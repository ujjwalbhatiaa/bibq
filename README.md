# bibq

Lint, deduplicate and summarise BibTeX files. Zero dependencies, Python 3.9+.

Research bibliographies rot quietly: the same paper imported twice under
different keys, a DOI pasted with different casing, entries missing the
journal or year that your style file needs. bibq catches those before
your LaTeX build does.

## Usage

```bash
python3 bibq.py check refs.bib    # duplicate keys/DOIs/titles, missing fields
python3 bibq.py dedup refs.bib > clean.bib
python3 bibq.py stats refs.bib    # counts by type/year, top venues (JSON)
cat refs.bib | python3 bibq.py check -
```

`check` exits non-zero when problems are found, so it drops into CI or a
pre-commit hook. Required fields are checked per entry type
(article/inproceedings/book/misc).

## Tests

```bash
python3 -m unittest discover tests
```
