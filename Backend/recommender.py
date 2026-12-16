import math
import re
import time
from collections import defaultdict

from database import execute, fetch_all, fetch_one, get_cursor
from queries import LISTING_COLUMNS

# ============================================================================
# SETTINGS
# ============================================================================
W_CATEGORY = 50
W_BRAND = 30
W_KEYWORDS = 20

VIEW_WEIGHT = 1.0
FAVORITE_WEIGHT = 2.0
PURCHASE_WEIGHT = 3.0

CF_MIN_SHARED = 2
SIMILAR_LIMIT = None
RECOMMEND_LIMIT = None
HISTORY_SIZE = None
BEST_SHARE = 0.5
CACHE_SECONDS = 20

WEIGHT_CAP = 100
WEIGHT_STEPS = {"view": 1, "favorite": 2, "purchase": 5}

RECENCY_DECAY = 1.0  # No time decay (pure interaction weighting)

def snapshot_public():
    return _snapshot()
# ============================================================================
# FEATURE EXTRACTION & CONTENT SCORE
# ============================================================================
_TOKEN_RE = re.compile(r"\w+", re.UNICODE)

STOPWORDS = {
    "with", "and", "the", "for", "set", "used", "new", "size", "of", "in",
    "pieces", "piece", "condition", "model", "color", "colour", "pcs",
}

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


def _prepare(row):
    """Extract category, brand, and keywords for content matching."""
    tokens = _TOKEN_RE.findall(str(row["title"]).lower())
    kw_tokens = _TOKEN_RE.findall(str(row.get("keywords") or "").lower())
    attrs = dict(row.get("attributes") or {})
    brand = attrs.get("Brand") or attrs.get("brand")

    return {
        "id": row["id"],
        "title": row["title"],
        "category": row["category"],
        "brand": str(brand).strip().lower() if brand else next((TOKEN_TO_BRAND[t] for t in tokens if t in TOKEN_TO_BRAND), None),
        "keywords": {
            t for t in tokens if len(t) > 1 and t not in STOPWORDS and t not in TOKEN_TO_BRAND
        } | {t for t in kw_tokens if len(t) > 1 and t not in STOPWORDS},
        "row": dict(row),
    }


def content_score(source, candidate):
    """Score attribute similarity (0–100): Category (50) + Brand (30) + Keywords (20)."""
    score = 0.0
    if source["category"] == candidate["category"]:
        score += W_CATEGORY
    if source["brand"] and source["brand"] == candidate["brand"]:
        score += W_BRAND
    union = source["keywords"] | candidate["keywords"]
    if union:
        score += W_KEYWORDS * len(source["keywords"] & candidate["keywords"]) / len(union)
    return score


# ============================================================================
# DATA SNAPSHOT & DYNAMIC WEIGHTS
# ============================================================================
_cache = {"at": 0.0, "data": None}


def _snapshot():
    """Load active listings and global interaction matrix (cached for CACHE_SECONDS)."""
    if _cache["data"] is not None and time.monotonic() - _cache["at"] < CACHE_SECONDS:
        return _cache["data"]

    interactions = defaultdict(dict)
    with get_cursor() as cur:
        cur.execute(f"SELECT {LISTING_COLUMNS} FROM listings WHERE status='Active' ORDER BY id")
        rows = cur.fetchall()

        cur.execute("SELECT visitor_id, listing_id, weight FROM listing_views")
        for r in cur.fetchall():
            interactions[r["listing_id"]][r["visitor_id"]] = float(r["weight"] or VIEW_WEIGHT)

        cur.execute("SELECT visitor_id, listing_id FROM favorites")
        for r in cur.fetchall():
            row = interactions[r["listing_id"]]
            row[r["visitor_id"]] = max(row.get(r["visitor_id"], 0.0), FAVORITE_WEIGHT)

    listings = [_prepare(r) for r in rows]
    _cache["data"] = {
        "listings": listings,
        "by_id": {l["id"]: l for l in listings},
        "interactions": interactions,
    }
    _cache["at"] = time.monotonic()
    return _cache["data"]


def clear_cache():
    _cache["data"] = None


def dynamic_weights():
    """Get global (content_weight, collaborative_weight) from DB."""
    row = fetch_one("SELECT content_weight, collaborative_weight FROM recommendation_weights WHERE id=1")
    if not row:
        execute("INSERT INTO recommendation_weights (id, content_weight, collaborative_weight) VALUES (1, 50, 50) ON CONFLICT (id) DO NOTHING")
        return 50, 50
    return int(row["content_weight"]), int(row["collaborative_weight"])


