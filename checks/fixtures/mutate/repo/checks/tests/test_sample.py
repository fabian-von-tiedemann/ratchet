"""The tests of sample.py. checks/tests/test_mutate.py runs them through checks/mutate.py, in a scratch copy of this
fixture, and never as part of the suite: the directory holds no __init__.py, so discover does not reach it."""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import sample


class Clamp(unittest.TestCase):
    def setUp(self):
        if not sample.ENABLED:
            self.skipTest("sample is not enabled")

    def test_a_negative_value_is_clamped(self):
        self.assertEqual(sample.clamp(-1), 0)

    def test_a_positive_value_is_kept(self):
        self.assertEqual(sample.clamp(2), 2)

    def test_a_wrong_expectation(self):
        # Red as it stands, for a run before the mutation that does not pass.
        self.assertEqual(sample.clamp(-1), -1)

    @unittest.skip("never runs")
    def test_never_runs(self):
        self.assertEqual(sample.clamp(-1), 0)
