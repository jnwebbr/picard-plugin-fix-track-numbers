"""Offline tests: synthetic metadata only, no disk writes or Picard GUI."""
import importlib.util
from pathlib import Path
import sys
import types
import tomllib
import unittest
from unittest.mock import Mock, patch


class Metadata(dict):
    __slots__ = ()


class File:
    def __init__(self, **metadata):
        self.metadata = Metadata(metadata)
        self.update = Mock()
        self.save = Mock(side_effect=AssertionError("must never save"))
        self.rename = Mock(side_effect=AssertionError("must never rename"))
        self.orig_metadata = dict(metadata)


class Cluster:
    def __init__(self, files):
        self.files = files
        self.update = Mock()
        self.save = Mock(side_effect=AssertionError("must never save"))


class BaseAction:
    def __init__(self):
        self.api = Mock()


ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("fix_sequence", ROOT / "__init__.py")
plugin = importlib.util.module_from_spec(spec)
api_module = types.ModuleType("picard.plugin3.api")
api_module.BaseAction = BaseAction
api_module.Cluster = Cluster
with patch.dict(sys.modules, {
    "picard": types.ModuleType("picard"),
    "picard.plugin3": types.ModuleType("picard.plugin3"),
    "picard.plugin3.api": api_module,
}):
    spec.loader.exec_module(plugin)


class TestSequence(unittest.TestCase):
    def setUp(self):
        self.action = plugin.FixTrackNumsUsingSeq()

    def assert_unwritten(self, files):
        for f in files:
            if f:
                f.save.assert_not_called()
                f.rename.assert_not_called()

    def test_registered_class_and_menu_label(self):
        api = Mock()
        plugin.enable(api)
        self.assertEqual(api.register_cluster_action.call_args_list, [
            unittest.mock.call(plugin.FixTrackNumsUsingTitles),
            unittest.mock.call(plugin.FixTrackNumsUsingSeq),
        ])
        self.assertEqual(self.action.TITLE, "Fix track numbers using sequence")

    def test_exact_order_and_only_tracknumber_changes(self):
        files = [
            File(title="Zulu", tracknumber="12", discnumber="2", artist="X"),
            File(title="Alpha", tracknumber="12", totaltracks="10"),
            File(title="Zulu", tracknumber="8", album="Y"),
        ]
        cluster = Cluster(files)
        self.action.callback([cluster])
        for i, f in enumerate(files, start=1):
            expected = dict(f.orig_metadata, tracknumber=str(i))
            self.assertEqual(f.metadata, expected)
            f.update.assert_called_once_with(signal=True)
        cluster.update.assert_called_once_with()
        self.assert_unwritten(files)
        cluster.save.assert_not_called()

    def test_multiple_clusters_restart_numbering(self):
        first = [File(title="B"), File(title="A")]
        second = [File(title="Y"), File(title="X")]
        self.action.callback([Cluster(first), Cluster(second)])
        self.assertEqual([f.metadata["tracknumber"] for f in first], ["1", "2"])
        self.assertEqual([f.metadata["tracknumber"] for f in second], ["1", "2"])

    def test_empty_and_non_cluster_are_ignored(self):
        empty = Cluster([])
        self.action.callback([None, object(), empty])
        empty.update.assert_not_called()

    def test_missing_metadata_keeps_original_position_semantics(self):
        titleless = File(album="Test")
        last = File(title="Track")
        self.action.callback([Cluster([titleless, None, File(), last])])
        self.assertEqual(titleless.metadata["tracknumber"], "1")
        self.assertEqual(last.metadata["tracknumber"], "4")

    def test_snapshot_retains_sequence_when_ui_refresh_reorders_list(self):
        files = [File(title="A"), File(title="B"), File(title="C")]
        cluster = Cluster(files.copy())
        files[0].update.side_effect = lambda **kwargs: cluster.files.reverse()
        self.action.callback([cluster])
        self.assertEqual([f.metadata["tracknumber"] for f in files], ["1", "2", "3"])

    def test_manifest(self):
        with (ROOT / "MANIFEST.toml").open("rb") as f:
            manifest = tomllib.load(f)
        self.assertEqual(manifest["api"], ["3.0"])
        self.assertEqual(manifest["license"], "GPL-3.0-or-later")
        self.assertEqual(manifest["name"], "Fix Track Numbers")


if __name__ == "__main__":
    unittest.main()
