# articles/templatetags/cats.py
# This page changes the color on Finance and Business section the category tags on the card. 

from django import template

register = template.Library()

def _iter_categories(categories):
    """
    Yield category-like objects safely whether 'categories' is:
    - a RelatedManager (.all()), a QuerySet, a list/tuple, a single object, or None.
    """
    if categories is None:
        return
    # RelatedManager or QuerySet
    if hasattr(categories, "all") and callable(getattr(categories, "all")):
        categories = categories.all()
    try:
        for c in categories:
            yield c
    except TypeError:
        # Single object passed
        yield categories

def _present_map(categories):
    """
    Build a lookup: lower(slug or name) -> display name (Category.name).
    """
    present = {}
    for c in _iter_categories(categories):
        display = getattr(c, "name", "") or ""
        slug = getattr(c, "slug", "") or ""
        if slug:
            present[str(slug).strip().lower()] = display
        if display:
            present[str(display).strip().lower()] = display
    return present

def _names_set(categories):
    """Lowercased set of present slugs/names."""
    return set(_present_map(categories).keys())

@register.filter
def has_cat(categories, value: str) -> bool:
    """
    True if 'value' (by slug or name, case-insensitive) is present in categories.
    Works with RelatedManager/QuerySet/list/single object.
    """
    v = (value or "").strip().lower()
    if not v:
        return False
    return v in _names_set(categories)

@register.simple_tag
def first_matching_cat(categories, *candidates) -> str:
    """
    Return the display name of the first candidate present (order matters).
    Matches by slug or name (case-insensitive).
    """
    present = _present_map(categories)
    wanted = [str(c).strip().lower() for c in candidates if str(c).strip()]
    for w in wanted:
        if w in present:
            return present[w]
    return ""

@register.simple_tag
def cat_chip_class(categories, default='text-muted'):
    """
    Finance -> text-primary
    Business -> text-success
    Else -> default
    """
    names = _names_set(categories)
    if "finance" in names:
        return "text-primary"
    if "business" in names:
        return "text-success"
    return default
