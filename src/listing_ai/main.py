"""
listing-ai: turn rough product details into a marketplace-ready listing.

The whole program is six steps:
  1. Read the product details (from the command line or a text file)
  2. Build the prompts: system = platform rules, user = product details
  3. Ask the LLM for the listing as JSON
  4. Validate the JSON with plain Python (lengths, counts, invented numbers)
  5. If there are problems, send them back to the LLM once and ask for a fix
  6. Print the listing as markdown (or raw JSON) and optionally save it
"""

import argparse
import json
import sys
from pathlib import Path

import openai
from dotenv import load_dotenv
from openai import OpenAI

from listing_ai.platforms import PLATFORMS, Platform
from listing_ai.validate import validate_listing

MODEL = "gpt-6-luna"
MAX_FIX_ATTEMPTS = 1  # One fix round is usually enough; more costs more money.


# ---------------------------------------------------------------------------
# Step 2: prompts
# ---------------------------------------------------------------------------

def build_system_prompt(platform: Platform) -> str:
    """
    The system prompt is the fixed "job description" for this app.
    It changes only with the platform, never with the product.
    The numbers come from platforms.py, the same place the validator reads
    them from, so the model is told exactly what we will check.
    """
    return f"""You are an expert e-commerce copywriter for {platform.name} sellers in India.
Turn the seller's rough product details into a listing that ranks well and converts.

Rules:
- Title: at most {platform.title_max} characters, most important search terms first.
- Exactly {platform.bullet_count} bullet points, each at most {platform.bullet_max} characters.
- Description: about {platform.description_words} words.
- Exactly {platform.keyword_count} search keywords that real Indian buyers would type.
- {platform.style}
- Be truthful: use ONLY facts from the seller's details. Never invent sizes,
  materials, warranties, certifications, quantities or any other numbers.
  If a useful detail is missing, simply leave it out.

Respond with a JSON object in exactly this shape:
{{"title": "...", "bullets": ["...", "..."], "description": "...", "keywords": ["...", "..."]}}"""


def build_user_prompt(details: str) -> str:
    """The user prompt carries the data that changes on every call: the product."""
    return f"Product details from the seller:\n\n{details.strip()}"


# ---------------------------------------------------------------------------
# Step 3: call the LLM
# ---------------------------------------------------------------------------

def ask_llm(client: OpenAI, messages: list[dict]) -> dict:
    """
    Send the conversation and return the reply parsed as a Python dict.

    response_format={"type": "json_object"} is "JSON mode": the API makes sure
    the reply is valid JSON, so json.loads() won't fail on stray text.
    (JSON mode requires the word "JSON" in the prompt, which ours has.)
    """
    response = client.chat.completions.create(
        model=MODEL,
        reasoning_effort="none",
        messages=messages,
        response_format={"type": "json_object"},
    )
    return json.loads(response.choices[0].message.content)


# ---------------------------------------------------------------------------
# Steps 3-5: generate, validate, fix
# ---------------------------------------------------------------------------

def generate_listing(
    details: str, platform_key: str, client: OpenAI | None = None
) -> tuple[dict, list[str]]:
    """
    Generate a listing and return (listing, remaining_problems).

    This is a tiny "self-correction loop", a pattern you'll see again with
    agents in Week 8: the LLM produces, code checks, the LLM fixes.
    """
    platform = PLATFORMS[platform_key]
    client = client or OpenAI()  # Reads OPENAI_API_KEY from the environment

    # The messages list is the whole conversation. The model has no memory,
    # so for the fix round we append to this list and send all of it again.
    messages = [
        {"role": "system", "content": build_system_prompt(platform)},
        {"role": "user", "content": build_user_prompt(details)},
    ]
    listing = ask_llm(client, messages)
    problems = validate_listing(listing, platform, details)

    for _ in range(MAX_FIX_ATTEMPTS):
        if not problems:
            break
        # Show the model its own answer plus our list of problems, and ask
        # for a corrected version. Same conversation, two more messages.
        messages += [
            {"role": "assistant", "content": json.dumps(listing, ensure_ascii=False)},
            {
                "role": "user",
                "content": "Your listing has these problems:\n- "
                + "\n- ".join(problems)
                + "\nReturn the corrected listing as a JSON object in the same shape.",
            },
        ]
        listing = ask_llm(client, messages)
        problems = validate_listing(listing, platform, details)

    return listing, problems


# ---------------------------------------------------------------------------
# Step 6: output
# ---------------------------------------------------------------------------

def to_markdown(listing: dict, platform: Platform, problems: list[str]) -> str:
    """Format the listing for reading or copy-pasting into a seller dashboard."""
    lines = [
        f"# {platform.name} listing",
        "",
        f"## Title ({len(listing['title'])}/{platform.title_max} chars)",
        listing["title"],
        "",
        "## Bullet points",
        *[f"- {b}" for b in listing["bullets"]],
        "",
        "## Description",
        listing["description"],
        "",
        "## Search keywords",
        ", ".join(listing["keywords"]),
    ]
    if problems:
        # Never hide problems from the seller: show them clearly at the end.
        lines += ["", "## ⚠ Please review", *[f"- {p}" for p in problems]]
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Step 1 + glue: the command line
# ---------------------------------------------------------------------------

def parse_args(argv: list[str] | None) -> argparse.Namespace:
    """Define the command-line options. argparse also builds --help for free."""
    parser = argparse.ArgumentParser(
        prog="listing-ai",
        description="Turn rough product details into a marketplace-ready listing.",
    )
    source = parser.add_mutually_exclusive_group(required=True)  # one or the other
    source.add_argument("details", nargs="?", help="Product details, in quotes")
    source.add_argument("-f", "--file", type=Path, help="Read product details from a text file")
    parser.add_argument(
        "-p", "--platform", choices=PLATFORMS, default="amazon",
        help="Target marketplace (default: amazon)",
    )
    parser.add_argument("--json", action="store_true", help="Print raw JSON instead of markdown")
    parser.add_argument("-o", "--out", type=Path, help="Also save the output to this file")
    return parser.parse_args(argv)


def cli(argv: list[str] | None = None) -> int:
    """Entry point. Exit code: 0 = success, 1 = listing has problems, 2 = API error."""
    # Windows terminals default to an old encoding that can't print ₹ or Hindi.
    sys.stdout.reconfigure(encoding="utf-8")
    load_dotenv()  # Load OPENAI_API_KEY from the .env file

    args = parse_args(argv)
    details = args.file.read_text(encoding="utf-8") if args.file else args.details

    try:
        listing, problems = generate_listing(details, args.platform)
    except openai.AuthenticationError:
        # Most common first-run problem: missing or wrong key. Explain, don't crash.
        print("Error: OpenAI rejected the API key. Put your real key in .env as "
              "OPENAI_API_KEY=sk-proj-...", file=sys.stderr)
        return 2
    except openai.OpenAIError as e:
        # Anything else from the API (no key at all, network down, rate limit...)
        print(f"Error talking to OpenAI: {e}", file=sys.stderr)
        return 2

    if args.json:
        output = json.dumps({**listing, "problems": problems}, indent=2, ensure_ascii=False)
    else:
        output = to_markdown(listing, PLATFORMS[args.platform], problems)

    print(output)
    if args.out:
        args.out.write_text(output, encoding="utf-8")
        print(f"\nSaved to {args.out}", file=sys.stderr)

    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(cli())
