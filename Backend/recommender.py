"""Hybrid recommender for Sahl: content-based + collaborative filtering.

How a candidate listing is scored against a source listing
----------------------------------------------------------
    Hybrid = (1 - a) * Content + a * Collaborative          (all scores 0-100)
    a      = CF_MAX_SHARE * min(1, shared_visitors / CF_MIN_SHARED)

* Content        - how alike the two listings are (category, brand, and keywords).
                   Category 50, brand 30, keyword similarity 20.
* Collaborative  - cosine similarity of "who looked at / saved what"
                   (a view counts 1, a favorite counts 3), scaled so the best
                   candidate for this source gets 100.
* a              - how much we trust the behaviour data. With no shared visitors
                   a = 0 (Cold-Start Mode: Content only, so new listings are not
                   penalised); with CF_MIN_SHARED or more shared visitors a = 0.4
                   (Normal Mode: 60% Content / 40% Collaborative). In between the
                   mix moves smoothly, so there is no sudden jump in a score.

Public functions: similar_listings(...) and recommend_for_visitor(...).
Every number you may want to tune is a constant in the "SETTINGS" block.
"""
import math
import re
import time
from collections import defaultdict

from database import execute, fetch_all, fetch_one, get_cursor
from queries import LISTING_COLUMNS

# ----------------------------------------------------------------------------
# SETTINGS (tune these while testing)
# ----------------------------------------------------------------------------
# Content weights - exactly 100.
W_CATEGORY = 50
W_BRAND = 30
W_KEYWORDS = 20

VIEW_WEIGHT = 1.0
FAVORITE_WEIGHT = 2.0
PURCHASE_WEIGHT = 3.0

CF_MIN_SHARED = 2
                        # (raise it, e.g. to 5-10, once the site has real traffic)

SIMILAR_LIMIT = 4       # "Similar Products"
RECOMMEND_LIMIT = 8     # "Recommended For You"
HISTORY_SIZE = None        # how many recent listings define a visitor's taste
RECENCY_DECAY = 0.85    # each older listing in the history counts a bit less
BEST_SHARE = 0.5        # recommendations: 50% closest interest + 50% average

CACHE_SECONDS = 20      # listings + everybody's activity are reused for this long
                        # (a visitor's OWN history is never cached, so it is always fresh)

# ----------------------------------------------------------------------------
# Text helpers
# ----------------------------------------------------------------------------
_TOKEN_RE = re.compile(r"\w+", re.UNICODE)

STOPWORDS = {
    "with", "and", "the", "for", "set", "used", "new", "size", "of", "in",
    "pieces", "piece", "condition", "model", "color", "colour", "pcs",
}

# brand -> words in a title that identify it (extend this list freely)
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
TOKEN_TO_BRAND = {t: b for b, words in BRAND_ALIASES.items() for t in words}

# Product type: tells a PlayStation from a TV even though both are "Electronics".
# Listed in priority order: "Galaxy Watch" must be a watch, not a phone.
PRODUCT_TYPES = [
    ("watch", {"watch", "smartwatch"}),
    ("console", {"playstation", "ps4", "ps5", "xbox", "nintendo", "switch", "dualsense", "controller", "controllers"}),
    ("laptop", {"laptop", "macbook", "thinkpad", "ideapad", "pavilion", "xps", "notebook"}),
    ("tv", {"tv", "television"}),
    ("audio", {"headphones", "speaker", "airpods", "earbuds", "headset"}),
    ("camera", {"camera", "dslr"}),
    ("phone", {"iphone", "galaxy", "redmi", "poco", "oppo", "huawei", "realme", "smartphone"}),
    ("shoes", {"sneakers", "shoes", "ultraboost", "jordan", "boots"}),
    ("jacket", {"jacket", "coat", "hoodie"}),
    ("bag", {"handbag", "bag", "backpack"}),
    ("sofa", {"sofa", "couch"}),
    ("bed", {"bed", "mattress", "crib"}),
    ("storage", {"wardrobe", "dresser", "bookshelf", "shelf", "cabinet"}),
    ("table", {"table", "desk"}),
    ("cooling", {"conditioner", "refrigerator", "fridge", "fan"}),
    ("washer", {"washing", "washer"}),
    ("stroller", {"stroller", "pram"}),
    ("seat", {"chair", "chairs", "seat"}),
]


def condition_bucket(condition):
    c = str(condition or "").lower()
    if "new" in c:
        return "like new"
    if "good" in c:
        return "good"
    return "fair"


