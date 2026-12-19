#!/usr/bin/env python3
"""bibq - lint, deduplicate and summarise BibTeX files.

Parses .bib entries (brace-balanced, quoted or bare values), then:
  check   report duplicate keys, duplicate DOIs/titles, missing fields
  dedup   print a cleaned file keeping the first of each duplicate
  stats   counts by entry type and year, top venues
No third-party dependencies.
"""
import argparse, json, re, sys
from collections import Counter

REQUIRED = {
    "article": ["author", "title", "journal", "year"],
    "inproceedings": ["author", "title", "booktitle", "year"],
    "book": ["author", "title", "publisher", "year"],
    "misc": ["title"],
}

def parse(text):
    entries, i, n = [], 0, len(text)
    while True:
        m = re.search(r"@(\w+)\s*\{", text[i:])
        if not m:
            break
        etype = m.group(1).lower()
        start = i + m.end()  # just after '{'
        depth, j = 1, start
        while j < n and depth:
            if text[j] == "{":
                depth += 1
            elif text[j] == "}":
                depth -= 1
            j += 1
        body = text[start:j - 1]
        i = j
        if etype in ("comment", "preamble", "string"):
            continue
        key, _, rest = body.partition(",")
        fields = {}
        for fm in re.finditer(r"(\w+)\s*=\s*(\{[^{}]*\}|\"[^\"]*\"|[^,]+)", rest):
            val = fm.group(2).strip().strip(",").strip()
            if val.startswith("{") and val.endswith("}"):
                val = val[1:-1]
            elif val.startswith('"') and val.endswith('"'):
                val = val[1:-1]
            fields[fm.group(1).lower()] = re.sub(r"\s+", " ", val).strip()
        entries.append({"type": etype, "key": key.strip(), "fields": fields})
    return entries

def norm_title(t):
    return re.sub(r"[^a-z0-9]", "", t.lower())

def problems(entries):
    out, seen_key, seen_doi, seen_title = [], {}, {}, {}
    for e in entries:
        f = e["fields"]
        if e["key"] in seen_key:
            out.append(f"duplicate key: {e['key']}")
        seen_key[e["key"]] = True
        doi = f.get("doi", "").lower().strip()
        if doi:
            if doi in seen_doi:
                out.append(f"duplicate DOI {doi}: {seen_doi[doi]}, {e['key']}")
            seen_doi.setdefault(doi, e["key"])
        t = norm_title(f.get("title", ""))
        if t:
            if t in seen_title and seen_title[t] != e["key"]:
                out.append(f"duplicate title: {seen_title[t]}, {e['key']}")
            seen_title.setdefault(t, e["key"])
        for req in REQUIRED.get(e["type"], ["title", "year"]):
            if not f.get(req):
                out.append(f"{e['key']}: missing {req} ({e['type']})")
        y = f.get("year", "")
        if y and not re.fullmatch(r"(19|20)\d\d", y):
            out.append(f"{e['key']}: suspicious year {y!r}")
    return out

def render(e):
    lines = [f"@{e['type']}{{{e['key']},"]
    for k, v in e["fields"].items():
        lines.append(f"  {k} = {{{v}}},")
    lines.append("}")
    return "\n".join(lines)

def dedup(entries):
    kept, keys, dois, titles = [], set(), set(), set()
    for e in entries:
        doi = e["fields"].get("doi", "").lower().strip()
        t = norm_title(e["fields"].get("title", ""))
        if e["key"] in keys or (doi and doi in dois) or (t and t in titles):
            continue
        keys.add(e["key"])
        if doi: dois.add(doi)
        if t: titles.add(t)
        kept.append(e)
    return kept

def stats(entries):
    return {
        "entries": len(entries),
        "by_type": dict(Counter(e["type"] for e in entries)),
        "by_year": dict(sorted(Counter(e["fields"].get("year", "?") for e in entries).items())),
        "top_venues": Counter(
            e["fields"].get("journal") or e["fields"].get("booktitle") or "?"
            for e in entries).most_common(5),
    }

def main(argv=None):
    p = argparse.ArgumentParser(prog="bibq", description=__doc__)
    p.add_argument("command", choices=["check", "dedup", "stats"])
    p.add_argument("file", help=".bib file, or - for stdin")
    a = p.parse_args(argv)
    text = sys.stdin.read() if a.file == "-" else open(a.file, encoding="utf-8").read()
    entries = parse(text)
    if a.command == "check":
        probs = problems(entries)
        for x in probs:
            print(x)
        print(f"{len(entries)} entries, {len(probs)} problem(s)")
        return 1 if probs else 0
    if a.command == "dedup":
        kept = dedup(entries)
        print("\n\n".join(render(e) for e in kept))
        print(f"% bibq: kept {len(kept)} of {len(entries)}", file=sys.stderr)
        return 0
    print(json.dumps(stats(entries), indent=2))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
