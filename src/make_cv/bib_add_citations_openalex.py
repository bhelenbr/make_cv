#!/usr/bin/env python3
# Update the citation counts in a .bib file from OpenAlex (https://openalex.org).
# The author is looked up by ORCID or OpenAlex author id, the same way bib_get_entries_openalex does.
# Each OpenAlex work is matched to a .bib entry by its "openalex" field, then DOI, then title+year.
import argparse

import bibtexparser
from bibtexparser.bwriter import BibTexWriter
from bibtexparser.bparser import BibTexParser

from .bib_get_entries_orcid import make_bibtex_id_list
from .bib_get_entries_orcid import make_title_id
from .bib_get_entries_openalex import get_api_key, get_works, short_id, openalex_get, OPENALEX_FIELD

import re

def bib_add_citations_openalex(bibfile, author_id, outputfile):
	api_key = get_api_key()
	author = openalex_get(f"/authors/orcid:{author_id}", {}, api_key)
	if not author:
		print(f"Could not find author {author_id} in OpenAlex")
		return
	author_oa_id = short_id(author.get("id"))
	works = get_works(author_oa_id, 0, api_key)
	if not works:
		print("No works found for this author in OpenAlex")
		return

	# Load bibfile
	tbparser = BibTexParser(common_strings=True)
	tbparser.homogenize_fields = False
	tbparser.alt_dict['url'] = 'url'    # this prevents change 'url' to 'link'
	with open(bibfile, encoding='utf-8') as bibtex_file:
		bib_database = bibtexparser.load(bibtex_file, tbparser)
	entries = bib_database.entries

	# Create list of existing index, title ids, and dois
	titles = make_bibtex_id_list(entries)

	# Create list of OpenAlex work ids if they exist
	openalex_ids = [entry.get(OPENALEX_FIELD) for entry in entries]

	nupdated = 0
	for work in works:
		ncites = work.get("cited_by_count") or 0
		if int(ncites) < 1:
			continue
		work_id = short_id(work.get("id"))
		title = work.get("title") or work.get("display_name") or ""
		year = work.get("publication_year")

		# First try to match by OpenAlex work id
		indices = [i for i, x in enumerate(openalex_ids) if x == work_id]

		# Then by doi
		if len(indices) != 1 and work.get("doi"):
			doi = re.sub(r"^https?://(dx\.)?doi\.org/", "", work["doi"]).lower()
			indices = [i for i, _, d in titles if d == doi]

		# Then by title and year
		if len(indices) != 1 and title and year:
			title_id = make_title_id(re.sub(r"<[^>]+>", "", title), str(year))
			indices = [i for i, x, _ in titles if x == title_id]
			if len(indices) > 1:
				# try to tell them apart by volume
				vol = (work.get("biblio") or {}).get("volume")
				indices = [i for i in indices if vol and entries[i].get("volume") == vol]
				if len(indices) != 1:
					print('couldnt find unique match for ' +title +' ' +str(year) +' ' +work_id)
					continue

		if len(indices) != 1:
			continue

		entry = entries[indices[0]]
		# Don't overwrite an id that belongs to a different OpenAlex record of the same paper
		if OPENALEX_FIELD not in entry:
			entry[OPENALEX_FIELD] = work_id
			openalex_ids[indices[0]] = work_id
		elif entry[OPENALEX_FIELD] != work_id:
			# two OpenAlex records (e.g. preprint and article) matched one entry; keep the larger count
			if int(entry.get('citations', '0') or 0) >= int(ncites):
				continue
		entry['citations'] = str(ncites)
		nupdated += 1

	print(f"Updated citation counts for {nupdated} entries from OpenAlex")

	writer = BibTexWriter()
	writer.order_entries_by = None
	with open(outputfile, 'w', encoding='utf-8') as thebibfile:
		thebibfile.write(bibtexparser.dumps(bib_database, writer))

if __name__ == "__main__":
	parser = argparse.ArgumentParser(description='This script adds OpenAlex citation counts to a bib file')
	parser.add_argument('-o', '--output', default="scholarship1.bib", help='the name of the output file')
	parser.add_argument('bibfile', help='the .bib file to add the citations to')
	parser.add_argument('-a', '--author_id', required=True, help='ORCID or OpenAlex author id (e.g. A5023888391) of the author')
	args = parser.parse_args()

	bib_add_citations_openalex(args.bibfile, args.author_id, args.output)
