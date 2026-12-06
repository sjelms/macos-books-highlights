"""
Handles BibTeX parsing and metadata matching.
"""
import re
import bibtexparser
from bibtexparser.bparser import BibTexParser
from bibtexparser.customization import convert_to_unicode
from thefuzz import fuzz
from typing import List, Optional, Dict, Any

class BibTexLibrarian:
    """Manages loading, searching, and normalizing a BibTeX library."""

    def __init__(self, bibtex_path: str):
        """
        Initializes the librarian and loads the BibTeX database.

        Args:
            bibtex_path: The path to the .bib file.
        """
        self.db = self._load_bibtex(bibtex_path)

    def _load_bibtex(self, bibtex_path: str) -> bibtexparser.bibdatabase.BibDatabase:
        """
        Loads and parses a BibTeX file.
        """
        with open(bibtex_path, 'r', encoding='utf-8') as bibtex_file:
            parser = BibTexParser(common_strings=True)
            parser.customization = convert_to_unicode
            return bibtexparser.load(bibtex_file, parser=parser)

    def _normalize_initials(self, name: str) -> str:
        return re.sub(r'\b([A-Z])\.\b', r'\1', name)

    def _strip_braces(self, text: str) -> str:
        return text.replace('{', '').replace('}', '')

    def _parse_names(self, field_value: str) -> List[str]:
        if not field_value:
            return []
        raw = self._strip_braces(field_value.strip())
        parts = re.split(r"\s+and\s+", raw)
        people: List[str] = []
        for p in parts:
            name = p.strip()
            if not name:
                continue
            parts = [s.strip() for s in name.split(',', 2)]
            if len(parts) == 3:
                # BibTeX's three-part form is family name, suffix, given names.
                full_name = f"{parts[2]} {parts[0]} {parts[1]}".strip()
            elif len(parts) == 2:
                full_name = f"{parts[1]} {parts[0]}".strip()
            else:
                full_name = parts[0]
            full_name = re.sub(r"\s+", " ", full_name)
            full_name = self._normalize_initials(full_name)
            people.append(full_name)
        return people

    def _get_authors_from_entry(self, entry: Dict[str, Any]) -> List[str]:
        return self._parse_names(entry.get('author', ''))

    def _get_editors_from_entry(self, entry: Dict[str, Any]) -> List[str]:
        return self._parse_names(entry.get('editor', ''))

    def find_bibtex_entry(
        self, title: str, authors: List[str], title_threshold: int = 80, author_threshold: int = 80
    ) -> Optional[Dict[str, Any]]:
        """
        Finds the best matching BibTeX entry for a given book title and author.
        """
        authors_list = authors if isinstance(authors, list) else [authors] if authors else []
        author_text = ', '.join(authors_list)
        last_field = author_text.rsplit(',', 1)[-1].strip()

        # Apple Books metadata places the BibTeX key after the last comma.
        for entry in self.db.entries:
            if last_field and entry.get('ID') == last_field:
                print(f"  Matched BibTeX by citation key: {last_field}")
                return entry

        first_author = author_text.split(',', 1)[0].strip()
        if not first_author:
            return None

        best_match = None
        best_score = 0
        ambiguous = False

        for entry in self.db.entries:
            bib_title = entry.get('title', '')
            bib_names = self._get_authors_from_entry(entry) + self._get_editors_from_entry(entry)

            title_score = fuzz.token_set_ratio(title, bib_title)

            if title_score > title_threshold:
                author_score = max((fuzz.token_set_ratio(first_author, name) for name in bib_names), default=0)
                if author_score > author_threshold:
                    total_score = title_score + author_score
                    if total_score > best_score:
                        best_score = total_score
                        best_match = entry
                        ambiguous = False
                    elif total_score == best_score:
                        ambiguous = True
        if ambiguous:
            print("  BibTeX title and author match is ambiguous.")
            return None
        if best_match:
            print(f"  Matched BibTeX by title and author/editor: {best_match['ID']}")
        return best_match

    def normalize_meta(self, entry: Dict[str, Any]) -> Dict[str, Any]:
        """
        Extracts and normalizes metadata from a BibTeX entry.
        """
        raw_title = re.sub(r'\s+', ' ', entry.get('title', '')).strip()
        title = raw_title.replace(':', ' – ')
        title = re.sub(r"\s+[-–—]\s+", " – ", title)
        title = re.sub(r'\s+', ' ', title)
        title = title.rstrip('.,:; ')

        short_title_split = re.split(r':|\s+[–—-]\s+', raw_title, maxsplit=1)
        short_title = short_title_split[0].strip() if short_title_split else title

        year = entry.get('year') or entry.get('date', '')
        match_year = re.search(r'\b(\d{4})\b', year)
        year_clean = match_year.group(1) if match_year else year

        return {
            'title': title,
            'short_title': short_title,
            'year': year_clean,
            'entry_type': entry.get('ENTRYTYPE', '').lower(),
            'citation_key': entry.get('ID', ''),
            'authors': self._get_authors_from_entry(entry),
            'editors': self._get_editors_from_entry(entry),
            'doi': entry.get('doi', ''),
            'url': entry.get('url', ''),
        }
