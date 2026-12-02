import shutil
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent  # Chính là D:\RECEIPTS

# 1. Thư mục WildReceipt trong ổ D:\ (chứa 'image_files')
DATASET_ROOT = Path(r"D:\wildreceipt")

# 2. Đường dẫn tới file txt (ví dụ để ngay trong D:\RECEIPTS\wildreceipt_kept_images.txt)
KEPT_TXT = BASE_DIR / "wildreceipt_kept_images.txt"

# 3. Lưu ảnh thẳng vào D:\RECEIPTS
OUTPUT_DIR = BASE_DIR

# True: giữ cấu trúc D:\RECEIPTS\image_files\Image_1\0\...
# False: đổ tất cả ảnh vào D:\RECEIPTS\...
KEEP_FOLDER_STRUCTURE = True


def main():
    if not DATASET_ROOT.exists():
        raise FileNotFoundError(f"Không tìm thấy DATASET_ROOT: {DATASET_ROOT}")
    if not KEPT_TXT.exists():
        raise FileNotFoundError(f"Không tìm thấy file txt: {KEPT_TXT}")

    with KEPT_TXT.open("r", encoding="utf-8") as f:
        rel_paths = [line.strip().replace("\\", "/") for line in f if line.strip()]

    copied = 0
    missing = []

    for rel in rel_paths:
        src = DATASET_ROOT / Path(rel)
        if not src.is_file():
            missing.append(rel)
            continue

        if KEEP_FOLDER_STRUCTURE:
            dst = OUTPUT_DIR / Path(rel)
        else:
            parts = Path(rel).parts
            flat_name = "_".join(parts[1:]) if len(parts) > 1 else parts[0]
            dst = OUTPUT_DIR / flat_name

        if src.resolve() == dst.resolve():
            copied += 1
            continue

        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
        copied += 1

    print(f"Tổng số dòng trong txt: {len(rel_paths)}")
    print(f"Đã lưu vào {OUTPUT_DIR}: {copied} ảnh")
    print(f"Không tìm thấy: {len(missing)} ảnh")

    if missing:
        missing_log = OUTPUT_DIR / "missing_images.txt"
        missing_log.write_text("\n".join(missing), encoding="utf-8")
        print(f"Đã lưu danh sách ảnh thiếu tại: {missing_log}")


if __name__ == "__main__":
    main()