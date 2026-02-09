#!/usr/bin/env python3
"""
parse_bib.py — Deterministic BibTeX parser.

Extracts all entries from a .bib file into structured JSON.
Does NOT use any external libraries — pure regex-based parsing
to avoid dependency issues in the Claude sandbox.

Usage:
    python3 parse_bib.py input.bib output.json
"""

import sys
import re
import json


def parse_bib_file(filepath):
    """Parse a .bib file and return a list of entry dicts."""
    with open(filepath, "r", encoding="utf-8", errors="replace") as f:
        content = f.read()

    entries = []
    # Match @type{key, ... } — handling nested braces
    entry_pattern = re.compile(
        r"@(\w+)\s*\{\s*([^,\s]+)\s*,", re.IGNORECASE
    )

    for match in entry_pattern.finditer(content):
        entry_type = match.group(1).lower()
        entry_key = match.group(2).strip()

        # Skip @comment, @string, @preamble
        if entry_type in ("comment", "string", "preamble"):
            continue

        # Find the matching closing brace
        start = match.end()
        depth = 1
        pos = start
        while pos < len(content) and depth > 0:
            if content[pos] == "{":
                depth += 1
            elif content[pos] == "}":
                depth -= 1
            pos += 1

        body = content[start : pos - 1]

        # Parse fields from body
        fields = parse_fields(body)

        entries.append(
            {"key": entry_key, "type": entry_type, "fields": fields}
        )

    return entries


def parse_fields(body):
    """Extract field = {value} or field = "value" or field = number pairs."""
    fields = {}

    # Match field = value patterns
    field_pattern = re.compile(
        r"(\w+)\s*=\s*", re.IGNORECASE
    )

    for match in field_pattern.finditer(body):
        field_name = match.group(1).lower()
        value_start = match.end()

        # Skip whitespace
        while value_start < len(body) and body[value_start] in " \t\n\r":
            value_start += 1

        if value_start >= len(body):
            continue

        char = body[value_start]

        if char == "{":
            # Brace-delimited value
            value = extract_braced(body, value_start)
        elif char == '"':
            # Quote-delimited value
            value = extract_quoted(body, value_start)
        else:
            # Bare value (number or string name)
            end = value_start
            while end < len(body) and body[end] not in ",}\n":
                end += 1
            value = body[value_start:end].strip()

        if value is not None:
            # Clean up the value
            value = clean_value(value)
            fields[field_name] = value

    return fields


def extract_braced(text, start):
    """Extract value within matching braces."""
    if start >= len(text) or text[start] != "{":
        return None
    depth = 1
    pos = start + 1
    while pos < len(text) and depth > 0:
        if text[pos] == "{":
            depth += 1
        elif text[pos] == "}":
            depth -= 1
        pos += 1
    return text[start + 1 : pos - 1]


def extract_quoted(text, start):
    """Extract value within double quotes."""
    if start >= len(text) or text[start] != '"':
        return None
    pos = start + 1
    while pos < len(text):
        if text[pos] == '"' and text[pos - 1] != "\\":
            break
        pos += 1
    return text[start + 1 : pos]


def clean_value(value):
    """Clean a BibTeX field value."""
    # Remove extra braces around the whole value
    value = value.strip()
    while value.startswith("{") and value.endswith("}"):
        inner = value[1:-1]
        # Only strip if braces are balanced
        depth = 0
        balanced = True
        for c in inner:
            if c == "{":
                depth += 1
            elif c == "}":
                depth -= 1
            if depth < 0:
                balanced = False
                break
        if balanced and depth == 0:
            value = inner.strip()
        else:
            break

    # Collapse whitespace
    value = re.sub(r"\s+", " ", value).strip()

    return value


def main():
    if len(sys.argv) < 3:
        print("Usage: python3 parse_bib.py input.bib output.json", file=sys.stderr)
        sys.exit(1)

    input_path = sys.argv[1]
    output_path = sys.argv[2]

    entries = parse_bib_file(input_path)

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(entries, f, indent=2, ensure_ascii=False)

    print(f"Parsed {len(entries)} entries from {input_path}")
    print(f"Output written to {output_path}")

    # Print summary
    types = {}
    for e in entries:
        types[e["type"]] = types.get(e["type"], 0) + 1
    for t, count in sorted(types.items()):
        print(f"  @{t}: {count}")


if __name__ == "__main__":
    main()
