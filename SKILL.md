---
name: bibtex-verifier
description: >
  Verify BibTeX citations against authoritative external sources (CrossRef API, web search)
  to find errors in authors, title, year, venue, volume, pages, and DOI. Use this skill whenever
  a user uploads or mentions a .bib file and asks to verify, check, validate, or review their
  bibliography. Also trigger when users mention "citation check", "DOI verification",
  "reference validation", "fake citations", "hallucinated references", or ask to find errors
  in their bibliography. Even if the user just says "check my references" or "are these citations
  correct", use this skill. The skill produces a Markdown report and a corrected .bib file.
---

# BibTeX Citation Verifier

Verify bibliographic citations against external authoritative sources. The fundamental principle
is **zero hallucination**: never declare a field correct based on memory alone. Every claim
must be backed by a verifiable external source.

## Why This Matters

LLM-generated papers often contain "phantom citations" — references that look plausible but have
wrong DOIs, swapped authors, incorrect years, or titles that don't exist. Manual verification is
tedious and error-prone. This skill automates the process with strict anti-hallucination rules.

## Pipeline Overview

The verification runs in 4 phases:

1. **Parse** — Deterministic BibTeX parsing extracts all entries and fields
2. **CrossRef Lookup** — Query CrossRef API by DOI or title+author (may be blocked in sandbox)
3. **Web Search Fallback** — For unresolved entries, search the web with strict evidence rules
4. **Report + Corrected BIB** — Generate structured Markdown report and a corrected .bib file

## Step-by-Step Workflow

### Step 1: Parse the BibTeX File

Run the parsing script to extract all entries into structured JSON:

```bash
python3 scripts/parse_bib.py /path/to/input.bib /home/claude/parsed_entries.json
```

This produces a JSON array of entries, each with: `key`, `type`, `fields` (title, author, year,
doi, journal, booktitle, volume, pages, publisher, url, isbn, note).

Inspect the output to understand how many entries there are and plan paging if needed.

### Step 2: Attempt CrossRef Verification

Run the CrossRef verification script:

```bash
python3 scripts/verify_crossref.py /home/claude/parsed_entries.json /home/claude/crossref_results.json
```

This queries `api.crossref.org` for each entry (by DOI first, then by title+author fallback).

**Important**: CrossRef API may be blocked in the Claude.ai sandbox. The script handles this
gracefully — blocked entries get status `"unresolved"` and proceed to web search. Check the
output JSON: if all entries are `"unresolved"`, CrossRef is blocked and that's expected.

### Step 3: Web Search for Unresolved Entries

For each entry with status `"unresolved"` from Step 2, use web search to verify.

**Read the anti-hallucination rules in `references/anti_hallucination_rules.md` before
starting this phase.** These rules are critical and non-negotiable.

For each unresolved entry, perform web searches using these strategies (in order):
1. If entry has a DOI → search `DOI {doi_value}` to find what the DOI actually resolves to
2. Search `"{title}" {first_author_surname} {year}` for exact title match
3. Search `{first_author_surname} {key_title_words} {venue} {year}` for fuzzy match
4. For books, search with ISBN if available

For each search result, extract and compare these fields against the BibTeX entry:
- **Title**: Must be a close match (minor punctuation/capitalization differences are OK)
- **Authors**: All authors present, names spelled correctly, order correct
- **Year**: Exact match required
- **Venue**: Journal/conference name matches (abbreviations are OK)
- **Volume/Pages**: Exact match if available in source
- **DOI**: Must resolve to the correct paper

**Classification rules:**
- ✅ **VERIFIED**: Source found, all critical fields match (title + authors + year + venue)
- ❌ **ERROR**: Source found, one or more fields don't match — document exactly which fields
- ⚠️ **WARNING**: Partial match or minor discrepancies (e.g., subtitle differences, author name variants)
- ❓ **UNVERIFIABLE**: No reliable source found after all search strategies exhausted

Process entries in batches of 10 for manageability. After each batch, update your working
results before proceeding.

### Step 4: Generate the Report and Corrected BIB

After all entries are verified, produce two outputs:

#### A) Markdown Report (in chat)

Use this exact structure:

```
# 📚 BibTeX Verification Report

**File**: {filename}
**Entries analyzed**: {total}
**Date**: {date}

## Summary

| Status | Count |
|--------|-------|
| ✅ Verified OK | {n} |
| ❌ Errors Found | {n} |
| ⚠️ Warnings | {n} |
| ❓ Unverifiable | {n} |

## ❌ Errors Found

### {entry_key} — {short_title}
**BibTeX says**: {field} = {wrong_value}
**Source says**: {field} = {correct_value}
**Source**: {url_or_description_of_source}
**All discrepant fields**: {list}

[repeat for each error]

## ⚠️ Warnings

### {entry_key} — {short_title}
**Issue**: {description}
**Source**: {url_or_description}

[repeat for each warning]

## ✅ Verified OK

{entry_key} — {short_title} (Source: {source_url})
[one line per verified entry]

## ❓ Unverifiable

{entry_key} — {short_title}
**Reason**: {why_not_found}
[one line per unverifiable entry]
```

#### B) Corrected .bib File

Run the report generator to produce the corrected .bib:

```bash
python3 scripts/generate_corrected_bib.py \
  /path/to/original.bib \
  /home/claude/verification_results.json \
  /mnt/user-data/outputs/corrected_references.bib
```

The corrected .bib file:
- Fixes all fields where errors were found (based on verified sources)
- Adds a comment `% CORRECTED: {description}` above each modified entry
- Leaves ⚠️ warnings and ❓ unverifiable entries unchanged with a comment noting the issue
- Preserves original formatting and entry order

**Always present both the Markdown report in chat AND the corrected .bib file as a download.**

## Handling Large Files

For files with many entries (>20), process in pages:
1. Parse all entries
2. Process in batches of 10 entries
3. After each batch, briefly summarize progress: "Verified 10/47 entries..."
4. Compile final report only after all batches complete

Never skip entries. Every single entry must be checked.

## Edge Cases

- **Missing DOI**: Not an error — many valid papers don't have DOIs. Search by title+author.
- **Books vs Articles**: Books use ISBN, not DOI. Use publisher + ISBN for verification.
- **ArXiv preprints**: Verify against arxiv.org. ArXiv IDs are reliable identifiers.
- **Technical Reports / Misc**: May not appear in CrossRef. Web search is primary strategy.
- **Non-English titles**: Search with the original language title first, then English if available.
- **`10.5555/*` DOIs**: These are ACM internal identifiers, not real CrossRef DOIs. Flag as ⚠️.
