"""Comprehensive tests for STW Lang 2.0 Modular Architecture."""

from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from stw_lang.errors import STWError
from stw_lang.interpreter import Interpreter
from stw_lang.lexer import tokenize, TokenType
from stw_lang.runtime import Runtime


class TestSTW2Modules(unittest.TestCase):
    def setUp(self):
        self.runtime = Runtime.reset_instance()
        self.interpreter = Interpreter(runtime=self.runtime)

    def test_1_selective_module_loading(self):
        # Initial state: no modules loaded
        self.assertFalse(self.runtime.module_manager.is_module_loaded("stwOperations"))

        # Use stwOperations
        res = self.interpreter.execute_line("Use stwOperations")
        self.assertIn("Loaded module stwOperations", res.output)
        self.assertTrue(self.runtime.module_manager.is_module_loaded("stwOperations"))

        # Alias / case variation: Use stwpdfoperation
        res2 = self.interpreter.execute_line("Use stwpdfoperation")
        self.assertIn("Loaded module stwPDFOperations", res2.output)
        self.assertTrue(self.runtime.module_manager.is_module_loaded("stwPDFOperations"))

        self.interpreter.execute_line("Use stwWebOperation")
        web_module = self.runtime.module_manager.get_module("stwWebOperations")
        res3 = self.interpreter.execute_line("Use stwWebOperations")
        self.assertIn("Loaded module stwWebOperations", res3.output)
        self.assertIs(web_module, self.runtime.module_manager.get_module("stwWebOperation"))

        self.interpreter.execute_line("Use stwPDFOperation")
        pdf_module = self.runtime.module_manager.get_module("stwPDFOperations")
        self.interpreter.execute_line("Use stwPDFOperations")
        self.assertIs(pdf_module, self.runtime.module_manager.get_module("stwPDFOperation"))

        # Unknown module error
        with self.assertRaises(STWError) as ctx:
            self.interpreter.execute_line("Use stwInvalidModule")
        self.assertIn("Unknown module", str(ctx.exception))

    def test_windows_path_literals_keep_backslashes(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            expected = str(Path(tmp_dir) / "tmp_output")
            token = next(token for token in tokenize(f'"{expected}"') if token.type == TokenType.STRING)
            self.assertEqual(token.value, expected)

    def test_2_stw_operations_file_workflows(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)
            self.interpreter.execute_line("Use stwOperations")

            # Direct CLI with AT clause
            sub_folder = tmp_path / "deep_dir" / "nested"
            res1 = self.interpreter.execute_line(f'CRT FOLDER "nested" AT "{sub_folder.parent}"')
            self.assertIn("Created folder", res1.output)
            self.assertTrue(sub_folder.is_dir())

            # File creation & write
            fpath = sub_folder / "script_data.txt"
            res2 = self.interpreter.execute_line(f'CRT FILE "{fpath}" WITH "Initial Data"')
            self.assertTrue(fpath.is_file())
            self.assertEqual(fpath.read_text(encoding="utf-8"), "Initial Data")

            # Read file
            res3 = self.interpreter.execute_line(f'READ "{fpath}"')
            self.assertIn("Initial Data", res3.output)

    def test_3_stw_web_operations_and_pdf_coordination(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            target_dir = Path(tmp_dir) / "Research_Output"

            # Case A: Only stwWebOperations loaded -> Markdown output only
            self.interpreter.execute_line("Use stwWebOperations")
            
            # Mock research output
            mock_res = patch("stw_lang.modules.web_operations.research").start()
            from stw_lang.scraper import Research, Source
            mock_res.return_value = Research("Quantum Computing", (
                Source("Quantum Intro", "https://example.com/q1", "Quantum mechanics principles applied to computation."),
            ))

            res1 = self.interpreter.execute_line(f'Research("Quantum Computing", "{target_dir}")')
            self.assertIn("Research report generated", res1.output)
            self.assertTrue((target_dir / "Quantum_Computing_Report.md").is_file())
            self.assertFalse((target_dir / "Quantum_Computing_Report.pdf").exists())

            # Case B: Both stwWebOperations and stwPDFOperations loaded -> Markdown + PDF generated
            self.interpreter.execute_line("Use stwPDFOperations")
            res2 = self.interpreter.execute_line(f'Research("Quantum Computing", "{target_dir}")')
            self.assertIn("Research reports generated", res2.output)
            self.assertIn("PDF", res2.output)
            self.assertTrue((target_dir / "Quantum_Computing_Report.pdf").is_file())

            patch.stopall()

    def test_4_stw_pdf_operations_themes_and_assets(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            pdf_mod = self.runtime.module_manager.get_module("stwPDFOperations")
            supported_themes = pdf_mod.get_supported_themes()
            self.assertIn("hero", supported_themes)
            self.assertIn("professional", supported_themes)
            self.assertIn("vibrant", supported_themes)

            # Generate PDF with 'professional' theme and custom assets
            doc_content = "# Technical Specifications\n\nDetailed architectural overview of STW 2.0."
            pdf_path = pdf_mod.create_pdf(
                source=doc_content,
                location=tmp_dir,
                output="TechSpec.pdf",
                theme="professional",
                title="STW 2.0 Architecture",
            )
            self.assertTrue(pdf_path.is_file())
            self.assertEqual(pdf_path.name, "TechSpec.pdf")
            with self.assertRaises(STWError):
                pdf_mod.create_pdf(
                    source=doc_content,
                    location=tmp_dir,
                    output="TechSpec.pdf",
                    theme="professional",
                )
            with self.assertRaises(STWError):
                pdf_mod.create_pdf(
                    source=doc_content,
                    location=tmp_dir,
                    output="../outside.pdf",
                )

            # Generate PDF with 'vibrant' theme
            pdf_path_vibrant = pdf_mod.create_pdf(
                source=doc_content,
                location=tmp_dir,
                output="TechSpec_Vibrant.pdf",
                theme="vibrant",
            )
            self.assertTrue(pdf_path_vibrant.is_file())

    def test_pdf_assets_fail_clearly_for_missing_and_unsupported_files(self):
        pdf_mod = self.runtime.module_manager.get_module("stwPDFOperations")
        with tempfile.TemporaryDirectory() as tmp_dir:
            output_dir = Path(tmp_dir) / "output"
            with self.assertRaisesRegex(STWError, "does not exist or is not a file"):
                pdf_mod.create_pdf(
                    source="# Content",
                    location=output_dir,
                    assets=Path(tmp_dir) / "missing.png",
                )
            self.assertFalse(output_dir.exists())

            unsupported_asset = Path(tmp_dir) / "asset.svg"
            unsupported_asset.write_text("<svg/>", encoding="utf-8")
            with self.assertRaisesRegex(STWError, "Unsupported PDF visual asset type"):
                pdf_mod.create_pdf(
                    source="# Content",
                    location=output_dir,
                    assets=unsupported_asset,
                )

            invalid_png = Path(tmp_dir) / "invalid.png"
            invalid_png.write_text("not an image", encoding="utf-8")
            with self.assertRaisesRegex(STWError, "not a readable PNG/JPEG image"):
                pdf_mod.create_pdf(
                    source="# Content",
                    location=output_dir,
                    assets=invalid_png,
                )

            from stw_lang.reporter import write_report
            from stw_lang.scraper import Research

            report_dir = Path(tmp_dir) / "report"
            with self.assertRaisesRegex(STWError, "does not exist or is not a file"):
                write_report(
                    Research("Asset Test", ()),
                    directory=report_dir,
                    asset_path=Path(tmp_dir) / "missing-logo.jpg",
                )
            self.assertFalse(report_dir.exists())

    def test_studyspace_asset_paths_resolve_from_script_directory(self):
        study = self.runtime.module_manager.load_module("stwStudySpace", self.runtime)
        with tempfile.TemporaryDirectory() as tmp_dir:
            project_dir = Path(tmp_dir).resolve()
            with patch.object(study, "generate_notes", return_value=(None, None)) as generate_notes:
                self.interpreter.execute_source(
                    'Assets: "assets/logo.png"\nGEN Notes AT "notes"',
                    report_directory=project_dir,
                )
            self.assertEqual(
                generate_notes.call_args.kwargs["assets"],
                project_dir / "assets" / "logo.png",
            )

    def test_5_studyspace_quiz_workflows(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            script_source = """
Use stwOperations
Use stwPDFOperations
Use stwWebOperations
Use stwStudySpace
stw.main()

Research("Artificial Intelligence").PrepareQuiz
Timer: 30sec
QuizCount: 5
Level: University
Grade: 12
Host: Local
GEN Quiz
"""
            res = self.interpreter.execute_source(script_source, report_directory=Path(tmp_dir))
            self.assertIn("Generated Quiz", res.output)
            self.assertIn("Artificial Intelligence", res.output)

    def test_6_studyspace_advanced_quiz_performance_analysis(self):
        class MockIO:
            def input(self, prompt):
                return "Student_Santosh"

        interp = Interpreter(runtime=self.runtime, io_handler=MockIO())
        script_source = """
Use stwOperations
Use stwPDFOperations
Use stwWebOperations
Use stwStudySpace
stw.main()

PopWindow( Input("username"), Button("okay") )
Research("Machine Learning").PrepareQuiz
.theme("hero")
RunCrawlsearch.PrepareQuizExplanation.Append( PrepareQuiz, "PrepareQuizExplanation" )
QuizCount: 5
Timer: 40sec
CheckAnswer."Student_Santosh"&"PrepareQuizExplanation"
PreparePerformanceAnalysis."Student_Santosh"
GEN QuizSession WITH PreparePerformanceAnalysis
Open QuizSession
"""
        with tempfile.TemporaryDirectory() as tmp_dir:
            res = interp.execute_source(script_source, report_directory=Path(tmp_dir))
        self.assertIn("Quiz Session Performance Analysis for Student_Santosh", res.output)
        self.assertIn("Score:", res.output)
        self.assertIn("Recommendations:", res.output)

    def test_7_studyspace_educational_notes_and_mindmap(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            notes_dir = Path(tmp_dir) / "Notes"
            script_source = f"""
Use stwOperations
Use stwPDFOperations
Use stwWebOperations
Use stwStudySpace
stw.main()

Research("Cybersecurity Principles").deep
PrepareNotes WITH Mindmap
Level: Robust
--ExamReady
Themes: Professional
GEN Notes AT "{notes_dir}"
"""
            res = self.interpreter.execute_source(script_source, report_directory=Path(tmp_dir))
            self.assertIn("Educational Notes generated", res.output)
            self.assertTrue((notes_dir / "Cybersecurity_Principles_Notes.md").is_file())
            self.assertTrue((notes_dir / "Cybersecurity_Principles_Notes.pdf").is_file())

            md_text = (notes_dir / "Cybersecurity_Principles_Notes.md").read_text(encoding="utf-8")
            self.assertIn("Conceptual Mindmap Structure", md_text)
            self.assertIn("ExamReady High-Yield Reference", md_text)
            self.assertIn("Comprehensive Source-Based Coverage", md_text)
            self.assertIn("Revision and Coverage Checklist", md_text)

    def test_deep_research_sources_are_reused_in_advanced_notes(self):
        from stw_lang.scraper import Research, Source

        source = Source("Refraction overview", "https://example.test/refraction", "Refraction source excerpt.")
        with tempfile.TemporaryDirectory() as tmp_dir:
            with patch(
                "stw_lang.modules.web_operations.research",
                return_value=Research("light refraction physics class 8", (source,)),
            ) as web_research, patch(
                "stw_lang.modules.study_space.research",
                side_effect=AssertionError("notes should reuse the deep research results"),
            ):
                result = self.interpreter.execute_source(
                    """
Use stwWebOperations
Use stwStudySpace
Research("light refraction physics class 8", "research").deep
PrepareNotes WITH Mindmap
Level: Advanced
Grade: 8
--ExamReady
GEN Notes AT "notes"
""",
                    report_directory=Path(tmp_dir),
                )
            self.assertIn("Educational Notes generated", result.output)
            web_research.assert_called_once_with("light refraction physics class 8", deep=True)
            markdown = Path(tmp_dir, "notes", "light_refraction_physics_class_8_Notes.md")
            content = markdown.read_text(encoding="utf-8")
            self.assertIn("Retrieved Sources:** 1", content)
            self.assertIn("Target Class/Grade:** 8", content)
            self.assertIn("https://example.test/refraction", content)

    def test_8_studyspace_textbook_question_banks(self):
        from stw_lang.scraper import Research, Source
        source = Source("Thermodynamics", "https://example.test/thermo", "Thermodynamics principles.")
        with tempfile.TemporaryDirectory() as tmp_dir:
            qna_dir = Path(tmp_dir) / "QuestionBank"
            script_source = f"""
Use stwOperations
Use stwPDFOperations
Use stwWebOperations
Use stwStudySpace
stw.main()

EdSearch("Physics Fundamentals", "Class 12", "Thermodynamics")
Report.EdSearch.Q&AFormat --examready
EdSearch.ChapterContentBasedQuiz
Structure.Marking(1,6)
QuizCount: Numerous
Themes: Vibrant
GEN Q&A AT "{qna_dir}"
"""
            with patch("stw_lang.modules.study_space.research", return_value=Research("Thermodynamics", (source,))):
                res = self.interpreter.execute_source(script_source)
            self.assertIn("Textbook Question Bank generated", res.output)
            self.assertTrue((qna_dir / "Physics_Fundamentals_ClassClass_12_Ch_Thermodynamics_QnA.md").is_file() or (qna_dir / "Physics_Fundamentals_Class12_Ch_Thermodynamics_QnA.md").is_file())

    def test_9_backward_compatibility_cli_without_modules(self):
        # Running direct CLI command CRT FOLDER without loading any module
        with tempfile.TemporaryDirectory() as tmp_dir:
            target = Path(tmp_dir) / "cli_folder"
            res = self.interpreter.execute_line(f'CRT FOLDER "{target}"')
            self.assertIn("Created folder", res.output)
            self.assertTrue(target.is_dir())

    def test_study_outputs_refuse_to_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            self.interpreter.execute_line("Use stwStudySpace")
            study = self.runtime.module_manager.get_module("stwStudySpace")
            with patch("stw_lang.modules.study_space.research") as mock_research:
                from stw_lang.scraper import Research

                mock_research.return_value = Research("Topic", ())
                study.generate_notes("Topic", tmp_dir, output_format="md")
                with self.assertRaises(STWError) as ctx:
                    study.generate_notes("Topic", tmp_dir, output_format="md")
            self.assertIn("Refusing to overwrite", str(ctx.exception))

    def test_interactive_quiz_scores_submitted_answers(self):
        from stw_lang.modules.study_space import QuizQuestion

        class QuizIO:
            @staticmethod
            def input(prompt):
                return "A"

        self.runtime.config.interactive = True
        interpreter = Interpreter(runtime=self.runtime, io_handler=QuizIO())
        study = self.runtime.module_manager.get_module("stwStudySpace")
        questions = [QuizQuestion(
            id=1,
            question="Which answer is correct?",
            options=["Correct", "Incorrect", "Incorrect", "Incorrect"],
            correct_answer="Correct",
            explanation="The submitted answer matches the key.",
        )]
        with patch.object(study, "prepare_quiz", return_value=questions):
            result = interpreter.execute_source("Use stwStudySpace\nGEN Quiz")
        self.assertIn("Score: 1/1 (Good)", result.output)

    def test_studyspace_rejects_unsupported_host_timer_and_marking_ranges(self):
            self.interpreter.execute_line("Use stwStudySpace")
            with self.assertRaisesRegex(STWError, "Only Host: Local is available"):
                self.interpreter.execute_source("Host: Cloud\nGEN Quiz")
            with self.assertRaisesRegex(STWError, "Timer must be between 1 and 3600"):
                self.interpreter.execute_line("Timer: 0sec")
            with self.assertRaisesRegex(STWError, "inclusive range from 1 to 6"):
                self.interpreter.execute_line("Structure.Marking(0,8)")
            with self.assertRaisesRegex(STWError, "not rendered in local text-mode quizzes"):
                self.interpreter.execute_source('Host: Local\nAssets: "missing.png"\nGEN Quiz')
            with self.assertRaisesRegex(STWError, "Unknown PDF theme"):
                self.runtime.module_manager.get_module("stwStudySpace").prepare_quiz(
                    "test", theme="celestial-live",
                )

    def test_question_bank_has_bounded_count_and_edition_provenance(self):
            from stw_lang.modules.study_space import STWStudySpace
            from stw_lang.scraper import Research, Source

            study = STWStudySpace()
            with tempfile.TemporaryDirectory() as tmp_dir:
                output_dir = Path(tmp_dir) / "limited"
                with self.assertRaisesRegex(STWError, "between 1 and 20, or Numerous"):
                    study.generate_question_bank(
                        "A Book", "Class 12", "Chapter 1", output_dir,
                        marking_tiers=[1, 2, 3, 4, 5, 6], quiz_count=21,
                    )
                self.assertFalse(output_dir.exists())

                source = Source("Reference", "https://example.test/chapter", "Chapter source content.")
                with patch("stw_lang.modules.study_space.research", return_value=Research("Query", (source,))):
                    markdown_path, pdf_path = study.generate_question_bank(
                        "A Book", "Class 12", "Chapter 1", output_dir,
                        marking_tiers=[1], quiz_count="Numerous",
                    )
                self.assertIsNone(pdf_path)
                content = markdown_path.read_text(encoding="utf-8")
                self.assertIn("Edition Verification:** Not verified", content)
                self.assertIn("In-Text Question Provenance:** Not verified", content)
                self.assertIn("**Question Count:** 5 per mark tier (5 total)", content)
                self.assertIn("https://example.test/chapter", content)

    def test_research_report_burn_is_explicitly_unsupported(self):
            with self.assertRaisesRegex(STWError, "behavior is unspecified"):
                self.interpreter.execute_line("Burn (Research).md")

    def test_pdf_rendering_with_markdown_formatting_and_numericals(self):
        from stw_lang.reporter import write_pdf

        with tempfile.TemporaryDirectory() as tmp_dir:
            sample_md = """# Physics Notes: Refraction

## Key Section
- **Point 1:** Speed of light is $3 \\times 10^8 \\text{ m/s}$.
- **Point 2:** Snell's Law $n = \\frac{\\sin i}{\\sin r}$.

| Medium | Refractive Index |
| Air | 1.00 |
| Glass | 1.50 |

> 📐 **Numerical Problem 1: Calculation of Refractive Index**
> **Given Data:** $c = 3 \\times 10^8 \\text{ m/s}$, $v = 2 \\times 10^8 \\text{ m/s}$
> **Formula Used:** $n = c / v$
> **Step-by-Step Solution:** $n = 3/2 = 1.5$
> 🟢 **Final Answer: Refractive Index = 1.5**
"""
            pdf_path = write_pdf(sample_md, location=tmp_dir, output_filename="test_refraction.pdf", theme_name="hero")
            self.assertTrue(pdf_path.is_file())
            self.assertGreater(pdf_path.stat().st_size, 1000)

    def test_studyspace_generate_notes_includes_physics_numericals(self):
        from stw_lang.modules.study_space import STWStudySpace
        from stw_lang.scraper import Research, Source

        study = STWStudySpace()
        with tempfile.TemporaryDirectory() as tmp_dir:
            source = Source("Refraction of Light", "https://en.wikipedia.org/wiki/Refraction", "Refraction is bending of light.")
            with patch("stw_lang.modules.study_space.research", return_value=Research("refraction of light", (source,))):
                md_path, _ = study.generate_notes("refraction of light", tmp_dir, depth="Robust", exam_ready=True, output_format="md")

            content = md_path.read_text(encoding="utf-8")
            self.assertIn("## 4. Solved Numerical Problems & Step-by-Step Worked Examples", content)
            self.assertIn("Numerical Problem 1: Calculation of Refractive Index", content)
            self.assertIn("Given Data:", content)
            self.assertIn("Formula Used:", content)
            self.assertIn("Step-by-Step Solution:", content)
            self.assertIn("Final Answer:", content)
            self.assertIn("Key Physics Formulas & Physical Constants", content)

    def test_gen_quiz_command(self):
        from stw_lang.scraper import Research, Source

        source = Source("Photosynthesis", "https://example.com/plant", "Plants convert sunlight into energy.")
        with patch("stw_lang.modules.study_space.research", return_value=Research("Photosynthesis", (source,))):
            res = self.interpreter.execute_line('GEN QUIZ "Photosynthesis|Chapter 4|Biology" --grade8')
            self.assertIn("=== STW Interactive Quiz Session ===", res.output)
            self.assertIn("Topic:     Photosynthesis", res.output)
            self.assertIn("Chapter:   Chapter 4", res.output)
            self.assertIn("Subject:   Biology", res.output)
            self.assertIn("Grade:     Class 8", res.output)
            self.assertIn("Questions: 10", res.output)

    def test_gen_quiz_command_interactive(self):
        from stw_lang.scraper import Research, Source

        prompts_received = []

        class MockIO:
            def input(self, prompt):
                prompts_received.append(prompt)
                return "A"

            def print(self, text):
                pass

        source = Source("Photosynthesis", "https://example.com/plant", "Plants convert sunlight into energy.")
        self.runtime.config.interactive = True
        self.interpreter.io_handler = MockIO()

        with patch("stw_lang.modules.study_space.research", return_value=Research("Photosynthesis", (source,))):
            res = self.interpreter.execute_line('GEN QUIZ "Photosynthesis|Chapter 4|Biology" --grade8')
            self.assertEqual(len(prompts_received), 10)
            self.assertIn("Q1.", prompts_received[0])
            self.assertIn("  A.", prompts_received[0])
            self.assertIn("Answer (A-D): ", prompts_received[0])
            self.assertIn("=== Quiz Performance Summary ===", res.output)


if __name__ == "__main__":
    unittest.main()

