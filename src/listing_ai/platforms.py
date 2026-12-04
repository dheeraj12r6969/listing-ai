"""
Marketplace rules.

Each marketplace wants listings in a slightly different shape. Keeping the
rules here (as data, not buried in a prompt) gives us two benefits:
  1. The same numbers go into the system prompt AND into the validator,
     so the model is told the exact limits we later check.
  2. Adding a new marketplace means adding one entry below, nothing else.

These limits are sensible defaults, not official policy. Marketplaces change
their guidelines, so check the current seller rules and adjust if needed.
"""

from dataclasses import dataclass


@dataclass(frozen=True)  # frozen = read-only, so rules can't be changed by accident
class Platform:
    name: str                # Display name, used in the prompt and output
    title_max: int           # Maximum characters in the title
    bullet_count: int        # Exact number of bullet points
    bullet_max: int          # Maximum characters per bullet
    description_words: int   # Target length of the description (words)
    keyword_count: int       # Number of search keywords
    style: str               # Platform-specific writing advice for the model


PLATFORMS: dict[str, Platform] = {
    "amazon": Platform(
        name="Amazon.in",
        title_max=200,
        bullet_count=5,
        bullet_max=250,
        description_words=120,
        keyword_count=10,
        style=(
            "Title pattern: Brand + Product type + Key feature + Material/Size + Colour. "
            "Bullets start with a short benefit in CAPS, then the detail. "
            "Formal, factual tone."
        ),
    ),
    "flipkart": Platform(
        name="Flipkart",
        title_max=150,
        bullet_count=5,
        bullet_max=200,
        description_words=100,
        keyword_count=10,
        style=(
            "Title pattern: Brand + Model/Product name + Key attribute. "
            "Bullets are short 'key features' a buyer scans quickly. "
            "Simple, clear language."
        ),
    ),
    "meesho": Platform(
        name="Meesho",
        title_max=100,
        bullet_count=5,
        bullet_max=150,
        description_words=80,
        keyword_count=8,
        style=(
            "Buyers are price-conscious and often first-time online shoppers. "
            "Use very simple English, focus on value, durability and everyday use. "
            "Avoid jargon."
        ),
    ),
}
