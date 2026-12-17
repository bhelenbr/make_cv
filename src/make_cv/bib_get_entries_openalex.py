#!/usr/bin/env python3
# Find new publications for an author in OpenAlex (https://openalex.org) and add them to a .bib file.
# The author is looked up by ORCID (preferred) or by OpenAlex author id (e.g. A5023888391).
# OpenAlex assigns works to authors automatically and often credits a namesake's paper to the
# wrong person, so every new entry shows the name OpenAlex matched and warns when the name or the
# institution on the paper doesn't fit; the user confirms each entry (in quiet mode doubtful
# matches are skipped and the rest are added with status = {new}).
import os
import re
import unicodedata
import argparse
from datetime import date

import requests

import bibtexparser
from bibtexparser.bparser import BibTexParser
from bibtexparser.bwriter import BibTexWriter
from bibtexautocomplete import BibtexAutocomplete

from .stringprotect import str2latex
from . import global_prefs

from .bib_get_entries_orcid import make_bibtex_id_list
from .bib_get_entries_orcid import make_title_id
from .bib_get_entries_orcid import getyear
from .bib_get_entries_orcid import bibtex_str2latex

# -------------------------------
# Configuration
# -------------------------------

OPENALEX_API = "https://api.openalex.org"
API_KEY_FILE = os.path.join('~', '.cache', 'openalex_api_key.txt')

# bibtex field that stores the OpenAlex work id (used to find the last OpenAlex entry for -N searches)
OPENALEX_FIELD = "openalex"

# OpenAlex work types that are not scholarship entries for a c.v.
SKIP_TYPES = {"paratext", "erratum", "retraction", "peer-review", "supplementary-materials",
	"dataset", "libguides", "editorial", "letter", "grant"}

# -------------------------------
# API helpers
# -------------------------------

def get_api_key():
	"""OpenAlex requires a free API key (openalex.org/settings/api) for more than a few calls a day.
	Read it from OPENALEX_API_KEY or ~/.cache/openalex_api_key.txt, asking once if neither is set."""
	key = os.environ.get("OPENALEX_API_KEY", "").strip()
	if key:
		return key
	keyfile = os.path.expanduser(API_KEY_FILE)
	if os.path.isfile(keyfile):
		with open(keyfile, 'r') as f:
			return f.read().strip() or None
	print("OpenAlex API key not found in " +API_KEY_FILE +".  A free key is available at https://openalex.org/settings/api")
	if global_prefs.quiet:
		return None
	key = input("Enter key and press Enter, or just press Enter to try without a key\n").strip()
	if key:
		os.makedirs(os.path.dirname(keyfile), exist_ok=True)
		with open(keyfile, 'w') as f:
			f.write(key)
		return key
	return None

def openalex_get(path, params, api_key):
	params = dict(params)
	if api_key:
		params["api_key"] = api_key
	try:
		r = requests.get(OPENALEX_API +path, params=params, timeout=30)
	except requests.RequestException as exc:
		print(f"OpenAlex request failed: {exc}")
		return None
	if r.status_code == 404:
		return None
	if r.status_code in (401, 403, 409, 429):
		print(f"OpenAlex refused the request ({r.status_code}).  You may need an API key in {API_KEY_FILE} or have used up today's allowance.")
		return None
	if not r.ok:
		print(f"OpenAlex request failed ({r.status_code}): {r.text[:200]}")
		return None
	return r.json()

def short_id(openalex_id):
	"""https://openalex.org/A5023888391 -> A5023888391"""
	return openalex_id.rstrip('/').split('/')[-1] if openalex_id else None

def get_works(author_oa_id, begin_year, api_key):
	"""All works attributed to the author from begin_year on, following the cursor."""
	filters = "authorships.author.id:" +author_oa_id
	if begin_year > 0:
		filters += f",from_publication_date:{begin_year}-01-01"
	params = {"filter": filters, "per_page": 100, "cursor": "*", "sort": "publication_year:desc"}
	works = []
	while True:
		data = openalex_get("/works", params, api_key)
		if not data:
			break
		works += data.get("results", [])
		cursor = (data.get("meta") or {}).get("next_cursor")
		if not cursor or not data.get("results"):
			break
		params["cursor"] = cursor
	return works

# -------------------------------
# Name checking (namesake detection)
# -------------------------------

def name_tokens(name):
	name = unicodedata.normalize("NFKD", name or "").encode("ascii", "ignore").decode().lower()
	return [t for t in re.split(r"[^a-z]+", name) if t]

