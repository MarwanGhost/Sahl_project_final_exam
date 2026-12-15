"""Real photos for the demo ads (free Unsplash photos), looked up by ad title.

Photo ids are the long number after "photo-" in an images.unsplash.com address.
To use your own picture for an ad, add its title and any image address below:
    "My ad title": "https://example.com/my-photo.jpg",
These are stock photos of the same KIND of product (a phone, a laptop, sneakers...),
not the exact model. Ads that are not listed keep their labelled placeholder.
"""

SAMSUNG_1 = "1581287053822-fd7bf4f4bfec"   # black Samsung Galaxy phone
SAMSUNG_2 = "1773414422164-eefdc240da58"   # dark grey Samsung phone, multi-camera
IPHONE_1 = "1632661674596-df8be070a5c5"    # iPhone 13 Pro
IPHONE_2 = "1511707171634-5f897ff02aa9"    # iPhone
ANDROID_1 = "1772182092777-6b1bf0a362fe"   # modern smartphone, multi-camera
ANDROID_2 = "1777013211433-689cef726241"   # close-up smartphone
ANDROID_3 = "1772182129439-7ab29e9d154c"   # two smartphones side by side
MACBOOK = "1498049860654-af1a5c566876"     # silver MacBook Pro
LAPTOP = "1593642632823-8f785ba67e45"      # laptop
PLAYSTATION = "1606813907291-d86efa9b94db" # PlayStation console + controller
DSLR = "1516035069371-29a1b244cc32"        # DSLR camera
WATCH = "1523275335684-37898b6baf30"       # wrist watch
SNEAKERS = "1584735935682-2f2b69dff9d2"    # sneakers
STROLLER = "1591154669695-5f2a8d20c089"    # baby stroller

CATEGORY_PHOTOS = {
    "Electronics & Computers": [LAPTOP, MACBOOK, PLAYSTATION, DSLR],
    "Phones & Tablets": [IPHONE_1, IPHONE_2, SAMSUNG_1, SAMSUNG_2, ANDROID_1, ANDROID_2, ANDROID_3],
    "Fashion & Accessories": [SNEAKERS, WATCH],
    "Home & Furniture": ["1555041469-a586c61ea9bc", "1617806118233-18e1de247200"],
    "Baby & Kids": [STROLLER],
    "Sports & Outdoors": ["1460353581641-37baddab0fa2", "1530137073520-4ea6e3c5b6a7"],
    "Vehicles & Automotive": ["1494976388531-d1058494cdd8", "1558981806-ec527fa84c39"],
    "Books, Hobbies & Other": ["1495446815901-a7297e633e8d", "1513364776144-60967b0f800f"],
}

PHOTO_BY_TITLE = {
    # ---- ads that came with the project
    "Samsung Galaxy S22 Ultra 256GB": SAMSUNG_1,
    "iPhone 12 64GB Black": IPHONE_2,
    "Xiaomi Redmi Note 11": ANDROID_1,
    "Oppo Reno 8 128GB": ANDROID_2,
    "MacBook Air M1 13-inch 256GB": MACBOOK,
    "Adidas Ultraboost Shoes Size 42": SNEAKERS,
    "Casio G-Shock Watch": WATCH,
    # ---- demo ads (seed_demo.py)
    "Samsung Galaxy S21 Ultra 256GB": SAMSUNG_2,
    "Samsung Galaxy A54 128GB": SAMSUNG_1,
    "Samsung Galaxy Note 20 Ultra 256GB": SAMSUNG_2,
    "iPhone 14 Pro 256GB Deep Purple": IPHONE_1,
    "iPhone 11 64GB White": IPHONE_2,
    "iPhone 13 128GB Midnight": IPHONE_1,
    "Xiaomi Redmi Note 12 Pro 256GB": ANDROID_3,
    "Xiaomi Poco X5 Pro 5G": ANDROID_2,
    "Oppo Reno 10 5G 256GB": ANDROID_1,
    "Huawei P40 Pro 256GB": ANDROID_3,
    "Realme 9 Pro+ 128GB": ANDROID_2,
    "Sony PlayStation 4 Slim 1TB + 2 Controllers": PLAYSTATION,
    "PlayStation 5 DualSense Controller (White)": PLAYSTATION,
    "HP Pavilion 15 Laptop (Core i5, 8GB RAM, 512GB SSD)": LAPTOP,
    "Lenovo ThinkPad T14 (Ryzen 5, 16GB RAM)": LAPTOP,
    "Asus ROG Strix G15 Gaming Laptop (RTX 3060)": LAPTOP,
    "MacBook Pro 14-inch M1 Pro 512GB": MACBOOK,
    "Nikon D3500 DSLR Camera with 18-55mm Lens": DSLR,
    "Samsung Galaxy Watch 5 44mm": WATCH,
    "Nike Air Force 1 White - Size 42": SNEAKERS,
    "Puma RS-X Sneakers Size 44": SNEAKERS,
    "Graco Travel System Stroller + Car Seat": STROLLER,
}


def photo_url(title, category=None):
    """Return a real photo address for an ad, with a category fallback."""
    lock = sum((index + 1) * ord(char) for index, char in enumerate(title)) % 100000
    value = PHOTO_BY_TITLE.get(title)
    if value is None and category:
        seed = str(lock) + "-" + "".join(ch.lower() if ch.isalnum() else "-" for ch in title)
        return f"https://picsum.photos/seed/{seed[:80]}/500/375"
    if value is None:
        return None
    if value.startswith("http"):
        return value
    return f"https://images.unsplash.com/photo-{value}?w=500&auto=format&fit=crop&q=60&sahl={lock}"
