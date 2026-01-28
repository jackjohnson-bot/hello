from comp_scraper.normalize import normalize_address, normalize_state, parse_date, parse_money


def test_parse_money():
    assert parse_money("$1,200,000") == 1200000
    assert parse_money("N/A") is None


def test_parse_date():
    assert parse_date("2024-01-15") == "2024-01-15"
    assert parse_date("02/20/2024") == "2024-02-20"


def test_normalize_address():
    assert normalize_address("123 Main Street.") == "123 MAIN ST"
    assert normalize_state("tx") == "TX"