def surname(name):
	"""Last name from "First M. Last" or "Last, First"."""
	if name and "," in name:
		tokens = name_tokens(name.split(",")[0])
	else:
		tokens = name_tokens(name)
	return tokens[-1] if tokens else ""

def known_surnames(author):
	names = [author.get("display_name")] + (author.get("display_name_alternatives") or [])
	return {surname(n) for n in names if n}

def known_institutions(author):
	"""OpenAlex ids of every institution the author has been affiliated with."""
	ids = {short_id((a.get("institution") or {}).get("id")) for a in author.get("affiliations") or []}
	ids |= {short_id(i.get("id")) for i in author.get("last_known_institutions") or []}
	ids.discard(None)
	return ids

def author_match(work, author_oa_id, surnames, institutions):
	"""Return (name on the paper that OpenAlex matched, list of reasons to doubt the match).
	A namesake's paper usually shows up as a different last name on the paper or an institution
	the author has never been at.  An authorship that carries the author's ORCID counts as
	confirmed and gets no warnings."""
	for a in work.get("authorships") or []:
		author = a.get("author") or {}
		if short_id(author.get("id")) != author_oa_id:
			continue
		raw = a.get("raw_author_name") or author.get("display_name") or ""
		if author.get("orcid"):
			return raw, []
		doubts = []
		if not set(name_tokens(raw)) & surnames:
			doubts.append("the name on the paper does not have the author's last name")
		paper_insts = {short_id(i.get("id")): i.get("display_name") for i in a.get("institutions") or [] if i.get("id")}
		if paper_insts and institutions and not set(paper_insts) & institutions:
			doubts.append("the paper lists " +", ".join(str(n) for n in paper_insts.values()) +", where the author has no known affiliation")
		return raw, doubts
	return "", ["OpenAlex did not list the author on this paper"]

# -------------------------------
# BibTeX writer
# -------------------------------

def clean_text(text):
	"""Strip the HTML markup OpenAlex leaves in titles (<i>, <sub>, ...) and protect for LaTeX."""
	if not text:
		return None
	text = re.sub(r"<[^>]+>", "", text)
	text = re.sub(r"\s+", " ", text).strip()
	return str2latex(text)

def bibtex_entry(work, cite_key):
	location = work.get("primary_location") or {}
	source = location.get("source") or {}
	source_name = source.get("display_name")
	source_type = (source.get("type") or "").lower()
	work_type = (work.get("type") or "").lower()
	biblio = work.get("biblio") or {}

	if work_type in ("conference-paper", "conference-abstract"):
		entry_type, container = "inproceedings", "booktitle"
	elif work_type in ("article", "review", "letter", "editorial", "book-review", "data-paper", "software-paper"):
		if source_type == "conference":
			entry_type, container = "inproceedings", "booktitle"
		elif source_type == "repository":
			entry_type, container = "misc", "howpublished"
		else:
			entry_type, container = "article", "journal"
	elif work_type in ("book-chapter", "reference-entry"):
		entry_type, container = "incollection", "booktitle"
	elif work_type in ("book", "monograph"):
		entry_type, container = "book", "series"
	elif work_type in ("report", "standard"):
		entry_type, container = "techreport", "institution"
	elif work_type == "dissertation":
		entry_type, container = "phdthesis", "school"
	else:	# preprint, other, software, ...
		entry_type, container = "misc", "howpublished"

	authors = [a.get("raw_author_name") or (a.get("author") or {}).get("display_name") for a in work.get("authorships") or []]
	authors = [a for a in authors if a]

	doi = work.get("doi")
	if doi:
		doi = re.sub(r"^https?://(dx\.)?doi\.org/", "", doi)

	pages = None
	if biblio.get("first_page"):
		pages = biblio["first_page"]
		if biblio.get("last_page") and biblio["last_page"] != biblio["first_page"]:
			pages += "--" +biblio["last_page"]

	fields = [
		("title", clean_text(work.get("title") or work.get("display_name"))),
		("author", " and ".join(authors) if authors else None),
		(container, clean_text(source_name)),
		("publisher", clean_text(source.get("host_organization_name")) if entry_type in ("book", "incollection") else None),
		("volume", biblio.get("volume")),
		("number", biblio.get("issue")),
		("pages", pages),
		("year", str(work.get("publication_year")) if work.get("publication_year") else None),
		("doi", doi),
	]
	bib = [f"@{entry_type}{{{cite_key},"]
	for field, value in fields:
		if value:
			bib.append(f"  {field} = {{{value}}},")
	bib[-1] = bib[-1].rstrip(",")
	bib.append("}\n")
	return "\n".join(bib)

