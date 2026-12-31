"""Regression tests of the original title-based numbering semantics."""
import itertools
import unittest
from test_sequence import File, Cluster, plugin


class TestTitles(unittest.TestCase):
    def setUp(self):
        self.action = plugin.FixTrackNumsUsingTitles()

    def files(self, names):
        return [File(title=name, tracknumber="99", album="Sample", discnumber="1")
                for name in names]

    def assert_numbers(self, files, numbers):
        for file, number in zip(files, numbers):
            self.assertEqual(file.metadata, dict(file.orig_metadata, tracknumber=str(number)))
            self.assertEqual(file.update.call_count, 1)
            file.save.assert_not_called()
            file.rename.assert_not_called()

    def test_original_documented_example(self):
        files = self.files(["Unit 1 - Lesson 1", "Unit 1 - Lesson 2",
                            "Unit 2 - Lesson 10", "Unit 2 - Lesson 1"])
        self.action.callback([Cluster(files)])
        self.assert_numbers(files, [1, 2, 4, 3])

    def test_all_permutations_sort_numerically(self):
        names = ["Unit 1 - Lesson 9", "Unit 1 - Lesson 10",
                 "Unit 2 - Lesson 1", "Unit 10 - Lesson 1"]
        expected = {name: i for i, name in enumerate(names, 1)}
        for permutation in itertools.permutations(names):
            with self.subTest(permutation=permutation):
                files = self.files(permutation)
                self.action.callback([Cluster(files)])
                self.assert_numbers(files, [expected[name] for name in permutation])

    def test_equal_numeric_pairs_preserve_sequence(self):
        files = self.files(["Unit 1 - Lesson 1 (a)", "Unit 1 - Lesson 1 (b)",
                            "Unit 1 - Lesson 2"])
        self.action.callback([Cluster(files)])
        self.assert_numbers(files, [1, 2, 3])

    def test_invalid_titles_are_ignored(self):
        files = self.files(["Intro", "1-1", "2-2-2", "3-3"])
        self.action.callback([Cluster(files)])
        # Original uses positions in the cluster, not a compressed list if
        # titles are skipped; the invalid titles and their numbers are intact.
        self.assertEqual([f.metadata["tracknumber"] for f in files], ["99", "2", "99", "4"])
        files[0].update.assert_not_called()
        files[2].update.assert_not_called()

    def test_duplicate_title_matches_legacy_behavior(self):
        # The original plugin requires unique titles; duplicate titles receive
        # the same last-assigned number. Do not silently change that behavior.
        files = self.files(["1-1", "1-1", "1-2"])
        self.action.callback([Cluster(files)])
        self.assert_numbers(files, [2, 2, 3])

    def test_multiple_clusters(self):
        files = self.files(["2-1", "1-1"])
        others = self.files(["4-1", "3-1"])
        self.action.callback([Cluster(files), Cluster(others)])
        self.assert_numbers(files, [2, 1])
        self.assert_numbers(others, [2, 1])

    def test_title_action_snapshot(self):
        files = self.files(["2-1", "1-1", "3-1"])
        cluster = Cluster(files.copy())
        files[0].update.side_effect = lambda **kwargs: cluster.files.reverse()
        self.action.callback([cluster])
        self.assert_numbers(files, [2, 1, 3])

    def test_empty_and_non_cluster_ignore(self):
        empty = Cluster([])
        self.action.callback([None, object(), empty])
        empty.update.assert_not_called()


if __name__ == "__main__":
    unittest.main()
