"""Comprehensive Expanded Command Library & STW Doctor Tests (Part 4 & Part 5)."""

import os
from pathlib import Path
import tempfile
import unittest

from stw_lang.errors import STWError
from stw_lang.interpreter import Interpreter
from stw_lang.runtime import Runtime
from stw_lang.stdlib import filesystem, system, applications, web


class TestSTW2Expanded(unittest.TestCase):
    def setUp(self):
        self.runtime = Runtime.reset_instance()
        self.interpreter = Interpreter(runtime=self.runtime)

    def test_4_1_filesystem_expanded_commands(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)

            # CRT FOLDER
            res1 = self.interpreter.execute_line(f'CRT FOLDER "{tmp_path / "subdir"}"')
            self.assertIn("Created folder", res1.output)
            self.assertTrue((tmp_path / "subdir").is_dir())

            # CRT FILE
            fpath = tmp_path / "subdir" / "test.txt"
            res2 = self.interpreter.execute_line(f'CRT FILE "{fpath}" WITH "Sample Data"')
            self.assertIn("Created", res2.output)
            self.assertTrue(fpath.is_file())

            # LIST
            res3 = self.interpreter.execute_line(f'LIST "{tmp_path / "subdir"}"')
            self.assertIn("test.txt", res3.output)

            # FIND FILE
            res4 = self.interpreter.execute_line(f'FIND FILE "test" IN "{tmp_path / "subdir"}"')
            self.assertIn("test.txt", res4.output)

            # COPY FILE
            cpath = tmp_path / "subdir" / "copy.txt"
            res5 = self.interpreter.execute_line(f'COPY FILE "{fpath}" TO "{cpath}"')
            self.assertIn("Copied", res5.output)
            self.assertTrue(cpath.is_file())

            # MOVE FILE
            mpath = tmp_path / "moved.txt"
            res6 = self.interpreter.execute_line(f'MOVE FILE "{cpath}" TO "{mpath}"')
            self.assertIn("Moved", res6.output)
            self.assertTrue(mpath.is_file())

            # RENAME FILE
            rpath = tmp_path / "renamed.txt"
            res7 = self.interpreter.execute_line(f'RENAME FILE "{mpath}" TO "renamed.txt"')
            self.assertIn("Renamed", res7.output)
            self.assertTrue(rpath.is_file())

            # BURN & RESTORE
            burn_target = tmp_path / "burn_me.txt"
            filesystem.crt_file(str(burn_target), "To be burned")

            class ConfirmIO:
                def input(self, prompt):
                    return "Y"

            interp_io = Interpreter(runtime=self.runtime, io_handler=ConfirmIO())
            res8 = interp_io.execute_line(f'BURN "{burn_target}"')
            self.assertIn("BURNED", res8.output)
            self.assertFalse(burn_target.exists())

            res9 = interp_io.execute_line(f'RESTORE "burn_me.txt"')
            self.assertIn("Restored", res9.output)
            self.assertTrue(burn_target.is_file())

    def test_4_1_protected_system_path_guard(self):
        root_path = Path("C:\\Windows") if os.name == "nt" else Path("/usr")
        with self.assertRaises(STWError) as ctx:
            filesystem.delete_file(str(root_path))
        self.assertIn("Protected system path", str(ctx.exception))

    def test_4_2_system_commands(self):
        res1 = self.interpreter.execute_line("SYS INFO")
        self.assertIn("System Diagnostics", res1.output)

        res2 = self.interpreter.execute_line("SYS OS")
        self.assertIn("Build", res2.output)

        res3 = self.interpreter.execute_line("SYS MEMORY")
        self.assertTrue(len(res3.output) > 0)

        res4 = self.interpreter.execute_line("SYS DISK")
        self.assertIn("Disk Space", res4.output)

        res5 = self.interpreter.execute_line("WAIT 0.1 SECONDS")
        self.assertIn("Waited 0.1 seconds", res5.output)

    def test_4_4_web_search_commands(self):
        # Verify commands resolve and format clean status messages
        res1 = self.interpreter.execute_line('SRCH "Python automation"')
        self.assertIn("Opened web browser search", res1.output)

        res2 = self.interpreter.execute_line('YT "Flutter development"')
        self.assertIn("Opened YouTube video search", res2.output)

    def test_5_0_stw_doctor(self):
        res1 = self.interpreter.execute_line("STW DOCTOR")
        self.assertIn("STW DOCTOR DIAGNOSTICS", res1.output)

        res2 = self.interpreter.execute_line("STW DOCTOR --FULL")
        self.assertIn("PATH Directory Analysis", res2.output)


if __name__ == "__main__":
    unittest.main()