def doi_bibtex(doi):
	"""BibTeX from the DOI's registration agency (Crossref, DataCite, ...) via doi.org content negotiation.
	These records use the publisher's own type (journal article, proceedings paper, chapter, ...),
	which is more reliable than OpenAlex's.  Returns None if there is no usable record."""
	try:
		r = requests.get("https://doi.org/" +doi, headers={"Accept": "application/x-bibtex; charset=utf-8"}, timeout=20)
	except requests.RequestException:
		return None
	if not r.ok:
		return None
	r.encoding = "utf-8"
	bib = r.text.strip()
	if not re.match(r"@\w+\s*\{", bib):
		return None
	return bib

MONTHS = {m: str(i) for i, m in enumerate(["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], 1)}

def brace_bare_values(bibtex_str):
	"""DOI records can have unbraced values like month = july, which the BibTeX parsers reject as
	undefined strings.  Put braces around every bare word value at the top level of the entry,
	turning month names into numbers."""
	out = []
	depth = 0
	in_quotes = False
	field_start = 0
	i = 0
	n = len(bibtex_str)
	while i < n:
		c = bibtex_str[i]
		if c == '"' and depth == 1:
			in_quotes = not in_quotes
		elif not in_quotes and c == '{':
			depth += 1
		elif not in_quotes and c == '}':
			depth -= 1
		if depth == 1 and not in_quotes and c in ',{':
			field_start = len(out) +1
		if depth == 1 and not in_quotes and c == '=':
			out.append(c)
			i += 1
			while i < n and bibtex_str[i] in ' \t\r\n':
				out.append(bibtex_str[i])
				i += 1
			j = i
			while j < n and (bibtex_str[j].isalnum() or bibtex_str[j] in '_.-'):
				j += 1
			word = bibtex_str[i:j]
			if word and word[0].isalpha():
				field = "".join(out[field_start:]).split('=')[0].strip().lower()
				if field == "month" and word[:3].lower() in MONTHS:
					word = MONTHS[word[:3].lower()]
				out.append("{" +word +"}")
				i = j
			continue
		out.append(c)
		i += 1
	return "".join(out)

def set_cite_key(bibtex_str, cite_key):
	return re.sub(r"@(\w+)\s*\{[^,\n]*,", lambda m: "@" +m.group(1).lower() +"{" +cite_key +",", bibtex_str, count=1)

def entry_type_of(bibtex_str):
	m = re.match(r"\s*@(\w+)", bibtex_str)
	return m.group(1).lower() if m else ""

def add_field(bibtex_str, field, value):
	"""Add field = {value} to a single-entry BibTeX string (after the cite key line)."""
	return re.sub(r"(@\w+\s*\{[^,\n]*,)", lambda m: m.group(1) +f"\n  {field} = {{{value}}},", bibtex_str, count=1)

# -------------------------------
# Main routine
# -------------------------------

def bib_get_entries_openalex(bibfile, author_id, years, outputfile):
	"""author_id: ORCID or OpenAlex author id.
	years > 0: search the last `years` years.  years <= 0: search from |years| years before the most
	recent entry previously found by OpenAlex (all years if there is none)."""

	tbparser = BibTexParser(common_strings=True)
	tbparser.alt_dict['url'] = 'url'	# this prevents change 'url' to 'link'
	tbparser.expect_multiple_parse = True
	with open(bibfile, encoding='utf-8') as bibtex_file:
		bib_database = bibtexparser.load(bibtex_file, tbparser)
	entries = bib_database.entries
	bib_entry_ids = make_bibtex_id_list(entries)

	OpenAlexYear = max((getyear(entry) for entry in entries if OPENALEX_FIELD in entry), default=1900)	# Set starting year for search
	if years > 0:
		begin_year = date.today().year - years
	else:
		begin_year = OpenAlexYear +years

	api_key = get_api_key()
	author = openalex_get(f"/authors/orcid:{author_id}", {}, api_key)
	
	if not author:
		print(f"Could not find author {author_id} in OpenAlex")
		return
	author_oa_id = short_id(author.get("id"))
	surnames = known_surnames(author)
	institutions = known_institutions(author)

	works = get_works(author_oa_id, begin_year, api_key)
	changed = False
	for work in works:
		work_oa_id = short_id(work.get("id"))
		year = work.get("publication_year")
		if not year or int(year) < begin_year:
			continue
		if (work.get("type") or "").lower() in SKIP_TYPES or work.get("is_retracted"):
			continue
		title = work.get("title") or work.get("display_name")
		if not title:
			continue

		doi = work.get("doi")
		if doi:
			doi = re.sub(r"^https?://(dx\.)?doi\.org/", "", doi).lower()
		title_id = make_title_id(re.sub(r"<[^>]+>", "", title), str(year))

		# Skip entries already in the .bib (by DOI, then title+year); remember the OpenAlex id on them
		match = None
		for i, entry_title_id, entry_doi in bib_entry_ids:
			if (doi is not None and doi == entry_doi) or title_id == entry_title_id:
				match = i
				break
		if match is not None:
			if OPENALEX_FIELD not in entries[match]:
				entries[match][OPENALEX_FIELD] = work_oa_id
				changed = True
			if doi is not None and not (entries[match].get('doi') or entries[match].get('DOI')):
				print(f"Adding DOI {doi} to existing entry {entries[match].get('ID')}")
				entries[match]['doi'] = doi
				changed = True
			continue

		raw_name, doubts = author_match(work, author_oa_id, surnames, institutions)

		# New entry
		# Prefer the publisher's BibTeX for the DOI; fall back to building one from the OpenAlex record
		new_entry = bibtex_entry(work, title_id)
		if doi is not None:
			doi_entry = doi_bibtex(doi)
			if doi_entry and not (entry_type_of(doi_entry) == "misc" and entry_type_of(new_entry) != "misc"):
				new_entry = brace_bare_values(set_cite_key(doi_entry, title_id))
				if not re.search(r"\bdoi\s*=", new_entry, re.IGNORECASE):
					new_entry = add_field(new_entry, "doi", doi)
		try:
			completer = BibtexAutocomplete()
			completer.load_string(new_entry)
			completer.autocomplete()
			bibtex_str = completer.write_string()[0]
		except Exception as exc:
			print(f"bibtexautocomplete could not complete this entry ({exc}); using it as is")
			bibtex_str = new_entry
		bibtex_str = bibtex_str2latex(bibtex_str)
		bibtex_str = add_field(bibtex_str, OPENALEX_FIELD, work_oa_id)
		print(bibtex_str)
		print(f"OpenAlex matched the author to the name \"{raw_name}\" on this paper (https://openalex.org/{work_oa_id})")
		for doubt in doubts:
			print("WARNING: " +doubt +"; this may be a namesake's paper.")

		if not global_prefs.quiet:
			print('Is this entry yours, correct, and ready to be added?\nOnce an entry is added any future changes must be done manually.')
			YN = input('Y/N? ')
			if YN.upper() != 'Y':
				continue
		elif doubts:
			print("Skipped in quiet mode; run without -q to review it")
			continue

		nbefore = len(bib_database.entries)
		bib_database = bibtexparser.loads(bibtex_str, tbparser)
		if global_prefs.quiet:
			for entry in entries[nbefore:]:
				entry['status'] = 'new'  # added without review in quiet mode; far_web_app acknowledges it
		# so a preprint and the published version found in the same run are not both added
		changed = True

	if changed or outputfile != bibfile:
		writer = BibTexWriter()
		writer.order_entries_by = None
		with open(outputfile, 'w', encoding='utf-8') as thebibfile:
			thebibfile.write(bibtexparser.dumps(bib_database, writer))

	#cleanup
	for file in ['dump.text', 'btac.bib']:
		try:
			os.remove(file)
		except OSError:
			pass


if __name__ == "__main__":
	parser = argparse.ArgumentParser(description='This script adds new publications from OpenAlex to a BibTeX file.')
	parser.add_argument('-o', '--output', default="scholarship1.bib", help='The name of the output file.')
	parser.add_argument('-y', '--years', default=1, type=int, help='N>0: search the last N years; N<=0: search from |N| years before the last OpenAlex entry in the .bib file')
	parser.add_argument('-a', '--author_id', required=True, help='ORCID or OpenAlex author id (e.g. A5023888391) of the author')
	parser.add_argument('bibfile', help='The .bib file to add entries to.')
	args = parser.parse_args()

	bib_get_entries_openalex(args.bibfile, args.author_id, args.years, args.output)
