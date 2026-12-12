import re


_SUMMARY_FIELDS = {
    "calories": (r"\bcalories?\b", "Calories"),
    "protein_g": (r"\bprotein\b", "Protein"),
    "carbs_g": (r"\b(?:carbohydrates?|carbs?)\b", "Carbs"),
    "fat_g": (r"\bfat\b", "Fat"),
}
_NUMBER_AFTER_LABEL = (
    r"(?:^|[\n|;,])\s*(?:total\s+)?{}\b"
    r"[^\d\n]*([0-9][0-9,]*(?:\.[0-9]+)?)"
)


def parse_mfp_summary(text: str) -> dict[str, float]:
    """Extract daily calories and macro totals from a labeled MFP summary."""
    if not text.strip():
        raise ValueError("Paste a MyFitnessPal daily summary first.")

    totals = {}
    missing = []
    for field, (label_pattern, label) in _SUMMARY_FIELDS.items():
        match = re.search(
            _NUMBER_AFTER_LABEL.format(label_pattern),
            text,
            flags=re.IGNORECASE | re.MULTILINE,
        )
        if match is None:
            missing.append(label)
            continue
        totals[field] = float(match.group(1).replace(",", ""))

    if missing:
        raise ValueError(
            "Could not find totals for: " + ", ".join(missing) + "."
        )
    return totals
