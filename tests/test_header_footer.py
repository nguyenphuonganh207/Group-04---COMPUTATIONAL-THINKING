"""Unit tests cho Module 5: Field Extractor ``extract_header_footer(lines)`` (W1-04)."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from header_footer import (
    clean_company_line,
    extract_date,
    extract_header_footer,
    extract_store,
    extract_store_details,
    extract_totals,
)


def make_semantic_lines(header: list[str], body: list[str], footer: list[str]) -> list[dict]:
    lines: list[dict] = []
    idx = 0
    for region, group in (("HEADER", header), ("BODY", body), ("FOOTER", footer)):
        for text in group:
            lines.append(
                {
                    "line_index": idx,
                    "region": region,
                    "text": text,
                    "boxes": [{"text": text, "bbox": [10, idx * 20, 200, idx * 20 + 15], "line_no": idx + 1}],
                }
            )
            idx += 1
    return lines


class ExtractStoreTest(unittest.TestCase):
    def test_company_suffix_skips_scanner_name_and_noise(self):
        headers = [
            "*** COPY ***",
            "TAN WOON YANN",
            "BOOK TA .K (TAMAN DAYA) SDN BHD",
            "789417-W",
            "NO.53 JALAN DAYA, 81100 JOHOR BAHRU",
        ]
        self.assertEqual(extract_store(headers), "BOOK TA .K (TAMAN DAYA) SDN BHD")

    def test_multiline_sdn_bhd_join(self):
        headers = [
            "PASARAYA BORONG PINTAR",
            "SDN BHD",
            "NO 19-G JALAN TASIK UTAMA 4",
        ]
        self.assertEqual(extract_store(headers), "PASARAYA BORONG PINTAR SDN BHD")

    def test_alpha_ratio_fallback(self):
        headers = [
            "TAX INVOICE",
            "GOLDEN PALACE",
            "TEL: 03-12345678",
        ]
        self.assertEqual(extract_store(headers), "GOLDEN PALACE")

    def test_strip_reg_no_and_prefixes(self):
        cases = [
            ("99 SPEED MART S/B (519537-X)", "99 SPEED MART S/B"),
            ("GARDENIA BAKERIES (KL) SDN BHD (139386 X)", "GARDENIA BAKERIES (KL) SDN BHD"),
            ("CONTENTO (JM0761170-K)", "CONTENTO"),
            ("DION REALTIES SDN BHD (CO. NO:20154-T)", "DION REALTIES SDN BHD"),
            ("YIN MA (M) SDN.BHD.(974306-T)", "YIN MA (M) SDN.BHD."),
            ("MONSIEUR ( M ) SDN. BHD. ( 121889-W )", "MONSIEUR ( M ) SDN. BHD."),
            ("URBAN IDEA SDN BHD (417940-M),", "URBAN IDEA SDN BHD"),
            ("MOONLIGHT CAKE HOUSE SDN BHD 862725-U", "MOONLIGHT CAKE HOUSE SDN BHD"),
            ("KING'S CONFECTIONERY S/B 273500-U (GKJ)", "KING'S CONFECTIONERY S/B"),
            ("#000002 BAIFU (M) SDN BHD", "BAIFU (M) SDN BHD"),
            ("DIMILIKI: BANH MI CAFE SDN BHD 1110644-W", "BANH MI CAFE SDN BHD"),
        ]
        for raw, expected in cases:
            with self.subTest(raw=raw):
                cleaned, _ = clean_company_line(raw)
                self.assertEqual(cleaned, expected)

    def test_preserve_valid_parens_numbers_and_mid_own_by(self):
        keep_cases = [
            "MR. D.I.Y. (M) SDN BHD",
            "MR. D. I. Y. (KUCHAI) SDN BHD",
            "BEMED (SP) SDN. BHD.",
            "BOOK TA .K (TAMAN DAYA) SDN BHD",
            "PASAR RAYA MEGA MAJU (SEMENYIH) SDN BHD",
            "OLIVE9 PHARMACY SDN BHD",
            "BHPETROL PERMAS JAYA 2",
            "118 MJ MOOKATA HOUSE",
            "32 PUB & BISTRO OWN BY CNU TRADING",
        ]
        for raw in keep_cases:
            with self.subTest(raw=raw):
                cleaned, reg_no = clean_company_line(raw)
                self.assertEqual(cleaned, raw)
                self.assertIsNone(reg_no)

    def test_two_tier_legal_entity_priority(self):
        # BHD đứng riêng + dính ĐKDN không bị rơi sang SHOPPING HOURS
        aeon = [
            "AEON CO. (M) BHD (126926-H)",
            "3RD FLR, AEON TAMAN MALURI SC",
            "SHOPPING HOURS",
        ]
        self.assertEqual(extract_store(aeon), "AEON CO. (M) BHD")

        # Pháp nhân cứng S/B thắng từ khóa ngành CAFE
        cafe_legal = [
            "WIN SOON CAFE",
            "PACIFIC ASIAN FOOD DELIGHTS S/B",
            "( COMPANY NO : 1164418D )",
        ]
        self.assertEqual(extract_store(cafe_legal), "PACIFIC ASIAN FOOD DELIGHTS S/B")

        # Tầng 2: không để dòng ngành BISTRO & CAFE ở L01 đè thương hiệu sạch L00
        brand_only = [
            "THREE STOOGES",
            "BISTRO & CAFE",
            "NO.12 JALAN SS2",
        ]
        self.assertEqual(extract_store(brand_only), "THREE STOOGES")

    def test_multiline_structural_merge(self):
        # 3 dòng có ngoặc mở chưa đóng
        aik_huat = [
            "AIK HUAT HARDWARE",
            "ENTERPRISE (SETIA",
            "ALAM) SDN BHD",
            "822737-X",
        ]
        self.assertEqual(
            extract_store(aik_huat),
            "AIK HUAT HARDWARE ENTERPRISE (SETIA ALAM) SDN BHD",
        )

        # Dòng đuôi bắt đầu bằng CO. / ( / & / từ ngành + hậu tố
        self.assertEqual(
            extract_store(["POPULAR BOOK", "CO. (M) SDN BHD", "(CO. NO. 113825-W)"]),
            "POPULAR BOOK CO. (M) SDN BHD",
        )
        self.assertEqual(
            extract_store(["PASAR RAYA MEGA MAJU", "(SEMENYIH) SDN BHD", "(767840-W)"]),
            "PASAR RAYA MEGA MAJU (SEMENYIH) SDN BHD",
        )
        self.assertEqual(
            extract_store(["WESTERN EASTERN", "STATIONERY SDN. BHD", "(123456-X)"]),
            "WESTERN EASTERN STATIONERY SDN. BHD",
        )
        self.assertEqual(
            extract_store(["THE COFFEE BEAN", "& TEA LEAF (M) SDN. BHD.", "COMPANY NO.:441970-H"]),
            "THE COFFEE BEAN & TEA LEAF (M) SDN. BHD.",
        )
        self.assertEqual(
            extract_store(["KEDAI UBAT & RUNCIT HONG", "NING SDN. BHD.", "(717853-P)"]),
            "KEDAI UBAT & RUNCIT HONG NING SDN. BHD.",
        )

    def test_cropped_previous_receipt_tail_filtered_before_window(self):
        headers = [
            "4.00 0.00",
            "Z = 0%",
            "THANK YOU AND DO VISIT US AGAIN",
            "CASHIER [P.NISANTHI] MACHINE [003]",
            "[19/06/17] [11:37]",
            "POSTED",
            "FIVE STAR CASH & CARRY",
            "(1365663-P)",
            "NO.1 JALAN SS 9/1, 47300 PJ",
        ]
        self.assertEqual(extract_store(headers), "FIVE STAR CASH & CARRY")

    def test_seller_block_stops_before_address_and_bill_to(self):
        b2b = [
            "BEYOND BROTHERS HARDWARE",
            "(872981-V)",
            "LOT 1-0-2, JLN 1/50,",
            "TAX INVOICE",
            "BILL TO:",
            "PDP UTEK (M) SDN BHD",
        ]
        self.assertEqual(extract_store(b2b), "BEYOND BROTHERS HARDWARE")

        sanyu = [
            "SANYU STATIONERY SHOP",
            "NO. 31G&33G, JALAN SETIA INDAH",
            "40170 SETIA ALAM",
            "TAX INVOICE",
            "OWNED BY :",
            "SANYU SUPPLY SDN BHD (1135772-K)",
        ]
        self.assertEqual(extract_store(sanyu), "SANYU STATIONERY SHOP")

        # TAX INVOICE đứng trước tên pháp nhân (chưa gặp địa chỉ) vẫn tìm được Tầng 1
        mrt = [
            "MRT",
            "OPERATED BY",
            "RAPIDKL",
            "TAX INVOICE",
            "RAPID RAIL SDN BHD",
            "NO.1 JALAN PJU 1A/46",
        ]
        self.assertEqual(extract_store(mrt), "RAPID RAIL SDN BHD")

    def test_store_details_confidence_and_reg_no(self):
        high = extract_store_details(["99 SPEED MART S/B (519537-X)", "NO.1 JALAN ABC"])
        self.assertEqual(high["store"], "99 SPEED MART S/B")
        self.assertEqual(high["confidence"], "HIGH")
        self.assertEqual(high["company_reg_no"], "519537-X")
        self.assertEqual(high["warnings"], [])

        med = extract_store_details(["GOLDEN PALACE", "TEL: 03-12345678"])
        self.assertEqual(med["confidence"], "MEDIUM")
        self.assertEqual(med["warnings"], [])

        low = extract_store_details([], fallback_texts=["GOLDEN PALACE"])
        self.assertEqual(low["confidence"], "LOW")
        self.assertTrue(low["warnings"])

    def test_top_header_locked_against_bottom_rerouted_header(self):
        lines = [
            {"line_index": 0, "region": "HEADER", "text": "THREE STOOGES", "boxes": []},
            {"line_index": 1, "region": "BODY", "text": "COFFEE 10.00", "boxes": []},
            {"line_index": 2, "region": "FOOTER", "text": "TOTAL 10.00", "boxes": []},
            {"line_index": 3, "region": "HEADER", "text": "REPRINT SERVICES SDN BHD", "boxes": []},
        ]
        out = extract_header_footer(lines)
        self.assertEqual(out["store"], "THREE STOOGES")


class ExtractDateTest(unittest.TestCase):
    def test_ambiguous_date(self):
        date, ambig = extract_date(["DATE: 03/04/18 14:22"])
        self.assertEqual(date, "03/04/18")
        self.assertTrue(ambig)

    def test_unambiguous_dmy(self):
        date, ambig = extract_date(["DATE: 25/12/2018 8:13:39 PM"])
        self.assertEqual(date, "25/12/2018")
        self.assertFalse(ambig)

    def test_same_day_month_not_ambiguous(self):
        date, ambig = extract_date(["05/05/2018"])
        self.assertEqual(date, "05/05/2018")
        self.assertFalse(ambig)

    def test_iso_and_text_dates(self):
        date1, ambig1 = extract_date(["2018-03-04"])
        self.assertEqual((date1, ambig1), ("2018-03-04", False))

        date2, ambig2 = extract_date(["28 MAR 18 18:32:36"])
        self.assertEqual((date2, ambig2), ("28 MAR 18", False))

        date3, ambig3 = extract_date(["DATE: OCT 3, 2016 12:16:25 PM"])
        self.assertEqual((date3, ambig3), ("OCT 3, 2016", False))


class ExtractTotalsTest(unittest.TestCase):
    def test_gst_summary_cutoff_and_bottom_up_candidates(self):
        # Bẫy 4: Có dòng TOTAL của bảng GST SUMMARY ở dưới cùng
        footer = [
            "TOTAL SALES (EXCLUDING GST) : 80.91",
            "DISCOUNT : 1.00",
            "TOTAL GST : 4.85",
            "ROUNDING -0.01",
            "TOTAL SALES (INCLUSIVE OF GST) : 84.75",
            "CASH : 100.00",
            "CHANGE : 15.25",
            "GST SUMMARY",
            "TAX CODE % AMT (RM) TAX (RM)",
            "SR 6 80.91 4.85",
            "TOTAL : 80.91 4.85",
        ]
        totals = extract_totals(footer)
        self.assertEqual(totals["subtotal"], 8091)
        self.assertEqual(totals["discount"], 100)
        self.assertEqual(totals["tax"], 485)
        self.assertEqual(totals["rounding"], -1)
        self.assertEqual(totals["extracted_total"], 8475)
        self.assertEqual(totals["total_candidates"], [8475])

    def test_multiple_total_candidates_ordered_bottom_up(self):
        footer = [
            "SUBTOTAL : 30.91",
            "TOTAL RM 30.91",
            "ROUNDING ADJUSTMENT -RM 0.01",
            "TOTAL ROUNDED RM 30.90",
            "CASH RM 50.00",
            "CHANGE RM 19.10",
        ]
        totals = extract_totals(footer)
        self.assertEqual(totals["subtotal"], 3091)
        self.assertEqual(totals["rounding"], -1)
        # Ứng viên dòng thấp hơn (TOTAL ROUNDED 30.90 -> 3090) đứng trước 3091
        self.assertEqual(totals["extracted_total"], 3090)
        self.assertEqual(totals["total_candidates"], [3090, 3091])


class ExtractHeaderFooterContractTest(unittest.TestCase):
    def test_contract_output_keys_and_types(self):
        lines = make_semantic_lines(
            header=[
                "F&P PHARMACY SDN BHD",
                "DATE: 03/04/18",
            ],
            body=[
                "PANADOL ACTIFAST 10S 25.00",
                "MINERAL WATER 500ML 2.60",
                "MYSTERY ITEM XYZ 5.00",
            ],
            footer=[
                "SUBTOTAL 32.60",
                "TOTAL RM 32.60",
                "CASH RM 50.00",
                "CHANGE RM 17.40",
            ],
        )
        out = extract_header_footer(lines)
        expected_keys = {
            "store",
            "date",
            "date_ambiguous",
            "subtotal",
            "tax",
            "discount",
            "rounding",
            "extracted_total",
            "total_candidates",
        }
        self.assertEqual(set(out.keys()), expected_keys)
        self.assertEqual(out["store"], "F&P PHARMACY SDN BHD")
        self.assertEqual(out["date"], "03/04/18")
        self.assertIs(out["date_ambiguous"], True)
        self.assertEqual(out["subtotal"], 3260)
        self.assertEqual(out["tax"], 0)
        self.assertEqual(out["discount"], 0)
        self.assertEqual(out["rounding"], 0)
        self.assertEqual(out["extracted_total"], 3260)
        self.assertEqual(out["total_candidates"], [3260])


if __name__ == "__main__":
    unittest.main()
