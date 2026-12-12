"""Comprehensive Core Language Tests for STW Lang 2.0 (Part 3)."""

from pathlib import Path
import tempfile
import unittest

from stw_lang.errors import STWError
from stw_lang.evaluator import evaluate_expression
from stw_lang.interpreter import Interpreter
from stw_lang.runtime import Runtime


class TestSTW2Core(unittest.TestCase):
    def setUp(self):
        self.runtime = Runtime.reset_instance()
        self.interpreter = Interpreter(runtime=self.runtime)

    def test_3_1_assignment_mode_and_data_types(self):
        source = """
ASSIGNMENT:

name = "Santosh Choubey"
age = 24
height = 5.9
is_developer = TRUE
skills = ["Python", "Flutter", "Automation"]
profile = {
    "name": name,
    "age": age,
    "designation": "Software Developer"
}
address = NULL
info = (
    name,
    age,
    "Software Developer"
)

SAVE
"""
        res = self.interpreter.execute_source(source)
        self.assertIn("saved successfully", res.output)
        self.assertEqual(self.runtime.current_env.get("name"), "Santosh Choubey")
        self.assertEqual(self.runtime.current_env.get("age"), 24)
        self.assertEqual(self.runtime.current_env.get("height"), 5.9)
        self.assertEqual(self.runtime.current_env.get("is_developer"), True)
        self.assertEqual(self.runtime.current_env.get("skills"), ["Python", "Flutter", "Automation"])
        self.assertEqual(self.runtime.current_env.get("address"), None)
        self.assertEqual(self.runtime.current_env.get("info"), ("Santosh Choubey", 24, "Software Developer"))

    def test_3_2_manipulate_data_mode(self):
        # Setup initial variables
        self.runtime.current_env.set("name", "Santosh")
        self.runtime.current_env.set("age", 24)
        self.runtime.current_env.set("skills", ["Python", "Flutter"])
        self.runtime.current_env.set("profile", {"name": "Santosh", "age": 24})

        source = """
MANIPULATE DATA:

SHOW name
UPDATE age TO 25
ADD "Dart" TO skills
REMOVE "Python" FROM skills
UPDATE profile.age TO 26

OVER
"""
        res = self.interpreter.execute_source(source)
        self.assertIn("Santosh", res.output)
        self.assertEqual(self.runtime.current_env.get("age"), 25)
        self.assertEqual(self.runtime.current_env.get("skills"), ["Flutter", "Dart"])
        self.assertEqual(self.runtime.current_env.get("profile")["age"], 26)

    def test_3_3_expressions_and_calculations(self):
        self.runtime.current_env.set("total", 100)
        val1 = evaluate_expression("total + 50 * 2", environment=self.runtime.current_env)
        self.assertEqual(val1, 200)

        val2 = evaluate_expression("(20 + 10) * 5", environment=self.runtime.current_env)
        self.assertEqual(val2, 150)

        val3 = evaluate_expression("total >= 100 AND 5 > 2", environment=self.runtime.current_env)
        self.assertEqual(val3, True)

        val4 = evaluate_expression("NOT (total == 50)", environment=self.runtime.current_env)
        self.assertEqual(val4, True)

        with self.assertRaises(STWError):
            evaluate_expression("100 / 0", environment=self.runtime.current_env)

    def test_3_4_conditional_execution(self):
        source = """
SET marks TO 85

IF marks >= 90
    PRINT "Excellent"
ELSE IF marks >= 75
    PRINT "Very Good"
ELSE
    PRINT "Needs Practice"
END IF
"""
        res = self.interpreter.execute_source(source)
        self.assertEqual(res.output, "Very Good")

    def test_3_5_loops_repeat_for_while(self):
        source1 = """
REPEAT 3 TIMES
    PRINT "Loop"
END REPEAT
"""
        res1 = self.interpreter.execute_source(source1)
        self.assertEqual(res1.output, "Loop\nLoop\nLoop")

        self.runtime.current_env.set("skills", ["Python", "Flutter"])
        source2 = """
FOR EACH item IN skills
    PRINT item
END FOR
"""
        res2 = self.interpreter.execute_source(source2)
        self.assertEqual(res2.output, "Python\nFlutter")

        source3 = """
SET counter TO 1
WHILE counter <= 3
    PRINT counter
    SET counter TO counter + 1
END WHILE
"""
        res3 = self.interpreter.execute_source(source3)
        self.assertEqual(res3.output, "1\n2\n3")

    def test_3_5_infinite_loop_guard(self):
        self.runtime.config.max_loop_iterations = 10
        source = """
WHILE TRUE
    PRINT "Infinite"
END WHILE
"""
        with self.assertRaises(STWError) as ctx:
            self.interpreter.execute_source(source)
        self.assertIn("STW ERROR E107", str(ctx.exception))

    def test_3_6_functions_and_procedures(self):
        source = """
FUNCTION ADD WITH a, b
    RETURN a + b
END FUNCTION

SET result TO CALL ADD WITH 10, 20
PRINT result
"""
        res = self.interpreter.execute_source(source)
        self.assertEqual(res.output, "30")

    def test_3_7_input_and_output(self):
        class DummyIO:
            def input(self, prompt):
                return "Santosh"

        interp = Interpreter(runtime=self.runtime, io_handler=DummyIO())
        res = interp.execute_source('ASK "Name?" AND STORE IN username\nPRINT "Hello " + username')
        self.assertEqual(res.output, "Hello Santosh")
        self.assertEqual(self.runtime.current_env.get("username"), "Santosh")

    def test_3_9_script_execution_and_isolation(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            script_path = Path(tmp_dir) / "test_program.stw"
            script_path.write_text("""
ASSIGNMENT:
x = 42
SAVE
PRINT "Value is " + x
""", encoding="utf-8")

            # Isolated execution
            res = self.interpreter.run_script_file(script_path, in_current=False)
            self.assertIn("Value is 42", res.output)
            self.assertFalse(self.runtime.current_env.has("x"))

            # Current environment execution
            res2 = self.interpreter.run_script_file(script_path, in_current=True)
            self.assertIn("Value is 42", res2.output)
            self.assertTrue(self.runtime.current_env.has("x"))
            self.assertEqual(self.runtime.current_env.get("x"), 42)

    def test_3_10_error_formatting(self):
        with self.assertRaises(STWError) as ctx:
            self.interpreter.execute_source("PRINT undefined_var")
        self.assertIn("STW ERROR E102", str(ctx.exception))

    def test_1x_backward_compatibility(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            fpath = Path(tmp_dir) / "notes.txt"
            res1 = self.interpreter.execute_line(f'CRT FILE "{fpath}" WITH "STW 1.x compat"')
            self.assertIn("Created", res1.output)

            res2 = self.interpreter.execute_line(f'READ "{fpath}"')
            self.assertIn("STW 1.x compat", res2.output)

    def test_append_and_stw_run_fixes(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            fpath = Path(tmp_dir) / "append_test.txt"
            fpath.write_text("Line 1\n", encoding="utf-8")

            # Multiline string append
            res1 = self.interpreter.execute_line(f'APPEND "{fpath}" WITH "\nLine 2\nLine 3"')
            self.assertIn("Appended", res1.output)
            self.assertEqual(fpath.read_text(encoding="utf-8"), "Line 1\n\nLine 2\nLine 3")

            # Empty string append
            res2 = self.interpreter.execute_line(f'APPEND "{fpath}" WITH ""')
            self.assertIn("Appended", res2.output)

            # STW RUN execution
            sub_script = Path(tmp_dir) / "sub.stw"
            sub_script.write_text('PRINT "Subscript executed"', encoding="utf-8")
            res3 = self.interpreter.execute_line(f'STW RUN "{sub_script}"')
            self.assertIn("Subscript executed", res3.output)

            res4 = self.interpreter.execute_line(f'RUN "{sub_script}"')
            self.assertIn("Subscript executed", res4.output)


if __name__ == "__main__":
    unittest.main()
