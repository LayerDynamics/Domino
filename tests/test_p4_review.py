import contextlib
import io
import json
import re
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import p4_review as review


class ReviewTests(unittest.TestCase):
    def test_actual_inventory(self):
        report = review.inspect()
        ids = [c['id'] for c in report['components']]
        self.assertEqual(len(ids),len(set(ids)))
        self.assertIn('supplier.uno.stp',ids)
        self.assertNotIn('supplier.display.step',ids)
        self.assertIn('B46',ids)
        active = json.loads((review.ROOT/'docs/engineering/p4-board-inventory.json').read_text())
        expected = {Path(path).name for path in active['installed']}
        self.assertEqual(len(expected),13)
        self.assertIn('CT155.J155',ids)
        self.assertIn('CT155.CT155',ids)
        self.assertEqual(active['installed']['DominoP4/Head/OptionA/CT155/CT155'][0],'CurrentBoard')
        self.assertEqual({b['name'] for b in report['boards']},expected)
        self.assertIn('HeadAKeyed.J207',ids)
        self.assertIn('Panel51.J52',ids)
        self.assertNotIn('H3',ids)
        for retired in ('Head','HeadA','HeadHub'):
            with self.assertRaisesRegex(ValueError,'No architecture record'):
                review.inspect(board=retired)
        for board in report['boards']:
            self.assertTrue(board['sha256'])
            self.assertEqual(board['sha256'],board['review']['sha256'])
        for issue in report['architecture']:
            self.assertNotIn('missing or unregistered interface board',issue)
            self.assertNotIn('missing from PCB',issue)
        panel = review.inspect(board='Panel51')
        self.assertIn('DSIPower',{r['id'] for r in panel['components']})
        self.assertFalse(any('absent from BOM' in m for m in report['architecture']))
        # Pin the ADC sensing circuits as well as the original power interfaces.
        # Panel51's two M2 holes are PCB-only. HeadAKeyed lists its holes in all three files.
        for name,folder,bom,column,groups,holes in [
            ('HeadAKeyed','Head/OptionA','HeadAKeyed.csv','Refs',
             {'C':9,'H':2,'J':9,'R':10,'TP':2,'U':3},set()),
            ('Panel51','Power/Panel51','circuit.csv','ref',
             {'C':4,'D':1,'F':1,'J':3,'R':8,'TP':2,'U':2},{'H51','H52'}),
        ]:
            base = review.ROOT/'electronics/DominoP4'/folder
            start = 201 if name == 'HeadAKeyed' else 51
            expected = {f'{prefix}{i}' for prefix,n in groups.items()
                        for i in range(start,start+n)}
            with self.subTest(board=name):
                self.assertCountEqual([row[column] for row in review.rows(base/bom)],expected)
                schematic = (base/(name+'.kicad_sch')).read_text()
                refs = re.findall(r'\(property\s+"Reference"\s+"([A-Z]+[0-9]+)"',schematic)
                self.assertCountEqual(refs,expected)
                self.assertCountEqual([key.split('.',1)[1] for key in ids
                                       if key.startswith(name+'.')],expected | holes)
                if holes:
                    pcb = (base/(name+'.kicad_pcb')).read_text()
                    blocks = re.split(r'\(footprint\s+"',pcb)[1:]
                    self.assertCountEqual([re.search(r'\(property\s+"Reference"\s+"([^"]+)"',b)[1]
                                           for b in blocks if b.startswith('MountingHole:MountingHole_2.2mm_M2"')],holes)

    def test_gates(self):
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(review.main([]),0)
            self.assertEqual(review.main(['--strict','--board','HeadAKeyed']),1)
            self.assertEqual(review.main(['--strict','--architecture','--board','HeadAKeyed']),1)

    def test_design_gate_and_evidence_invalidation(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            register = root / review.REGISTER
            register.parent.mkdir(parents=True)
            config = json.loads((review.ROOT/review.REGISTER).read_text())
            pcb = 'electronics/Backplane/Backplane.kicad_pcb'
            design = config['boards']['Backplane']
            for source in [pcb, design['basis']['source'], *config['inventories']]:
                (root/source).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(review.ROOT/source,root/source)
            design.update(decision='custom justified',minimum='isolated ports',gap='fuse routing',
                          reviewer='fixture',comparison={k:'fixture comparison' for k in review.FIT})
            def check():
                register.write_text(json.dumps(config))
                return review.inspect(root,board='Backplane')
            self.assertEqual(check()['architecture'],['Backplane missing justification'])
            design['justification']='isolation requires local fuses'
            self.assertFalse(check()['architecture'])
            self.assertFalse(check()['qualified'])
            proof = root/'proof.txt'
            proof.write_text('sample fixture')
            config['evidence']['Backplane.J1']=dict(level=4,source=proof.name,
                sha256=review.digest(proof),revision=next(c['revision'] for c in check()['components']
                if c['id']=='Backplane.J1'),reviewer='inspector',result='pass')
            def level():
                return next(c['level'] for c in check()['components'] if c['id']=='Backplane.J1')
            self.assertEqual(level(),'Q4')
            item = config['evidence']['Backplane.J1']
            item['result']='failed'
            self.assertEqual(level(),'Q0')
            item['result']='pass'
            with (root/pcb).open('a') as f:
                f.write('\n')
            self.assertEqual(level(),'Q0')
            item['revision']=next(c['revision'] for c in check()['components'] if c['id']=='Backplane.J1')
            self.assertEqual(level(),'Q4')
            proof.write_text('different sample')
            self.assertEqual(level(),'Q0')
            with (root/pcb).open('a') as f:
                f.write('\n')
            self.assertIn('Backplane unreviewed board revision',check()['architecture'])


if __name__=='__main__':
    unittest.main()
