"""Replace the text placeholder pictures (placehold.co) with a clean built-in one.

Run from the project root (the folder that contains Backend/ and Frontend/):

    python fix_placeholder_images.py

Why: ads posted without a photo get a placehold.co picture with the title written inside it.
That service cannot draw Arabic (you see boxes) and reverses mixed text. The title is already
shown under every card, so the picture does not need it. This edit makes the website draw a
coloured, text-free placeholder instead. Only Frontend/js/app.js changes; the database is untouched.
Safe to run twice.
"""
import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
PATH = os.path.join(ROOT, "Frontend", "js", "app.js")

OLD = """function normalizeListing(l) {
    const gov = l.gov || l.governorate || 'Cairo';
    return { ...l, gov, station: l.station || `${gov} Station Drop-Off`, views: l.views || 1, price: Number(l.price) || 0 };
}
"""

NEW = """// Ads without a photo have a placehold.co picture with the title drawn inside it. That service
// cannot render Arabic (boxes) and scrambles mixed text, so draw a text-free placeholder instead.
const PLACEHOLDER_COLORS = {
    'Electronics & Computers': ['#ccfbf1', '#0f766e'],
    'Phones & Tablets': ['#e0f2fe', '#0369a1'],
    'Fashion & Accessories': ['#ffe4e6', '#be123c'],
    'Home & Furniture': ['#fef3c7', '#b45309'],
    'Baby & Kids': ['#e0e7ff', '#4338ca'],
    'Sports & Outdoors': ['#dcfce7', '#166534'],
    'Vehicles & Automotive': ['#fee2e2', '#991b1b'],
    'Books, Hobbies & Other': ['#f3e8ff', '#7e22ce'],
};

function placeholderImage(category) {
    const [bg, fg] = PLACEHOLDER_COLORS[category] || ['#f1f5f9', '#475569'];
    const svg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 300">` +
        `<rect width="400" height="300" fill="${bg}"/>` +
        `<g fill="${fg}" opacity="0.4"><rect x="150" y="105" width="100" height="80" rx="10" fill="none" stroke="${fg}" stroke-width="8"/>` +
        `<circle cx="180" cy="135" r="10"/><path d="M158 178l30-28 20 18 14-12 28 22z"/></g></svg>`;
    return `data:image/svg+xml;charset=utf-8,${encodeURIComponent(svg)}`;
}

function normalizeListing(l) {
    const gov = l.gov || l.governorate || 'Cairo';
    const image = String(l.image || '').includes('placehold.co') ? placeholderImage(l.category) : l.image;
    return { ...l, image, gov, station: l.station || `${gov} Station Drop-Off`, views: l.views || 1, price: Number(l.price) || 0 };
}
"""

if not os.path.exists(PATH):
    sys.exit("Run this from the project root (the folder that contains Backend/ and Frontend/).")
with open(PATH, encoding="utf-8", newline="") as f:
    text = f.read()
crlf = "\r\n" in text
text = text.replace("\r\n", "\n")
if "function placeholderImage" in text:
    sys.exit("Already applied - nothing to do.")
if OLD not in text:
    sys.exit("Could not find normalizeListing in app.js (file differs from the expected version). Nothing changed.")
text = text.replace(OLD, NEW, 1)
if crlf:
    text = text.replace("\n", "\r\n")
with open(PATH, "w", encoding="utf-8", newline="") as f:
    f.write(text)
print("Done: Frontend/js/app.js now draws a clean placeholder for ads without a photo.")