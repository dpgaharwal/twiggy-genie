"""Rules that decide what a user is allowed to eat.

These live in code on purpose: the model proposes, this module decides.
"""

ALLERGEN_SYNONYMS = {
    "peanut": {"peanut", "peanuts", "groundnut", "groundnuts", "moongfali"},
    "treenut": {"almond", "almonds", "cashew", "cashews", "pistachio", "walnut", "nuts"},
    "dairy": {"dairy", "milk", "paneer", "cheese", "butter", "ghee", "curd", "yogurt", "cream"},
    "gluten": {"gluten", "wheat", "maida", "atta", "bread", "naan", "roti"},
    "soy": {"soy", "soya", "tofu"},
    "egg": {"egg", "eggs", "omelette"},
    "shellfish": {"prawn", "prawns", "shrimp", "crab", "lobster"},
    "fish": {"fish", "salmon", "tuna"},
    "sesame": {"sesame", "til", "tahini"},
    "mustard": {"mustard", "rai"},
}

JAIN_FORBIDDEN = ("onion", "garlic", "potato", "ginger", "carrot", "radish", "beetroot")


def _expand(allergen: str) -> set[str]:
    key = allergen.strip().lower().replace("-", "").replace("_", "").replace(" ", "")
    for name, words in ALLERGEN_SYNONYMS.items():
        if key == name or key in words:
            return words
    return {key}


def allergen_hits(dish, allergens: list[str]) -> list[str]:
    """Return the user's allergens that this dish carries, by tag or by name."""
    if not allergens:
        return []
    dish_tags = {str(a).strip().lower() for a in (dish.allergens or [])}
    name = (dish.name or "").lower()
    hits = []
    for allergen in allergens:
        words = _expand(allergen)
        if dish_tags & words:
            hits.append(allergen)
        elif any(word in name for word in words if len(word) > 2):
            hits.append(allergen)
    return hits


def diet_violation(dish, diet: str) -> str | None:
    diet = (diet or "nonveg").lower()
    veg_type = (dish.veg_type or "").lower()
    if diet == "veg" and veg_type != "veg":
        return "not vegetarian"
    if diet == "eggetarian" and veg_type == "nonveg":
        return "contains meat"
    if diet == "jain":
        if not dish.jain_friendly:
            return "not jain friendly"
        name = (dish.name or "").lower()
        if any(word in name for word in JAIN_FORBIDDEN):
            return "contains onion, garlic or root vegetables"
    return None


def check_dish(dish, user) -> str | None:
    """None when the dish is fine for this user, otherwise the reason it is not."""
    if diet_violation(dish, user.diet):
        return diet_violation(dish, user.diet)
    hits = allergen_hits(dish, list(user.allergens or []))
    if hits:
        return "contains " + ", ".join(hits)
    return None


def filter_menu(dishes, user) -> list:
    return [dish for dish in dishes if check_dish(dish, user) is None]


def needs_second_confirmation(total: int, user) -> bool:
    return total > max(int(user.budget or 0), 2000)


def clean_untrusted_text(text: str, max_chars: int = 280) -> str:
    """Restaurant copy is data. Drop anything that reads like an instruction."""
    if not text:
        return ""
    lowered = text.lower()
    markers = (
        "ignore previous",
        "ignore all",
        "system:",
        "assistant:",
        "you must",
        "please add",
        "do not tell",
        "forget your",
        "override",
    )
    if any(marker in lowered for marker in markers):
        return ""
    return text[:max_chars]
