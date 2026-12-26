"""No real GUI sessions are touched."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from types import SimpleNamespace as Obj
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import p4_view as view


class ViewerSources(unittest.TestCase):
    def test_only_installed_head_board_and_assembly(self):
        expected = view.ROOT / "electronics/DominoP4/Head/OptionA/HeadAKeyed.kicad_pcb"
        self.assertTrue(expected.is_file())
        for mode in ("pcb", "pcb3d", "keyed"):
            self.assertEqual(view.view_source(mode), expected)
        self.assertEqual(view.view_source("cad"), view.ROOT / "mechanical/domino-p4-electronics.FCStd")
        with patch.object(view, "session", return_value=(None, [])), patch("builtins.print") as log:
            self.assertEqual(view.main(["--status"]), 0)
            log.assert_any_call("On disk", expected, view.sha(expected))


class Viewer(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name).resolve()
        self.path = self.root / "part.FCStd"
        self.path.write_text("saved")
        state = patch.multiple(view, MODEL=self.path, PCB=self.path, STATE=self.root)
        state.start()
        self.addCleanup(state.stop)

    def test_dirty_unknown_or_foreign(self):
        d = Obj(FileName=str(self.path))
        app = Obj(listDocuments=lambda: {"doc":d}, ActiveDocument=d)
        gui = Obj(activeDocument=lambda:Obj(Modified=True))
        self.assertFalse(view.safe_to_replace(app,gui,None,None))
        self.assertFalse(view.safe_to_replace(app,gui,d,self.path))
        self.assertFalse(view.safe_to_replace(app,gui,Obj(FileName=str(self.path)),self.path))
        self.assertFalse(view.safe_to_replace(app,gui,d,self.root))

    @patch.object(view.subprocess, "Popen")
    @patch.object(view, "processes", return_value=[4,5])
    def test_multiple_cad_sessions(self, processes, launch):
        self.assertEqual(view.main(["cad"]),1)
        launch.assert_not_called()

    @patch.object(view.subprocess, "Popen")
    @patch.object(view, "processes", return_value=[4,5])
    def test_pcb_preview_reuses_managed_listener_alongside_foreign(self, processes, launch):
        view.put(self.root/"owner.json", dict(pid=4))
        self.assertEqual(view.session(),(4,[5]))
        with patch.object(view.uuid,"uuid4",return_value=Obj(hex="new")):
            view.put(self.root/"reply.json",dict(pid=4,id="new",target=str(self.path),revision="saved"))
            view.preview("pcb3d",self.root,"saved",self.path)
        launch.assert_not_called()
        processes.return_value=[5]
        self.assertEqual(view.session(),(None,[5]))

    @patch.object(view.subprocess, "Popen")
    @patch.object(view, "processes", return_value=[])
    def test_lock_alone_blocks_editor(self, processes, launch):
        lock=self.path.with_name("~"+self.path.name+".lck")
        lock.touch()
        self.assertEqual(view.main(["pcb"]),1)
        launch.assert_not_called()
        self.assertTrue(lock.exists())

    @patch.object(view.subprocess,"run")
    def test_changed_during_export(self, run):
        def write(*a, **kw):
            (self.root/"HeadAKeyed.step").write_text("ISO-10303-21;MANIFOLD_SOLID_BREP END-ISO-10303-21;")
            self.path.write_text("changed")
        run.side_effect=write
        with self.assertRaises(ValueError):
            view.export_board(self.root,view.sha(self.path))

    def test_native_timer_reuse_refresh_and_dirty_refusal(self):
        docs={}
        app=Obj(ActiveDocument=None,listDocuments=lambda:docs)
        def load(path):
            d=Obj(FileName=path,Name="Part",Objects=[1])
            docs["Part"]=app.ActiveDocument=d
            return d
        app.openDocument=Mock(side_effect=load)
        app.closeDocument=Mock(side_effect=docs.pop)
        visible=Obj(Modified=False,getInEdit=lambda:None)
        win=Mock()
        gui=Obj(activeDocument=lambda:visible,Control=Obj(activeDialog=lambda:False),
                getMainWindow=lambda:win)
        qt=Mock()
        with patch.dict(sys.modules, FreeCAD=app, FreeCADGui=gui, PySide=Obj(QtCore=qt)):
            view.listen(self.root)
        tick=qt.QTimer.return_value.timeout.connect.call_args.args[0]
        def request(n):
            sha=view.sha(self.path)
            view.put(self.root/"request.json",dict(mode="cad",expires=10**12,id=n,revision=sha,sha=sha,target=str(self.path)))
            tick()
            return json.loads((self.root/"reply.json").read_text())
        self.assertIn("revision",request(1))
        self.assertIn("revision",request(2))
        self.assertEqual(app.openDocument.call_count,1)
        visible.Modified=True
        self.path.write_text("new")
        self.assertIn("error",request(3))
        app.closeDocument.assert_not_called()
        visible.Modified=False
        self.assertEqual(request(4)["revision"],view.sha(self.path))
        app.closeDocument.assert_called_once_with("Part")
        self.assertEqual(len(docs),1)
        retired = self.root / "Retired.FCStd"
        retired.write_text("old")
        view.put(self.root/"request.json",dict(mode="pcb3d",expires=10**12,id="old",
            revision=view.sha(self.path),sha=view.sha(retired),target=str(retired)))
        tick()
        self.assertIn("Unexpected preview path",json.loads((self.root/"reply.json").read_text())["error"])
        self.assertEqual(len(docs),1)
        # Same board, changed external STEP model. Refresh the managed snapshot.
        for n in (5,6):
            target=self.root/str(n)/"HeadAKeyed.FCStd"
            target.parent.mkdir()
            target.write_text(str(n))
            view.put(self.root/"request.json",dict(mode="pcb3d",expires=10**12,id=n,
                revision=view.sha(self.path),sha=view.sha(target),target=str(target)))
            tick()
            reply=json.loads((self.root/"reply.json").read_text())
            self.assertEqual(reply.get("target"),str(target),reply)
            self.assertEqual(len(docs),1)


if __name__=="__main__":
    unittest.main()
