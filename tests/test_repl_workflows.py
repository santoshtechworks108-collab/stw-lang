"""REPL multiline and workflow help tests."""

import io
import unittest
from unittest.mock import patch

from rich.console import Console

from stw_lang.help_system import help_text
from stw_lang.parser import execute_command
from stw_lang.repl import _block_end, _block_start, run_repl
from stw_lang.runtime import Runtime
from stw_lang.errors import STWError


class TestReplWorkflows(unittest.TestCase):
    def test_bye_exits_the_interactive_session(self):
        self.assertTrue(execute_command("BYE").should_exit)

    def test_multiline_block_recognition_supports_nested_and_ui_blocks(self):
        self.assertEqual(_block_start("IF TRUE"), "IF")
        self.assertEqual(_block_start("ON CLICK save_button"), "CLICK")
        self.assertEqual(_block_start("ADD BUTTONS IN GRID VIEW:"), "BUTTONS")
        self.assertEqual(_block_end("END CLICK"), "CLICK")
        self.assertEqual(_block_end("END IF"), "IF")

    def test_repl_collects_nested_multiline_source(self):
        runtime = Runtime.reset_instance()
        lines = iter([
            "SET result TO 0",
            "IF TRUE",
            "IF TRUE",
            "SET result TO 42",
            "END IF",
            "END IF",
            "EXIT",
        ])

        class FakeSession:
            def prompt(self, prompt):
                return next(lines)

        console = Console(file=io.StringIO(), force_terminal=False)
        with patch("stw_lang.repl.PromptSession", return_value=FakeSession()), patch(
            "stw_lang.repl.FileHistory"
        ):
            self.assertEqual(run_repl(console), 0)
        self.assertEqual(runtime.current_env.get("result"), 42)

    def test_contextual_help_lists_only_supported_workflow_commands(self):
        self.assertIn("PY RUN", help_text("PYTHON"))
        self.assertIn("GIT STATUS", help_text("GIT"))
        self.assertIn("FLUTTER DOCTOR", help_text("FLUTTER"))
        self.assertIn("CRT FOLDER", help_text("FILE"))
        self.assertIn("Stw.main()", help_text("UI"))
        self.assertIn("FUNCTION", help_text("LANGUAGE"))

    def test_unknown_help_suggests_nearby_commands(self):
        with self.assertRaises(STWError) as error:
            help_text("FLUTER")
        self.assertIn("Did you mean", str(error.exception))


if __name__ == "__main__":
    unittest.main()
