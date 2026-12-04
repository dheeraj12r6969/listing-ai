"""
Quality checks for a generated listing.

LLMs are good writers but don't reliably count characters, and they sometimes
"improve" a product by inventing details (a 5-year warranty nobody mentioned).
For a seller, an invented claim can mean returns or a policy violation, so we
check the output with plain Python before showing it.

Every check returns a human-readable problem string. An empty list = all good.
Those same strings are sent back to the model so it can fix its own mistakes.
"""

import re

from listing_ai.platforms import Platform

# Matches numbers like 49, 27.5, 8498. Used for the "invented numbers" check.
NUMBER = re.compile(r"\d+(?:\.\d+)?")


def _numbers_in(text: str) -> set[str]:
    """Return every number in the text. '8,498' is treated as '8498'."""
    text = re.sub(r"(?<=\d),(?=\d)", "", text)  # remove thousands separators
    return set(NUMBER.findall(text))


def find_invented_numbers(details: str, listing: dict) -> list[str]:
    """
    Numbers in the listing that never appeared in the seller's details.

    Why numbers? They are the most dangerous kind of hallucination: sizes,
    weights, warranty years, quantities. Wording can be rephrased freely,
    but a number should always come from the seller.
    """
    listing_text = " ".join(
        [listing.get("title", ""), listing.get("description", "")]
        + listing.get("bullets", [])
    )
    return sorted(_numbers_in(listing_text) - _numbers_in(details))


def validate_listing(listing: dict, platform: Platform, details: str) -> list[str]:
    """Check one listing against the platform rules. Returns a list of problems."""
    problems: list[str] = []

    # 1. Shape check: are all the fields there, with the right types?
    #    If not, the other checks would crash, so stop early.
    expected = {"title": str, "bullets": list, "description": str, "keywords": list}
    for field, kind in expected.items():
        if not isinstance(listing.get(field), kind):
            problems.append(f"Field '{field}' is missing or is not a {kind.__name__}.")
    if problems:
        return problems

    # 2. Title length: marketplaces truncate or reject long titles.
    title_len = len(listing["title"])
    if title_len > platform.title_max:
        problems.append(
            f"Title is {title_len} characters; the maximum is {platform.title_max}."
        )

    # 3. Bullet count and length.
    bullets = listing["bullets"]
    if len(bullets) != platform.bullet_count:
        problems.append(
            f"There are {len(bullets)} bullets; exactly {platform.bullet_count} are required."
        )
    for i, bullet in enumerate(bullets, start=1):
        if len(bullet) > platform.bullet_max:
            problems.append(
                f"Bullet {i} is {len(bullet)} characters; the maximum is {platform.bullet_max}."
            )

    # 4. Description length: allow 50% leeway either side of the target.
    words = len(listing["description"].split())
    low, high = platform.description_words // 2, int(platform.description_words * 1.5)
    if not low <= words <= high:
        problems.append(
            f"Description is {words} words; aim for about {platform.description_words}."
        )

    # 5. Keyword count.
    if len(listing["keywords"]) != platform.keyword_count:
        problems.append(
            f"There are {len(listing['keywords'])} keywords; exactly {platform.keyword_count} are required."
        )

    # 6. Invented facts (numbers the seller never gave us).
    invented = find_invented_numbers(details, listing)
    if invented:
        problems.append(
            "These numbers are not in the product details and may be invented: "
            + ", ".join(invented)
            + ". Remove them or use only numbers from the details."
        )

    return problems
