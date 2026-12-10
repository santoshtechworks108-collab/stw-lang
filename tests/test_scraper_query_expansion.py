from unittest.mock import patch

from stw_lang.scraper import (
    Source,
    _build_queries,
    _split_query,
    research,
)


TOPIC = "Living and non-living thing"


def test_living_and_nonliving_topics_expand_to_biotic_abiotic():
    parts = _split_query(TOPIC)

    wiki_queries, web_queries = _build_queries(
        TOPIC, parts, ("biotic abiotic",)
    )

    assert "biotic abiotic" in wiki_queries
    assert "biotic abiotic" in web_queries


def test_biotic_abiotic_search_results_pass_relevance_filter():
    source = Source(
        "Biotic and abiotic factors",
        "https://example.org/biotic-abiotic",
        "Biotic and abiotic factors describe living and non-living components "
        "of an ecosystem.",
    )

    with (
        patch("stw_lang.scraper._wikipedia_sources", return_value=[source]) as wikipedia,
        patch("stw_lang.scraper._search_results", return_value=[]),
        patch("stw_lang.scraper._expand_wikipedia"),
    ):
        result = research(TOPIC)

    assert result.sources == (source,)
    assert "biotic abiotic" in wikipedia.call_args.args[1]
