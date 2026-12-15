"""Product recommender for Sahl.

The idea in one sentence:
    "Show products that look like what the visitor liked, or that other people
     looked at together with it."

Two ways of measuring "similar":
    1. CONTENT       - the products look alike (same category, same brand, same words).
    2. COLLABORATIVE - the same people viewed / saved both products.

Two features use it:
    * similar_listings(...)      -> "Similar Products" on a product page
    * recommend_for_visitor(...) -> "Recommended For You" on the home page

All the numbers you may want to tune are in the SETTINGS block just below.
"""
import math
import re
import time
from collections import defaultdict

from database import execute, fetch_all, fetch_one, get_cursor
from queries import LISTING_COLUMNS

# =============================================================================
# SETTINGS  (change these to tune the system)
# =============================================================================

# --- Content score: three parts that add up to 100 ---
W_CATEGORY = 50   # same category (e.g. both "Electronics")
W_BRAND = 30      # same brand (e.g. both Samsung)
W_KEYWORDS = 20   # shared words in the title / keywords

# --- How strong each kind of visitor action is ---
VIEW_WEIGHT = 1.0       # looked at a product
FAVORITE_WEIGHT = 2.0   # pressed the heart
PURCHASE_WEIGHT = 3.0   # bought it

# --- Collaborative score ---
CF_MIN_SHARED = 2   # with this many shared visitors we fully trust the behaviour data

# --- How many products to show ---
SIMILAR_LIMIT = 4     # "Similar Products"
RECOMMEND_LIMIT = 8   # "Recommended For You"

# --- "Recommended For You" ---
HISTORY_SIZE = None   # None = use the visitor's whole history; or a number = only the newest N
RECENCY_DECAY = 0.85  # each older product in the history counts 15% less than the one before
BEST_SHARE = 0.5      # final score = 50% best single match + 50% average match

# --- Speed ---
CACHE_SECONDS = 20    # keep all products + everyone's activity in memory this long

# =============================================================================
# TEXT HELPERS  (turn a product into brand + keywords)
# =============================================================================
_WORD_RE = re.compile(r"\w+", re.UNICODE)

# Common words that say nothing about a product, so they are ignored.
STOPWORDS = {
    "with", "and", "the", "for", "set", "used", "new", "size", "of", "in",
    "pieces", "piece", "condition", "model", "color", "colour", "pcs",
}

# Brand -> words in a title that identify it (e.g. "iphone" means Apple).
# Add more brands here freely.
BRAND_ALIASES = {
    "apple": {"apple", "iphone", "macbook", "ipad", "airpods", "imac"},
    "samsung": {"samsung", "galaxy"},
    "xiaomi": {"xiaomi", "redmi", "poco"},
    "oppo": {"oppo"},
    "realme": {"realme"},
    "huawei": {"huawei"},
    "sony": {"sony", "playstation", "ps4", "ps5"},
    "microsoft": {"microsoft", "xbox", "surface"},
    "nintendo": {"nintendo", "switch"},
    "dell": {"dell", "xps", "alienware"},
    "hp": {"hp"},
    "lenovo": {"lenovo", "thinkpad", "ideapad"},
    "asus": {"asus", "rog"},
    "canon": {"canon"},
    "nikon": {"nikon"},
    "jbl": {"jbl"},
    "lg": {"lg"},
    "toshiba": {"toshiba"},
    "sharp": {"sharp"},
    "tornado": {"tornado"},
    "carrier": {"carrier"},
    "nike": {"nike", "jordan"},
    "adidas": {"adidas", "ultraboost"},
    "puma": {"puma"},
    "zara": {"zara"},
    "casio": {"casio"},
    "levis": {"levis", "levi"},
    "rayban": {"rayban", "ray"},
    "ikea": {"ikea"},
    "chicco": {"chicco"},
    "fisher": {"fisher"},
}
# Flip it around for fast lookup: "iphone" -> "apple".
TOKEN_TO_BRAND = {word: brand for brand, words in BRAND_ALIASES.items() for word in words}


