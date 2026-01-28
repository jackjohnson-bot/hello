from comp_scraper.dedupe import stable_record_id
from comp_scraper.schema import CompRecord


def test_stable_record_id():
    record = CompRecord(
        record_id="",
        scraped_at="2024-01-01T00:00:00Z",
        source_name="local",
        source_type="listing",
        source_url="https://example.com/1",
        market_name="Test",
        address_line1="123 MAIN ST",
        city="Austin",
        state="TX",
        postal_code="78701",
    )
    first = stable_record_id(record)
    record.address_line1 = "123 MAIN ST"
    second = stable_record_id(record)
    assert first == second
