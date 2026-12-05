import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from semantic_splitter import (
    BodyStartMethod,
    FooterStartMethod,
    Line,
    Region,
    detect_body_boundary,
    split_regions,
)
from semantic_splitter.body_anchor import (
    ends_with_price,
    is_footer_start,
    is_table_header,
)


def make_lines(*texts: str) -> list[Line]:
    return [Line(text=text) for text in texts]


class PriceEndRegexTest(unittest.TestCase):
    def test_plain_price(self):
        self.assertTrue(ends_with_price("1 PC * 9.000 0.00 9.00"))

    def test_tax_code_suffix(self):  # Bẫy 2
        for text in ("000000111 1 193.00 193.00 SR", "1 MAJESTA HSS 2 4.00 8.00 SR*",
                     "2 * 30.00 60.00 S6", "FUELSAVE 95 RM 50.00 C", "5.00 ZRL", "9.00 *",
                     "WOx PERF-BRS MS 5.00 $", "GARLIC BREAD I @30 ,000 60 , 000",
                     "PL_HaLFSHALF PIZZA I 229000",
                     "Mandois Brut BREUDER HOLIDAY (17 075.00) 1275 00"):
            with self.subTest(text=text):
                self.assertTrue(ends_with_price(text))

    def test_not_price(self):
        for text in ("DATE: 25/12/2018", "PPD 4MM DENLIME", "1.887 SR", "TEL: 03-7805 7889",
                     "PRODUCT 123456", "MEMBER I 123456", "Subtotal 2977 00",
                     "VISA 50 40"):
            with self.subTest(text=text):
                self.assertFalse(ends_with_price(text))


class TableHeaderTest(unittest.TestCase):
    def test_headers(self):
        for text in ("CODE/DESC PRICE DISC AMOUNT", "QTY ITEM TOTAL", "ITEM QTY U.PRICE AMOUNT TAX",
                     "CODE DESC QTY RM 0% AMT", "RM CODE", "DESCRIPTION",
                     "Descrlptlon Qiy; Price hount"):
            with self.subTest(text=text):
                self.assertTrue(is_table_header(text))

    def test_not_headers(self):
        for text in ("ITEM (S) : 5 QTY(S) : 5", "TOTAL AMOUNT 9.00", "GST SUMMARY AMOUNT(RM) TAX(RM)",
                     "TOTAL RM", "MEMBER PRICE"):
            with self.subTest(text=text):
                self.assertFalse(is_table_header(text))


class FooterStartTest(unittest.TestCase):
    def test_header_with_total_is_not_footer(self):  # Bẫy 1
        lines = make_lines("QTY ITEM TOTAL", "2 M SPICYDELUXE 25.40")
        self.assertFalse(is_footer_start(lines, 0))

    def test_item_count_is_not_footer(self):
        lines = make_lines("TOT QTY: 1 7.66", "TOTAL QTY: 3")
        self.assertFalse(is_footer_start(lines, 0))
        self.assertFalse(is_footer_start(lines, 1))

    def test_amount_on_next_line(self):
        lines = make_lines("TOTAL AMOUNT", "CASH RM 6.00")
        self.assertTrue(is_footer_start(lines, 0))


