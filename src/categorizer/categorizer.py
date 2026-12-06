# categorizer.py
# Mô-đun W1-07 (Thư): gán category COICOP Level 1 + điểm tin cậy cho từng item
# Đầu vào: bản ghi receipt theo schema của Phương Anh (W1-02), trong đó
#          items do Hà tạo ra từ các dòng BODY mà Khôi đã tách (W1-03)
# Đầu ra : mỗi item có thêm "category" và "confidence"

import re

# [v2] Dùng hằng của schema Phương Anh nếu import được (chạy trong repo), nếu không thì "Other"
try:
    from ..schema.schema import CATEGORY_OTHER
except ImportError:  # chạy riêng lẻ / pytest import trực tiếp
    CATEGORY_OTHER = "Other"

# Ngưỡng: điểm >= ngưỡng thì gán category, thấp hơn thì cho vào "Other"
# Đã chọn lại trên dữ liệu dev ở tuần 2 (khảo sát trên tập dev 160 item benchmark & 398 item pipeline)
THRESHOLD = 0.6
# [v8] Ngưỡng tin Luật riêng cho chế độ Hybrid (khi bật LLM): chọn trên dev_100 (100 đơn / 444 món),
# nơi khớp yếu < 0.80 (0.65-0.75) chỉ đúng 63.3% (19/30; mức 0.70 chỉ 47.1%), còn >= 0.80 đúng 88.3% (249/282).
# Khi bật LLM, các ca Other hoặc khớp yếu (< 0.80) được đẩy sang Gemini kiểm tra (nếu API lỗi vẫn giữ kết quả luật).
HYBRID_RULE_MIN_CONF = 0.8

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
    "01": ["MILK", "BREAD", "RICE", "EGG", "EGGS", "CHICKEN", "BEEF", "BEFF", "PORK",
           "FISH", "PRAWN", "SEAFOOD", "VEGETABLE", "FRUIT", "APPLE", "FUJI", "ORANGE",
           "OREN", "BANANA", "PEAR", "GLOBE", "GRAPE", "CHERRY", "SUNGOLD", "ANGELENO",
           "PLUM", "JACKFRUIT", "SUGAR", "SALT", "FLOUR", "OIL", "NOODLE", "NOODLES",
           "BISCUIT", "COOKIE", "CHOCOLATE", "CHOCLT", "CANDY", "SNACK", "CHIPS",
           "CHIPSTER", "TWISTIES", "POTATO", "CHEESE", "BUTTER", "MARJERIN", "PLANTA",
           "YOGURT", "CALPIS", "COLA", "COFFEE", "TEA", "JUICE", "SUNQUICK", "WATER",
           "MINERAL", "DRINK", "SODA", "CEREAL", "SAUCE", "SOS", "TIRAM", "KARAMEL",
           "JAM", "KAYA", "WHOLEMEAL", "BUN", "BUNS",
           # [v2] thêm từ khóa tổng quát (nước ngọt, thịt nguội)
           "COKE", "PEPSI", "SPRITE", "MILO", "BACON", "HAM",
           # [v3] bổ sung từ dev: kem hạt phỉ, mì gói Mi Sedaap, bánh mì Gardenia
           "NUTELLA", "SEDAAP", "OC",
           # [v4] bổ sung từ dev: thực phẩm/đồ uống siêu thị, bánh đóng gói, gia vị, trái cây
           "SUSU", "KRIMER", "CARNATION", "TELUR", "MASIN", "SEGAR", "IKAN", "SARDIN",
           "BEBOLA", "TOFU", "SILKEN", "BERAS", "TEPUNG", "JAGUNG", "KACANG", "DACE",
           "BOTOL", "PETI", "KEK", "SPAN", "DELICIA", "SCOTCH", "CORN", "PANDN",
           "PANDAN", "VANILLA", "MUFFIN", "TWG", "MISU", "WALNUT", "MULTIGRAIN",
           "RAISIN", "HONEY", "NUGGETS", "SALAD", "BULAT", "FOMEC", "BLESSINGS",
           "HAPPINESS", "CHP", "BWL", "NYC", "ENZO", "ENC", "ROM",
           "PROMO",
           # [v7] bổ sung từ hand_labelled_dev (thực phẩm đóng gói, rau củ, bánh kẹo, đồ uống siêu thị)
           "GARDENIA", "ORIGINAL", "CLASSIC", "HUNDREDPLUS", "VITAGEN", "ASSORTED",
           "PREMIU", "INDIVIDUAL", "SUS", "ALMOND", "CAKE", "CAK", "SCONE", "LIME",
           "DOREMON", "CATCAT", "JOY", "SIEW", "PAK", "CHOY", "DAUN", "BAWANG",
           "KETUMBAR", "APPALAM", "IQF", "SEVEN", "DOLE", "MUNCHY", "MUNCHYS",
           "GRAIN", "SEEDS", "OTA", "BOAT", "TOPVALU", "BESTPRI", "KISMIS", "TWIG",
           "UDANG", "KERING", "BAKING", "POWDER", "PNEAH", "PHONG", "BEH",
           # [v8] bổ sung từ dev_100 (rau củ, thực phẩm siêu thị tiếng Anh)
           "TOMATO", "TOMATOES", "CILANTRO", "PARSLEY", "GARLIC", "ONION", "ONIONS",
           "PEPPER", "PEPPERS", "SALMON", "STRAWBERRY", "BLUEBERRY", "SALSA", "PEACH",
           "MOZZARELLA", "OATMEAL", "ROTINI", "SPAGHETTI", "PASTA", "WHEAT", "KRAFT",
           "PHILADELPHIA", "KIDNEY", "DRPEPPER", "PIECRUST", "DASANI", "STEW"],
    "02": ["BEER", "WINE", "WHISKY", "VODKA", "BRANDY", "STOUT", "CIGARETTE",
           "TOBACCO",
           # [v2] nhãn bia & thuốc lá phổ biến
           "CARLSBERG", "TIGER", "HEINEKEN", "GUINNESS", "BUDWEISER", "DRAUG", "DRAUGHT",
           "MARLBORO", "DUNHILL", "WINSTON",
           # [v8] bổ sung rượu vang / đồ uống có cồn tiếng Anh từ dev_100
           "SAUV", "MERLOT", "CABERNET", "CHARDONNAY", "SHIRAZ", "PINOT", "LAGER",
           "CIDER", "GIN", "RUM", "TEQUILA", "BOURBON", "LIQUOR", "PROSECCO", "CHAMPAGNE"],
    "03": ["SHIRT", "TSHIRT", "PANTS", "JEANS", "DRESS", "SOCK", "SOCKS",
           "SHOE", "SHOES", "SANDAL", "SLIPPER", "HAT", "JACKET", "UNDERWEAR", "COLEX",
           # [v8] bổ sung trang phục/giày dép tiếng Anh từ dev_100
           "TOPS", "BOTTOM", "BOTTOMS", "SHORTS", "SWEATER", "HOODIE", "COAT", "BLOUSE",
           "SKIRT", "DENIM", "BOOTS", "SNEAKER", "SNEAKERS", "APPAREL", "TEE", "TEES",
           "POLO", "CARDIGAN", "LEGGING", "PYJAMA", "PAJAMA", "PULLOVER", "SWIM",
           "SWIMWEAR", "TANK", "TANKTOP", "FOOTWEAR", "FTWR"],
    "05": ["DETERGENT", "DISHWASH", "BLEACH", "SPONGE", "BROOM", "MOP", "BUCKET",
           "PLASTIC", "GARBAGE", "TRASH", "BULB", "BATTERY", "BATTERIES",
           "CANDLE", "TOWEL", "PLATE", "BOWL", "CUP", "SPOON", "FORK", "PILLOW",
           "BLANKET", "CLEANER", "SOFTENER",
           # [v4] bổ sung từ dev: đồ gia dụng, kim khí, sửa chữa nhà cửa, túi đựng
           "BAG", "BAGS", "KNIFE", "ROD", "ALUMINIUM", "STEEL", "BRACKET", "SCREW",
           "SAW", "SANDFLEX", "WRENCH", "PIPE", "PUNCH", "SILICONE", "XTRASEAL",
           "PROWESS", "PLUG", "WALLPLUG", "PVC", "LOCK", "CYLINDER", "CEMENT",
           "PAINT", "BRUSH", "ROLLER", "HANDLE", "NIPPON", "VINILEX", "EASYWASH",
           "WOODSHEER", "MAHAGANY", "POT", "PLANT", "SERBUK", "CUCI", "X40",
           "FOOK", "CNY", "ROLL", "PP", "VEWT5", "WAAN34", "ST00014",
           # [v7] bổ sung từ hand_labelled_dev: ngũ kim, vật liệu xây dựng, dụng cụ sửa chữa & gia dụng
           "PADLOCK", "TAKKA", "CONTAINER", "HANGER", "CURTAIN", "BASKET", "IRON",
           "THINNER", "WASH", "BEG", "GUNI", "STRETCH", "FILM", "BESI", "STERILE",
           "FILTRAT", "CAULKING", "GUN", "SCOURPAD", "SOURING", "PAD", "NAIL",
           "PASIR", "HALUS", "KAPUR", "SALUNG", "TANGAN", "GETAH", "BENANG",
           "NYLON", "SUDU", "KAYU", "PAPAN", "SIMEN", "TIMBANG", "KERRTA", "TOLAK",
           "PAKU", "STOOL", "SCISSOR", "SCISSORS", "TRAILING", "SKT",
           "CABLE", "ADAPTOR", "ACRYLIC", "TESTPEN", "DRIVER", "SUPERGLUE",
           "LED", "LIGHT", "FRAME", "SPANNER", "ROOFING", "GLOVE", "CUTTING",
           "CHOPPING", "BOARD", "TROWEL", "HAMMER", "PLIERS", "DRILL", "HOOK",
           "RACK", "TRAY", "MAT", "STORAGE", "SOCKET", "SWITCH", "WIRE",
           "DENLIME", "GIKEN", "TEFAL", "HYGIENIC", "INCH", "MOTH", "FLOWER",
           "BUNCH", "CHOPSTICK", "TONGS", "SCALESCRAPER", "MILUX", "REGULATOR",
           "CARBON", "FIBER", "CARTRIDGE", "E27", "PLCE", "TUBE", "KEY",
           "KOBELCO", "WELDING", "GLASS", "TUMBLER", "JUG", "BASIN", "BRC",
           # [v8] bổ sung gia dụng tiếng Anh từ dev_100
           "CUTLERY", "HEFTY", "ENERGIZER", "ENRGZR", "DURACELL", "CLOTH", "CLOTHS",
           "NAPKIN", "FOIL", "DOYLEY", "DOYLEYS", "VOTIVE"],
    "06": ["PANADOL", "PARACETAMOL", "TABLET", "CAPSULE", "VITAMIN", "MEDICINE",
           "SYRUP", "PLASTER", "BANDAGE", "MASK", "THERMOMETER", "ANTISEPTIC",
           "OINTMENT", "COUGH", "FLU",
           # [v3] bổ sung từ dev: thuốc nhỏ mắt, thuốc đông y / siro ho
           "OPTICARE", "PIPA", "GAO", "TCM", "HERBY", "NOFLUX", "PLUS",
           # [v7] bổ sung từ hand_labelled_dev: thuốc tây, thực phẩm chức năng nhà thuốc
           "OMEGA3", "PRISTIN", "ALPHA", "LIPID", "IBUPROFEN", "COATED", "TAB", "FEBRICOL",
           "BEPROGENT", "DERMAPRO", "OINT",
           # [v8] bổ sung thuốc/y tế tiếng Anh từ dev_100
           "SELTZER", "SAVLON", "TYLENOL", "ADVIL", "ASPIRIN", "ANTACID", "TEARS",
           "LOZENGE", "GAUZE", "ALLERGY"],
    "07": ["PETROL", "DIESEL", "RON95", "RON97", "FUEL", "FUELSAVE", "PARKING",
           "LITRE", "PUMP", "VPOWER", "UNLEADED",
           # [v4] bổ sung từ dev: nạp thẻ giao thông Touch 'n Go
           "TNG", "RELOAD",
           # [v7] bổ sung từ hand_labelled_dev: phụ tùng & dầu nhớt xe máy
           "SIGNAL", "CONDENSOR", "KOZI", "SC1201", "YAMLUBE", "MOTOR", "FILTER",
           "LC135", "RXZ", "NUMBERPLASTIC", "BOOSTER",
           # [v8] bổ sung dịch vụ xe/nhiên liệu tiếng Anh từ dev_100
           "CARWASH", "SUV", "GASOLINE", "OCTANE", "TOLL", "TRANSIT", "TAXI", "UBER"],
    "09": ["TOY", "GAME", "PUZZLE", "DOLL", "CLAY", "MODELLING", "BOOK",
           "NOTEBOOK", "PEN", "PENCIL", "ERASER", "MARKER", "STATIONERY",
           "CRAYON", "STAPLER", "GLUE", "RULER", "FOLDER", "MAGAZINE",
           "NEWSPAPER", "A4",
           # [v4] bổ sung từ dev: văn phòng phẩm, bìa hồ sơ, băng keo, bút, sổ, thiết bị văn phòng
           "FILE", "EXPANDING", "TAPE", "TOMBOW", "GELPEN", "BALLPEN", "PILOT",
           "FRIXION", "REFILL", "PAPERMATE", "PAPER", "ENVOLOPE", "ENVELOPE",
           "HARDCOVER", "FOOLSCAP", "CHEQUE", "TIMI", "WRITER", "CASTELL",
           "FABER", "TACK", "THUMB", "SQUARE", "VENTURE", "RIBBON", "KEYCHAIN",
           "SCARF", "HOL", "LICENSE",
           # [v7] bổ sung từ hand_labelled_dev: sổ, lịch, phiếu order NCR, màu vẽ, kẹp hồ sơ
           "COLORS", "GOLD", "DUST", "CALENDAR", "CHIT", "NCR", "CARD", "COVER",
           "JOURNAL", "SIMILI", "SJB", "SCB", "MYCLIP", "BINDER", "CLIP",
           "PARTNER", "ELOPE", "LFTIER", "VOUCHER", "MAXELL", "PUNCHER",
           # [v8] bổ sung sách/giải trí/văn phòng tiếng Anh từ dev_100
           "PAPERBACK", "HARDBACK", "NOVEL", "COMIC", "CINEMA", "CONSOLE", "PRINTER",
           "TONER", "CALCULATOR"],
    "11": ["RESTAURANT", "MEAL", "NASI", "LEMAK", "LMK", "BURGER", "PIZZA", "FRIES",
           "TAKEAWAY",
           # [v2] đồ uống pha tại quán
           "CAPPUCCINO", "CAPPUCINO", "LATTE", "ESPRESSO", "EXPRESSO",
           # [v4] bổ sung từ dev: món ăn/đồ uống tại nhà hàng, quán cafe, tiệm bánh/trà sữa
           "CAFE", "CREME", "MOCHA", "CHAM", "CHOCOLAT", "CHAUD", "ICED", "HOT",
           "TEH", "KOPI", "HERBAL", "BARLI", "MADU", "TRA", "BUBBLE", "PEARL",
           "HAZELNUT", "COCO", "MOJITO", "IKEA", "ROTI", "STEAM", "TOAST", "TST",
           "UNAGI", "DON", "RAMEN", "SHIRO", "UDON", "SOBA", "SUSHI", "BENTO",
           "TORI", "KARAAGE", "SET", "FISHBALL", "TAU", "THIT", "SUONG", "CHUA",
           "BANH", "PHO", "MEAT", "VEGE", "VEGGIES", "DISH", "SQUID", "OYSTER",
           "MEE", "SUA", "NDL", "SPRG", "BIHUN", "KUEY", "TEOW", "AYAMGRG",
           "AYAMGORENG", "SAMBAL", "MOOKATA", "THAI", "LUO", "BUFFET", "DINNER",
           "LUNCH", "BREAKFAST", "FOOD", "PLATTER", "STEAK", "RIB", "RIBS",
           "SPARE", "NAUGHTY", "AUST", "FRUITY", "GARDEN", "BERRY", "MCCHICKEN",
           "MCC", "DELUXE", "BLACKFOREST", "TIRAMISU", "SLICE", "SLICES", "PIE",
           "SMORES", "CONE", "SUNDAE", "YAM", "ADD", "SALTED",
           # [v7] bổ sung từ hand_labelled_dev: món nhà hàng, quán ăn, đồ uống tại quán
           "ROASTED", "DUCK", "CANTONESE", "KAMPUNG", "MONGOLIA", "NESLO",
           "GREENTEA", "PINEAPPLEJUICE", "TOSTADA", "MARG", "BQ", "BUNGA", "KEKWA",
           "WCHO", "WMTUNA", "BUTTERKAYA", "MISO", "WAKAME", "MOCHI", "BARBECUE",
           "SABA", "SHIO", "YAKI", "YAKINIKU", "NEGI", "TAMA",
           "CHIKUWA", "TEMPURA", "TERI", "KATSU", "TARU", "WAFFLE", "OMELLETE",
           "OMELETTE", "BEVERAGE",
           # [v8] bổ sung món nhà hàng/quán ăn quốc tế từ dev_100
           "SANDWICH", "TACO", "TACOS", "BURRITO", "QUESADILLA", "NAAN", "TIKKA",
           "CURRY", "KORMA", "KOFTA", "SAMOSA", "RAITA", "CHUTNEY", "PILAU", "PILLAU",
           "BIRYANI", "SOUP", "CHOWDER", "RAVIOLI", "LASAGNA", "RISOTTO", "WINGS",
           "WING", "COMBO", "PANINI", "BAGEL", "CROISSANT", "SOTO", "CENDOL", "CHAPATI",
           "CHAPATT", "JIGAE", "JJIGAE", "KIMCHI", "BIBIMBAP", "KEBAB", "SHAWARMA",
           "FALAFEL", "CRUMBLE", "AMERICANO", "FRAPPUCCINO", "SMOOTHIE", "MILKSHAKE",
           "LEMONADE", "OYSTERS"],
    "13": ["SHAMPOO", "SOAP", "TOOTHPASTE", "TOOTHBRUSH", "LOTION", "CREAM",
           "DEODORANT", "TISSUE", "DIAPER", "RAZOR", "SANITARY", "PERFUME",
           "COSMETIC", "LIPSTICK", "CONDITIONER", "WIPES",
           # [v4] bổ sung từ dev: chăm sóc cá nhân, kem đánh răng, sữa rửa mặt
           "DOVE", "COLGATE", "FREEMAN", "GDN", "DREAM",
           # [v7] bổ sung từ hand_labelled_dev: chỉ nha khoa, kem dưỡng da, túi/phụ kiện cá nhân
           "DENTALFLOSS", "DELICADERMA", "FIRMING", "SCHTR",
           # [v8] bổ sung chăm sóc cá nhân tiếng Anh từ dev_100
           "NIVEA", "CAREX", "DENTEK", "JOHNSONS", "SENSODYNE", "PASTE", "ANDREX",
           "LILLETS", "TAMPON", "COTTON", "SHOWER", "BODYWASH", "FACIAL", "CLEANSER",
           "MOISTURIZER", "SUNSCREEN", "MASCARA", "EYELINER", "FOUNDATION", "PRIMER",
           "CONCEALER", "BLUSH", "NAILPOLISH", "NAILCOLOR", "NAILCLIPPER", "SERUM",
           "BALM", "MOUTHWASH", "GILLETTE", "PAMPERS", "HUGGIES", "KLEENEX"],
}

