"""Unit tests cho Module 5: Field Extractor ``extract_header_footer(lines)`` (W1-04)."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from header_footer import (
    extract_date,
    extract_header_footer,
    extract_store,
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
