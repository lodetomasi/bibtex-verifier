# BibTeX Verifier

A Claude Code skill that automatically verifies BibTeX citations against authoritative external sources — catching phantom references, wrong DOIs, swapped authors, and incorrect metadata before they make it into your paper.

## The Problem

LLM-generated papers and manually curated bibliographies often contain **phantom citations**: references that look plausible but have wrong DOIs, swapped authors, incorrect years, or titles that don't actually exist. Manual verification is tedious and error-prone.

## How It Works

The verifier runs a **4-phase pipeline**:

```
.bib file
   │
   ▼
┌──────────────────┐
│  1. PARSE        │  Deterministic BibTeX parsing → structured JSON
└────────┬─────────┘
         ▼
┌──────────────────┐
│  2. CROSSREF     │  Query CrossRef API by DOI or title+author
└────────┬─────────┘
         ▼
┌──────────────────┐
│  3. WEB SEARCH   │  Fallback for unresolved entries (strict evidence rules)
└────────┬─────────┘
         ▼
┌──────────────────┐
│  4. REPORT       │  Markdown report + corrected .bib file
└──────────────────┘
```

### Phase 1 — Parse

Extracts all BibTeX entries into structured JSON using a pure-Python regex-based parser (no external dependencies). Handles `@article`, `@inproceedings`, `@book`, `@misc`, and all standard entry types.

### Phase 2 — CrossRef Lookup

Queries the [CrossRef API](https://api.crossref.org) for each entry:
- **By DOI** (if available) — direct lookup
- **By title + first author surname** — fuzzy search fallback

Compares title, authors, year, venue, volume, pages, and DOI against the source data.

### Phase 3 — Web Search Fallback

For entries that CrossRef can't resolve (API blocked, no DOI, not indexed), the skill performs structured web searches following strict anti-hallucination rules. Search strategies include DOI resolution, exact title match, and author+keyword queries.

### Phase 4 — Report & Corrected BIB

Produces two outputs:
- **Markdown report** with per-entry verification status
- **Corrected `.bib` file** with fixes applied and comments explaining each change

## Entry Classification

| Status | Meaning |
|--------|---------|
| VERIFIED | Source found, all critical fields match |
| ERROR | Source found, one or more fields don't match |
| WARNING | Partial match or minor discrepancies |
| UNVERIFIABLE | No reliable source found after all strategies exhausted |

## Installation in Claude Code

### Option A — Personal skill (available in all your projects)

```bash
# Clone the repo into your Claude Code skills directory
git clone https://github.com/lodetomasi/bibtex-verifier.git ~/.claude/skills/bibtex-verifier
```

### Option B — Project-level skill (available only in a specific project)

```bash
# From your project root
git clone https://github.com/lodetomasi/bibtex-verifier.git .claude/skills/bibtex-verifier
```

### Option C — Manual copy

1. Download or clone this repository
2. Copy the entire folder into `~/.claude/skills/` (personal) or `<your-project>/.claude/skills/` (project-level)

That's it. **No restart needed** — Claude Code automatically discovers new skills.

## Usage

### As a Claude Code Skill

Once installed, the skill triggers **automatically** when you:
- Upload or reference a `.bib` file and ask to verify, check, or validate it
- Mention "citation check", "DOI verification", "reference validation"
- Ask to find errors or "hallucinated references" in a bibliography

You can also invoke it manually with:

```
/bibtex-verifier path/to/references.bib
```

#### Example prompts

```
Check my references.bib for errors
```

```
Are these citations correct? (with a .bib file in the project)
```

```
Verify the DOIs in bibliography.bib
```

Claude will run the full pipeline and produce a Markdown verification report plus a corrected `.bib` file.

### Standalone Scripts

#### 1. Parse a BibTeX file

```bash
python3 scripts/parse_bib.py input.bib parsed_entries.json
```

Outputs a JSON array of entries with `key`, `type`, and `fields` (title, author, year, doi, journal, etc.).

#### 2. Verify against CrossRef

```bash
python3 scripts/verify_crossref.py parsed_entries.json crossref_results.json
```

Queries CrossRef for each entry. Handles API blocks gracefully — blocked entries get status `"unresolved"` for manual or web-search-based follow-up.

#### 3. Generate corrected BibTeX

```bash
python3 scripts/generate_corrected_bib.py original.bib verification_results.json corrected.bib
```

Produces a corrected `.bib` file with:
- Fixed fields where errors were found
- `% CORRECTED: ...` comments above modified entries
- Unchanged entries for warnings and unverifiable references

## Anti-Hallucination Rules

The core design principle is **zero hallucination** — no field is ever declared correct or incorrect based on LLM memory alone. Every claim must be backed by a verifiable external source.

Key rules (see [`references/anti_hallucination_rules.md`](references/anti_hallucination_rules.md) for the full list):

1. **Source or Silence** — every claim must cite an external source; no source = UNVERIFIABLE
2. **DOI Is Not Proof** — a DOI existing doesn't mean it points to the claimed paper
3. **Don't Trust Memory** — author lists are where hallucination is most dangerous
4. **Never Fabricate Corrections** — if the correct value is unknown, leave it unchanged

## Requirements

- **Python 3.7+** (no external dependencies — uses only `re`, `json`, `urllib`, `sys`, `time`)
- Internet access for CrossRef API queries
- When used as a Claude Code skill: Claude Code CLI

## Project Structure

```
bibtex-verifier/
├── README.md
├── SKILL.md                                  # Claude Code skill definition
├── scripts/
│   ├── parse_bib.py                          # BibTeX parser
│   ├── verify_crossref.py                    # CrossRef API verification
│   └── generate_corrected_bib.py             # Corrected .bib generator
└── references/
    └── anti_hallucination_rules.md           # Verification rules
```

## License

MIT
