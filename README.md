# listing-ai

**Turn rough product details into marketplace-ready listings for Amazon.in, Flipkart and Meesho, in seconds.**

A seller types what they know about a product ("wooden kids bed, sheesham, 49x26 inch, with ladder") and gets back a complete listing: an SEO-friendly title, five bullet points, a description and search keywords, all within that marketplace's limits, and checked so it doesn't contain made-up facts.

---

## The problem

India has lakhs of small online sellers. For each product they must write a title, bullet points, a description and keywords, and each marketplace wants a different format. Most sellers:

- don't have time to write 50 listings by hand,
- aren't copywriters, so their listings don't rank in search or convert to sales,
- pay agencies or freelancers per listing.

## The solution

`listing-ai` does the writing with an LLM, then **checks the result with code** before the seller sees it:

| What it does | Why it matters to a seller |
|---|---|
| Writes title, 5 bullets, description, keywords | A complete listing ready to paste |
| Follows each platform's limits (title length, bullet count...) | Fewer rejected or truncated listings |
| Flags numbers that weren't in the seller's details | No invented sizes or warranties that lead to returns |
| Automatically asks the AI to fix any problems it finds | Better output without the seller doing anything |
| Platform-specific style (formal for Amazon, simple for Meesho) | Copy that suits each marketplace's buyers |

---

## How it works

```
 Seller's rough details
          │
          ▼
 ┌──────────────────────┐   system prompt = platform rules (from platforms.py)
 │  1. Build prompts    │   user prompt   = the product details
 └──────────┬───────────┘
            ▼
 ┌──────────────────────┐
 │  2. LLM writes JSON  │   {"title", "bullets", "description", "keywords"}
 └──────────┬───────────┘
            ▼
 ┌──────────────────────┐   title length, bullet count, description length,
 │  3. Python validates │   keyword count, numbers not in the details
 └──────────┬───────────┘
            ▼
     problems found? ── yes ──► 4. Send problems back to the LLM, get a fixed version
            │ no                          (once; anything still wrong is shown to the seller)
            ▼
 ┌──────────────────────┐
 │  5. Print / save     │   Markdown for reading, or JSON for other programs
 └──────────────────────┘
```

**Key idea:** the LLM is good at *writing*; plain Python is good at *checking*. Using each for what it's good at gives reliable results. The same limits feed both the prompt and the validator, so the model is told exactly what will be checked.

---

## Quick start

**Requirements:** Python 3.12+, [uv](https://docs.astral.sh/uv/), an OpenAI API key.

```powershell
git clone https://github.com/dheeraj12r6969/listing-ai.git
cd listing-ai
uv sync
```

Create a file called `.env` in the project folder:

```
OPENAI_API_KEY=sk-proj-your-real-key
```

> `.env` is in `.gitignore`. Never commit your key.

---

## Usage

```powershell
# Details straight from the command line (default platform: Amazon)
uv run listing-ai "Wooden kids bed, solid sheesham, honey finish, 49x26x27.5 inch, with ladder, ages 3-10"

# Choose a marketplace
uv run listing-ai -p meesho "Cotton printed kurti, sizes M L XL, machine washable"

# Read details from a file and save the result
uv run listing-ai -f examples/kids-bed.txt -p flipkart -o kids-bed-flipkart.md

# Raw JSON output (for connecting to other tools later)
uv run listing-ai -f examples/kids-bed.txt --json
```

| Option | Meaning |
|---|---|
| `"details"` | Product details in quotes, **or** use `-f` |
| `-f, --file` | Read product details from a text file |
| `-p, --platform` | `amazon` (default), `flipkart` or `meesho` |
| `--json` | Print JSON instead of markdown |
| `-o, --out` | Also save the output to a file |

**Exit codes:** `0` = listing passed all checks, `1` = listing has problems (shown under "⚠ Please review"), `2` = API error (e.g. wrong key).

### Example output (shape)

```markdown
# Amazon.in listing

## Title (112/200 chars)
Acacia Solid Sheesham Wood Kids Bed with Ladder | Honey Finish | 49 x 26 x 27.5 inch | For Kids Aged 3-10

## Bullet points
- STURDY SHEESHAM BUILD: ...
- (4 more)

## Description
...

## Search keywords
kids bed, wooden bed for kids, sheesham kids bed, ...
```

Run the example yourself to see a real result: `uv run listing-ai -f examples/kids-bed.txt`

---

## Project structure

```
listing-ai/
├── src/listing_ai/
│   ├── __init__.py    # Entry point for the `listing-ai` command
│   ├── main.py        # Prompts, LLM call, self-correction loop, CLI
│   ├── platforms.py   # Rules per marketplace (limits + writing style)
│   └── validate.py    # Quality checks (lengths, counts, invented numbers)
├── examples/
│   └── kids-bed.txt   # Sample product details
├── pyproject.toml     # Project info and dependencies (managed by uv)
├── uv.lock            # Exact dependency versions
└── .env               # Your API key (not committed)
```

### Adding a new marketplace

Add one entry to `PLATFORMS` in `src/listing_ai/platforms.py`. The prompt, the validator and the `--platform` option all pick it up automatically.

---

## Limitations (current version)

- **Text only.** You describe the product; photos aren't supported yet.
- **The invented-facts check covers numbers only.** It can't catch an invented *word* claim (e.g. "waterproof"). Always review before publishing.
- **Platform limits are sensible defaults**, not official policy. Marketplaces update their rules, so check current seller guidelines.
- **One product at a time.** Bulk mode is on the roadmap.

---

## Roadmap

- [x] **v0.1:** CLI, three marketplaces, validation and auto-fix
- [ ] **v0.2:** Web UI with Gradio (form → listing, copy button)
- [ ] **v0.3:** Photo → listing (vision models)
- [ ] **v0.4:** Hindi / Hinglish output
- [ ] **v0.5:** Bulk mode: upload a CSV of products, download all listings
- [ ] **v0.6:** Use top-ranking listings and marketplace guidelines as context (RAG)
- [ ] **v1.0:** Hosted version with login, usage limits and payments

---

## Built with

- [OpenAI API](https://platform.openai.com/) (Chat Completions, JSON mode)
- [uv](https://docs.astral.sh/uv/) for packaging
- Built while studying the LLM Engineering course by Ed Donner