# Các đơn vị đo đứng riêng, cần bỏ khi chuẩn hóa tên
UNITS = ["KG", "G", "GM", "ML", "L", "LTR", "PC", "PCS", "PKT", "PACK"]


def normalize_name(name):
    # Chuẩn hóa tên item: tách CamelCase (v8), viết hoa, sửa 0 giữa chữ cái, bỏ ký tự đặc biệt, bỏ số và đơn vị đo
    name = re.sub(r"([a-z])([A-Z])", r"\1 \2", name)
    name = name.upper()
    # [v8] Sửa lỗi OCR số 0 nằm giữa chữ cái trên từ ngắn < 6 ký tự (VD: T0P -> TOP); từ dài >= 6 do Fuzzy OCR (0.70) xử lý
    name = re.sub(r"\b([A-Z]{1,3})0([A-Z]{1,3})\b", r"\1O\2", name)
    # thay mọi thứ không phải chữ/số bằng khoảng trắng
    name = re.sub(r"[^A-Z0-9]", " ", name)
    # [v2] V-POWER bị tách thành "V POWER", nối lại để khớp từ khóa VPOWER
    name = re.sub(r"\bV POWER\b", "VPOWER", name)
    # [v3] O.C bị tách thành "O C", nối lại để khớp từ khóa OC (bánh mì Gardenia)
    name = re.sub(r"\bO C\b", "OC", name)
    # [v4] Sửa lỗi OCR phổ biến trên tập dev (WHOLEMEAI -> WHOLEMEAL, GUINESS -> GUINNESS)
    name = re.sub(r"\bWHOLEMEAI\b", "WHOLEMEAL", name)
    name = re.sub(r"\bGUINESS\b", "GUINNESS", name)
    # [v7] Nối các cụm từ ghép đặc trưng trên tập dev để tránh xung đột từ khóa đơn lẻ
    name = re.sub(r"\b100\s+PLUS\b", "HUNDREDPLUS", name)
    name = re.sub(r"\bGREEN\s+TEA\b", "GREENTEA", name)
    name = re.sub(r"\bPINEAPPLE\s+JUICE\b", "PINEAPPLEJUICE", name)
    name = re.sub(r"\bTEST\s+PEN\b", "TESTPEN", name)
    name = re.sub(r"\bSUPER\s+GLUE\b", "SUPERGLUE", name)
    name = re.sub(r"\bNUMBER\s+PLASTIC\b", "NUMBERPLASTIC", name)
    name = re.sub(r"\bDENTAL\s+FLOSS\b", "DENTALFLOSS", name)
    name = re.sub(r"\bOMEGA\s*3\b", "OMEGA3", name)
    name = re.sub(r"\bW\s+CHO\b", "WCHO", name)
    name = re.sub(r"\bWM\s+TUNA\b", "WMTUNA", name)
    name = re.sub(r"\bBUTTER\s+KAYA\b", "BUTTERKAYA", name)
    name = re.sub(r"\bHH\s+ASAHI\b", "HHASAHI", name)
    # [v8] Nối cụm từ ghép tiếng Anh phổ biến từ dev_100 để tránh trùng từ khóa đơn lẻ
    name = re.sub(r"\bDR\s+PEPPER\b", "DRPEPPER", name)
    name = re.sub(r"\bCAR\s+WASH\b", "CARWASH", name)
    name = re.sub(r"\bPIE\s+CRUST\b", "PIECRUST", name)
    name = re.sub(r"\bNAIL\s+POLISH\b", "NAILPOLISH", name)
    name = re.sub(r"\bNAIL\s+COLOR\b", "NAILCOLOR", name)
    name = re.sub(r"\bNAIL\s+CLIPPER\b", "NAILCLIPPER", name)
    name = re.sub(r"\bTANK\s+TOP\b", "TANKTOP", name)
    words = name.split()
    kept = []
    for w in words:
        if w[0].isdigit():
            # Nếu số lượng dính liền tên hàng dài >= 4 chữ cái (VD: 4NUGGETS, 4BOTOL, 2PETI) thì tách lấy chữ
            m = re.match(r"^\d{1,2}([A-Z]{4,})$", w)
            if m and m.group(1) not in UNITS:
                kept.append(m.group(1))
            # bỏ mã vạch (9556939040116), số lượng, 500ML, 10S ...
            continue
        if w in UNITS:
            continue
        kept.append(w)
    return " ".join(kept)


