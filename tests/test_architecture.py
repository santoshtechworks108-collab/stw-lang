"""Architecture and language component tests for STW Lang 2.0."""

import tempfile
from pathlib import Path
import unittest

from stw_lang import __version__, __author__
from stw_lang.ast_nodes import CommandCallNode, ProgramNode
from stw_lang.commands import register_all_commands
from stw_lang.doctor.diagnostics import run_diagnostics
from stw_lang.environment import Environment
from stw_lang.interpreter import Interpreter
from stw_lang.lexer import Token, TokenType, tokenize
from stw_lang.parser import Parser, execute_command, execute_script
from stw_lang.registry import CommandRegistry
from stw_lang.runtime import Runtime
from stw_lang.stdlib import filesystem, system, strings, math as stw_math


class TestLexer(unittest.TestCase):
    def test_tokenize_basic_command(self):
        tokens = tokenize('CRT FILE "notes.txt" WITH "Hello World"')
        self.assertEqual(tokens[0].value, "CRT")
        self.assertEqual(tokens[1].value, "FILE")
        self.assertEqual(tokens[2].type, TokenType.STRING)
        self.assertEqual(tokens[2].value, "notes.txt")
        self.assertEqual(tokens[3].value, "WITH")
        self.assertEqual(tokens[4].type, TokenType.STRING)
        self.assertEqual(tokens[4].value, "Hello World")
        self.assertEqual(tokens[-1].type, TokenType.EOF)

    def test_tokenize_string_escapes(self):
        tokens = tokenize(r'"Line 1\nLine 2\tTabbed"')
        self.assertEqual(tokens[0].value, "Line 1\nLine 2\tTabbed")


class TestParser(unittest.TestCase):
    def test_parse_tokens_to_ast(self):
        tokens = tokenize('CRT FILE "test.txt"')
        parser = Parser(tokens)
        ast = parser.parse()
        self.assertIsInstance(ast, ProgramNode)
        self.assertGreaterEqual(len(ast.statements), 1)
        self.assertIsInstance(ast.statements[0], CommandCallNode)
        self.assertEqual(ast.statements[0].command, "CRT")


class TestRegistryAndInterpreter(unittest.TestCase):
    def test_registry_registration(self):
        registry = CommandRegistry.reset_instance()
        register_all_commands(registry)
        commands = registry.list_commands()
        self.assertGreater(len(commands), 5)
        spec = registry.get("CRT FILE")
        self.assertEqual(spec.category, "Filesystem")

    def test_interpreter_executes_file_ops(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            env = Environment(working_directory=Path(tmp_dir))
            runtime = Runtime.reset_instance()
            runtime.current_env = env
            interpreter = Interpreter(runtime=runtime)

            res1 = interpreter.execute_line('CRT FILE "demo.txt" WITH "Testing STW 2.0"')
            self.assertIn("Created", res1.output)
            self.assertTrue((Path(tmp_dir) / "demo.txt").is_file())

            res2 = interpreter.execute_line('READ "demo.txt"')
            self.assertIn("Testing STW 2.0", res2.output)

            res3 = interpreter.execute_line('APPEND "demo.txt" WITH "\nSecond line"')
            self.assertIn("Appended to", res3.output)

            res4 = interpreter.execute_line('DEL FILE "demo.txt"')
            self.assertIn("Deleted", res4.output)
            self.assertFalse((Path(tmp_dir) / "demo.txt").exists())


class TestStandardLibrary(unittest.TestCase):
    def test_filesystem_stdlib(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            p = filesystem.crt_file("test.txt", "data", working_dir=Path(tmp_dir))
            self.assertTrue(p.is_file())
            _, content = filesystem.read_file("test.txt", working_dir=Path(tmp_dir))
            self.assertEqual(content, "data")
            self.assertTrue(filesystem.file_exists("test.txt", working_dir=Path(tmp_dir)))

    def test_system_stdlib(self):
        info = system.system_info()
        self.assertIn("os", info)
        self.assertIn("python_version", info)

    def test_strings_and_math_stdlib(self):
        self.assertEqual(strings.slugify("Hello World! 123"), "Hello_World_123")
        self.assertEqual(stw_math.clamp(15, 0, 10), 10)


class TestDoctor(unittest.TestCase):
    def test_diagnostics(self):
        report = run_diagnostics()
        self.assertIn(__version__, report)
        self.assertIn(__author__, report)
        self.assertIn("STW DOCTOR DIAGNOSTICS", report)


class TestBackwardCompatibility(unittest.TestCase):
    def test_execute_command(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            file_path = Path(tmp_dir) / "back_compat.txt"
            res = execute_command(f'CRT FILE "{file_path}" WITH "Backward Compatible"')
            self.assertIn("Created", res.output)
            self.assertTrue(file_path.is_file())

    def test_execute_script(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            script_path = Path(tmp_dir) / "test.stw"
            script_path.write_text(
                'CRT FILE "notes.txt" WITH "Script execution"\n'
                'READ "notes.txt"\n',
                encoding="utf-8",
            )
            results = execute_script(script_path)
            self.assertEqual(len(results), 2)
            self.assertIn("Created", results[0][1].output)
            self.assertIn("Script execution", results[1][1].output)


if __name__ == "__main__":
    unittest.main()
