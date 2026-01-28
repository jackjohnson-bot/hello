from pathlib import Path

from comp_scraper.sources.template_source import TemplateSource


def test_template_source_parse():
    fixture = Path("tests/fixtures/template_source.html")
    source = TemplateSource(str(fixture))
    raw = source.fetch(source.build_requests(None)[0], client=None, out_dir=Path("tests/fixtures"))
    rows = source.parse(raw)
    assert len(rows) == 2
    assert rows[0]["property_name"] == "Riverfront Flats"
