"""Shared SQL fragments."""
LISTING_COLUMNS = (
    "listings.id, listings.title, listings.price, listings.category, "
    "listings.governorate, listings.condition, listings.subcategory, listings.attributes, "
    "listings.keywords, listings.image, listings.seller, "
    "to_char(listings.date, 'YYYY-MM-DD') AS date, listings.views"
)