def _prepare(row):
    """Boil a listing down to the few facts the scoring needs: id, title, category, brand, keywords."""
    title_words = _WORD_RE.findall(str(row["title"]).lower())
    keyword_words = _WORD_RE.findall(str(row.get("keywords") or "").lower())
    attributes = row.get("attributes") or {}

    # Brand: use the seller's "Brand" field if filled in, otherwise guess it from the title.
    brand = attributes.get("Brand") or attributes.get("brand")
    if brand:
        brand = str(brand).strip().lower()
    else:
        brand = next((TOKEN_TO_BRAND[w] for w in title_words if w in TOKEN_TO_BRAND), None)

    # Keywords: the useful words from the title (brand words excluded, the brand has its own
    # score) plus the keywords the seller typed.
    keywords = {
        w for w in title_words
        if len(w) > 1 and w not in STOPWORDS and w not in TOKEN_TO_BRAND
    } | {
        w for w in keyword_words
        if len(w) > 1 and w not in STOPWORDS
    }

    return {
        "id": row["id"],
        "title": row["title"],
        "category": row["category"],
        "brand": brand,
        "keywords": keywords,
    }


# =============================================================================
# 1) CONTENT SCORE  (0-100): do the two products look alike?
# =============================================================================
def content_score(a, b):
    score = 0.0

    if a["category"] == b["category"]:
        score += W_CATEGORY

    if a["brand"] and a["brand"] == b["brand"]:
        score += W_BRAND

    # Keywords: the share of words the two products have in common (0 to 1),
    # multiplied by the points available for keywords.
    all_words = a["keywords"] | b["keywords"]
    if all_words:
        score += W_KEYWORDS * len(a["keywords"] & b["keywords"]) / len(all_words)

    return score


# =============================================================================
# DATA LOADING  (cached, because the database is the slow part)
# =============================================================================
_cache = {"at": 0.0, "data": None}


def _snapshot():
    """Everything the recommender needs, loaded from the database at most once per CACHE_SECONDS.

    Returns a dict with:
        listings     - all active products, ready for scoring
        by_id        - the same products, looked up by id
        interactions - {product id: {visitor id: weight}}  i.e. who looked at what, how strongly
    """
    data = _cache["data"]
    if data is not None and time.monotonic() - _cache["at"] < CACHE_SECONDS:
        return data

    interactions = defaultdict(dict)
    with get_cursor() as cur:  # one connection for all three queries
        # All active products.
        cur.execute(f"SELECT {LISTING_COLUMNS} FROM listings WHERE status='Active' ORDER BY id")
        rows = cur.fetchall()

        # Views / clicks / purchases (each row already has its own weight).
        cur.execute("SELECT visitor_id, listing_id, weight FROM listing_views")
        for r in cur.fetchall():
            interactions[r["listing_id"]][r["visitor_id"]] = float(r["weight"] or VIEW_WEIGHT)

        # Favorites count at least FAVORITE_WEIGHT (never lower an existing, stronger weight).
        cur.execute("SELECT visitor_id, listing_id FROM favorites")
        for r in cur.fetchall():
            visitors = interactions[r["listing_id"]]
            visitors[r["visitor_id"]] = max(visitors.get(r["visitor_id"], 0.0), FAVORITE_WEIGHT)

    listings = []
    for r in rows:
        item = _prepare(r)
        item["row"] = dict(r)  # the full listing exactly as the API returns it
        listings.append(item)

    data = {
        "listings": listings,
        "by_id": {item["id"]: item for item in listings},
        "interactions": interactions,
    }
    _cache["data"], _cache["at"] = data, time.monotonic()
    return data


def clear_cache():
    """Forget the cached data so the next request reloads it (call after any change)."""
    _cache["data"] = None


def snapshot_public():
    """Same as _snapshot(); other modules (admin, routes) use this name."""
    return _snapshot()


# =============================================================================
# CONTENT vs COLLABORATIVE BALANCE  (stored in the database, learns over time)
# =============================================================================
def dynamic_weights():
    """Return (content %, collaborative %). They always add up to 100. Starts at 50 / 50."""
    row = fetch_one("SELECT content_weight, collaborative_weight FROM recommendation_weights WHERE id=1")
    if not row:
        # First run: create the row with the default 50 / 50 split.
        execute(
            "INSERT INTO recommendation_weights (id, content_weight, collaborative_weight) "
            "VALUES (1, 50, 50) ON CONFLICT (id) DO NOTHING"
        )
        return 50, 50
    return int(row["content_weight"]), int(row["collaborative_weight"])