def adjust_dynamic_weights(success_type, favored_side):
    """Shift weights by intent step (View=1, Fav=2, Purchase=5) up to WEIGHT_CAP."""
    content, _ = dynamic_weights()
    step = WEIGHT_STEPS.get(str(success_type).lower(), 1)
    content = min(WEIGHT_CAP, content + step) if favored_side == "content" else max(100 - WEIGHT_CAP, content - step)
    execute(
        "UPDATE recommendation_weights SET content_weight=%s, collaborative_weight=%s, updated_at=now() WHERE id=1",
        (content, 100 - content),
    )


# ============================================================================
# HYBRID SCORING & PUBLIC ENDPOINTS
# ============================================================================
def hybrid_scores(source, listings, interactions):
    """Score all candidates against `source` using Content + Collaborative blending."""
    src_vec = interactions.get(source["id"], {})
    src_norm = math.sqrt(sum(w * w for w in src_vec.values()))

    cosine, shared = {}, {}
    for cand in listings:
        cid = cand["id"]
        if cid == source["id"]:
            continue
        other_vec = interactions.get(cid, {})
        common = src_vec.keys() & other_vec.keys()
        shared[cid] = len(common)
        if common and src_norm > 0:
            other_norm = math.sqrt(sum(w * w for w in other_vec.values()))
            cosine[cid] = sum(src_vec[v] * other_vec[v] for v in common) / (src_norm * other_norm)

    peak = max(cosine.values(), default=0.0)
    _, collab_weight = dynamic_weights()

    results = {}
    for cand in listings:
        cid = cand["id"]
        if cid == source["id"]:
            continue
        c_score = content_score(source, cand)
        n = shared[cid]
        cf_score = (100.0 * cosine.get(cid, 0.0) / peak) if peak > 0 else 0.0

        if n == 0:
            alpha = 0.5
            score = 0.5 * c_score + 0.5 * cf_score
        else:
            alpha = (collab_weight / 100.0) * min(1.0, n / CF_MIN_SHARED)
            score = (1.0 - alpha) * c_score + alpha * cf_score

        results[cid] = {
            "score": score,
            "content": c_score,
            "collaborative": cf_score,
            "alpha": alpha,
            "shared_visitors": n,
            "mode": "cold-start" if n == 0 else "blended",
        }
    return results


def _attach(ranked_ids, details, by_id, debug=False):
    out = []
    for lid in ranked_ids:
        item = dict(by_id[lid]["row"])
        item["match"] = int(round(details[lid]["score"]))
        if debug:
            item["breakdown"] = {k: (round(v, 2) if isinstance(v, float) else v) for k, v in details[lid].items()}
        out.append(item)
    return out


def similar_listings(listing_id, limit=SIMILAR_LIMIT, debug=False):
    """Return ranked similar listings for a product page."""
    snap = _snapshot()
    source = snap["by_id"].get(listing_id)
    if not source:
        return None
    scores = hybrid_scores(source, snap["listings"], snap["interactions"])
    ranked = sorted(scores, key=lambda c: (-scores[c]["score"], c))[:limit]
    return _attach(ranked, scores, snap["by_id"], debug=debug)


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
    """Fallback for new visitors: most interacted listings + newest listings."""
    popularity = {
        lid: sum(w.values()) for lid, w in snap["interactions"].items()
        if lid not in seen and lid in snap["by_id"]
    }
    ranked = sorted(popularity, key=lambda i: (-popularity[i], -i))[:limit]
    if limit is None or len(ranked) < limit:
        newest = [l["id"] for l in sorted(snap["listings"], key=lambda l: -l["id"]) if l["id"] not in seen and l["id"] not in ranked]
        ranked += newest[: None if limit is None else limit - len(ranked)]
    return [dict(snap["by_id"][i]["row"]) for i in ranked]


def recommend_for_visitor(visitor_id, limit=RECOMMEND_LIMIT):
    """Return (recommended_listings, based_on) weighted by user-item interactions."""
    snap = _snapshot()
    activity = fetch_all(HISTORY_SQL, (visitor_id, FAVORITE_WEIGHT, visitor_id))
    seen = {r["listing_id"] for r in activity}
    history = activity[:HISTORY_SIZE]

    total, best, denom, based_on = defaultdict(float), defaultdict(float), 0.0, []
    for h in history:
        source = snap["by_id"].get(h["listing_id"])
        if not source:
            continue
        weight = float(h["w"] or VIEW_WEIGHT)
        denom += weight
        based_on.append({"id": source["id"], "title": source["title"]})

        for cid, info in hybrid_scores(source, snap["listings"], snap["interactions"]).items():
            if cid in seen:
                continue
            total[cid] += weight * info["score"]
            best[cid] = max(best[cid], info["score"])

    if not total:
        return _trending(seen, snap, limit), []

    final = {cid: BEST_SHARE * best[cid] + (1 - BEST_SHARE) * total[cid] / denom for cid in total}
    ranked = sorted(final, key=lambda c: (-final[c], c))[:limit]
    return _attach(ranked, {cid: {"score": final[cid]} for cid in ranked}, snap["by_id"]), based_on
