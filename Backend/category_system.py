"""Centralized SAHL category, attribute, and keyword definitions."""

CATEGORY_SYSTEM = {
    "Electronics & Computers": {
        "icon": "fa-laptop",
        "subcategories": {
            "Computers & Laptops": ["laptop", "computer", "pc", "macbook", "desktop"],
            "Computer Accessories": ["keyboard", "mouse", "monitor", "hub", "printer"],
            "Audio Equipment": ["headphones", "speaker", "microphone", "soundbar", "jbl"],
            "Cameras & Photography": ["camera", "dslr", "lens", "tripod", "nikon", "canon"],
            "Gaming": ["playstation", "xbox", "nintendo", "console", "controller", "gaming"],
            "TVs & Entertainment": ["tv", "television", "projector", "receiver", "streaming"],
            "Electronic Accessories": ["cable", "adapter", "charger", "powerbank", "battery"],
            "Smart Devices": ["smartwatch", "smart speaker", "iot", "tracker", "alexa"],
            "Other": ["electronics", "computer", "device", "gadget", "technology"],
        },
        "attributes": ["Processor", "RAM", "Storage", "Screen Size", "Operating System"],
        "keywords": ["electronics", "computer", "laptop", "macbook", "pc", "desktop", "keyboard", "mouse", "monitor", "printer", "headphones", "speaker", "soundbar", "camera", "dslr", "lens", "tripod", "playstation", "xbox", "nintendo", "console", "gaming", "tv", "projector", "charger", "cable", "adapter", "smartwatch", "smart device", "gadget"],
    },
    "Phones & Tablets": {
        "icon": "fa-mobile-screen",
        "subcategories": {
            "Smartphones": ["iphone", "samsung", "galaxy", "android", "xiaomi", "smartphone"],
            "Basic Phones": ["basic phone", "feature phone", "nokia", "dual sim"],
            "Phone Accessories": ["case", "cover", "screen protector", "holder", "stand"],
            "Charging Accessories": ["charger", "charging cable", "wireless charger", "power bank"],
            "Audio Accessories": ["earphones", "earbuds", "airpods", "handsfree", "headset"],
            "Mobile Components": ["screen", "battery", "camera module", "motherboard", "parts"],
            "Tablets": ["ipad", "tablet", "android tablet", "kindle"],
            "Wearables": ["watch", "smartwatch", "fitness tracker", "band"],
            "Other": ["mobile", "phone", "telecom", "accessory", "communication"],
        },
        "attributes": ["Brand", "Model", "Storage Capacity", "RAM", "Battery Condition"],
        "keywords": ["phone", "smartphone", "iphone", "android", "samsung", "galaxy", "xiaomi", "oppo", "huawei", "nokia", "feature phone", "case", "cover", "screen protector", "charger", "cable", "power bank", "earphones", "earbuds", "airpods", "headset", "battery", "screen", "tablet", "ipad", "smartwatch", "fitness tracker", "wearable", "sim", "mobile"],
    },
    "Fashion & Accessories": {
        "icon": "fa-shirt",
        "subcategories": {
            "Men's Clothing": ["men", "shirt", "pants", "jacket", "suit"],
            "Women's Clothing": ["women", "dress", "skirt", "blouse", "abaya"],
            "Children's Clothing": ["children", "kids", "uniform", "schoolwear"],
            "Shoes": ["shoes", "sneakers", "boots", "sandals", "nike", "adidas"],
            "Bags": ["bag", "handbag", "backpack", "wallet", "luggage"],
            "Fashion Accessories": ["watch", "glasses", "sunglasses", "jewelry", "belt"],
            "Sportswear": ["sportswear", "tracksuit", "gym", "running", "activewear"],
            "Traditional Clothing": ["traditional", "galabeya", "kaftan", "hijab", "thobe"],
            "Other": ["fashion", "clothing", "apparel", "style", "accessory"],
        },
        "attributes": ["Gender", "Size", "Material", "Color"],
        "keywords": ["fashion", "clothing", "shirt", "dress", "pants", "jacket", "coat", "hoodie", "men", "women", "kids", "children", "shoes", "sneakers", "boots", "sandals", "nike", "adidas", "puma", "zara", "bag", "handbag", "backpack", "wallet", "watch", "glasses", "jewelry", "belt", "sportswear", "traditional"],
    },
    "Home & Furniture": {
        "icon": "fa-couch",
        "subcategories": {
            "Living Room Furniture": ["sofa", "couch", "table", "shelf", "tv unit"],
            "Bedroom Furniture": ["bed", "wardrobe", "dresser", "mattress", "nightstand"],
            "Dining Furniture": ["dining table", "chair", "kitchen table", "buffet"],
            "Kitchen Appliances": ["oven", "microwave", "blender", "coffee maker", "cookware"],
            "Home Appliances": ["washing machine", "refrigerator", "fridge", "air conditioner", "vacuum"],
            "Home Decor": ["decor", "carpet", "rug", "curtain", "art"],
            "Lighting": ["lamp", "light", "chandelier", "ceiling light", "bulb"],
            "Home Tools & Storage": ["tools", "storage", "cabinet", "rack", "organizer"],
            "Other": ["home", "furniture", "house", "domestic", "interior"],
        },
        "attributes": ["Material", "Dimensions", "Color", "Furniture Type"],
        "keywords": ["home", "furniture", "sofa", "couch", "table", "chair", "bed", "wardrobe", "dresser", "mattress", "dining", "oven", "microwave", "blender", "coffee", "washing machine", "refrigerator", "air conditioner", "vacuum", "decor", "carpet", "rug", "curtain", "lamp", "lighting", "chandelier", "tools", "storage", "cabinet", "organizer"],
    },
    "Baby & Kids": {
        "icon": "fa-baby-carriage",
        "subcategories": {
            "Baby Clothing": ["baby clothes", "onesie", "romper", "infant"],
            "Children's Clothing": ["kids clothes", "school", "children", "uniform"],
            "Baby Furniture": ["crib", "cot", "changing table", "baby bed"],
            "Baby Transportation": ["stroller", "pram", "car seat", "baby carrier"],
            "Feeding Products": ["bottle", "high chair", "breast pump", "baby food"],
            "Baby Care": ["diapers", "monitor", "hygiene", "skincare", "baby care"],
            "Baby Toys": ["toy", "soft toy", "educational toy", "playset"],
            "Safety Products": ["safety", "gate", "lock", "babyproof", "helmet"],
            "Nursery Accessories": ["nursery", "decor", "blanket", "storage", "bath"],
            "Other": ["baby", "kids", "child", "infant", "toddler"],
        },
        "attributes": ["Age Group", "Material"],
        "keywords": ["baby", "kids", "children", "toddler", "infant", "clothes", "crib", "cot", "stroller", "pram", "car seat", "carrier", "high chair", "bottle", "diapers", "baby monitor", "hygiene", "toys", "educational", "safety", "gate", "nursery", "blanket", "playset", "feeding", "chicco", "fisher price", "graco", "baby care", "children"],
    },
    "Sports & Outdoors": {
        "icon": "fa-person-running",
        "subcategories": {
            "Fitness Equipment": ["treadmill", "dumbbells", "weights", "bench", "gym"],
            "Sports Equipment": ["football", "basketball", "tennis", "racket", "equipment"],
            "Bicycles": ["bike", "bicycle", "cycle", "mountain bike", "helmet"],
            "Camping Equipment": ["tent", "camping", "sleeping bag", "camp stove"],
            "Outdoor Equipment": ["hiking", "backpack", "trekking", "binoculars"],
            "Sportswear": ["jersey", "running shoes", "tracksuit", "activewear"],
            "Sports Accessories": ["gloves", "ball", "protector", "bottle", "bag"],
            "Other": ["sport", "outdoor", "recreation", "fitness", "exercise"],
        },
        "attributes": ["Sport Type", "Equipment Type", "Brand"],
        "keywords": ["sports", "outdoor", "fitness", "gym", "treadmill", "dumbbells", "weights", "football", "basketball", "tennis", "racket", "bike", "bicycle", "cycling", "helmet", "camping", "tent", "sleeping bag", "hiking", "backpack", "trekking", "running", "jersey", "tracksuit", "sportswear", "exercise", "gloves", "recreation", "ball", "equipment"],
    },
    "Vehicles & Automotive": {
        "icon": "fa-car",
        "subcategories": {
            "Cars": ["car", "sedan", "suv", "hatchback", "vehicle"],
            "Motorcycles": ["motorcycle", "motorbike", "scooter", "bike"],
            "Car Accessories": ["car accessories", "seat cover", "camera", "stereo"],
            "Motorcycle Accessories": ["helmet", "motorcycle gear", "exhaust", "lights"],
            "Spare Parts": ["spare part", "engine", "brake", "filter", "body part"],
            "Tires & Wheels": ["tire", "tyre", "wheel", "rim", "alloy"],
            "Automotive Equipment": ["tools", "jack", "diagnostic", "compressor", "charger"],
            "Other": ["vehicle", "automotive", "transport", "mechanical", "accessory"],
        },
        "attributes": ["Vehicle Type", "Brand", "Model", "Year", "Mileage", "Engine Type"],
        "keywords": ["car", "vehicle", "automotive", "motorcycle", "scooter", "sedan", "suv", "hatchback", "car accessories", "motorcycle accessories", "helmet", "spare parts", "engine", "brake", "filter", "tire", "tyre", "wheel", "rim", "battery", "tools", "diagnostic", "mechanical", "transport", "diesel", "petrol", "hybrid", "electric", "year", "mileage"],
    },
    "Books, Hobbies & Other": {
        "icon": "fa-book-open",
        "subcategories": {
            "Books": ["book", "novel", "textbook", "magazine", "comic"],
            "Educational Materials": ["education", "course", "tutorial", "dictionary", "study"],
            "Musical Instruments": ["guitar", "piano", "keyboard", "drums", "instrument"],
            "Art Supplies": ["art", "paint", "brush", "canvas", "drawing"],
            "Collectibles": ["collectible", "antique", "coin", "stamp", "memorabilia"],
            "Stationery": ["notebook", "pen", "paper", "office", "supplies"],
            "Board Games": ["board game", "puzzle", "chess", "cards", "game"],
            "Other": ["hobby", "miscellaneous", "collectible", "creative", "other"],
        },
        "attributes": ["Author or Manufacturer", "Type", "Language"],
        "keywords": ["books", "book", "novel", "textbook", "magazine", "education", "course", "study", "guitar", "piano", "musical instrument", "music", "art", "paint", "canvas", "drawing", "collectible", "antique", "coin", "stamp", "stationery", "notebook", "pen", "puzzle", "board game", "chess", "cards", "hobby", "creative", "language"],
    },
}

COMMON_ATTRIBUTES = ["Brand", "Model", "Price", "Color", "Location", "Description"]


def normalize_keyword(value):
    import unicodedata
    text = unicodedata.normalize("NFKC", str(value or "")).strip().casefold()
    return " ".join(text.split())


def normalize_keywords(values):
    result = []
    seen = set()
    for value in values or []:
        normalized = normalize_keyword(value)
        if normalized and normalized not in seen:
            seen.add(normalized)
            result.append(normalized)
    return result
