CREATE TABLE IF NOT EXISTS users (
    email         TEXT PRIMARY KEY,
    name          TEXT NOT NULL,
    password_hash TEXT NOT NULL,
    phone         TEXT NOT NULL DEFAULT '',
    governorate   TEXT NOT NULL DEFAULT 'Cairo'
);

CREATE TABLE IF NOT EXISTS sessions (
    token      TEXT PRIMARY KEY,
    email      TEXT NOT NULL REFERENCES users(email) ON DELETE CASCADE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS listings (
    id          SERIAL PRIMARY KEY,
    title       TEXT NOT NULL,
    price       DOUBLE PRECISION NOT NULL CHECK (price > 0),
    category    TEXT NOT NULL,
    governorate TEXT NOT NULL,
    condition   TEXT NOT NULL,
    image       TEXT NOT NULL,
    seller      TEXT NOT NULL,
    date        DATE NOT NULL DEFAULT CURRENT_DATE,
    views       INTEGER NOT NULL DEFAULT 0,
    is_seed     BOOLEAN NOT NULL DEFAULT FALSE
);
CREATE INDEX IF NOT EXISTS idx_listings_category    ON listings (category);
CREATE INDEX IF NOT EXISTS idx_listings_governorate ON listings (governorate);

CREATE TABLE IF NOT EXISTS stations (
    id          TEXT PRIMARY KEY,
    name        TEXT NOT NULL,
    governorate TEXT NOT NULL,
    address     TEXT NOT NULL,
    status      TEXT NOT NULL,
    sort_order  INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS parcels (
    barcode            TEXT PRIMARY KEY,
    item               TEXT NOT NULL,
    status             TEXT NOT NULL,
    origin             TEXT NOT NULL,
    destination        TEXT NOT NULL,
    estimated_delivery TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS parcel_history (
    barcode    TEXT NOT NULL REFERENCES parcels(barcode) ON DELETE CASCADE,
    position   INTEGER NOT NULL,
    step       TEXT NOT NULL,
    event_time TEXT NOT NULL,
    PRIMARY KEY (barcode, position)
);

CREATE TABLE IF NOT EXISTS listing_views (
    visitor_id TEXT    NOT NULL,
    listing_id INTEGER NOT NULL REFERENCES listings(id) ON DELETE CASCADE,
    PRIMARY KEY (visitor_id, listing_id)
);

-- Recommendation system -------------------------------------------------
-- When a visitor last looked at a listing (recent activity counts more).
ALTER TABLE listing_views ADD COLUMN IF NOT EXISTS created_at TIMESTAMPTZ NOT NULL DEFAULT now();
-- How strong the interaction was: view 1, buy_intent 2, purchase 4 (the strongest one is kept).
ALTER TABLE listing_views ADD COLUMN IF NOT EXISTS weight DOUBLE PRECISION NOT NULL DEFAULT 1;
CREATE INDEX IF NOT EXISTS idx_listing_views_listing ON listing_views (listing_id);

-- Listings a visitor saved with the heart button (a stronger signal than a view).
CREATE TABLE IF NOT EXISTS favorites (
    visitor_id TEXT    NOT NULL,
    listing_id INTEGER NOT NULL REFERENCES listings(id) ON DELETE CASCADE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (visitor_id, listing_id)
);
CREATE INDEX IF NOT EXISTS idx_favorites_visitor ON favorites (visitor_id);
