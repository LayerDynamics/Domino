"""Keep the installed assembly, collision inventory and visibility rules in sync."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import runpy
from types import SimpleNamespace
import unittest
from xml.etree import ElementTree
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
collect = runpy.run_path(str(ROOT/'tools/p4-geometry.py'))['collect']


class GeometryInventory(unittest.TestCase):
    def setUp(self):
        with ZipFile(ROOT/'mechanical/domino-p4-electronics.FCStd') as model:
            tree = ElementTree.fromstring(model.read('Document.xml'))
        self.names = {obj.get('name') for obj in tree.findall('ObjectData/Object')
                      if obj.find("Properties/Property[@name='Shape']") is not None}
        self.doc = SimpleNamespace(Objects=[
            SimpleNamespace(Name=name, TypeId='Part::Feature', Visibility=True,
                            Shape=SimpleNamespace(isNull=lambda: False))
            for name in sorted(self.names)])

    def test_exact_saved_inventory(self):
        required = (ROOT/'tools/p4-installed-features.txt').read_text().splitlines()
        self.assertEqual(set(required), self.names)
        self.assertFalse({'Waveshare', 'USBElbowAllowance', 'HDMIElbowAllowance'} & self.names)
        self.assertTrue({'DisplaySeated', 'DSIRibbon', 'DSIPower'} <= self.names)

    def test_hidden_and_new_geometry_included_once(self):
        self.doc.Objects[0].Visibility = False
        self.doc.Objects.append(SimpleNamespace(Name='NewComponent', TypeId='PartDesign::Feature',
                                Visibility=False, Shape=SimpleNamespace(isNull=lambda: False)))
        self.doc.Objects.append(SimpleNamespace(Name='Assembly', TypeId='App::DocumentObjectGroup',
                                Visibility=False, Shape=SimpleNamespace(isNull=lambda: False)))
        output = StringIO()
        with redirect_stdout(output):
            found = collect(self.doc)
        self.assertEqual(set(found), self.names | {'NewComponent'})
        self.assertIn('NewComponent', output.getvalue())
        self.assertIn(self.doc.Objects[0].Name, output.getvalue())

    def test_missing_feature_cannot_be_replaced_by_equal_count(self):
        self.doc.Objects[0].Name = 'Unrelated'
        with self.assertRaisesRegex(ValueError, 'Missing installed features'):
            collect(self.doc)

    def test_null_hidden_feature_blocks_verification(self):
        self.doc.Objects[0].Visibility = False
        self.doc.Objects[0].Shape.isNull = lambda: True
        with self.assertRaisesRegex(ValueError, 'Null geometry'):
            collect(self.doc)
