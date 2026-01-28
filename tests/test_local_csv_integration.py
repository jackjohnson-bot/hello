from pathlib import Path

from comp_scraper.config import GeographySpec, MarketSpec, RunConfig, SourceConfig
from comp_scraper.scrape import scrape


def test_local_csv_end_to_end(tmp_path: Path):
    market = MarketSpec(
        market_name="Test Market",
        geography=GeographySpec(cities=["Portland"]),
    )
    source = SourceConfig(
        name="local_csv",
        type="local_csv",
        options={"csv_path": "example_configs/sample_comps.csv"},
    )
    config = RunConfig(market=market, sources=[source])
    result = scrape(config, sources=["local_csv"], out_dir=tmp_path)
    assert result.records
    assert (result.manifest_path).exists()