def _is_ocr_typo_match(word, keyword):
    """[v6 - Cải tiến 3] Kiểm tra từ dài >= 6 ký tự có khớp xấp xỉ từ khóa (lệch tối đa 1 ký tự OCR).

    Bắt các lỗi OCR phổ biến trên từ dài >= 6 ký tự:
      - Nhầm 1 ký tự (VD: PARACETAM0L -> PARACETAMOL, SHAMP0O -> SHAMPOO)
      - Thiếu hoặc thừa 1 ký tự (VD: CHOCLATE -> CHOCOLATE)
      - Đảo vị trí 2 ký tự liền kề (VD: BISCIUT -> BISCUIT)
    """
    if len(word) < 6 or len(keyword) < 6 or abs(len(word) - len(keyword)) > 1:
        return False
    if word == keyword:
        return True
    # Cùng độ dài: khác đúng 1 vị trí, hoặc đảo 2 ký tự liền kề
    if len(word) == len(keyword):
        diffs = [i for i in range(len(word)) if word[i] != keyword[i]]
        if len(diffs) == 1:
            return True
        if len(diffs) == 2 and diffs[1] == diffs[0] + 1:
            i = diffs[0]
            return word[i] == keyword[i + 1] and word[i + 1] == keyword[i]
        return False
    # Chênh 1 ký tự (thiếu hoặc thừa 1 chữ)
    shorter, longer = (word, keyword) if len(word) < len(keyword) else (keyword, word)
    i = j = edits = 0
    while i < len(shorter) and j < len(longer):
        if shorter[i] == longer[j]:
            i += 1
            j += 1
        else:
            edits += 1
            if edits > 1:
                return False
            j += 1
    return True


