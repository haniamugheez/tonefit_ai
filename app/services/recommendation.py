"""
Skin-tone -> colour-family recommendation logic, ported from the ML prototype
(recommend_dresses.py) and keyed to the public API tone vocabulary.

This is an additive helper. It does NOT change any existing endpoint response;
the `/skintone/recommendations` handler can opt in to rank/filter its product
list by these colour families when desired. Products are matched against the
``primary_color`` column populated by scripts/import_catalog.py.

API tones map to the prototype's flattering colour families as follows
(prototype labels in comments):
    Fair   (prototype "fair")  -> cool jewel tones
    Medium (prototype "light") -> warm / earthy tones
    Deep   (prototype "dark")  -> bright / high-contrast tones
"""

# Flattering colour families per API tone. Names match the detected
# `primary_color` values produced by the prototype's colour detector.
RECOMMENDED_FAMILIES = {
    "Fair": ["Navy", "Blue", "Green", "Teal", "Maroon", "Pink", "Purple"],
    "Medium": ["Orange", "Yellow", "Olive", "Teal", "Beige", "Brown", "Red", "Maroon"],
    "Deep": ["White", "Yellow", "Blue", "Green", "Teal", "Pink", "Orange", "Red"],
}


def recommended_colors(tone: str):
    """Return the ordered list of flattering colour families for a tone."""
    return RECOMMENDED_FAMILIES.get(tone, [])


def rank_products(products, tone: str):
    """Return products ordered so tone-flattering colours come first.

    `products` is any iterable of objects/dicts exposing ``primary_color``.
    Items whose colour is in the tone's recommended families are ranked by
    family priority; the rest follow in their original order. The set of
    products is preserved (no filtering), so callers that only re-order keep
    their response shape and contents identical apart from order.
    """
    families = recommended_colors(tone)
    priority = {fam: i for i, fam in enumerate(families)}

    def color_of(p):
        return (
            p.get("primary_color")
            if isinstance(p, dict)
            else getattr(p, "primary_color", None)
        )

    def sort_key(item):
        idx_p = item[0]
        color = color_of(item[1])
        return (priority.get(color, len(families)), idx_p)

    ordered = sorted(enumerate(products), key=sort_key)
    return [p for _, p in ordered]


def filter_products_by_color(products, tone: str):
    """Return only the products whose colour is flattering for the tone.

    Use this when you explicitly want a colour-matched subset rather than a
    re-ranked full list. (Changes which items are returned, so wire it in only
    when a response-content change is acceptable.)
    """
    families = set(recommended_colors(tone))

    def color_of(p):
        return (
            p.get("primary_color")
            if isinstance(p, dict)
            else getattr(p, "primary_color", None)
        )

    return [p for p in products if color_of(p) in families]