def adjust_dynamic_weights(success_type, favored_side):
    """After a success (favorite, purchase, click), move the balance 5 points toward the
    side ("content" or "collaborative") that found it. Neither side goes above 70 / below 30.
    `success_type` is only for readability; every success moves the balance by the same 5.
    """
    content, collaborative = dynamic_weights()
    if favored_side == "content":
        content = min(70, content + 5)
        collaborative = 100 - content
    else:
        collaborative = min(70, collaborative + 5)
        content = 100 - collaborative

    execute(
        """UPDATE recommendation_weights
           SET content_weight=%s, collaborative_weight=%s, updated_at=now()
           WHERE id=1""",
        (content, collaborative),
    )


# =============================================================================
# 2) COLLABORATIVE SCORE + FINAL HYBRID SCORE
# =============================================================================
def _norm(visitor_weights):
    """Length of a {visitor: weight} vector (needed for cosine similarity)."""
    return math.sqrt(sum(w * w for w in visitor_weights.values()))


def hybrid_scores(source, listings, interactions, weights=None):
    """Score every listing against ONE source listing.

    Returns {candidate id: details} where details holds:
        score          - final 0-100 score
        content        - content score (0-100)
        collaborative  - collaborative score (0-100)
        alpha          - share of the final score that came from collaborative (0-1)
        shared_visitors- how many visitors looked at both products
        mode           - "cold-start" (no shared visitors) or "blended"

    `weights` = (content %, collaborative %). Pass it in when scoring many sources in a
    row so the database is asked only once; otherwise it is loaded here.
    """
    source_visitors = interactions.get(source["id"], {})
    source_norm = _norm(source_visitors)

    # Step 1: for each candidate, count the visitors it shares with the source and compute
    # the cosine similarity of their visitor vectors (1 = same crowd, 0 = nobody in common).
    shared, cosine = {}, {}
    for cand in listings:
        if cand["id"] == source["id"]:
            continue
        cand_visitors = interactions.get(cand["id"], {})
        common = source_visitors.keys() & cand_visitors.keys()
        shared[cand["id"]] = len(common)
        if common:
            dot = sum(source_visitors[v] * cand_visitors[v] for v in common)
            cosine[cand["id"]] = dot / (source_norm * _norm(cand_visitors))

    # Step 2: scale so the best candidate gets 100 and the others are relative to it.
    best_cosine = max(cosine.values(), default=0.0)

    content_pct, collaborative_pct = weights or dynamic_weights()

    # Step 3: combine content and collaborative for every candidate.
    result = {}
    for cand in listings:
        cid = cand["id"]
        if cid == source["id"]:
            continue

        content = content_score(source, cand)
        collab = 100.0 * cosine.get(cid, 0.0) / best_cosine if best_cosine > 0 else 0.0
        n = shared[cid]

        if n == 0:
            # Nobody viewed both (e.g. a brand-new product): use content only,
            # so new products are not punished for having no history.
            mode, alpha, score = "cold-start", 0.0, content
        else:
            # The more shared visitors, the more we trust the behaviour data (up to
            # CF_MIN_SHARED visitors = full trust).
            mode = "blended"
            alpha = (collaborative_pct / 100.0) * min(1.0, n / CF_MIN_SHARED)
            score = (1 - alpha) * content + alpha * collab

        result[cid] = {
            "score": score,
            "content": content,
            "collaborative": collab,
            "alpha": alpha,
            "shared_visitors": n,
            "mode": mode,
        }
    return result


def _build_rows(ranked_ids, details, by_id, show_breakdown=False):
    """Turn ranked ids into API rows: the listing + a "match" percentage (+ optional breakdown)."""
    rows = []
    for listing_id in ranked_ids:
        row = dict(by_id[listing_id]["row"])
        row["match"] = int(round(details[listing_id]["score"]))
        if show_breakdown:
            row["breakdown"] = {
                key: (round(value, 2) if isinstance(value, float) else value)
                for key, value in details[listing_id].items()
            }
        rows.append(row)
    return rows


