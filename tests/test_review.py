from dataclasses import replace
import unittest
from arcloom import TreeLimits
from arcloom.contracts import Task
from arcloom_library import reviewed, make_reader, refreshed


class ReviewTests(unittest.TestCase):
    def test_conflict_does_not_guess(self):
        task = Task("id", "东馆《海底两万里》")
        ok = reviewed().build().run(task)
        self.assertEqual((ok.tree_steps, ok.tree_tool_calls), (4,2))
        self.assertIn("east#7", ok.answer)
        other = reviewed(make_reader(refreshed,"2")).build().run(task)
        self.assertEqual(other.status, "needs_input")
        self.assertIn("冲突", other.answer)
        failed = replace(reviewed(),tree_limits=TreeLimits(4,1)).build().run(task)
        self.assertEqual((failed.status, failed.tree_tool_calls), ("failed",1))
