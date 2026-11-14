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