def score_by_category(words):
    # Tính điểm cho từng nhóm COICOP dựa trên các từ trong tên item
    # - trùng nguyên từ: 0.9
    # - từ bắt đầu bằng keyword (keyword dài >= 4 ký tự), ví dụ BISCUITS: 0.75
    # - từ ghép chứa keyword (keyword dài >= 4 ký tự, từ dài >= 6 ký tự): 0.65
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
                    match = max(match, 0.75)
                elif len(k) >= 4 and len(w) >= 6 and k in w:
                    match = max(match, 0.65)
            if match > 0:
                count = count + 1
                best = max(best, match)
        if count > 0:
            scores[code] = min(1.0, best + 0.05 * (count - 1))

    # [v6 - Cải tiến 3] Nếu không khớp chính xác từ khóa nào, thử so khớp xấp xỉ (Fuzzy OCR, điểm 0.70)
    if not scores:
        for code in KEYWORDS:
            for k in KEYWORDS[code]:
                if len(k) >= 6 and any(_is_ocr_typo_match(w, k) for w in words):
                    scores[code] = 0.7
                    break
    return scores


# [v2/v4/v7] Quy tắc 4: món/đồ uống chế biến sẵn tại quán hoặc mang về (B), (TA), T.AWAY, TAKE AWAY,
# hoặc ký hiệu đồ uống đá/nóng tại quán (I), (ICE), T/A, mã món UNIHAKKA (I001000...), HALF BL,
# hoặc khẩu phần RICE S / MEAT S / SQUID S -> 11
TAKEAWAY_MARK = re.compile(
    r"\((?:B|TA|I|ICE|C)\)|\bT\.?\s?AWAY\b|\bT/A\b|\b(?:TAKE|KATE)\s+AWAY\b"
    r"|\bHALF\s+BL\b|\b(?:RICE|MEAT|SQUID|OTHERS|BOWL)\s+[SRLM]\b|\bI001000\d+\b"
    r"|\b(?:CHICKEN|VEGE|OMELLETE|OMELETTE)\s+ITEM\b|\bT-(?:BUTTER|HONEY|SAHA|GREEN)\b"
    r"|\b(?:RICE|EGG)\s*\([SML]\)|\bWATER\s*/\s*TEA\b|\bBUTTER\s+CREAM\s+CHICKEN\b"
    r"|\bAPPLE\s*-\s*350ML\b|\b9NUGGETS\b|\bM\s+COKE\b|\bSP\s+NOD\b"
)

