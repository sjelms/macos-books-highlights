# Apple Books highlights: technical guide

The tool reads annotations from the local Apple Books databases, matches each book to the upstream version of `apple_books_highlights/epub.bib`, and exports enriched JSON, Obsidian Markdown and CSV. A BibTeX match is required; unmatched books are reported and skipped.

## Running the workflow

The project uses `~/python-venv` and an editable project installation. From the project root:

```bash
~/python-venv/bin/pip install -r requirements.txt
~/python-venv/bin/pip install -e .
~/python-venv/bin/python scripts/apple-books-highlights.py sync
```

For Automator, use `/bin/zsh` and keep the command on one line:

```zsh
cd /Users/stephenelms/Dev/macos-books-highlights && /Users/stephenelms/python-venv/bin/python scripts/apple-books-highlights.py sync
```

Use `sync -n` to omit the automatic Books refresh. Otherwise the script opens Books, waits 20 seconds and asks it to quit before reading the databases. The script reads `config.yaml` from the working directory and applies overrides from the ignored `config.local.yaml` alongside it. Relative paths are resolved from the working directory. Defaults are `output/json`, `output/markdown` and `output/csv`; the local `md_output_dir` override points directly to the Obsidian vault's `Literature Highlights/Apple Books` folder. Markdown is written there directly.

## Permissions and preflight

Before loading configuration or BibTeX, creating output directories, opening Books or exporting, `sync` checks that it can list both Apple Books database directories and read the first byte of the selected `.sqlite` file in each. These are under `~/Library/Containers/com.apple.iBooksX/Data/Documents/AEAnnotation` and `BKLibrary`. A permission denial or missing database stops the command immediately with an error; this check does not guarantee that a later SQLite query or output write will succeed.

If access is denied, check **System Settings → Privacy & Security → Full Disk Access** for the app actually running the workflow, such as Terminal, Automator or a saved workflow application. Quit and reopen that app after changing its permission. Access granted to Terminal does not necessarily grant access to Automator. To check the annotation directory from Terminal:

```zsh
ls -la "$HOME/Library/Containers/com.apple.iBooksX/Data/Documents/AEAnnotation"
```

A prior permissions failure appeared as `FileNotFoundError: iBooks database not found` even though the file existed. The preflight now reports access denial separately. The Automator message `env: python: No such file or directory` can occur when a line break separates the Python executable from the script; use the single-line command above.

## Processing and matching

1. After the database access preflight, load configuration and fetch the current branch's Git remote. Load the configured bibliography from the updated upstream branch into a temporary file, without changing the checked-out bibliography or other working files. Stop before opening Books if the fetch fails, the upstream is unavailable, or the local bibliography has uncommitted or unmerged local changes. The working copy is not updated; the fetched version is used for that run. Initialize exporters, fetch annotations and group them by Apple Books asset ID.
2. For each book, treat the final comma-separated item in the Apple Books author field as a possible citation key. If it exactly matches a BibTeX ID, select that entry.
3. If there is no exact key match, compare the title against BibTeX titles and the first Apple Books author against individual BibTeX authors **or editors**. Both fuzzy scores must be greater than 80. The highest combined score wins; a tied best score is treated as ambiguous and skipped. The log reports the match method.
4. Normalize the matched entry and write an enriched JSON file. Then export Markdown and CSV from that JSON. BibTeX supplies the citation key, title, author and editor names, entry type and year. The year comes from `year`, or from `date` when `year` is absent. Whitespace is collapsed in titles; colons and spaced dashes become ` – `. The short title ends before the first colon or spaced dash. Names in BibTeX's `family, suffix, given` form become `given family suffix`.

The BibTeX parser can warn that nonstandard entry types such as `report` or `online` were not considered. Those warnings are separate from database permission failures and may mean such entries are unavailable for matching.

## Obsidian Markdown

Files use `<citation_key> <entry_type>-ab.md`. JSON and CSV use the corresponding filename with their own extensions. A new Markdown file has this frontmatter order (the year and type come from BibTeX):

```yaml
---
title: "Artificial Intelligence – A Modern Approach"
year: 2021
author-1: "[[Stuart J Russell]]"
author-2: "[[Peter Norvig]]"
citation-key: "[[@Russell2021-vx]]"
aliases:
  - "Artificial Intelligence"
book-id: "7AFF8E6B436567B49C02C3ABACA4C111"
highlights: 15
type: "[[@book]]"
tags:
  - "books-ab"
creation: 2025-09-08T12:09
modified: 2026-12-06T12:12
---
```

There is one alias, derived from the short title; when there is no subtitle separator it can be the full title. YAML strings are escaped. Authors are numbered in BibTeX order; editors are available for matching but are not emitted as author fields. The `highlights` count comes from the current extracted annotations. New timestamps use local time at minute precision.

On each successful export of a matched book, the exporter refreshes its managed frontmatter, even when there are no new highlights. It retains the existing creation value, other recognizable properties and existing tags, and adds `books-ab`. Existing note bodies are retained. The exporter validates the reconstructed YAML and raises an error rather than writing when it cannot safely interpret the frontmatter or tags. Notes for books not extracted or not matched on a run are not updated.

Annotations contain hidden IDs such as `<!-- an_id: ... -->`. Existing IDs are compared to the extracted annotations, and only missing highlights are appended under a dated heading. Highlight tags are derived from the Apple Books color mapping in `export_md.py`. The Markdown body and manually added notes are not intentionally replaced.

## Main modules

- `scripts/apple-books-highlights.py`: CLI, preflight, orchestration and per-book reporting.
- `apple_books_highlights/booksdb.py`: database access and annotation query.
- `apple_books_highlights/bib.py`: BibTeX loading, matching and metadata normalization.
- `apple_books_highlights/export_json.py`: enrichment and JSON output.
- `apple_books_highlights/export_md.py` and `templates/export_md_template.md`: Markdown frontmatter and append-only highlights.
- `apple_books_highlights/export_csv.py`: CSV output.
