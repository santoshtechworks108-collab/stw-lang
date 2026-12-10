"""Tests for STW application parsing, models, and interpreter-backed events."""

import tempfile
import unittest
from pathlib import Path

from stw_lang.errors import STWError
from stw_lang.interpreter import Interpreter
from stw_lang.runtime import Runtime


class FakeBackend:
    def __init__(self) -> None:
        self.dialogs: list[tuple[str, str]] = []
        self.updates: list[tuple[str, str, str]] = []

    def run(self, application, interpreter):
        self.application = application
        self.interpreter = interpreter
        interpreter.runtime.current_env.set("first", 4)
        interpreter.runtime.current_env.set("second", 7)
        application.events.dispatch("calculate_button", "click", interpreter)
        return 0

    def set_component_property(self, identifier, property_name, value):
        self.updates.append((identifier, property_name, value))

    def show_dialog(self, kind, message):
        self.dialogs.append((kind, message))

    def ask(self, prompt):
        return True


class TestApplications(unittest.TestCase):
    def setUp(self) -> None:
        self.runtime = Runtime.reset_instance()
        self.backend = FakeBackend()
        self.interpreter = Interpreter(runtime=self.runtime, application_backend=self.backend)

    def test_window_controls_layout_theme_and_interpreter_event(self):
        result = self.interpreter.execute_source(
            'Stw.main()\n'
            'CRT WINDOW "Calculator"\n'
            'DEVICE desktop\n'
            'SET WINDOW SIZE TO 400 BY 500\n'
            'SET WINDOW THEME TO FUTURISTIC --LIVE(CELESTIAL)\n'
            'INPUT "First number" AS first TYPE INTEGER\n'
            'INPUT "Second number" AS second TYPE INTEGER\n'
            'ADD BUTTON "Calculate" AS calculate_button\n'
            'ON CLICK calculate_button\n'
            '    SET result TO first + second\n'
            '    SHOW MESSAGE result\n'
            'END CLICK\n'
            'ADD BUTTONS IN GRID VIEW WITH 2 COLUMNS:\n'
            '    "One"\n'
            '    "Two"\n'
            'END BUTTONS\n'
            'RUN APPLICATION\n'
        )

        self.assertEqual(result.output, "")
        self.assertEqual(self.backend.application.title, "Calculator")
        self.assertEqual(self.backend.application.size, (400, 500))
        self.assertEqual(self.backend.application.themes.effect, "CELESTIAL")
        self.assertEqual(self.backend.application.layouts.groups[0].kind, "grid")
        self.assertEqual(self.backend.application.layouts.groups[0].columns, 2)
        self.assertEqual(self.runtime.current_env.get("result"), 11)
        self.assertEqual(self.backend.dialogs, [("message", "11")])

    def test_component_updates_and_position_shorthand(self):
        self.interpreter.execute_source(
            'Stw.main()\n'
            'CRT WINDOW "Labels"\n'
            'ADD LABEL "Welcome" AS welcome_label\n'
            '.PlaceAtCenter\n'
            'SET welcome_label TEXT TO "Hello"\n'
        )
        component = self.interpreter.application.components.get("welcome_label")
        self.assertEqual(component.position, "CENTER")
        self.assertEqual(component.text, "Hello")

    def test_input_default_and_vertical_layout(self):
        self.interpreter.execute_source(
            'Stw.main()\nCRT WINDOW "Form"\n'
            'INPUT "Age" AS age TYPE INTEGER DEFAULT 18\n'
            'ADD BUTTONS IN VERTICAL VIEW:\n"Save"\n"Cancel"\nEND BUTTONS\n'
        )
        component = self.interpreter.application.components.get("age")
        self.assertEqual(component.default_value, 18)
        self.assertEqual(self.interpreter.application.layouts.groups[0].kind, "vertical")

    def test_unknown_platform_fails_instead_of_faking_support(self):
        with self.assertRaisesRegex(STWError, "backend is not available"):
            self.interpreter.execute_source(
                'Stw.main()\nCRT WINDOW "Mobile"\nDEVICE android\nRUN APPLICATION\n'
            )

    def test_missing_and_duplicate_component_identifiers_are_reported(self):
        with self.assertRaisesRegex(STWError, "Unknown application component"):
            self.interpreter.execute_source(
                'Stw.main()\nCRT WINDOW "Invalid"\nON CLICK missing\nEND CLICK\n'
            )

        with self.assertRaisesRegex(STWError, "already in use"):
            self.interpreter.execute_source(
                'Stw.main()\nCRT WINDOW "Duplicate"\n'
                'ADD BUTTON "One" AS action\nADD LABEL "Two" AS action\n'
            )

    def test_theme_validation_and_live_property_update(self):
        with self.assertRaisesRegex(STWError, "Unknown window theme"):
            self.interpreter.execute_source(
                'Stw.main()\nSET WINDOW THEME TO RAINBOW\n'
            )

        self.interpreter.execute_source(
            'Stw.main()\nCRT WINDOW "Update"\n'
            'ADD LABEL "Before" AS title\n'
            'SET title TEXT TO "After"\n'
        )
        self.assertEqual(self.interpreter.application.components.get("title").text, "After")
        self.assertEqual(self.backend.updates[-1], ("title", "text", "After"))

    def test_script_errors_keep_original_file_and_line(self):
        with tempfile.TemporaryDirectory() as directory:
            script = Path(directory) / "invalid.stw"
            script.write_text(
                'Stw.main()\n\nCRT WINDOW "Broken"\nSET WINDOW THEME TO RAINBOW\n',
                encoding="utf-8",
            )
            with self.assertRaises(STWError) as error:
                self.interpreter.run_script_file(script, in_current=True)
            self.assertEqual(error.exception.line, 4)
            self.assertEqual(error.exception.file, str(script.resolve()))


if __name__ == "__main__":
    unittest.main()