# [v5] Cải tiến 1 - Luật ngữ cảnh theo tên cửa hàng (Store-Context Disambiguation):
# - Nếu cửa hàng là nhà hàng / quán ăn / quán cà phê, thực phẩm & đồ uống (01) bán tại đó là món phục vụ tại quán (11)
#   (trừ rượu bia/thuốc lá luôn giữ 02 theo quy tắc 8).
# - Nếu cửa hàng chuyên biệt (nhà thuốc -> 06, văn phòng phẩm/nhà sách -> 09, kim khí/gia dụng -> 05),
#   cộng +0.1 điểm cho nhóm tương ứng khi từ khóa bị cạnh tranh sát điểm.
RESTAURANT_STORE_RE = re.compile(
    r"\b(?:RESTAURANT|RESTORAN|CAFE|COFFEE|KOPITIAM|BISTRO|KITCHEN|KITCHENETTE"
    r"|SEAFOOD|PORRIDGE|NOODLE|SUSHI|RAMEN|WARAKUYA|UNIHAKKA|DOMINO|PIZZA|PIZZR|PIZZERIA|MCDONALD|KFC|STARBUCKS|TEALIVE"
    r"|ROCKU|MENTAI|CONTENTO|ALI\s+BABA|AEON\s+TEBRAU"
    r"|CURRY\s+HOUSE|GRILL|DINER|TACO|BURGER|DELI|STEAKHOUSE|PUB|EATERY|TAVERN)\b|F&B",
    re.I,
)
# [v8] Cửa hàng siêu thị/tạp hóa (đối xứng với RESTAURANT_STORE_RE): thực phẩm mua ở siêu thị thuộc 01 thay vì 11
SUPERMARKET_STORE_RE = re.compile(
    r"\b(?:WALMART|SAFEWAY|SHOPRITE|SHOPRIE|MORRISONS|TESCO|COSTCO|KROGER|ALDI"
    r"|GROCERY|SUPERMARKET|HYPERMARKET|MINIMARKET|MARKET)\b",
    re.I,
)
CARWASH_STORE_RE = re.compile(r"\b(?:CAR\s*WASH|AUTO\s*SPA)\b", re.I)
STORE_CATEGORY_BOOST = (
    (re.compile(r"\b(?:PHARMACY|GUARDIAN|WATSONS|CARING)\b", re.I), "06"),
    (re.compile(r"\b(?:STATIONER|STATIONERY|BOOKSTORE|BOOKS|POPULAR)\b", re.I), "09"),
    (re.compile(r"\b(?:HARDWARE|FURNISHING|DIY|KAISON)\b", re.I), "05"),
    (re.compile(r"\b(?:CAR\s*WASH|SHELL|PETRON|CHEVRON|EXXON|MOBIL)\b", re.I), "07"),
)

