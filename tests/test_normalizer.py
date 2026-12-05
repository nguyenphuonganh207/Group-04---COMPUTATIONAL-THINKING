import pytest

from src.normalizer.normalizer import fix_numeric_token, normalize_text, parse_money

# Requirements:
def test_ocr_errors_become_money_ints():
    assert parse_money("2.6O") == 260
    assert parse_money("25.4S") == 2545


@pytest.mark.parametrize("word", ["COLA", "F&P PHARMACY", "BOSS", "SOBI", "TOTAL", "BISCUIT"])
def test_normal_words_untouched(word):
    assert normalize_text(word) == word


def test_numeric_fix_inside_text():
    assert normalize_text("TOTAL 2.6O") == "TOTAL 2.60"
    assert normalize_text("CASH 25.4S") == "CASH 25.45"


def test_php_currency_prefix_allows_ocr_zero_correction():
    assert normalize_text("Php3g.45 Php3oo.00") == "Php3g.45 Php300.00"
    assert normalize_text("Php3oo.0o") == "Php300.00"


# --- Không sửa nhầm -----------------------------------------------------------
@pytest.mark.parametrize("tok", ["10S", "500ML", "B52", "BOSS.15", "S.50", "03/04/18", "2.60", "12"])
def test_tokens_that_must_not_change(tok):
    assert fix_numeric_token(tok) == tok


def test_interior_letters_without_decimal_point():
    assert fix_numeric_token("1O0") == "100"
    assert fix_numeric_token("1l0") == "110"


# --- Thập phân, khoảng trắng ----------------------------------------------------
def test_decimal_unification():
    assert normalize_text("2,60") == "2.60"
    assert normalize_text("1,234.50") == "1234.50"


def test_whitespace_collapsed():
    assert normalize_text("  A   B \t C\u00a0D  ") == "A B C D"
    assert normalize_text(None) == ""


def test_punctuation_around_numbers():
    assert normalize_text("(2.6O)") == "(2.60)"
    assert normalize_text("TOTAL: 2.6O,") == "TOTAL: 2.60,"


# --- parse_money ------------------------------------------------------------------
@pytest.mark.parametrize("raw,expected", [
    ("2.60", 260), ("0.05", 5), ("RM 1,234.50", 123450), ("RM2.6O", 260),
    ("PHP300.00", 30000),
    ("-2.50", -250), ("2.50-", -250), ("(2.50)", -250),
    ("12", 1200), ("2,60", 260), ("0.125", 13),
])
def test_parse_money(raw, expected):
    assert parse_money(raw) == expected


@pytest.mark.parametrize("raw", ["", "  ", None, "COLA", "abc", "1.2.3", "S.50"])
def test_parse_money_unparseable_is_none(raw):
    assert parse_money(raw) is None


def test_parse_money_returns_int():
    assert type(parse_money("2.60")) is int