def _prepare(row):
    """Pre-compute the features used by the content score."""
    tokens = _TOKEN_RE.findall(str(row["title"]).lower())
    keyword_tokens = _TOKEN_RE.findall(str(row.get("keywords") or "").lower())
    attrs = dict(row.get("attributes") or {})
    brand = attrs.get("Brand") or attrs.get("brand")
    return {
        "id": row["id"],
        "title": row["title"],
        "category": row["category"],
        "subcategory": row.get("subcategory") or "",
        "attributes": attrs,
        "gov": row["governorate"],
        "cond": condition_bucket(row["condition"]),
        "price": float(row["price"]),
        "brand": str(brand).strip().lower() if brand else next((TOKEN_TO_BRAND[t] for t in tokens if t in TOKEN_TO_BRAND), None),
        "keywords": {
            t for t in tokens
            if len(t) > 1 and t not in STOPWORDS and t not in TOKEN_TO_BRAND
        } | {t for t in keyword_tokens if len(t) > 1 and t not in STOPWORDS},
    }


# ----------------------------------------------------------------------------
# Content-based score (0-100)
# ----------------------------------------------------------------------------
def content_score(a, b):
    score = 0.0
    if a["category"] == b["category"]:
        score += W_CATEGORY
    if a["brand"] and a["brand"] == b["brand"]:
        score += W_BRAND
    union = a["keywords"] | b["keywords"]
    if union:
        score += W_KEYWORDS * len(a["keywords"] & b["keywords"]) / len(union)
    return score


# ----------------------------------------------------------------------------
# Data loading (cached: this data changes slowly, and the database is the slow part)
# ----------------------------------------------------------------------------
_cache = {"at": 0.0, "data": None}


def _snapshot():
    """All listings + everybody's interactions. Hits the database at most once per CACHE_SECONDS."""
    data = _cache["data"]
    if data is not None and time.monotonic() - _cache["at"] < CACHE_SECONDS:
        return data

    weights = defaultdict(dict)  # listing id -> {visitor id: weight}
    with get_cursor() as cur:  # one connection for all three queries
        cur.execute(f"SELECT {LISTING_COLUMNS} FROM listings WHERE status='Active' ORDER BY id")
        rows = cur.fetchall()
        cur.execute("SELECT visitor_id, listing_id, weight FROM listing_views")
        for r in cur.fetchall():  # view 1, favorite 2, purchase 3
            weights[r["listing_id"]][r["visitor_id"]] = float(r["weight"] or VIEW_WEIGHT)
        cur.execute("SELECT visitor_id, listing_id FROM favorites")
        for r in cur.fetchall():  # a favorite adds to the view weight
            row = weights[r["listing_id"]]
            row[r["visitor_id"]] = max(row.get(r["visitor_id"], 0.0), FAVORITE_WEIGHT)

    listings = []
    for r in rows:
        item = _prepare(r)
        item["row"] = dict(r)  # the full listing, exactly as the API returns it
        listings.append(item)
    data = {
        "listings": listings,
        "by_id": {l["id"]: l for l in listings},
        "interactions": weights,
    }
    _cache["data"], _cache["at"] = data, time.monotonic()
    return data


def clear_cache():
    _cache["data"] = None


def snapshot_public():
    return _snapshot()


def dynamic_weights():
    row = fetch_one(
        "SELECT content_weight, collaborative_weight FROM recommendation_weights WHERE id=1"
    )
    if not row:
        execute(
            "INSERT INTO recommendation_weights (id,content_weight,collaborative_weight) "
            "VALUES (1,50,50) ON CONFLICT (id) DO NOTHING"
        )
        return 50, 50
    return int(row["content_weight"]), int(row["collaborative_weight"])


def adjust_dynamic_weights(success_type, favored_side):
    """Move 5 percentage points toward the scoring side that produced success."""
    content, collaborative = dynamic_weights()
    # The limits are adjusted in 5 percentage-point increments.
    steps = 1
    if favored_side == "content":
        content = min(100, content + 5 * steps)
        collaborative = 100 - content
    else:
        collaborative = min(100, collaborative + 5 * steps)
        content = 100 - collaborative
    execute(
        """UPDATE recommendation_weights
           SET content_weight=%s, collaborative_weight=%s, updated_at=now()
           WHERE id=1""",
        (content, collaborative),
    )