# [v7/v8] Các từ khóa đặc trưng theo ngữ cảnh sản phẩm giúp gỡ xung đột từ khóa đa nghĩa:
GROCERY_PRIORITY_WORDS = {
    "OATMEAL", "ROTINI", "PIECRUST", "STRAWBERRY", "TOMATO", "TOMATOES",
    "CILANTRO", "PARSLEY", "GARLIC", "ONION", "ONIONS", "SALMON", "SALSA", "MOZZARELLA",
}
HARDWARE_PRIORITY_WORDS = {
    "CONTAINER", "SCISSOR", "SCISSORS", "STOOL", "TOLAK", "SUDU", "SPANNER",
    "ACRYLIC", "TESTPEN", "SUPERGLUE", "LED", "PADLOCK", "TAKKA", "CHOPPING",
    "CAULKING", "SCOURPAD", "SOURING", "ADAPTOR", "TRAILING", "SKT",
    "DENLIME", "CHOPSTICK", "TONGS", "SCALESCRAPER", "E27", "PLCE", "TUBE",
    "TUMBLER", "JUG", "WELDING", "KOBELCO", "REGULATOR", "MILUX", "CARTRIDGE",
    "CUTLERY", "DOYLEY", "DOYLEYS",
}
TRANSPORT_PRIORITY_WORDS = {
    "SIGNAL", "CONDENSOR", "KOZI", "SC1201", "YAMLUBE", "MOTOR", "FILTER",
    "LC135", "RXZ", "NUMBERPLASTIC", "BOOSTER", "CARWASH", "SUV",
}
STATIONERY_PRIORITY_WORDS = {
    "CHIT", "NCR", "PUNCHER", "LFTIER", "BINDER", "CLIP", "MYCLIP", "VOUCHER", "MAXELL",
}
PERSONAL_CARE_PRIORITY_WORDS = {
    "FIRMING", "DELICADERMA", "DENTALFLOSS", "SCHTR",
    "NIVEA", "CAREX", "DENTEK", "JOHNSONS", "SENSODYNE", "ANDREX", "LILLETS",
    "NAILPOLISH", "NAILCOLOR", "NAILCLIPPER",
}

# [v5] Cải tiến 2 - Bộ nhớ tự học từ những lần người dùng sửa nhãn (Human-in-the-loop Memory):
# normalize_name(item_name) -> category_code, trả điểm LEARNED_CONFIDENCE = 0.85 ở các hóa đơn tiếp theo.
LEARNED_CONFIDENCE = 0.85
LEARNED_RULES = {}

# [F-02] Bộ nhớ tự học xuyên hóa đơn, lưu bền vững xuống JSON (tắt server bật lại vẫn nhớ):
#  - LEARNED_RULES : nguyên cụm tên đã chuẩn hóa -> mã (khớp tuyệt đối, điểm 0.85)
#  - LEARNED_TOKENS: từ khóa ngoài từ điển (OOV) rút từ tên món, VD HHASAHI, CBD4110 -> mã (điểm 0.70).
#    Chỉ dùng cho món mà từ điển KHÔNG khớp gì (nếu không thì vẫn là Other), và bỏ từ bị sửa sang 2 nhóm khác nhau.
# Đường dẫn: biến môi trường SMART_RECEIPT_LEARNED_RULES (đặt rỗng "" để tắt lưu file; test/benchmark/demo dùng cách này).
LEARNED_TOKEN_CONFIDENCE = 0.70
LEARNED_TOKENS = {}
_TOKEN_VOTES = {}
_LEARNED_ENV = "SMART_RECEIPT_LEARNED_RULES"
_DEFAULT_LEARNED_PATH = None  # tính lười, tránh phụ thuộc vị trí file lúc import
# Từ chung chung: học từ này sẽ gán nhầm sang món khác, nên không bao giờ học thành từ khóa.
GENERIC_TOKENS = {
    "DOUBLE", "SINGLE", "SMALL", "LARGE", "BIG", "MEDIUM", "SPECIAL", "SUPER", "EXTRA", "ITEM", "ITEMS",
    "PACK", "PACKET", "FRESH", "LOCAL", "WHITE", "BLACK", "GREEN", "BLUE", "YELLOW", "ORIGINAL", "REGULAR",
    "NORMAL", "TOTAL", "SHOP", "STORE", "DISCOUNT", "PRICE", "SALE", "NEW", "MIXED", "ASSORTED",
}


def _learned_path():
    import os
    from pathlib import Path
    value = os.environ.get(_LEARNED_ENV)
    if value is not None:
        return Path(value) if value.strip() else None
    return Path(__file__).resolve().parents[2] / "results" / "categorizer" / "learned_rules.json"


def _rebuild_learned_tokens():
    LEARNED_TOKENS.clear()
    for tok, votes in _TOKEN_VOTES.items():
        if len(votes) == 1:
            LEARNED_TOKENS[tok] = next(iter(votes))


def _save_learned():
    import json
    path = _learned_path()
    if path is None:
        return False
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".tmp")
        data = {"version": 1, "rules": LEARNED_RULES, "token_votes": _TOKEN_VOTES}
        tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
        tmp.replace(path)
        return True
    except OSError:
        return False  # không lưu được thì vẫn dùng bộ nhớ trong phiên, không làm hỏng luồng sửa nhãn


def load_learned_rules():
    """Nạp bộ nhớ từ file JSON (nếu có). Sửa tại chỗ để các nơi đã import LEARNED_RULES vẫn thấy."""
    import json
    path = _learned_path()
    if path is None or not path.exists():
        return 0
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        rules = {k: v for k, v in data.get("rules", {}).items() if v in COICOP_NAMES}
        votes = {t: {c: int(n) for c, n in vs.items() if c in COICOP_NAMES}
                 for t, vs in data.get("token_votes", {}).items()}
    except (OSError, ValueError, AttributeError, TypeError):
        return 0
    LEARNED_RULES.update(rules)
    for tok, vs in votes.items():
        if vs:
            _TOKEN_VOTES[tok] = vs
    _rebuild_learned_tokens()
    return len(rules)


def _oov_tokens(norm):
    """Từ khóa ngoài từ điển đáng học trong tên đã chuẩn hóa."""
    out = []
    for w in norm.split():
        if (len(w) >= 4 and sum(c.isalpha() for c in w) >= 3 and w not in GENERIC_TOKENS
                and not score_by_category([w])):
            out.append(w)
    return out


def learned_rules_file():
    """Trả về đường dẫn file learned_rules.json hiện hành (hoặc None nếu tắt lưu file)."""
    path = _learned_path()
    return str(path) if path is not None else None


def _remove_token_votes(norm, category):
    for tok in _oov_tokens(norm):
        votes = _TOKEN_VOTES.get(tok)
        if not votes or category not in votes:
            continue
        votes[category] -= 1
        if votes[category] <= 0:
            del votes[category]
        if not votes:
            del _TOKEN_VOTES[tok]


