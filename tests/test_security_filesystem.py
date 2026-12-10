"""Security and Filesystem protection regression tests for STW Lang 2.0."""

import io
import os
from pathlib import Path
import tempfile
import sys
import unittest
from unittest.mock import MagicMock, patch

from rich.console import Console
from stw_lang.errors import STWError
from stw_lang.interpreter import Interpreter
from stw_lang.repl import run_repl
from stw_lang.runtime import Runtime, RuntimeConfig
from stw_lang.stdlib import filesystem, system


class TestSecurityFilesystem(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.work_dir = Path(self.temp_dir.name).resolve()
        self.runtime = Runtime.reset_instance(RuntimeConfig(working_directory=self.work_dir))
        self.interpreter = Interpreter(runtime=self.runtime)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_protected_paths_ancestry_detection(self):
        # System root is protected
        root = Path("C:\\") if sys.platform == "win32" else Path("/")
        self.assertTrue(filesystem.is_critical_path(root))
        self.assertTrue(filesystem.is_protected_target(root))

        # System OS dir is protected
        sys_dir = Path(os.environ.get("SystemRoot", "C:\\Windows")) if sys.platform == "win32" else Path("/etc")
        if sys_dir.exists():
            self.assertTrue(filesystem.is_critical_path(sys_dir))
            self.assertTrue(filesystem.is_protected_target(sys_dir))
            # Child inside OS system directory is protected
            child = sys_dir / "sub_item"
            self.assertTrue(filesystem.is_protected_target(child))

        # Home directory itself is protected from deletion/replacement
        home = Path.home()
        self.assertTrue(filesystem.is_critical_path(home))
        self.assertTrue(filesystem.is_protected_target(home))

        # Descendants inside Home directory are ALLOWED
        home_child = home / "my_stw_test_project_12345" / "sub_file.txt"
        self.assertFalse(filesystem.is_protected_target(home_child))
        self.assertFalse(filesystem.is_critical_path(home_child))

    def test_file_operations_block_protected_targets(self):
        sys_target = Path("C:\\Windows\\poison.txt") if sys.platform == "win32" else Path("/etc/poison.txt")
        
        with self.assertRaises(STWError) as cm:
            filesystem.crt_file(str(sys_target), "bad content", working_dir=self.work_dir)
        self.assertIn("Protected system path", str(cm.exception))

        with self.assertRaises(STWError) as cm:
            filesystem.write_file(str(sys_target), "bad content", working_dir=self.work_dir)
        self.assertIn("Protected system path", str(cm.exception))

        with self.assertRaises(STWError) as cm:
            filesystem.delete_file(str(Path.home()), working_dir=self.work_dir)
        self.assertIn("Protected system path", str(cm.exception))

    def test_destination_path_protection(self):
        src_file = self.work_dir / "source.txt"
        src_file.write_text("hello", encoding="utf-8")
        sys_dst = Path("C:\\Windows\\copied.txt") if sys.platform == "win32" else Path("/etc/copied.txt")

        with self.assertRaises(STWError) as cm:
            filesystem.copy_file(str(src_file), str(sys_dst), working_dir=self.work_dir)
        self.assertIn("protected system path", str(cm.exception).lower())

        with self.assertRaises(STWError) as cm:
            filesystem.move_file(str(src_file), str(sys_dst), working_dir=self.work_dir)
        self.assertIn("protected system path", str(cm.exception).lower())

        sys_dir = Path("C:\\Windows") if sys.platform == "win32" else Path("/etc")
        with self.assertRaises(STWError) as cm:
            filesystem.rename_file(str(sys_dir), "new_name", working_dir=self.work_dir)
        self.assertIn("protected system path", str(cm.exception).lower())

    def test_symlink_traversal_escape_prevention(self):
        sys_dir = Path(os.environ.get("SystemRoot", "C:\\Windows")) if sys.platform == "win32" else Path("/etc")
        if not sys_dir.exists():
            return

        symlink_path = self.work_dir / "symlink_to_sys"
        try:
            os.symlink(sys_dir, symlink_path, target_is_directory=True)
        except (OSError, NotImplementedError):
            self.skipTest("Symlinks not supported in current environment.")

        target_file_via_symlink = symlink_path / "poison.txt"
        with self.assertRaises(STWError) as cm:
            filesystem.crt_file(str(target_file_via_symlink), "data", working_dir=self.work_dir)
        self.assertIn("Protected system path", str(cm.exception))

        with self.assertRaises(STWError) as cm:
            filesystem.delete_file(str(symlink_path), working_dir=self.work_dir)
        self.assertIn("Protected system path", str(cm.exception))

    def test_bi_directional_ancestry_check_for_directory_deletion(self):
        root = Path("C:\\") if sys.platform == "win32" else Path("/")
        with self.assertRaises(STWError) as cm:
            filesystem.delete_file(str(root), working_dir=self.work_dir)
        self.assertIn("Protected system path", str(cm.exception))

    def test_shell_injection_prevention_in_system_and_applications(self):
        payload = "test_file.txt; echo INJECTED"
        with self.assertRaises(STWError):
            system.run_command(payload, timeout=5)

        # Process listing uses list arguments without shell=True
        with patch("subprocess.check_output", return_value="fake process list") as mock_chk:
            res = system.sys_process()
            self.assertIn("fake process list", res)
            args, kwargs = mock_chk.call_args
            self.assertIsInstance(args[0], list)
            self.assertNotIn("shell", kwargs)

    def test_open_file_no_shell(self):
        test_file = self.work_dir / "test.txt"
        test_file.write_text("content", encoding="utf-8")

        if sys.platform == "win32":
            with patch("os.startfile") as mock_start:
                filesystem.open_file(str(test_file), working_dir=self.work_dir)
                mock_start.assert_called_once_with(str(test_file))
        else:
            with patch("subprocess.run") as mock_run:
                filesystem.open_file(str(test_file), working_dir=self.work_dir)
                self.assertFalse(mock_run.call_args.kwargs.get("shell", True))

    def test_repl_error_recovery_preserves_environment(self):
        self.runtime.current_env.set("pre_var", 99)

        lines = iter([
            "IF TRUE",
            "SET result TO invalid +++ syntax",
            "END IF",
            "EXIT"
        ])
        class FakeSession:
            def prompt(self, prompt):
                return next(lines)
        
        with patch("stw_lang.repl.PromptSession", return_value=FakeSession()), patch("stw_lang.repl.FileHistory"):
            run_repl(Console(file=io.StringIO(), force_terminal=False))

        # Verify environment variable defined before error was PRESERVED
        self.assertEqual(self.runtime.current_env.get("pre_var"), 99)

    def test_interactive_delete_confirmation(self):
        target = self.work_dir / "to_delete.txt"
        target.write_text("del me", encoding="utf-8")

        # Confirm NO cancels deletion
        mock_handler = MagicMock(return_value="N")
        with self.assertRaises(STWError) as cm:
            filesystem.delete_file(str(target), working_dir=self.work_dir, confirm=True, io_handler=MagicMock(input=mock_handler))
        self.assertIn("cancelled", str(cm.exception).lower())
        self.assertTrue(target.exists())

        # Confirm YES completes deletion
        mock_handler_yes = MagicMock(return_value="Y")
        deleted = filesystem.delete_file(str(target), working_dir=self.work_dir, confirm=True, io_handler=MagicMock(input=mock_handler_yes))
        self.assertEqual(deleted, target)
        self.assertFalse(target.exists())


if __name__ == "__main__":
    unittest.main()