# ----------------------------------------------------------------------------
# Hybrid score of every listing against one source listing
# ----------------------------------------------------------------------------
def hybrid_scores(source, listings, interactions):
    """Return {candidate id: breakdown dict} for every listing except `source`."""
    src = interactions.get(source["id"], {})
    src_norm = math.sqrt(sum(w * w for w in src.values()))

    cosine, shared = {}, {}
    for cand in listings:
        if cand["id"] == source["id"]:
            continue
        other = interactions.get(cand["id"], {})
        common = src.keys() & other.keys()
        shared[cand["id"]] = len(common)
        if common:
            other_norm = math.sqrt(sum(w * w for w in other.values()))
            dot = sum(src[v] * other[v] for v in common)
            cosine[cand["id"]] = dot / (src_norm * other_norm)

    peak = max(cosine.values(), default=0.0)

    result = {}
    content_weight, collaborative_weight = dynamic_weights()
    for cand in listings:
        cid = cand["id"]
        if cid == source["id"]:
            continue
        content = content_score(source, cand)
        n = shared[cid]
        collab = 100.0 * cosine.get(cid, 0.0) / peak if peak > 0 else 0.0
        if n == 0:
            mode = "cold-start"
            score = content
        else:
            mode = "blended"
            available = min(1.0, n / CF_MIN_SHARED)
            effective_collaborative = (collaborative_weight / 100.0) * available
            effective_content = 1.0 - effective_collaborative
            score = effective_content * content + effective_collaborative * collab
        result[cid] = {
            "score": score,
            "content": content,
            "collaborative": collab,
            "alpha": 0.0 if n == 0 else effective_collaborative,
            "shared_visitors": n,
            "mode": mode,
        }
    return result


def _attach(ranked_ids, details, by_id, extra=None):
    """Build the API rows (in ranked order) and add the match percentage."""
    out = []
    for lid in ranked_ids:
        item = dict(by_id[lid]["row"])
        item["match"] = int(round(details[lid]["score"]))
        if extra:
            item["breakdown"] = {
                k: (round(v, 2) if isinstance(v, float) else v)
                for k, v in details[lid].items()
            }
        out.append(item)
    return out


# ----------------------------------------------------------------------------
# "Similar Products": ranked against the listing being viewed
# ----------------------------------------------------------------------------
def similar_listings(listing_id, limit=SIMILAR_LIMIT, debug=False):
    """Top matches for one listing, or None if the listing does not exist."""
    snap = _snapshot()
    source = snap["by_id"].get(listing_id)
    if source is None:
        return None
    scores = hybrid_scores(source, snap["listings"], snap["interactions"])
    ranked = sorted(scores, key=lambda c: (-scores[c]["score"], c))[:limit]
    return _attach(ranked, scores, snap["by_id"], extra=debug)


# ----------------------------------------------------------------------------
# "Recommended For You": based on what this visitor viewed / saved recently
# ----------------------------------------------------------------------------
# Everything this visitor viewed or saved, newest first (one query).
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
    """Fallback for brand-new visitors: the most viewed / saved listings."""
    popularity = {
        lid: sum(w.values()) for lid, w in snap["interactions"].items()
        if lid not in seen and lid in snap["by_id"]
    }
    ranked = sorted(popularity, key=lambda i: (-popularity[i], -i))[:limit]
    # Not enough activity on the site yet: fill the rest with the newest listings,
    # so the home page is never empty.
    if len(ranked) < limit:
        newest = [l["id"] for l in sorted(snap["listings"], key=lambda l: -l["id"])
                  if l["id"] not in seen and l["id"] not in ranked]
        ranked += newest[: limit - len(ranked)]
    return [dict(snap["by_id"][i]["row"]) for i in ranked]


def recommend_for_visitor(visitor_id, limit=RECOMMEND_LIMIT):
    """Return (listings, based_on) where based_on are the listings that drove the result."""
    snap = _snapshot()
    activity = fetch_all(HISTORY_SQL, (visitor_id, FAVORITE_WEIGHT, visitor_id))
    seen = {r["listing_id"] for r in activity}
    history = activity[:HISTORY_SIZE]
    listings, by_id, interactions = snap["listings"], snap["by_id"], snap["interactions"]

    total, best, denom, based_on = defaultdict(float), defaultdict(float), 0.0, []
    for rank, h in enumerate(history):
        source = by_id.get(h["listing_id"])
        if source is None:
            continue
        weight = float(h["w"] or VIEW_WEIGHT) * RECENCY_DECAY ** rank
        denom += weight
        based_on.append({"id": source["id"], "title": source["title"]})
        for cid, info in hybrid_scores(source, listings, interactions).items():
            if cid in seen:
                continue
            total[cid] += weight * info["score"]
            best[cid] = max(best[cid], info["score"])

    if not total:
        return _trending(seen, snap, limit), []

    final = {
        cid: BEST_SHARE * best[cid] + (1 - BEST_SHARE) * total[cid] / denom
        for cid in total
    }
    ranked = sorted(final, key=lambda c: (-final[c], c))[:limit]
    details = {cid: {"score": final[cid]} for cid in ranked}
    return _attach(ranked, details, by_id), based_on
