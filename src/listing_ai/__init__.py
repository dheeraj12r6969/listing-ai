"""listing-ai: AI product listing generator for Indian marketplaces."""

from listing_ai.main import cli


def main() -> None:
    """Called by the `listing-ai` command defined in pyproject.toml."""
    raise SystemExit(cli())
