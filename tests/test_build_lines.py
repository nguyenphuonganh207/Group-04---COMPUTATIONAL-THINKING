"""Unit tests cho Pha 2 (Semantic Re-routing) và hàm hợp đồng ``build_lines(boxes)``."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from semantic_splitter import (
    Line,
    SemanticZone,
    assign_semantic_zones,
    build_lines,
)
from semantic_splitter.line_clustering import realign_right_column_prices
from semantic_splitter.models import BoundingBox


def make_lines(*texts: str) -> list[Line]:
    return [Line(text=text) for text in texts]


class BuildLinesContractTest(unittest.TestCase):
    def test_empty_input(self):
        self.assertEqual(build_lines([]), [])

    def test_contract_schema_and_clustering(self):
        boxes = [
            # Dòng 0 (HEADER): 2 box bị đảo thứ tự x_min
            {"text": "SDN BHD", "bbox": [210, 20, 320, 45], "line_no": 2},
            {"text": "BOOK TA .K", "bbox": [50, 22, 200, 44], "line_no": 1},
            # Dòng 1 (HEADER): tiêu đề bảng
            {"text": "QTY ITEM TOTAL", "bbox": [50, 80, 320, 100], "line_no": 3},
            # Dòng 2 (BODY): món hàng
            {"text": "9.00", "bbox": [260, 130, 310, 150], "line_no": 5},
            {"text": "1 NOTEBOOK", "bbox": [50, 131, 200, 151], "line_no": 4},
            # Dòng 3 (FOOTER): tổng tiền
            {"text": "TOTAL RM 9.00", "bbox": [50, 190, 310, 210], "line_no": 6},
            # Dòng 4 (BOTTOM nhưng có ngày giờ -> định tuyến về HEADER)
            {"text": "25/12/2018 8:13:39 PM", "bbox": [50, 240, 280, 260], "line_no": 7},
            # Dòng 5 (FOOTER): lời cảm ơn
            {"text": "THANK YOU", "bbox": [100, 290, 220, 310], "line_no": 8},
        ]

        semantic_lines = build_lines(boxes)
        self.assertEqual(len(semantic_lines), 6)

        for idx, item in enumerate(semantic_lines):
            self.assertEqual(item["line_index"], idx)
            self.assertIn(item["region"], ("HEADER", "BODY", "FOOTER"))
            self.assertIsInstance(item["text"], str)
            self.assertIsInstance(item["boxes"], list)
            self.assertGreaterEqual(len(item["boxes"]), 1)

        # Kiểm tra ghép text trái sang phải và bảo toàn dict box gốc
        self.assertEqual(semantic_lines[0]["text"], "BOOK TA .K SDN BHD")
        self.assertEqual(semantic_lines[0]["region"], "HEADER")
        self.assertEqual([b["line_no"] for b in semantic_lines[0]["boxes"]], [1, 2])

        self.assertEqual(semantic_lines[1]["text"], "QTY ITEM TOTAL")
        self.assertEqual(semantic_lines[1]["region"], "HEADER")

        self.assertEqual(semantic_lines[2]["text"], "1 NOTEBOOK 9.00")
        self.assertEqual(semantic_lines[2]["region"], "BODY")

        self.assertEqual(semantic_lines[3]["text"], "TOTAL RM 9.00")
        self.assertEqual(semantic_lines[3]["region"], "FOOTER")

        # Bẫy 5a: Ngày tháng nằm ở đáy phiếu được định tuyến lại về HEADER
        self.assertEqual(semantic_lines[4]["text"], "25/12/2018 8:13:39 PM")
        self.assertEqual(semantic_lines[4]["region"], "HEADER")

        self.assertEqual(semantic_lines[5]["text"], "THANK YOU")
        self.assertEqual(semantic_lines[5]["region"], "FOOTER")

    def test_right_column_prices_realign_when_a_price_is_standalone(self):
        def make_line(*entries):
            line = Line()
            for text, bbox in entries:
                line.add_box(BoundingBox.from_dict({"text": text, "bbox": bbox}))
            return line

        lines = [
            make_line(("Ao SOUP", [269, 529, 418, 572]), ("E", [428, 540, 452, 572])),
            make_line(
                ("Ao APPLE", [264, 566, 435, 614]),
                ("CRUMBLE", [443, 576, 592, 621]),
                ("E", [602, 588, 626, 618]),
                ("2.80", [831, 557, 913, 595]),
            ),
            make_line(
                ("B", [14, 586, 76, 642]),
                ("HOT", [258, 604, 330, 644]),
                ("COFFEE", [339, 609, 472, 653]),
                ("E", [484, 620, 510, 652]),
                ("7", [834, 596, 860, 628]),
                ("50", [873, 597, 921, 633]),
            ),
            make_line(
                ("GLS", [253, 643, 327, 685]),
                ("THISTR APPLE", [339, 648, 592, 698]),
                ("E", [604, 662, 628, 694]),
                ("3.20", [839, 635, 925, 671]),
            ),
            make_line(("4.20", [845, 673, 931, 709])),
        ]

        aligned = realign_right_column_prices(lines)
        by_item = {
            next(
                token
                for token in ("SOUP", "CRUMBLE", "HOT", "THISTR")
                if token in line.text
            ): line.text
            for line in aligned
        }

        self.assertEqual(by_item["SOUP"], "Ao SOUP E 2.80")
        self.assertEqual(by_item["CRUMBLE"], "Ao APPLE CRUMBLE E 7 50")
        self.assertEqual(by_item["HOT"], "B HOT COFFEE E 3.20")
        self.assertEqual(by_item["THISTR"], "GLS THISTR APPLE E 4.20")


class SemanticReroutingTest(unittest.TestCase):
    def test_bottom_date_and_cashier_rerouted_to_header(self):
        lines = make_lines(
            "RESTAURANT ABC",
            "QTY ITEM AMOUNT",
            "1 NASI LEMAK 5.50",
            "TOTAL RM 5.50",
            "CASH RM 10.00",
            "CHANGE RM 4.50",
            "12-01-19 21:13 SH01 ZK09 T4 R000027830",
            "OPERATOR TRAINEE CASHIER",
            "INVOICE NO: 22497",
            "TEL: 03-12345678",
            "GOODS SOLD ARE NOT RETURNABLE",
            "7 DAYS WITH RECEIPT.",
            "THANK YOU FOR SHOPPING AT PASARAYA",
            "BORONG PINTAR SDN BHD",
        )
        zones = assign_semantic_zones(lines)
        expected = [
            SemanticZone.HEADER,  # RESTAURANT ABC
            SemanticZone.HEADER,  # QTY ITEM AMOUNT
            SemanticZone.BODY,    # 1 NASI LEMAK 5.50
            SemanticZone.FOOTER,  # TOTAL RM 5.50
            SemanticZone.FOOTER,  # CASH RM 10.00
            SemanticZone.FOOTER,  # CHANGE RM 4.50
            SemanticZone.HEADER,  # 12-01-19 21:13 ... (Date ở đáy -> HEADER)
            SemanticZone.HEADER,  # OPERATOR TRAINEE CASHIER (-> HEADER)
            SemanticZone.HEADER,  # INVOICE NO: 22497 (-> HEADER)
            SemanticZone.HEADER,  # TEL: 03-12345678 (-> HEADER)
            SemanticZone.FOOTER,  # GOODS SOLD ARE NOT RETURNABLE (Policy -> FOOTER)
            SemanticZone.FOOTER,  # 7 DAYS WITH RECEIPT. (Policy -> FOOTER)
            SemanticZone.FOOTER,  # THANK YOU FOR SHOPPING AT PASARAYA (Thanks -> FOOTER)
            SemanticZone.FOOTER,  # BORONG PINTAR SDN BHD (Nối tiếp câu cảm ơn -> FOOTER)
        ]
        self.assertEqual(zones, expected)

    def test_top_payment_line_rerouted_to_footer(self):
        lines = make_lines(
            "SHOP SDN BHD",
            "CASH RM 20.00",
            "QTY ITEM PRICE",
            "1 COFFEE 12.00",
            "TOTAL 12.00",
        )
        zones = assign_semantic_zones(lines)
        self.assertEqual(zones[0], SemanticZone.HEADER)
        self.assertEqual(zones[1], SemanticZone.FOOTER)
        self.assertEqual(zones[2], SemanticZone.HEADER)
        self.assertEqual(zones[3], SemanticZone.BODY)
        self.assertEqual(zones[4], SemanticZone.FOOTER)


if __name__ == "__main__":
    unittest.main()