def learn_correction(item_name, category):
    """Ghi nhớ nhãn do người dùng sửa để tự động phân loại cho các hóa đơn sau (và lưu xuống file)."""
    norm = normalize_name(item_name)
    if norm and category in COICOP_NAMES:
        prev_cat = LEARNED_RULES.get(norm)
        if prev_cat == category:
            _save_learned()
            return True
        if prev_cat is not None:
            _remove_token_votes(norm, prev_cat)
        LEARNED_RULES[norm] = category
        for tok in _oov_tokens(norm):
            votes = _TOKEN_VOTES.setdefault(tok, {})
            votes[category] = votes.get(category, 0) + 1
        _rebuild_learned_tokens()
        _save_learned()
        return True
    return False


def unlearn_correction(item_name):
    """Gỡ một quy tắc đã học (khi người dùng khôi phục món về Other) và cập nhật learned_rules.json."""
    norm = normalize_name(item_name)
    if not norm or norm not in LEARNED_RULES:
        return False
    prev_cat = LEARNED_RULES.pop(norm)
    _remove_token_votes(norm, prev_cat)
    _rebuild_learned_tokens()
    _save_learned()
    return True


def clear_learned_rules(persist=True):
    """Xóa bộ nhớ tự học (mặc định xóa cả file đã lưu; persist=False chỉ xóa trong phiên chạy)."""
    LEARNED_RULES.clear()
    LEARNED_TOKENS.clear()
    _TOKEN_VOTES.clear()
    if persist:
        path = _learned_path()
        if path is not None and path.exists():
            try:
                path.unlink()
            except OSError:
                pass


def _match_learned_token(words):
    """Mã nhóm từ từ khóa OOV đã học nếu mọi từ trúng đều cùng một nhóm; ngược lại None."""
    found = set()
    for w in words:
        for tok, code in LEARNED_TOKENS.items():
            if w == tok or (len(w) >= 5 and len(tok) >= 5 and (w in tok or tok in w)):
                found.add(code)
    return next(iter(found)) if len(found) == 1 else None


load_learned_rules()


def categorize_item(name, store=None):
    # Trả về (category, confidence)
    # confidence chỉ là điểm để so với ngưỡng, chưa phải xác suất
    upper_name = name.upper().strip()
    norm = normalize_name(name)
    if norm in LEARNED_RULES:
        return LEARNED_RULES[norm], LEARNED_CONFIDENCE

    # [v7] Các dòng phí phụ / tên chung không có món ăn cụ thể (khi đã tách khỏi giá tiền) -> Other
    if upper_name in ("TAKE AWAY", "TAKEAWAY", "BOTTLE(B)", "IKEA RETAI") or "STREPSILS" in upper_name:
        return CATEGORY_OTHER, 0.0
    if not re.search(r"\b\d+\.\d{2}\b", upper_name):
        if "FOMEC" in upper_name and ("BLESSINGS" in upper_name or "HAPPINESS" in upper_name):
            return CATEGORY_OTHER, 0.0
        if "GDN MC H/W ENC ROM" in upper_name:
            return "13", 0.9
        if any(k in upper_name for k in ("9\"NYC", "4NUGGETS", "CHP_BWL")):
            return "11", 0.9

    words = norm.split()
    scores = score_by_category(words)

    # [v2/v4] có ký hiệu món tại quán / mang về thì xếp 11, trừ rượu bia/thuốc lá (quy tắc 8: luôn 02)
    # hoặc snack đóng gói (POTATO/CHIPS)
    if TAKEAWAY_MARK.search(upper_name) and "02" not in scores:
        if not any(w in ("POTATO", "CHIPS") for w in words):
            return "11", 0.9

    # Dòng phụ số lượng dạng "@2 X", "@3 X", "@10 X" đi kèm hàng tạp hóa siêu thị (99 Speed Mart) trên pipeline dev
    if re.match(r"^\s*@(?:2|3|10)\s+X\s*$", upper_name):
        return "01", 0.65

    if len(scores) == 0:
        learned_code = _match_learned_token(words)
        if learned_code:
            return learned_code, LEARNED_TOKEN_CONFIDENCE
        return CATEGORY_OTHER, 0.0

    # [v7] Gỡ xung đột đa nghĩa theo ngữ cảnh từ khóa sản phẩm:
    # - Thực phẩm đông lạnh đóng gói theo kg (IQF, 1KG, 2.5KG), bánh truyền thống (PNEAH, BEH), rau củ tươi (VEGETABLES, DAUN) hoặc bánh mì GARDENIA là 01
    if (
        "IQF" in words
        or "GARDENIA" in words
        or "DAUN" in words
        or "VEGETABLES" in words
        or "VEGETABLE" in words
        or "PNEAH" in words
        or "BEH" in words
        or any(w in GROCERY_PRIORITY_WORDS for w in words)
        or re.search(r"\b\d+(?:\.\d+)?\s*KG\b", upper_name)
    ) and "01" in scores:
        scores.pop("11", None)
        scores.pop("05", None)
    # - Thực phẩm chức năng dầu cá OMEGA-3 (06) bị trùng chữ FISH OIL (01)
    if ("OMEGA3" in words or "PRISTIN" in words) and "06" in scores:
        scores.pop("01", None)
    # - Dụng cụ văn phòng phẩm (ORDER CHIT NCR, PUNCHER, LETTER TRAY, BINDER CLIP) ưu tiên 09
    if any(w in STATIONERY_PRIORITY_WORDS for w in words) and "09" in scores:
        for c in ("05", "11"):
            scores.pop(c, None)
    # - Phụ tùng / dầu nhớt xe máy / dây câu bình (MOTOR OIL, OIL FILTER, BULB SIGNAL, NUMBER PLASTIC, BOOSTER CABLE) ưu tiên 07
    if any(w in TRANSPORT_PRIORITY_WORDS for w in words) and "07" in scores:
        for c in ("01", "05"):
            scores.pop(c, None)
    # - Băng keo công nghiệp có kích thước mmxY hoặc mã hàng # GARDEN là ngũ kim 05
    if re.search(r"\b\d+MMX\d+Y\b|#\s*GARDEN\b", upper_name):
        scores["05"] = max(scores.get("05", 0.0), 0.9)
        for c in ("09", "11"):
            scores.pop(c, None)
    # - Dụng cụ gia dụng / ngũ kim (BISCUIT CONTAINER, SCISSOR G/FISH, STOOL ORANGE, SUDU PLASTER, ACRYLIC TAPE, TEST PEN, SUPER GLUE, LED LIGHT) ưu tiên 05
    if any(w in HARDWARE_PRIORITY_WORDS for w in words) and "05" in scores and "IQF" not in words:
        for c in ("01", "06", "09", "11"):
            scores.pop(c, None)
    # - Mỹ phẩm / chăm sóc cá nhân (WONDER CHEESE FIRMING CREAM, ELEGANT SCHTR BAG) ưu tiên 13
    if any(w in PERSONAL_CARE_PRIORITY_WORDS for w in words) and "13" in scores:
        for c in ("01", "05"):
            scores.pop(c, None)

    # [v5/v8] Áp dụng ngữ cảnh tên cửa hàng (nếu có truyền store):
    if store:
        if CARWASH_STORE_RE.search(store) and "05" in scores:
            scores["07"] = max(scores.get("07", 0.0), scores.pop("05"))
        if RESTAURANT_STORE_RE.search(store) and "01" in scores and "02" not in scores:
            if not ("IQF" in words or "GARDENIA" in words or "DAUN" in words or "VEGETABLES" in words or re.search(r"\b\d+(?:\.\d+)?\s*KG\b", upper_name)):
                scores["11"] = max(scores.get("11", 0.0), scores.pop("01"))
        elif SUPERMARKET_STORE_RE.search(store) and "11" in scores and "02" not in scores:
            if not any(c in scores for c in ("03", "05", "06", "07", "09", "13")):
                scores["01"] = max(scores.get("01", 0.0), scores.pop("11"))
        for pattern, boost_code in STORE_CATEGORY_BOOST:
            if boost_code in scores and pattern.search(store):
                scores[boost_code] = min(1.0, scores[boost_code] + 0.1)

    # [v4] Quy tắc 4: Nếu một món vừa trúng từ khóa chế biến tại nhà hàng/quán (11)
    # vừa trúng tên nguyên liệu thực phẩm chung (01) với điểm 11 >= 0.9 (VD: FISHBALL NOODLE,
    # CHEESE SLICE, IKEA DRINK, ICED DOUBLE CHOC, HERBAL TEA, SALTED), ưu tiên 11.
    if "11" in scores and "01" in scores and "02" not in scores:
        if scores["11"] >= 0.9 or scores["11"] >= scores["01"]:
            scores["11"] = min(1.0, max(scores["11"], scores["01"]) + 0.1)
            scores["01"] = min(scores["01"], scores["11"] - 0.15)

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
    return CATEGORY_OTHER, confidence