class DetectBodyBoundaryTest(unittest.TestCase):
    def test_table_header_anchor_multiline_header(self):
        lines = make_lines(
            "BOOK TA .K(TAMAN DAYA) SDN BHD",
            "DATE: 25/12/2018 8:13:39 PM",
            "CODE/DESC PRICE DISC AMOUNT",
            "QTY RM RM",
            "9556939040116 KF MODELLING CLAY KIDDY FISH",  # tên món không có giá (Bẫy 3)
            "1 PC * 9.000 0.00 9.00",
            "TOTAL: 9.00",
            "CASH 10.00",
        )
        boundary = detect_body_boundary(lines)
        self.assertEqual(boundary.body_start_method, BodyStartMethod.TABLE_HEADER)
        self.assertEqual(boundary.table_header_idx, 3)
        self.assertEqual((boundary.body_start_idx, boundary.footer_start_idx), (4, 6))

    def test_header_containing_total(self):  # Bẫy 1
        lines = make_lines(
            "MCDONALD'S", "QTY ITEM TOTAL", "2 M SPICYDELUXE 25.40", "1 L FRIES",
            "TOTAL (INCL GST) 25.40", "CASH 30.00",
        )
        boundary = detect_body_boundary(lines)
        self.assertEqual((boundary.body_start_idx, boundary.footer_start_idx), (2, 4))

    def test_description_only_header_starts_body(self):
        lines = make_lines(
            "MORRISONS",
            "DATE: 09/05/2009",
            "DESCRIPTION",
            "INSOM FLOUR",
            "KRAFT PHILADELPHIA",
            "Cash 80.00",
        )
        boundary = detect_body_boundary(lines)
        self.assertEqual(boundary.body_start_method, BodyStartMethod.TABLE_HEADER)
        self.assertEqual((boundary.body_start_idx, boundary.footer_start_idx), (3, 5))

    def test_ocr_damaged_description_header_with_price_starts_body(self):
        lines = make_lines(
            "PETRON",
            "DATE: 10/16/2015",
            "Descrlptlon Qiy; Price hount",
            "Petron XTRAADVANCEEO Php3g.45 Php300.00",
            "Total (Incl VAT) Php300.00",
            "Cash Tendered Php300.00",
        )
        boundary = detect_body_boundary(lines)
        self.assertEqual(boundary.body_start_method, BodyStartMethod.TABLE_HEADER)
        self.assertEqual((boundary.body_start_idx, boundary.footer_start_idx), (3, 4))

    def test_integer_item_prices_with_and_without_grouping(self):
        lines = make_lines(
            "PIZZA HUT",
            "DATE: 29/04/2012",
            "PL_HaLFSHALF PIZZA I 229000",
            "1/2 PL_MEATLOUERS I",
            "1/2 PL_CHICKEN BLACK PEP I",
            "PR_HALFRHALF PIZZA I 149000",
            "GARLIC BREAD I @30 ,000 60 , 000",
            "DASANI I 19000",
            "coca-COLA LIGHT (CAN) I @25 50000",
            "SPITE I @21000 63 ,000",
            "Sub Total 570 , 000",
            "Amt Due : 570 000",
        )
        boundary = detect_body_boundary(lines)
        self.assertEqual(boundary.first_price_idx, 2)
        self.assertEqual((boundary.body_start_idx, boundary.footer_start_idx), (2, 10))

    def test_split_cents_item_and_total_boundaries(self):
        lines = make_lines(
            "RESTAURANT",
            "DATE: 01/02/2018",
            "Mandois Brut BREUDER HOLIDAY (17 075.00) 1275 00",
            "Chateau Brana ce Ducru 0120 . 240 00",
            "Subtotal 2977 00",
            "Total 3572 40",
            "Cash 4000 00",
        )
        boundary = detect_body_boundary(lines)
        self.assertEqual(boundary.first_price_idx, 2)
        self.assertEqual((boundary.body_start_idx, boundary.footer_start_idx), (2, 4))

    def test_comma_decimal_prices_and_ocr_damaged_subtotal(self):
        lines = make_lines(
            "ROSS",
            "400108003222 US ARMY ONE KNOT R 2.99 R",
            "400108116809 BTS COTTON FLOOR 2 8 ,99 R",
            "Subtota] 811,98",
            "Sales Tax 8.7508 81,05",
            "Total 813.03",
        )
        boundary = detect_body_boundary(lines)
        self.assertEqual((boundary.body_start_idx, boundary.footer_start_idx), (1, 3))

    def test_integer_total_with_lost_decimal_starts_footer(self):
        lines = make_lines("SHOP", "ITEM A 5,00", "TOTAL 1295", "THANK YOU")
        boundary = detect_body_boundary(lines)
        self.assertEqual((boundary.body_start_idx, boundary.footer_start_idx), (1, 2))

    def test_fallback_first_price_line_with_lookbehind(self):  # Bẫy 3, không có Table Header
        lines = make_lines(
            "MR D.I.Y. (M) SDN BHD",
            "-INVOICE-",
            "KILAT AUTO ECO WASH & SHINE ES1000 1L",
            "WA45 /2A - 12",
            "9555916500133 1 X 3.11 3.11",
            "TOTAL RM 3.11",
        )
        boundary = detect_body_boundary(lines)
        self.assertEqual(boundary.body_start_method, BodyStartMethod.FIRST_PRICE_LINE)
        self.assertEqual(boundary.first_price_idx, 4)
        self.assertEqual((boundary.body_start_idx, boundary.footer_start_idx), (2, 5))

    def test_price_with_trailing_currency_symbol_starts_body(self):
        lines = make_lines(
            "PIZZA HUT",
            "CUSTOMER NAME",
            "WOx PERF-BRS MS 5.00 $",
            "Sub Total 5.00",
            "Total 5.00",
        )
        boundary = detect_body_boundary(lines)
        self.assertEqual(boundary.first_price_idx, 2)
        self.assertEqual((boundary.body_start_idx, boundary.footer_start_idx), (2, 3))

    def test_lookbehind_stops_at_metadata(self):
        lines = make_lines("SHOP SDN BHD", "DATE: 01/02/2018", "1 SEAFOOD 23.40 ZRL", "TOTAL 23.40")
        boundary = detect_body_boundary(lines)
        self.assertEqual((boundary.body_start_idx, boundary.footer_start_idx), (2, 3))

    def test_stray_price_at_l00_does_not_swallow_header(self):
        lines = make_lines(
            "4.00 0.00",
            "THANK YOU AND DO VISIT US AGAIN",
            "FIVE STAR CASH & CARRY",
            "TEL/FAX : 603-7877 9712",
            "TAX INVOICE",
            "RECEIPT NO.[00550388] 19/06/17 11:43",
            "9555339300051 X 1 45.00 S",
            "[AKS]APPALAM 3KG",
            "NET TOTAL : 45.00",
        )
        boundary = detect_body_boundary(lines)
        self.assertEqual(boundary.body_start_method, BodyStartMethod.FIRST_PRICE_LINE)
        self.assertEqual(boundary.first_price_idx, 6)
        self.assertEqual((boundary.body_start_idx, boundary.footer_start_idx), (6, 8))

    def test_gst_summary_header_is_not_table_header(self):  # Bẫy 4
        lines = make_lines(
            "SHOP SDN BHD", "1 COFFEE 4.00 SR", "TOTAL: 4.00", "GST SUMMARY",
            "TAX CODE % AMOUNT GST", "SR 6 3.77 0.23", "TOTAL : 3.77 0.23",
        )
        boundary = detect_body_boundary(lines)
        self.assertEqual(boundary.body_start_method, BodyStartMethod.FIRST_PRICE_LINE)
        self.assertEqual((boundary.body_start_idx, boundary.footer_start_idx), (1, 2))

    def test_section_subtotal_stays_in_body(self):
        lines = make_lines(
            "DESCRIPTION U.P ISS EXC D SALE AMT(RM)",
            "O.C. WHITE 2.13 10 8 0 2 4.26",
            "TOTAL 0% SUPPLIES: 4.26",
            "CR-CHOCLT 0.72 20 0 0 20 14.40",
            "TOTAL 6% SUPPLIES (EXCL. GST): 14.40",
            "GST: 0.86",
        )
        boundary = detect_body_boundary(lines)
        self.assertEqual((boundary.body_start_idx, boundary.footer_start_idx), (1, 4))

    def test_no_footer_keyword(self):
        lines = make_lines("RESTAURANT SIN DU", "DPT.05 RM 149.00", "CASH", "RM 149.00")
        boundary = detect_body_boundary(lines)
        self.assertEqual(boundary.footer_start_method, FooterStartMethod.PAYMENT_KEYWORD)
        self.assertEqual((boundary.body_start_idx, boundary.footer_start_idx), (1, 2))

    def test_empty(self):
        boundary = detect_body_boundary([])
        self.assertEqual(boundary.body_start_method, BodyStartMethod.NOT_FOUND)
        self.assertFalse(boundary.has_body)

    def test_split_regions(self):
        lines = make_lines("SHOP", "ITEM QTY AMOUNT", "COFFEE 1 4.00", "TOTAL 4.00", "THANK YOU")
        boundary = detect_body_boundary(lines)
        regions = split_regions(lines, boundary)
        self.assertEqual([line.text for line in regions[Region.TOP]], ["SHOP", "ITEM QTY AMOUNT"])
        self.assertEqual([line.text for line in regions[Region.BODY]], ["COFFEE 1 4.00"])
        self.assertEqual([line.text for line in regions[Region.BOTTOM]], ["TOTAL 4.00", "THANK YOU"])
        self.assertEqual(boundary.region_of(3), Region.BOTTOM)


if __name__ == "__main__":
    unittest.main()
