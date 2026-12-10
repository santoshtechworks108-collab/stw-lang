"""Deterministic tests for Python, Git, and Flutter workflow integration."""

import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from stw_lang.developer_tools import ToolResult, ToolRunner
from stw_lang.commands.workflow_commands import _flutter_invocation
from stw_lang.errors import STWError
from stw_lang.interpreter import Interpreter
from stw_lang.runtime import Runtime, RuntimeConfig


class FakeRunner:
    def __init__(self) -> None:
        self.calls = []
        self.git_root = None

    def find(self, tool, configured_path=None):
        if tool == "python":
            return configured_path or "python"
        return f"C:\\Tools\\{tool}.exe"

    def run(self, executable, arguments, **kwargs):
        arguments = list(arguments)
        self.calls.append((executable, arguments, kwargs))
        if arguments == ["rev-parse", "--show-toplevel"]:
            if self.git_root is None:
                return ToolResult(executable, tuple(arguments), 128, "", "not a repository")
            return ToolResult(executable, tuple(arguments), 0, str(self.git_root), "")
        return ToolResult(executable, tuple(arguments), 0, "fake output", "")


class TestDeveloperWorkflows(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.directory = Path(self.temp.name)
        self.runtime = Runtime.reset_instance(RuntimeConfig(working_directory=self.directory))
        self.interpreter = Interpreter(runtime=self.runtime)
        self.fake = FakeRunner()
        self.runner_patch = patch("stw_lang.commands.workflow_commands._RUNNER", self.fake)
        self.runner_patch.start()

    def tearDown(self):
        self.runner_patch.stop()
        self.temp.cleanup()

    def test_python_commands_use_selected_interpreter_and_argument_list(self):
        script = self.directory / "my main.py"
        script.write_text("print('ok')", encoding="utf-8")
        result = self.interpreter.execute_line('PY RUN "my main.py" "arg with spaces"')
        self.assertIn("fake output", result.output)
        executable, argv, kwargs = self.fake.calls[-1]
        self.assertEqual(executable, self.runtime.selected_python)
        self.assertEqual(argv, [str(script.resolve()), "arg with spaces"])
        self.assertEqual(kwargs["cwd"], self.directory)
        self.assertNotIn("shell", kwargs)

    def test_python_install_requires_interactive_confirmation_and_validates_name(self):
        with self.assertRaisesRegex(STWError, "Confirmation required"):
            self.interpreter.execute_line('PY INSTALL "requests"')

        with self.assertRaisesRegex(STWError, "Invalid package name"):
            self.interpreter.execute_line('PY INSTALL "--index-url=https://example.invalid"')

        self.runtime.config.interactive = True
        self.runtime.confirmation_handler = lambda prompt: "NO"
        result = self.interpreter.execute_line('PY INSTALL "requests"')
        self.assertIn("cancelled", result.output)
        self.assertEqual(self.fake.calls, [])

    def test_confirmed_python_install_targets_selected_interpreter(self):
        self.runtime.config.interactive = True
        self.runtime.confirmation_handler = lambda prompt: "YES"
        self.interpreter.execute_line('PY INSTALL "requests"')
        executable, argv, _kwargs = self.fake.calls[-1]
        self.assertEqual(executable, self.runtime.selected_python)
        self.assertEqual(argv, ["-m", "pip", "install", "requests"])

    def test_venv_activation_changes_stw_selection_only(self):
        venv = self.directory / ".venv"
        python = venv / ("Scripts" if os.name == "nt" else "bin") / ("python.exe" if os.name == "nt" else "python")
        python.parent.mkdir(parents=True)
        python.touch()
        result = self.interpreter.execute_line('PY VENV ACTIVATE ".venv"')
        self.assertIn("parent terminal environment was not changed", result.output)
        self.assertEqual(self.runtime.selected_python, str(python.resolve()))
        self.assertEqual(self.runtime.active_venv, venv.resolve())

    def test_git_requires_repository_and_checks_operation_target(self):
        with self.assertRaisesRegex(STWError, "not inside a Git repository"):
            self.interpreter.execute_line("GIT STATUS")

        self.fake.git_root = self.directory
        result = self.interpreter.execute_line("GIT STATUS")
        self.assertIn("fake output", result.output)
        self.assertEqual(self.fake.calls[-1][1], ["status", "--short", "--branch"])
        self.assertEqual(self.fake.calls[-1][2]["cwd"], self.directory)

    def test_git_pull_requires_exact_interactive_confirmation(self):
        self.fake.git_root = self.directory
        self.runtime.config.interactive = True
        self.runtime.confirmation_handler = lambda prompt: "NO"
        result = self.interpreter.execute_line("GIT PULL")
        self.assertIn("cancelled", result.output)
        self.assertEqual(self.fake.calls[-1][1], ["rev-parse", "--show-toplevel"])

    def test_git_branch_creation_validates_name_and_uses_argument_list(self):
        self.fake.git_root = self.directory
        self.interpreter.execute_line('GIT BRANCH CREATE "feature/demo"')
        self.assertEqual(self.fake.calls[-1][1], ["branch", "feature/demo"])

    def test_missing_tool_errors_include_install_guidance(self):
        class MissingRunner:
            def find(self, tool, configured_path=None):
                return None

            def run(self, *args, **kwargs):
                raise AssertionError("A missing tool must not be executed")

        with patch("stw_lang.commands.workflow_commands._RUNNER", MissingRunner()):
            with self.assertRaisesRegex(STWError, "Install Git"):
                self.interpreter.execute_line("GIT INIT")
            with self.assertRaisesRegex(STWError, "Install Flutter"):
                self.interpreter.execute_line("FLUTTER VERSION")
            result = self.interpreter.execute_line("PY CHECK")
            self.assertIn("Python was not found", result.output)

    def test_flutter_project_detection_and_command_arguments(self):
        with self.assertRaisesRegex(STWError, "not a Flutter project"):
            self.interpreter.execute_line("FLUTTER BUILD APK")

        (self.directory / "pubspec.yaml").write_text("name: app", encoding="utf-8")
        result = self.interpreter.execute_line("FLUTTER BUILD APK")
        self.assertIn("fake output", result.output)
        self.assertEqual(self.fake.calls[-1][1], ["build", "apk"])

    def test_windows_flutter_batch_launcher_uses_dart_without_shell(self):
        flutter_root = self.directory / "Flutter"
        launcher = flutter_root / "bin" / "flutter.bat"
        dart = flutter_root / "bin" / "cache" / "dart-sdk" / "bin" / "dart.exe"
        snapshot = flutter_root / "bin" / "cache" / "flutter_tools.snapshot"
        dart.parent.mkdir(parents=True)
        launcher.touch()
        dart.touch()
        snapshot.touch()
        executable, arguments = _flutter_invocation(str(launcher), ["doctor", "-v"])
        if os.name == "nt":
            self.assertEqual(executable, str(dart.resolve()))
            self.assertEqual(arguments, ["--disable-dart-dev", str(snapshot.resolve()), "doctor", "-v"])

    def test_flutter_dependency_install_requires_confirmation(self):
        (self.directory / "pubspec.yaml").write_text("name: app", encoding="utf-8")
        with self.assertRaisesRegex(STWError, "Confirmation required"):
            self.interpreter.execute_line("FLUTTER PUB GET")

        self.runtime.config.interactive = True
        self.runtime.confirmation_handler = lambda prompt: "NO"
        result = self.interpreter.execute_line("FLUTTER PUB GET")
        self.assertIn("cancelled", result.output)
        self.assertEqual(self.fake.calls, [])

    def test_natural_language_adapter_uses_existing_stw_command(self):
        result = self.interpreter.execute_line(
            'INTERPRET "Create a folder called My Project."'
        )
        self.assertIn("Created folder", result.output)
        self.assertTrue((self.directory / "My Project").is_dir())
        self.assertTrue(self.interpreter.execute_line(
            'INTERPRET "Find all Python files in this directory"'
        ).output.startswith("No files matching '*.py' found in"))

        with self.assertRaisesRegex(STWError, "does not support"):
            self.interpreter.execute_line('INTERPRET "Open Calculator"')

    def test_natural_language_rejects_unsupported_or_malicious_requests(self):
        with self.assertRaisesRegex(STWError, "does not support"):
            self.interpreter.execute_line(
                'INTERPRET "run python -c import os and delete files"'
            )
        with self.assertRaisesRegex(STWError, "folder name only"):
            self.interpreter.execute_line(
                'INTERPRET "Create a folder called ..\\\\outside"'
            )

    def test_runner_reports_exit_codes_and_timeouts(self):
        runner = ToolRunner(timeout=0.1)
        with patch(
            "stw_lang.developer_tools.subprocess.run",
            return_value=SimpleNamespace(returncode=7, stdout="", stderr="bad"),
        ) as process_run:
            result = runner.run("git", ["status"])
            self.assertEqual(result.returncode, 7)
            self.assertIn("bad", result.output)
            process_run.assert_called_once()
            self.assertFalse(process_run.call_args.kwargs["shell"])

        import subprocess
        with patch(
            "stw_lang.developer_tools.subprocess.run",
            side_effect=subprocess.TimeoutExpired(["git", "status"], 0.1),
        ):
            with self.assertRaisesRegex(STWError, "timed out"):
                runner.run("git", ["status"])


if __name__ == "__main__":
    unittest.main()