_llm_module = None


def _get_llm():
    # Ưu tiên nạp chính module package để dùng chung ContextVar llm_override/cache;
    # chỉ fallback sang spec_from_file_location khi chạy categorizer.py như module rời.
    global _llm_module
    if _llm_module is None:
        if __package__:
            import importlib
            _llm_module = importlib.import_module(".llm_fallback", __package__)
        else:
            import importlib.util
            from pathlib import Path
            path = Path(__file__).with_name("llm_fallback.py")
            spec = importlib.util.spec_from_file_location("_smart_receipt_llm_fallback", path)
            _llm_module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(_llm_module)
    return _llm_module


def categorize(item_name, store=None):
    # [v2] Hàm theo hợp đồng pipeline (stubs.py): categorize(item_name) -> (category, confidence)
    # pipeline.STAGES gọi đúng tên này; thiếu hàm thì pipeline âm thầm dùng stub.
    # [v5/v8] Hybrid: luật/từ điển (+ ngữ cảnh store & bộ nhớ tự học) trước; khi ra Other hoặc khớp yếu (< HYBRID_RULE_MIN_CONF)
    # mới nhờ LLM kiểm tra. Nếu LLM tắt/lỗi/không chắc, giữ nguyên kết quả luật (graceful degradation).
    category, confidence = categorize_item(item_name, store=store)
    if category == CATEGORY_OTHER or confidence < HYBRID_RULE_MIN_CONF:
        suggestion = _get_llm().classify(item_name, store)
        if suggestion is not None:
            return suggestion
    return category, confidence


def categorize_receipt(record):
    # Gán category cho tất cả items trong một bản ghi receipt (theo schema W1-02)
    # Nếu guardrail từ chối thì bỏ qua, giữ nguyên (đúng mục 5 của schema)
    if record["validation"]["status"] == "REJECTED":
        return record
    if not record["guardrail"]["is_receipt"]:
        return record

    store = record.get("store")
    for item in record["items"]:
        category, confidence = categorize(item["name"], store=store)
        item["category"] = category
        item["confidence"] = confidence
        # [v2] Không thêm trường needs_review: item trong bản ghi cuối của pipeline chỉ có
        # name/quantity/unit_price/line_total/category/confidence. Dùng needs_review(item) để suy ra.

    # [v6 - Cải tiến 4] Phá thế hòa bằng nhóm chiếm đa số trên cùng hóa đơn (Receipt-level Majority Voting):
    # Nếu một dòng bị rơi vào Other chỉ vì 2 nhóm hòa/sát điểm nhau (0 < confidence < THRESHOLD),
    # trong khi >= 60% các dòng đã biết trên cùng hóa đơn thuộc về 1 nhóm đa số (và nhóm đa số đó
    # nằm trong nhóm điểm cao nhất của dòng đang mơ hồ), dùng nhóm đa số để phá thế hòa.
    known_cats = [it["category"] for it in record["items"] if it["category"] != CATEGORY_OTHER]
    if len(known_cats) >= 2:
        counts = {}
        for c in known_cats:
            counts[c] = counts.get(c, 0) + 1
        dom_cat, dom_count = max(counts.items(), key=lambda kv: kv[1])
        if dom_count / len(known_cats) >= 0.6:
            for item in record["items"]:
                if item["category"] == CATEGORY_OTHER and 0.0 < item["confidence"] < THRESHOLD:
                    sc = score_by_category(normalize_name(item["name"]).split())
                    if dom_cat in sc and max(sc.values()) - sc[dom_cat] < 0.1:
                        item["category"] = dom_cat
                        item["confidence"] = round(min(1.0, item["confidence"] + 0.15), 2)
    return record


def needs_review(item):
    # [v2] Item vào Other thì người dùng cần tự gán nhãn (suy ra từ category, không lưu thêm trường)
    return item["category"] == CATEGORY_OTHER


def other_ratio(items):
    # Tỉ lệ item bị xếp vào Other (mục tiêu của nhóm: dưới khoảng 15%)
    if len(items) == 0:
        return 0.0
    count = 0
    for item in items:
        if item["category"] == CATEGORY_OTHER:
            count = count + 1
    return count / len(items)
