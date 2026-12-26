#!/usr/bin/env python3
import json
from scholarly import scholarly
from scholarly import ProxyGenerator

import bibtexparser
from bibtexparser.bwriter import BibTexWriter
from bibtexparser.bibdatabase import BibDatabase
from bibtexparser.customization import convert_to_unicode
from bibtexparser.bparser import BibTexParser

import re
import string

import argparse

from make_cv.bib_get_entries_google import _bib_add_citations_google

# pip3 install scholarly
# pip3 uninstall urllib3
# pip3 install 'urllib3<=2'

from .bib_get_entries_orcid import make_bibtex_id_list
from .bib_get_entries_orcid import make_title_id
from .bib_get_entries_google import get_google_scholar_data


def bib_add_citations_google(bibfile,author_id,outputfile,scraper_id=None):
	author = get_google_scholar_data(author_id,scraper_id)
	_bib_add_citations_google(bibfile,author,outputfile)

if __name__ == "__main__":
	parser = argparse.ArgumentParser(description='This script adds citations counts to a bib file')
	parser.add_argument('-o', '--output',default="scholarship1.bib",help='the name of the output file')
	parser.add_argument('bibfile',help='the .bib file to add the citations to')
	parser.add_argument('-a', '--author_id',default="",help='the google scholar id for the author. If not provided it will look for a file titled "google_id" in the current working directory')
	parser.add_argument('-s', '--scraperID',help='A scraper ID in case Google Scholar is blocking requests')          
	args = parser.parse_args()
	
	if (not args.author_id):
		with open("google_id") as google_file:
			args.author_id = google_file.readline().strip('\n\r')
	
	bib_add_citations_google(args.bibfile,args.author_id,args.output,args.scraperID)