# =============================================================================
# FEATURE 1: "Similar Products"  (based on the product being viewed)
# =============================================================================
def similar_listings(listing_id, limit=SIMILAR_LIMIT, debug=False):
    """The best matches for one product, or None if that product does not exist."""
    snap = _snapshot()
    source = snap["by_id"].get(listing_id)
    if source is None:
        return None

    scores = hybrid_scores(source, snap["listings"], snap["interactions"])
    # Highest score first; on a tie, the lower id wins so the order is stable.
    ranked = sorted(scores, key=lambda cid: (-scores[cid]["score"], cid))[:limit]
    return _build_rows(ranked, scores, snap["by_id"], show_breakdown=debug)


# =============================================================================
# FEATURE 2: "Recommended For You"  (based on the visitor's own history)
# =============================================================================
# Everything this visitor viewed or saved, newest first. One row per product.
HISTORY_SQL = """
    SELECT listing_id, MAX(ts) AS ts, MAX(w) AS w FROM (
        SELECT listing_id, created_at AS ts, weight AS w          FROM listing_views WHERE visitor_id = %s
        UNION ALL
        SELECT listing_id, created_at AS ts, %s::double precision FROM favorites     WHERE visitor_id = %s
    ) t
    GROUP BY listing_id
    ORDER BY MAX(ts) DESC
"""


def _trending(seen, snap, limit):
    """For brand-new visitors (no history): the products people interact with most,
    topped up with the newest products so the page is never empty."""
    popularity = {
        listing_id: sum(visitors.values())
        for listing_id, visitors in snap["interactions"].items()
        if listing_id not in seen and listing_id in snap["by_id"]
    }
    ranked = sorted(popularity, key=lambda i: (-popularity[i], -i))[:limit]

    if len(ranked) < limit:
        newest = [
            item["id"] for item in sorted(snap["listings"], key=lambda item: -item["id"])
            if item["id"] not in seen and item["id"] not in ranked
        ]
        ranked += newest[: limit - len(ranked)]

    return [dict(snap["by_id"][i]["row"]) for i in ranked]


def recommend_for_visitor(visitor_id, limit=RECOMMEND_LIMIT):
    """Return (recommended products, the products they are based on)."""
    snap = _snapshot()
    listings, by_id, interactions = snap["listings"], snap["by_id"], snap["interactions"]

    # 1. What did this visitor look at / save? (never cached, so it is always fresh)
    activity = fetch_all(HISTORY_SQL, (visitor_id, FAVORITE_WEIGHT, visitor_id))
    seen = {row["listing_id"] for row in activity}  # we never recommend what they already saw
    history = activity if HISTORY_SIZE is None else activity[:HISTORY_SIZE]
    weights = dynamic_weights()  # loaded once for the whole request

    # 2. Score every product against every product in the history.
    total = defaultdict(float)  # candidate -> sum of (history weight x score)
    best = defaultdict(float)   # candidate -> its single highest score
    weight_sum = 0.0
    based_on = []

    for rank, entry in enumerate(history):  # rank 0 = the newest product
        source = by_id.get(entry["listing_id"])
        if source is None:  # the product was deleted or deactivated
            continue

        # This history product's importance: stronger action = more, older = less.
        importance = float(entry["w"] or VIEW_WEIGHT) * RECENCY_DECAY ** rank
        weight_sum += importance
        based_on.append({"id": source["id"], "title": source["title"]})

        for cid, info in hybrid_scores(source, listings, interactions, weights).items():
            if cid in seen:
                continue
            total[cid] += importance * info["score"]
            best[cid] = max(best[cid], info["score"])

    # 3. New visitor (or nothing usable in the history): show trending products instead.
    if not total:
        return _trending(seen, snap, limit), []

    # 4. Final score = half "best single match" + half "weighted average match".
    final = {
        cid: BEST_SHARE * best[cid] + (1 - BEST_SHARE) * total[cid] / weight_sum
        for cid in total
    }
    ranked = sorted(final, key=lambda cid: (-final[cid], cid))[:limit]
    details = {cid: {"score": final[cid]} for cid in ranked}
    return _build_rows(ranked, details, by_id), based_on