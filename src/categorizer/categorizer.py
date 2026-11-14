# categorizer.py
# Mô-đun W1-07 (Thư): gán category COICOP Level 1 + điểm tin cậy cho từng item
# Đầu vào: bản ghi receipt theo schema của Phương Anh (W1-02), trong đó
#          items do Hà tạo ra từ các dòng BODY mà Khôi đã tách (W1-03)
# Đầu ra : mỗi item có thêm "category" và "confidence"

import re

# Ngưỡng: điểm >= ngưỡng thì gán category, thấp hơn thì cho vào "Other"
# Giá trị này chỉ là tạm, sẽ chọn lại trên dữ liệu dev ở tuần 2
THRESHOLD = 0.5

# Các nhóm COICOP Level 1 mà nhóm dùng (mã -> tên), theo COICOP 2018 (đã chốt)
COICOP_NAMES = {
    "01": "Food and non-alcoholic beverages",
    "02": "Alcoholic beverages, tobacco and narcotics",
    "03": "Clothing and footwear",
    "05": "Furnishings, household equipment and routine household maintenance",
    "06": "Health",
    "07": "Transport",
    "09": "Recreation, sport and culture",
    "11": "Restaurants and accommodation services",
    "13": "Personal care and miscellaneous goods and services",
}

# Từ điển từ khóa gốc -> mã COICOP (viết hoa hết)
KEYWORDS = {
    "01": ["MILK", "BREAD", "RICE", "EGG", "EGGS", "CHICKEN", "BEEF", "PORK",
           "FISH", "PRAWN", "VEGETABLE", "FRUIT", "APPLE", "ORANGE", "BANANA",
           "SUGAR", "SALT", "FLOUR", "OIL", "NOODLE", "NOODLES", "BISCUIT",
           "COOKIE", "CHOCOLATE", "CANDY", "SNACK", "CHIPS", "CHEESE", "BUTTER",
           "YOGURT", "COLA", "COFFEE", "TEA", "JUICE", "WATER", "MINERAL",
           "DRINK", "SODA", "CEREAL", "SAUCE", "JAM", "WHOLEMEAL", "BUN", "BUNS"],
    "02": ["BEER", "WINE", "WHISKY", "VODKA", "BRANDY", "STOUT", "CIGARETTE",
           "TOBACCO"],
    "03": ["SHIRT", "TSHIRT", "PANTS", "JEANS", "DRESS", "SOCK", "SOCKS",
           "SHOES", "SANDAL", "SLIPPER", "HAT", "JACKET", "UNDERWEAR"],
    "05": ["DETERGENT", "DISHWASH", "BLEACH", "SPONGE", "BROOM", "MOP", "BUCKET",
           "PLASTIC", "GARBAGE", "TRASH", "BULB", "BATTERY", "BATTERIES",
           "CANDLE", "TOWEL", "PLATE", "BOWL", "CUP", "SPOON", "FORK", "PILLOW",
           "BLANKET", "CLEANER", "SOFTENER"],
    "06": ["PANADOL", "PARACETAMOL", "TABLET", "CAPSULE", "VITAMIN", "MEDICINE",
           "SYRUP", "PLASTER", "BANDAGE", "MASK", "THERMOMETER", "ANTISEPTIC",
           "OINTMENT", "COUGH", "FLU"],
    "07": ["PETROL", "DIESEL", "RON95", "RON97", "FUEL", "PARKING", "LITRE", "PUMP"],
    "09": ["TOY", "GAME", "PUZZLE", "DOLL", "CLAY", "MODELLING", "BOOK",
           "NOTEBOOK", "PEN", "PENCIL", "ERASER", "MARKER", "STATIONERY",
           "CRAYON", "STAPLER", "GLUE", "RULER", "FOLDER", "MAGAZINE",
           "NEWSPAPER"],
    "11": ["RESTAURANT", "MEAL", "NASI", "LEMAK", "BURGER", "PIZZA", "FRIES",
           "TAKEAWAY"],
    "13": ["SHAMPOO", "SOAP", "TOOTHPASTE", "TOOTHBRUSH", "LOTION", "CREAM",
           "DEODORANT", "TISSUE", "DIAPER", "RAZOR", "SANITARY", "PERFUME",
           "COSMETIC", "LIPSTICK", "CONDITIONER", "WIPES"],
}

