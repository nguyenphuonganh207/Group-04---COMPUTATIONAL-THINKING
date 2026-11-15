import argparse
from pathlib import Path
import pandas as pd
import io

VALID_COICOP = {
    "01", "02", "03", "04", "05", "06", "07",
    "08", "09", "10", "11", "12", "13", "Other"
}


def load_label_file(path: Path) -> pd.DataFrame:
    if not path.exists():
        raise FileNotFoundError(f"Không tìm thấy file: {path}")

    raw_bytes = path.read_bytes()

    # 1. Hỗ trợ cả file .xlsx thật hoặc file .xlsx bị đổi đuôi thành .csv
    if path.suffix.lower() in {".xlsx", ".xls"} or raw_bytes.startswith(b"PK\x03\x04"):
        df = pd.read_excel(io.BytesIO(raw_bytes), sheet_name=0, dtype=str)
    else:
        text = None
        for enc in ("utf-8-sig", "utf-16", "cp1258", "latin1"):
            try:
                text = raw_bytes.decode(enc)
                break
            except UnicodeDecodeError:
                continue
        if text is None:
            raise ValueError(f"Không đọc được bảng mã của file: {path}")
        # Tự động nhận diện dấu phân cách ',' hoặc ';' hoặc tab
        df = pd.read_csv(io.StringIO(text), sep=None, engine="python", dtype=str)

    df.columns = [str(c).replace("\ufeff", "").strip() for c in df.columns]

    # 2. Nếu dòng 1 bị trống hoặc có tiêu đề phụ khiến 'item_id' tụt xuống dòng dưới
    if "item_id" not in df.columns:
        for idx in range(min(5, len(df))):
            row_vals = [str(v).replace("\ufeff", "").strip() for v in df.iloc[idx].tolist()]
            if "item_id" in row_vals:
                df.columns = row_vals
                df = df.iloc[idx + 1 :].reset_index(drop=True)
                break

    if "item_id" not in df.columns:
        raise KeyError(f"File {path} thiếu cột 'item_id'. Các cột đọc được: {list(df.columns)}")

    # 3. Loại bỏ các dòng trống ở cuối file
    df = df.dropna(subset=["item_id"])
    df = df[df["item_id"].str.strip() != ""]
    return df


def normalize_label(val) -> str:
    if pd.isna(val):
        return ""
    s = str(val).strip()
    if s.isdigit() and len(s) == 1:
        return f"0{s}"
    if s.lower() == "other":
        return "Other"
    return s


def main():
    ap = argparse.ArgumentParser(description="Gộp và kiểm tra chéo nhãn COICOP 2018")
    ap.add_argument("--thu", type=Path, default=Path("data/benchmark/assign_Thu_80.csv"))
    ap.add_argument("--han", type=Path, default=Path("data/benchmark/assign_Han_80.csv"))
    ap.add_argument("--nguyen", type=Path, default=Path("data/benchmark/assign_Nguyen_80.csv"))
    ap.add_argument("--out", type=Path, default=Path("data/benchmark/items_240_master_labeled.csv"))
    ap.add_argument("--partial", action="store_true", help="Cho phép chạy kiểm tra trước khi đủ 3 file")
    args = ap.parse_args()

    sources = [("Thu", args.thu), ("Han", args.han), ("Nguyen", args.nguyen)]
    dfs = []
    for owner, path in sources:
        if not path.exists():
            if args.partial:
                print(f"[Bỏ qua] Chưa có file của {owner}: {path}")
                continue
            raise FileNotFoundError(f"Thiếu file của {owner}: {path}")
        df = load_label_file(path)
        df["annotator"] = owner
        dfs.append(df)

    merged = pd.concat(dfs, ignore_index=True)
    merged["coicop_label"] = merged["coicop_label"].apply(normalize_label)
    merged["rationale"] = merged["rationale"].fillna("").astype(str).str.strip()

    # 1. Kiểm tra trùng lặp và thứ tự item_id
    dup_ids = merged[merged.duplicated("item_id", keep=False)]["item_id"].tolist()
    assert not dup_ids, f"Phát hiện item_id bị trùng: {dup_ids}"
    merged = merged.sort_values("item_id").reset_index(drop=True)

    # 2. Kiểm tra nhãn rỗng hoặc sai mã COICOP
    invalid_rows = merged[~merged["coicop_label"].isin(VALID_COICOP)]
    if not invalid_rows.empty:
        print("\n[CẢNH BÁO] Các dòng có nhãn trống hoặc sai chuẩn COICOP:")
        print(invalid_rows[["item_id", "annotator", "raw_line", "coicop_label"]].to_string(index=False))
    else:
        print("\n[OK] 100% dòng đã gán nhãn hợp lệ theo chuẩn COICOP 2018.")

    # 3. Thống kê phân bố nhãn và tỷ lệ Other (mục tiêu < 15%)
    total = len(merged)
    other_cnt = (merged["coicop_label"] == "Other").sum()
    other_pct = round(other_cnt / max(total, 1) * 100, 2)
    print(f"\nTổng số item đã gộp: {total} (dev={(merged['split']=='dev').sum()}, test={(merged['split']=='test').sum()})")
    print(f"Tỷ lệ nhãn 'Other': {other_cnt}/{total} ({other_pct}%) — Mục tiêu nhóm: < 15%")
    print("\nPhân bố nhãn theo tập (dev / test):")
    print(pd.crosstab(merged["coicop_label"], merged["split"], margins=True))

    # 4. Xuất file master nếu đã đủ 240 dòng hợp lệ (hoặc lưu tạm nếu --partial)
    out_path = args.out if not args.partial else args.out.with_name("items_partial_checked.csv")
    cols = ["item_id", "receipt_id", "split", "raw_line", "coicop_label", "rationale", "annotator"]
    merged[cols].to_csv(out_path, index=False, encoding="utf-8-sig")
    print(f"\nĐã xuất file chuẩn hóa tại: {out_path}")


if __name__ == "__main__":
    main()