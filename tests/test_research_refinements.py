from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from stw_lang.parser import execute_command, execute_script
from stw_lang.scraper import (
    Research,
    _article_text,
    _clean,
    _canonical_url,
    _normalize_query,
    _search_results,
    _topic_terms,
)
from stw_lang.reporter import _slug, write_report


class ResearchRefinementTests(unittest.TestCase):
    def test_excerpt_ends_at_sentence_or_word_boundary(self):
        complete_sentence = "A complete sentence that ends here. "
        text = complete_sentence + "continuing words " * 20
        self.assertEqual(_clean(text, 60), "A complete sentence that ends here...")

        excerpt = _clean("alpha beta gamma delta epsilon zeta", 17)
        self.assertEqual(excerpt, "alpha beta...")

    def test_query_normalization_keeps_core_hyphenated_topic(self):
        topic = "EVOLUTION OF EARTH AND IT'S BIO-DIVERSITY"
        self.assertEqual(_normalize_query(topic), "EVOLUTION EARTH BIO DIVERSITY")
        terms = _topic_terms(topic)
        self.assertTrue({"evolution", "earth", "biodiversity"}.issubset(terms))
        self.assertNotIn("its", terms)
        self.assertIn("ai", _topic_terms("AI"))

    def test_web_search_filters_noise_before_source_cap(self):
        html = """
        <div class="result">
          <a class="result__a" href="https://example.com/instagram">Instagram account tips</a>
          <a class="result__snippet">Create an account and share pictures.</a>
        </div>
        <div class="result">
          <a class="result__a" href="https://example.com/biodiversity">Earth biodiversity and evolution</a>
          <a class="result__snippet">A relevant overview of biodiversity on Earth.</a>
        </div>
        """

        class Response:
            text = html

            @staticmethod
            def raise_for_status():
                return None

        with patch("stw_lang.scraper.requests.get", return_value=Response()):
            results = _search_results("evolution earth biodiversity", {"evolution", "earth", "biodiversity"})
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0][0], "Earth biodiversity and evolution")

    def test_non_english_article_is_skipped(self):
        class Response:
            headers = {"Content-Type": "text/html; charset=utf-8"}
            content = b'<html lang="it"><body><main>Articolo sulla biodiversita della Terra.</main></body></html>'

            @staticmethod
            def raise_for_status():
                return None

        with patch("stw_lang.scraper.requests.get", return_value=Response()):
            self.assertEqual(_article_text("https://example.it/topic", {"earth"}), "")

    def test_italian_article_without_language_tag_is_skipped(self):
        class Response:
            headers = {"Content-Type": "text/html; charset=utf-8"}
            content = (
                "<html><body><main>Come studiare la biodiversita della Terra. "
                "Questo articolo spiega la vita e l'ambiente naturale.</main></body></html>"
            ).encode("utf-8")

            @staticmethod
            def raise_for_status():
                return None

        with patch("stw_lang.scraper.requests.get", return_value=Response()):
            self.assertEqual(_article_text("https://example.com/topic", {"terra"}), "")

    def test_report_slug_collapses_repeated_underscores(self):
        self.assertEqual(_slug("It's  bio-diversity"), "It_s_bio-diversity")

    def test_mobile_wikipedia_url_deduplicates_with_canonical_page(self):
        self.assertEqual(
            _canonical_url("https://en.m.wikipedia.org/wiki/Evolution?output=1"),
            _canonical_url("https://en.wikipedia.org/wiki/Evolution"),
        )

    def test_script_reports_default_beside_script(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            script_dir = Path(temporary_directory) / "STW_Test"
            script_dir.mkdir()
            script = script_dir / "research.stw"
            script.write_text('RESEARCH "earth biodiversity"\n', encoding="utf-8")
            research_result = Research("earth biodiversity", ())
            with (
                patch("stw_lang.scraper.research", return_value=research_result),
                patch("stw_lang.reporter.write_report", return_value=(Path("report.pdf"), Path("report.md"))) as write,
            ):
                execute_script(script)
            self.assertEqual(write.call_args.kwargs["directory"], script_dir.resolve())

    def test_explicit_report_directory_is_relative_to_active_project(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            project = Path(temporary_directory)
            research_result = Research("earth", ())
            with (
                patch("stw_lang.scraper.research", return_value=research_result),
                patch("stw_lang.reporter.write_report", return_value=(Path("report.pdf"), Path("report.md"))) as write,
            ):
                execute_command('RESEARCH "earth" TO "reports"', report_directory=project)
            self.assertEqual(write.call_args.kwargs["directory"], project / "reports")

    def test_report_writes_pdf_markdown_and_local_logo(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            output = Path(temporary_directory) / "reports"
            report = Research("Earth's  Bio-Diversity", ())
            pdf, markdown = write_report(report, output)
            self.assertEqual(pdf.name, "Earth_s_Bio-Diversity_Report.pdf")
            self.assertTrue(pdf.is_file())
            self.assertIn("assets/Santosh_TechWorks_Developer_Icon_512.png", markdown.read_text(encoding="utf-8"))
            self.assertTrue((output / "assets" / "Santosh_TechWorks_Developer_Icon_512.png").is_file())


if __name__ == "__main__":
    unittest.main()