# Các đơn vị đo đứng riêng, cần bỏ khi chuẩn hóa tên
UNITS = ["KG", "G", "GM", "ML", "L", "LTR", "PC", "PCS", "PKT", "PACK"]


def normalize_name(name):
    # Chuẩn hóa tên item: viết hoa, bỏ ký tự đặc biệt, bỏ số và đơn vị đo
    name = name.upper()
    # thay mọi thứ không phải chữ/số bằng khoảng trắng
    name = re.sub(r"[^A-Z0-9]", " ", name)
    words = name.split()
    kept = []
    for w in words:
        if w[0].isdigit():
            # bỏ mã vạch (9556939040116), số lượng, 500ML, 10S ...
            continue
        if w in UNITS:
            continue
        kept.append(w)
    return " ".join(kept)


def score_by_category(words):
    # Tính điểm cho từng nhóm COICOP dựa trên các từ trong tên item
    # - trùng nguyên từ: 0.9
    # - từ bắt đầu bằng keyword (keyword dài >= 4 ký tự), ví dụ BISCUITS: 0.7
    # - nhóm có nhiều keyword trúng thì cộng thêm 0.05 cho mỗi keyword
    scores = {}
    for code in KEYWORDS:
        best = 0.0
        count = 0
        for k in KEYWORDS[code]:
            match = 0.0
            for w in words:
                if w == k:
                    match = max(match, 0.9)
                elif len(k) >= 4 and w.startswith(k):
                    match = max(match, 0.7)
            if match > 0:
                count = count + 1
                best = max(best, match)
        if count > 0:
            scores[code] = min(1.0, best + 0.05 * (count - 1))
    return scores


def categorize_item(name):
    # Trả về (category, confidence)
    # confidence chỉ là điểm để so với ngưỡng, chưa phải xác suất
    words = normalize_name(name).split()
    scores = score_by_category(words)

    if len(scores) == 0:
        return "Other", 0.0

    # tìm nhóm điểm cao nhất và điểm cao thứ hai
    best_code = None
    best_score = 0.0
    second_score = 0.0
    for code in scores:
        if scores[code] > best_score:
            second_score = best_score
            best_score = scores[code]
            best_code = code
        elif scores[code] > second_score:
            second_score = scores[code]

    confidence = best_score
    # hai nhóm gần bằng điểm nhau => không chắc, trừ 0.2
    if second_score > 0 and best_score - second_score < 0.1:
        confidence = best_score - 0.2
    confidence = round(confidence, 2)

    if confidence >= THRESHOLD:
        return best_code, confidence
    return "Other", confidence


def categorize_receipt(record):
    # Gán category cho tất cả items trong một bản ghi receipt (theo schema W1-02)
    # Nếu guardrail từ chối thì bỏ qua, giữ nguyên (đúng mục 5 của schema)
    if record["validation"]["status"] == "REJECTED":
        return record
    if not record["guardrail"]["is_receipt"]:
        return record

    for item in record["items"]:
        category, confidence = categorize_item(item["name"])
        item["category"] = category
        item["confidence"] = confidence
        # Item vào Other thì người dùng cần tự gán (theo tài liệu tuần 1)
        item["needs_review"] = (category == "Other")
    return record


def other_ratio(items):
    # Tỉ lệ item bị xếp vào Other (mục tiêu của nhóm: dưới khoảng 15%)
    if len(items) == 0:
        return 0.0
    count = 0
    for item in items:
        if item["category"] == "Other":
            count = count + 1
    return count / len(items)
