import unittest
from dataclasses import replace

from arcloom import TreeLimits
from arcloom.contracts import Task
from arcloom_library import consumer, guided, library, updated


class LibraryTests(unittest.TestCase):
    def test_read_only_child_and_budget(self):
        task = Task("id", "东馆《海底两万里》")
        result = library().build().run(task)
        self.assertEqual((result.answer, result.tree_steps, result.tree_tool_calls), ("东馆 可借 [east#7]", 4, 2))
        stopped = replace(library(), tree_limits=TreeLimits(4, 1)).build().run(task)
        self.assertEqual((stopped.status, stopped.answer, stopped.tree_tool_calls), ("failed", "tree_tool_limit", 1))

    def test_clarification_absence_and_failure(self):
        host = library().build()
        missing = host.run(Task("id", "《海底两万里》"))
        self.assertEqual((missing.status, missing.tree_tool_calls), ("needs_input", 0))
        self.assertIn("没有", host.run(Task("id", "东馆《其他》")).answer)
        broken = host.run(Task("id", "东馆《故障样本》"))
        self.assertEqual((broken.status, broken.answer), ("failed", "catalog_unavailable"))

    def test_replacing_or_removing_service(self):
        profile = replace(library(), plugins=(consumer, updated))
        self.assertIn("east#9", profile.build().run(Task("id", "东馆《海底两万里》")).answer)
        with self.assertRaisesRegex(ValueError, "library.reader@1"):
            replace(profile, plugins=(consumer,)).build()

    def test_installed_skill_precedes_query(self):
        result = guided().build().run(Task("id", "西馆《海底两万里》"))
        self.assertEqual([o.tool for o in result.state.history], ["load_skill__catalog-guide", "lookup_catalog"])
        self.assertEqual(len(result.state.history[0].result["sha256"]), 64)
        self.assertIn("west#8", result.answer)
