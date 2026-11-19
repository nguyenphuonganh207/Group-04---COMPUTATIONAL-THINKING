from item_parser.parser import parse_items

def test_only_body_lines_are_parsed():
    lines = [
        {"line_index": 0, "region": "HEADER", "text": "F&P PHARMACY"},
        {"line_index": 1, "region": "BODY", "text": "COLA 2.60"},
        {"line_index": 2, "region": "FOOTER", "text": "TOTAL 2.60"},
    ]
    items = parse_items(lines)
    assert [i["name"] for i in items] == ["COLA"]

def test_tax_and_cash_lines_are_not_items():
    lines = [
        {"region": "BODY", "text": "COLA 2.60"},
        {"region": "BODY", "text": "GST 6% 0.16"},
        {"region": "BODY", "text": "CASH 5.00"},
    ]
    assert len(parse_items(lines)) == 1

def test_price_found_from_separate_box():
    # The text does not end with a price because of a trailing "*" box.
    lines = [
        {
            "region": "BODY",
            "text": "COLA 2.60 *",
            "boxes": [
                {"text": "COLA", "bbox": [10, 5, 60, 20]},
                {"text": "2.60", "bbox": [200, 5, 240, 20]},
                {"text": "*", "bbox": [250, 5, 260, 20]},
            ],
        }
    ]
    items = parse_items(lines)
    assert len(items) == 1
    assert items[0]["name"] == "COLA" and items[0]["line_total"] == 260

def test_missing_boxes_key_does_not_crash():
    lines = [{"region": "BODY", "text": "2 x MILK 6.50"}]
    items = parse_items(lines)
    assert items[0]["quantity"] == 2 and items[0]["line_total"] == 650

def _body(text):
    return {"region": "BODY", "text": text}

def test_name_taken_from_previous_line():
    items = parse_items([_body("LIDI BROOM W/P"), _body("1X 000006697655 4.90SR")])
    assert len(items) == 1
    assert items[0]["name"] == "LIDI BROOM W/P"
    assert items[0]["line_total"] == 490

def test_last_line_with_a_real_name_is_used():
    lines = [
        _body("KEY HOLDER (GRID)#*VS *S"),
        _body("0100 - 12/480"),
        _body("9045734 1 X 7.50 7.50"),
    ]
    assert parse_items(lines)[0]["name"] == "KEY HOLDER (GRID)#*VS *S"

def test_own_name_is_kept_when_it_is_real():
    items = parse_items([_body("SOME TITLE"), _body("COLA 2.60")])
    assert items[0]["name"] == "COLA"

def test_previous_line_is_not_reused_for_the_next_item():
    lines = [_body("BREAD"), _body("1 X 3.00 3.00"), _body("2 X 2.00 4.00")]
    items = parse_items(lines)
    assert items[0]["name"] == "BREAD"
    assert items[1]["name"] != "BREAD"

def test_item_without_previous_line_is_kept():
    items = parse_items([_body("8970669 1 X 19.00 19.00")])
    assert len(items) == 1 and items[0]["line_total"] == 1900


def test_header_lines_are_never_used_as_names():
    lines = [{"region": "HEADER", "text": "STORE NAME"}, _body("1X 000006697655 4.90SR")]
    assert parse_items(lines)[0]["name"] != "STORE NAME"

def test_total_lines_are_never_used_as_names():
    items = parse_items([_body("TOTAL ITEMS"), _body("1X 000006697655 4.90SR")])
    assert items[0]["name"] != "TOTAL ITEMS"

def test_label_word_name_is_replaced_by_the_previous_line():
    lines = [
        _body("CYLINDER LOCK AGASS-587AB"),
        _body("LG12 - 24 1 X 13.90 QTY(S) : 2 13.90"),
    ]
    assert parse_items(lines)[0]["name"] == "CYLINDER LOCK AGASS-587AB"