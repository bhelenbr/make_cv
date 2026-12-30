#!/usr/bin/env python
# Script to create cv
# must be executed from Faculty/CV folder
# script folder must be in path

import os
import sys
import subprocess
import glob
import pandas as pd
import platform
import shutil
import configparser
import argparse
import inspect
from pathlib import Path
import datetime
import warnings
import re
import pybliometrics
from git import Repo
from importlib import metadata

from make_cv.bib_add_citations_scopus import bib_add_citations_scopus

from .create_config import create_config
from .create_config import verify_config, load_personal_data
from .reviews2excel_wos import reviews2excel_wos
from .reviews2excel_orcid import reviews2excel_orcid
from .author_stats2latex import Google_stats2latex
from .author_stats2latex import Scopus_stats2latex
from .author_stats2latex import OpenAlex_stats2latex
from .bib_add_citations_google import bib_add_citations_google
from .bib_get_entries_google import bib_get_entries_google
from .bib_get_entries_orcid import bib_get_entries_orcid
from .bib_get_entries_scopus import bib_get_entries_scopus
from .bib_get_entries_openalex import bib_get_entries_openalex
from .bib_add_citations_openalex import bib_add_citations_openalex
from .bib_add_student_markers import bib_add_student_markers
from .bib_add_keywords import bib_add_keywords
from .grants2latex_far import grants2latex_far
from .props2latex_far import props2latex_far
from .UR2latex import UR2latex
from .bib2latex_far import bib2latex_far
from .thesis2latex_far import thesis2latex_far
from .thesis_committee2latex_far import thesis_committee2latex_far
from .externalwork2latex import externalwork2latex
from .personal_awards2latex import personal_awards2latex
from .student_awards2latex import student_awards2latex
from .service2latex import service2latex, service2latex_separate
from .reviews2latex_far import reviews2latex_far
from .teaching2latex_far import teaching2latex_far
from .teaching2latex_short import teaching2latex_short
from .copy_with_timestamp import copy_with_timestamp
from . import global_prefs
	
sections = global_prefs.pub_categories +global_prefs.other_sections

def getSectionVals(config,section):
	include = config.getboolean(section)
	if include is None:
		include = True;
	years = config.getint(section +'Years')
	if years is None:
		years = -1
	max_pubs = config.getint(section +'Count')
	if max_pubs is None:
		max_pubs = -1
	defaultyears = config.getint('Years')
	if years < 0:
		years = defaultyears
	return([include,years,max_pubs])
	
def make_cv_tables(config,table_dir):
	# override faculty source to be relative to CV folder
	faculty_source = config['data_dir']
	
	if not os.path.exists(table_dir):
		os.makedirs(table_dir)
	else:
		# remove all .tex files in table_dir
		for path in glob.glob(os.path.join(table_dir, '*.tex')):
			os.remove(path)

 	# Scholarly Works
	print('Updating scholarship tables')
	filename = os.path.join(faculty_source,config['ScholarshipFile'])
	if os.path.isfile(filename):
		for Statname in ['GoogleStats','ScopusStats','OpenAlexStats']:
			fpstats = open(table_dir +os.sep +Statname +'.tex', 'w') # file to write
			if Statname == 'GoogleStats':
				success = Google_stats2latex(fpstats,filename)
			elif Statname == 'ScopusStats':
				success = Scopus_stats2latex(fpstats,filename)
			elif Statname == 'OpenAlexStats':
				success = OpenAlex_stats2latex(fpstats,filename)
			fpstats.close()
			if not success:
				os.remove(table_dir +os.sep +Statname +'.tex')

		for name in global_prefs.pub_categories:
			[include,years,max_pubs] = getSectionVals(config,name)
			if include:
				# allow possibility of overriding category name 
				category = name
				if name +"Key" in config.keys():
					category = config[name +"Key"]
				with open(table_dir +os.sep +name +".tex", 'w') as fpubs:
					nrecords = bib2latex_far(fpubs,filename,[category],years=years,max_pubs=max_pubs)
				if not(nrecords > 0):
					os.remove(table_dir+os.sep +name +".tex")
	
	# Personal Awards
	[include,years,max_rows] = getSectionVals(config,'PersonalAwards')
	if include:
		print('Updating personal awards table')
		fpawards = open(table_dir +os.sep +'PersonalAwards.tex', 'w') # file to write
		filename = os.path.join(faculty_source,config['PersonalAwardsFile'])
		nrows = personal_awards2latex(fpawards,years,filename,max_rows=max_rows,ExcludeColumn=config['ExcludeColumn'],type_order=config.get('PersonalAwardsTypeOrder',''))
		fpawards.close()
		if not(nrows):
			os.remove(table_dir+os.sep +'PersonalAwards.tex')
	
	# Student Awards
	[include,years,max_rows] = getSectionVals(config,'StudentAwards')
	if include:
		print('Updating student awards table')
		fsawards = open(table_dir +os.sep +'StudentAwards.tex', 'w') # file to write
		filename = os.path.join(faculty_source,config['StudentAwardsFile'])
		nrows = student_awards2latex(fsawards,years,filename,max_rows=max_rows,ExcludeColumn=config['ExcludeColumn'])	
		fsawards.close()
		if not(nrows):
			os.remove(table_dir+os.sep +'StudentAwards.tex')
	
	# Service Activities
	[include,years,max_rows] = getSectionVals(config,'Service')
	if include:
		print('Updating service table')
		filename = os.path.join(faculty_source,config['ServiceFile'])
		if config.get('ServiceGroups','combined').strip().lower() == 'separate':
			# one file per Type: Service_<Type>.tex
			service2latex_separate(table_dir,'Service',years,filename,max_rows=max_rows,ExcludeColumn=config['ExcludeColumn'],type_order=config.get('ServiceTypeOrder',''))
		else:
			fservice = open(table_dir +os.sep +'Service.tex', 'w') # file to write
			nrows = service2latex(fservice,years,filename,max_rows=max_rows,ExcludeColumn=config['ExcludeColumn'],type_order=config.get('ServiceTypeOrder',''))	
			fservice.close()
			if not(nrows):
				os.remove(table_dir+os.sep +'Service.tex')

	# Professional Development
	[include,years,max_rows] = getSectionVals(config,'ProfDevelopment')	
	if include:
		print('Updating professional development table')
		fprof_development = open(table_dir +os.sep +'ProfDevelopment.tex', 'w') # file to write
		filename = os.path.join(faculty_source,config['ProfDevelopmentFile'])
		nrows = service2latex(fprof_development,years,filename,max_rows=max_rows,ExcludeColumn=config['ExcludeColumn'],macro='profdevelopmententry',type_order=config.get('ProfDevelopmentTypeOrder',''))	
		fprof_development.close()
		if not(nrows):
			os.remove(table_dir+os.sep +'ProfDevelopment.tex')

	# Consulting and Clinical Work (External Work folder); only when the file exists
	for name, macro in [('Consulting','consultingentry'),('ClinicalWork','clinicalworkentry')]:
		[include,years,max_rows] = getSectionVals(config,name)
		if include and name +'File' in config.keys():
			filename = os.path.join(faculty_source,config[name +'File'])
			if os.path.isfile(filename):
				print('Updating ' +name +' table')
				with open(table_dir +os.sep +name +'.tex', 'w') as fext:
					nrows = externalwork2latex(fext,years,filename,macro=macro,max_rows=max_rows,ExcludeColumn=config['ExcludeColumn'])
				if not(nrows):
					os.remove(table_dir +os.sep +name +'.tex')

	# Reviewing Activity
	[include,years,max_rows] = getSectionVals(config,'Reviews')	
	if include:
		print('Updating reviews table')
		freviews = open(table_dir +os.sep +'Reviews.tex', 'w') # file to write
		filename = os.path.join(faculty_source,config['ReviewsFile'])
		nrows = reviews2latex_far(freviews,years,filename,max_rows=max_rows)
		freviews.close()
		if not(nrows):
			os.remove(table_dir+os.sep +'Reviews.tex')
	
	# Graduate Advisees & Theses
	[include,years,max_rows] = getSectionVals(config,'GradAdvisees')
	[include_theses,years_theses,max_rows_theses] = getSectionVals(config,'Theses')
	if include:
		print('Updating graduate advisees table')
		fadvisees = open(table_dir +os.sep +'GradAdvisees.tex', 'w') # file to write
		filename1 = os.path.join(faculty_source,config['CurrentGradAdviseesFile'])
		filename2 = os.path.join(faculty_source,config['GradThesesFile'])
		if config.getboolean('SplitAdviseesAndTheses') or not include_theses:
			nrows = thesis2latex_far(fadvisees,years,filename1,"empty",max_rows=max_rows)
		else:
			nrows = thesis2latex_far(fadvisees,years,filename1,filename2,max_rows=max_rows)
		fadvisees.close()
		if not(nrows):
			os.remove(table_dir+os.sep +'GradAdvisees.tex')

	# Theses
	if include_theses and config.getboolean('SplitAdviseesAndTheses'):
		print('Updating graduate thesis table')
		fthesis = open(table_dir +os.sep +'Theses.tex', 'w') # file to write
		filename = os.path.join(faculty_source,config['GradThesesFile'])
		nrows = thesis2latex_far(fthesis,years,"empty",filename,max_rows=max_rows)
		fthesis.close()
		if not(nrows):
			os.remove(table_dir+os.sep +'Theses.tex')

	# Thesis Committees
	[include,years,max_rows] = getSectionVals(config,'ThesisCommittees')
	if include:
		filename = os.path.join(faculty_source,config['ThesisCommitteesFile'])
		if os.path.isfile(filename):
			print('Updating thesis committees table')
			fcommittees = open(table_dir +os.sep +'ThesisCommittees.tex', 'w') # file to write
			nrows = thesis_committee2latex_far(fcommittees,years,filename,max_rows=max_rows)
			fcommittees.close()
			if not(nrows):
				os.remove(table_dir+os.sep +'ThesisCommittees.tex')
	
	# Undergraduate Research
	[include,years,max_rows] = getSectionVals(config,'UndergradResearch')	
	if include:
		print('Updating undergraduate research table')
		fur = open(table_dir +os.sep +'UndergradResearch.tex', 'w') # file to write
		filename = os.path.join(faculty_source,config['UndergradResearchFile'])
		nrows = UR2latex(fur,years,filename,max_rows=max_rows)	
		fur.close()
		if not(nrows):
			os.remove(table_dir +os.sep +'UndergradResearch.tex')
	
	# Teaching
	[include,years,max_rows] = getSectionVals(config,'Teaching')	
	if include:
		print('Updating teaching table')
		fteaching = open(table_dir +os.sep +'Teaching.tex', 'w') # file to write
		filename = os.path.join(faculty_source,config['TeachingFile'])
		hide_evals = config.getboolean('HideTeachingEvals')
		if config.getboolean('ShortTeachingTable'):
			nrows = teaching2latex_short(fteaching,years,filename,private=hide_evals,ExcludeColumn=config['ExcludeColumn'])
		else:
			nrows = teaching2latex_far(fteaching,years,filename,sortbycourse=config.getboolean('SortTeachingByCourse'),private=hide_evals,ExcludeColumn=config['ExcludeColumn'])
		fteaching.close()
		if not(nrows):
			os.remove(table_dir+os.sep +'Teaching.tex')
	
	[include,years,max_rows] = getSectionVals(config,'Grants')	
	if include:
		print('Updating grants table')
		fgrants = open(table_dir +os.sep +'Grants.tex', 'w') # file to write
		filename = os.path.join(faculty_source,config['GrantsFile'])
		if not os.path.isfile(filename):
			print('Falling back to using Proposals file for Grants table')
			filename = os.path.join(faculty_source,config['ProposalsFile'])
		nrows = grants2latex_far(fgrants,years,filename,max_rows=max_rows,ExcludeColumn=config['ExcludeColumn'])
		fgrants.close()
		if not(nrows):
			os.remove(table_dir +os.sep +'Grants.tex')
	
	# Proposals
	[include,years,max_rows] = getSectionVals(config,'Proposals')	
	if include:
		print('Updating proposals table')
		fprops = open(table_dir +os.sep +'Proposals.tex', 'w') # file to write
		filename = os.path.join(faculty_source,config['ProposalsFile'])
		nrows = props2latex_far(fprops,years,filename,max_rows=max_rows)	
		fprops.close()
		if not(nrows):
			os.remove(table_dir +os.sep +'Proposals.tex')
	

def add_default_args(parser):
	parser.add_argument('-b','--begin', help='create default directory structure & files named <>',)
	parser.add_argument('-d','--data_dir', help='the name of root directory containing the data folders')
	parser.add_argument('-f','--configfile', default='make_cv.cfg', help='the configuration file, default is make_cv.cfg')
	parser.add_argument('-F','--file', help='override data file location in config file.  Format is NAME=<file name> where NAME can be: Scholarship, PersonalAwards, StudentAwards, Service, Reviews, CurrentGradAdvisees, GradTheses, ThesisCommittees, UndergradResearch, Teaching, Proposals, Grants, Consulting, ClinicalWork', action='append')
	parser.add_argument('-G','--GoogleID', help='GoogleID (used for finding new publications()')
	parser.add_argument('-g','--GetNewGoogleEntries', help='search for and add new entries to the .bib file. N>0: search last N years; N<0: search from |N| years prior to last Google publication in .bib onward', nargs='?', const='1')
	parser.add_argument('-I','--SearchForDOIs', help='search for and add missing DOIs to the .bib file',  choices=['true','false'])
	parser.add_argument('-c','--UpdateCitations', help='update citation counts',  choices=['false','Google','Scopus','OpenAlex'])
	parser.add_argument('-C','--IncludeCitationCounts', help='put citation counts in cv', choices=['true','false'])
	parser.add_argument('-m','--UpdateStudentMarkers', help='update the student author markers', choices=['true','false'])
	parser.add_argument('-M','--IncludeStudentMarkers', help='put student author markers in cv', choices=['true','false'])
	parser.add_argument('-E','--ExcludeColumn', help='Title of the column used to control what entries from service, personal awards, student awards, and teaching excel files are excluded from cv')
	parser.add_argument('-e','--Exclude', help='exclude section from cv', choices=sections,action='append')
	parser.add_argument('-T','--Timestamp', help='Include last update timestamp at the bottom of cv', nargs='?', const='true')
	parser.add_argument('-o','--GetNewOrcidEntries', help='search for and add new entries to the .bib file. N>0: search last N years; N<0: search from |N| years prior to last Orcid publication in .bib onward', nargs='?', const='1')
	parser.add_argument('-O','--ORCID', help='ORCID (used for finding new publications()')
	parser.add_argument('-S','--ScopusID', help='ScopusID (used for finding new publications()')
	parser.add_argument('-s','--GetNewScopusEntries', help='search for and add new entries to the .bib file. N>0: search last N years; N<0: search from |N| years prior to last Scopus publication in .bib onward', nargs='?', const='1')
	parser.add_argument('-a','--GetNewOpenAlexEntries', help='search for and add new entries to the .bib file from OpenAlex. N>0: search last N years; N<0: search from |N| years prior to last OpenAlex publication in .bib onward', nargs='?', const='1')
	parser.add_argument('-A','--OpenAlexID', help='OpenAlex author ID (e.g. A5023888391); if not given the ORCID is used to find the author in OpenAlex')
	parser.add_argument('-y','--years', help='number of years of data to include in tables',type=int)
	parser.add_argument('-n','--NoCleanUp', help='Don''t delete autogenerated LaTex files after typset', action='store_true')
	parser.add_argument('-v', '--verbose', help='Give verbose compilations output', action='store_true')
	parser.add_argument('-W','--WebScraperID', help='ScraperID (not necessary, but avoids Google blocking requests)')
	parser.add_argument('-w','--UseWebScraper', help='Use scraper to avoid blocking by Google',  choices=['true','false'])
	parser.add_argument('-q','--quiet', help='Import and classify citations without asking for guidance', action='store_true')

def read_args(parser,argv):
	if argv is None:
		args = parser.parse_args()
	else:
		args = parser.parse_args(argv)
		
		
	if args.begin is not None:
		# Set up file structure and exit
		if os.path.exists(args.begin):
			print("This directory already exists.  Please provide a different directory name")
			exit()
		else:
			Repo.clone_from("https://github.com/bhelenbr/make_cv_files.git",args.begin)

			# IDs will be kept in PersonalData/personal_data.txt rather than in the config files
			# Override google/orcid/scopus/scraper args to empty strings if not provided
			if args.GoogleID is None:
				args.GoogleID = ""
			if args.ORCID is None:
				args.ORCID = ""
			if args.ScopusID is None:
				args.ScopusID = ""
			if args.WebScraperID is None:
				args.WebScraperID = ""
			if args.OpenAlexID is None:
				args.OpenAlexID = ""

			# Create PersonalData/personal_data.txt in the new project
			dst = Path(args.begin)
			personal_dir = os.path.join(dst, 'make_cv', 'PersonalData')
			pfile = os.path.join(personal_dir, 'personal_data.txt')
			with open(pfile, 'w', encoding='utf-8') as pf:
				pf.write('# Personal data (IDs) for make_cv\n')
				pf.write(f'googleid = {args.GoogleID}\n')
				pf.write(f'webscraperid = {args.WebScraperID}\n')
				pf.write(f'scopusid = {args.ScopusID}\n')
				pf.write(f'orcid = {args.ORCID}\n')
				pf.write(f'openalexid = {args.OpenAlexID}\n')
			print('Directory created.  Now type "cd ' +args.begin +'/make_cv/CV" to change to that folder and type "make_cv" to create sample')
			exit()
		
	global_prefs.quiet = args.quiet
		
	configuration = configparser.ConfigParser()
	configuration.read(args.configfile)

	# Load personal data from bio_dir/personal_data.txt and inject into configuration
	configuration = load_personal_data(configuration)

	# verify configuration file
	ok = verify_config(configuration)
	if (not ok):
		print("Incomplete or Unreadable configuration file " +args.configfile +".\n") 
		if not global_prefs.quiet:
			YN = input('Would you like to update configuration file named ' +args.configfile +' [Y/N]?')
		else:
			YN = 'Y'
			print('Auto-updating configuration file named ' +args.configfile)

		if YN == 'Y' or YN =='y':
			# create_config drops the personal IDs, so carry them over to the new configuration
			ids = {k: configuration['DEFAULT'].get(k, '') for k in ('googleid', 'webscraperid', 'scopusid', 'orcid', 'openalexid')}
			configuration = create_config(args.configfile,configuration)
			for k, v in ids.items():
				if v:
					configuration['DEFAULT'][k] = v
			configuration = load_personal_data(configuration)
		else:
			print("Couldn't proceed due to Incomplete or Unreadable configuration file")
			exit(1)


	# Check command and file versions
	try:
		files_repo = Repo(configuration['CV']['data_dir'])
		files_tag = files_repo.git.tag('-l','--sort=v:refname')
		files_tag = files_tag.split('\n')[-1].split('-')[0]
	except:
		# Not a git folder
		files_tag = None


	try:
		cmd_root = Path(__file__).resolve().parents[2]
		cmd_repo = Repo(cmd_root)
		cmd_tag = cmd_repo.git.tag('-l','--sort=v:refname')
		cmd_tag = cmd_tag.split('\n')[-1].split('-')[0]
	except:
		cmd_tag = metadata.version("make_cv")


	if files_tag == None:
		print('Unable to verify compatibility command and data folder versions; no .git folder in data folder.')
	elif not cmd_tag == files_tag:
		print('Warning: Mismatch between command and folder file versions: ' +cmd_tag +', ' +files_tag)
		print('Please upgrade command: pip install --upgrade make_cv')
		print('Please upgrade files in data folder: git pull')

	return([configuration,args])

def process_default_args(config,args):
	# override config with command line arguments
	if args.data_dir is not None: config['data_dir'] = args.data_dir
	if args.GoogleID is not None: config['GoogleID'] = args.GoogleID
	if args.ORCID is not None: config['ORCID'] = args.ORCID
	if args.ScopusID is not None: config['ScopusID'] = args.ScopusID
	if args.OpenAlexID is not None: config['OpenAlexID'] = args.OpenAlexID
	if args.WebScraperID is not None: config['WebScraperID'] = args.WebScraperID
	if args.UseWebScraper is not None: config['UseScraper'] = args.UseWebScraper
	if args.UpdateCitations is not None: config['UpdateCitations'] = args.UpdateCitations
	if args.UpdateStudentMarkers is not None: config['UpdateStudentMarkers'] = args.UpdateStudentMarkers
	if args.GetNewGoogleEntries is not None: config['GetNewGoogleEntries'] = args.GetNewGoogleEntries
	if args.GetNewOrcidEntries is not None: config['GetNewOrcidEntries'] = args.GetNewOrcidEntries
	if args.GetNewScopusEntries is not None: config['GetNewScopusEntries'] = args.GetNewScopusEntries
	if args.GetNewOpenAlexEntries is not None: config['GetNewOpenAlexEntries'] = args.GetNewOpenAlexEntries
	if args.SearchForDOIs is not None: config['SearchForDOIs'] = args.SearchForDOIs
	if args.IncludeStudentMarkers is not None: config['IncludeStudentMarkers'] = args.IncludeStudentMarkers
	if args.IncludeCitationCounts is not None: config['IncludeCitationCounts'] = args.IncludeCitationCounts
	if args.ExcludeColumn is not None: config['ExcludeColumn'] = args.ExcludeColumn
	if args.Timestamp is not None: config['Timestamp'] = args.Timestamp
	if args.years is not None: config['Years'] = str(args.years)
	
	if args.NoCleanUp is True: 
		config['NoCleanUp'] = 'true'
	else:
		config['NoCleanUp'] = 'false'
		
	if args.verbose is True: 
		config['verbose'] = 'true'
	else:
		config['verbose'] = 'false'
	
	if args.Exclude is not None:
		for section in args.Exclude	:
			config[section] = 'false'
	
	if args.file is not None:
		for file in args.file:
			strings = file.split('=')
			if len(strings) == 2 and strings[0] in global_prefs.files.keys():
				config[strings[0]+'File'] = strings[1]
			else:
				print('Unable to parse filename ' + file)
				exit()
	
	
		
# 	argdict = vars(args)
# 	for file in files:
# 		if argdict[file+'File'] is not None: config[file+'File'] = argdict[file+'File']
# 		if argdict[file+'Folder'] is not None: config[file+'Folder'] = argdict[file+'Folder']
		
	# do the preprocessing stuff first
	faculty_source = config['data_dir']
	
	if config['UseWebScraper'] == 'false':
		webscraperID = None
	else:
		webscraperID = config['WebScraperID']
		
	scholarship_file = os.path.join(faculty_source,config['ScholarshipFile'])
		
	# convert a reviewing history json file from Web of Science
	reviewfile = config['ReviewsFile']
	json = os.path.join(faculty_source,reviewfile +'_wos.json')
	if os.path.exists(json):
		print('Converting json reviewing file')
		xls = os.path.join(faculty_source,reviewfile +'_wos.xlsx')
		reviews2excel_wos(json,xls)
		os.remove(json)

	# get reviewing history from Orcid
	if config.getint('GetNewOrcidEntries') != 0:
		if not (config['ORCID'] == ""):
			xls = os.path.join(faculty_source,reviewfile +'_orcid.xlsx')
			reviews2excel_orcid(config['ORCID'],xls)

	pybliometricsInit = False
	if config.getint('GetNewScopusEntries') != 0:
		if not (config['ScopusID'] == ""):
			print("Trying to find new .bib entries from Scopus")
			pybliometrics.init()
			pybliometricsInit = True
			filename = os.path.join(faculty_source,config['ScholarshipFile'])
			backup_path= os.path.join(faculty_source,'make_cv','Backups')
			copy_with_timestamp(filename, str(backup_path))
			nyears = int(config['GetNewScopusEntries'])
			bib_get_entries_scopus(filename,config['ScopusID'],nyears,filename)
		else:
			print("Can't get entries from Scopus without providing Scopus ID")

	if config.getint('GetNewOrcidEntries') != 0:
		if not (config['ORCID'] == ""):
			print("Trying to find new .bib entries from ORCID")
			filename = os.path.join(faculty_source,config['ScholarshipFile'])
			backup_path= os.path.join(faculty_source,'make_cv','Backups')
			copy_with_timestamp(filename, str(backup_path))
			nyears = int(config['GetNewOrcidEntries'])
			bib_get_entries_orcid(filename,config['ORCID'],nyears,filename)
		else:
			print("Can't get entries from ORCID without providing ORCID")

	if config.getint('GetNewOpenAlexEntries') != 0:
		# find the author in OpenAlex by OpenAlex author ID if given, otherwise by ORCID
		openalex_author = config['OpenAlexID'] if config['OpenAlexID'] != "" else config['ORCID']
		if not (openalex_author == ""):
			print("Trying to find new .bib entries from OpenAlex")
			filename = os.path.join(faculty_source,config['ScholarshipFile'])
			backup_path= os.path.join(faculty_source,'make_cv','Backups')
			copy_with_timestamp(filename, str(backup_path))
			nyears = int(config['GetNewOpenAlexEntries'])
			bib_get_entries_openalex(filename,openalex_author,nyears,filename)
		else:
			print("Can't get entries from OpenAlex without providing an ORCID or OpenAlex ID")

	if config.getint('GetNewGoogleEntries') != 0:
		if not (config['GoogleID'] == ""):
			print("Trying to find new .bib entries from Google Scholar")
			# read api key for uspto from .cache
			odp_file = os.path.join('~','.cache', 'odp_api_key.txt')
			if os.path.isfile(os.path.expanduser(odp_file)):
				with open(os.path.expanduser(odp_file), 'r') as f:
					global_prefs.odp_api_key = f.read().strip()
			else:
				print("USPTO's Open Data Portal API key not found in ~/.cache/odp_api_key.txt for looking up patent information from Google Scholar.")
				print("Follow the instructions here: https://data.uspto.gov/home")
				global_prefs.odp_api_key = input("Enter key and press Enter to continue... or hit enter to skip patent lookup\n")
				if global_prefs.odp_api_key != "":
					with open(os.path.expanduser(odp_file), 'w') as f:
						f.write(global_prefs.odp_api_key)
				else:
					global_prefs.odp_api_key = None

			filename = os.path.join(faculty_source,config['ScholarshipFile'])
			backup_path= os.path.join(faculty_source,'make_cv','Backups')
			copy_with_timestamp(filename, str(backup_path))
			nyears = int(config['GetNewGoogleEntries'])
			bib_get_entries_google(filename,config['GoogleID'],nyears,filename,webscraperID)
		else:
			print("Can't get entries from Google without providing Google ID")
	
	# add/update citations counts in .bib file	
	if config['UpdateCitations'].lower() == 'google':
		print("Updating citation counts using Google Scholar")
		if not config['GoogleID'] == "":
			filename = os.path.join(faculty_source,config['ScholarshipFile'])
			backup_path= os.path.join(faculty_source,'make_cv','Backups')
			copy_with_timestamp(filename, str(backup_path))
			bib_add_citations_google(filename,config['GoogleID'],filename,webscraperID)
		else:
			print("Can't update citations without providing Google ID")

	# add/update citations counts in .bib file	
	if config['UpdateCitations'].lower() == 'scopus':
		print("Updating citation counts using Scopus")
		if not config['ScopusID'] == "":
			if not (pybliometricsInit):
				pybliometrics.init()
			filename = os.path.join(faculty_source,config['ScholarshipFile'])
			backup_path= os.path.join(faculty_source,'make_cv','Backups')
			copy_with_timestamp(filename, str(backup_path))
			bib_add_citations_scopus(filename,config['ScopusID'],filename)
		else:
			print("Can't update citations without providing Scopus ID")

	# add/update citations counts in .bib file
	if config['UpdateCitations'].lower() == 'openalex':
		print("Updating citation counts using OpenAlex")
		openalex_author = config['OpenAlexID'] if config['OpenAlexID'] != "" else config['ORCID']
		if not openalex_author == "":
			filename = os.path.join(faculty_source,config['ScholarshipFile'])
			backup_path= os.path.join(faculty_source,'make_cv','Backups')
			copy_with_timestamp(filename, str(backup_path))
			bib_add_citations_openalex(filename,openalex_author,filename)
		else:
			print("Can't update citations from OpenAlex without providing an ORCID or OpenAlex ID")
		
	# add/update citations counts in .bib file	
	if config.getboolean('UpdateStudentMarkers'):
		print("Updating student markers in .bib file")
		filename = os.path.join(faculty_source,config['ScholarshipFile'])
		backup_path= os.path.join(faculty_source,'make_cv','Backups')
		copy_with_timestamp(filename, str(backup_path))
		cur_grads = os.path.join(faculty_source,config['CurrentGradAdviseesFile'])
		gradfile = os.path.join(faculty_source,config['GradThesesFile'])
		ugradfile = os.path.join(faculty_source,config['UndergradResearchFile'])
		bib_add_student_markers(100,ugradfile,gradfile,cur_grads,filename,filename)
		
	if config.getboolean('SearchForDOIs'):
		filename = os.path.join(faculty_source,config['ScholarshipFile'])
		backup_path= os.path.join(faculty_source,'make_cv','Backups')
		copy_with_timestamp(filename, str(backup_path))
		subprocess.run(["btac", "-i","-v","-c","doi","-m",filename])
		# I think btac deletes the comments from a .bib file so I need to add them back in?

	# Check for missing keywords in .bib file
	filename = os.path.join(faculty_source,config['ScholarshipFile'])
	if os.path.isfile(filename):
		print('Checking for .bib entries that are missing type specifiers')
		backup_path= os.path.join(faculty_source,'make_cv','Backups')
		bib_add_keywords(filename,filename,backup_dir=str(backup_path))

def add_timestamp_to_cv():
	# Get current timestamp
	current_time = datetime.datetime.now().strftime("%B %d, %Y")
	# Create timestamp in LaTeX format
	timestamp_tex = f"""
		% Add timestamp to bottom of CV
		\\vspace*{{\\fill}}
		\\begin{{center}}
		\\small
		Last updated: {current_time}
		\\end{{center}}
		"""
	
	# Write timestamp to a separate file
	with open('timestamp.tex', 'w') as f:
		f.write(timestamp_tex)
		
def latex_env():
	# TeX's default main memory (5,000,000 words) is too small for very long CVs:
	# biblatex keeps every .bbl entry in memory (~3M words for ~1300 entries) and a
	# long xltabular adds ~2.5k words per row while tabularx sizes its columns, giving
	# "TeX capacity exceeded, sorry [main memory size=5000000]".  kpathsea reads
	# extra_mem_bot/extra_mem_top from the environment, so enlarge memory for the
	# LaTeX runs without needing to rebuild formats.  A user's own setting wins.
	env = os.environ.copy()
	env.setdefault('extra_mem_bot', '10000000')
	env.setdefault('extra_mem_top', '5000000')
	return env

def typeset(config,filename,command):
	# Create exclusion file
	with open('exclusions.tex', 'w') as exclusions:
		#exclusions.write('\\makeatletter\n\\def\\input@path{{Tables_' +filename +'/}{' +config['bio_dir'] +'/}} % Add folder to file search path\n\\makeatother\n')
		#exclusions.write('\\def\\input@path{{' +config['bio_dir'] +'/}} % Add folder to file search path\n')
		exclusions.write('\\makeatletter\n')
		exclusions.write('\\def\\tabledir{Tables_' +filename +'}\n')
		exclusions.write('\\def\\biodir{' +config['bio_dir'] +'}\n')
		exclusions.write('\\makeatother\n')

		for section in sections:
			# \ifcsname: a LaTeXStyles folder older than the section has no boolean for it
			if not config.getboolean(section): exclusions.write('\\ifcsname if' +section +'\\endcsname\\setboolean{' +section +'}{false}\\fi\n')
		if not config.getboolean('IncludeCitationCounts'): exclusions.write('\\DeclareFieldFormat{citations}{}\n')
		if not config.getboolean('IncludeStudentMarkers'):
			exclusions.write('\\renewcommand{\\us}{}\n')
			exclusions.write('\\renewcommand{\\gs}{}\n')
		exclusions.write('\n')

		if not config.getboolean('GoogleStats'): exclusions.write('\\setboolean{GoogleStats}{false}\n')
		if not config.getboolean('ScopusStats'): exclusions.write('\\setboolean{ScopusStats}{false}\n')
		if not config.getboolean('OpenAlexStats'): exclusions.write('\\setboolean{OpenAlexStats}{false}\n')

	
	if "Timestamp" in config.keys() and config.getboolean("Timestamp"):
		# Create timestamp
		add_timestamp_to_cv()
	else:
		with open('timestamp.tex', 'w') as f:
			f.write('')

	with open('biblatex-dm.cfg', 'w') as configLatex:
		configLatex.write('\\DeclareDatamodelFields[type=field, datatype=integer, nullok=true]{citations}\n')
		configLatex.write('\\DeclareDatamodelEntryfields{citations}\n')
	
	env = latex_env()
	bcffile = filename +".bcf"
	pdffile = filename +".pdf"
	print("\ntypesetting pass 1\n")
	if "verbose" in config.keys() and config.getboolean("verbose"):
		print(command)
		subprocess.run(command,check=True,env=env) 
	else:
		subprocess.run(command,stdout=subprocess.DEVNULL,stderr=subprocess.STDOUT,check=True,env=env) 
	
	print("\ncreating bibliography\n")
	if os.path.exists(bcffile):
		subprocess.run(["biber", bcffile],check=True)
	else:
		print(f"{bcffile} not found, skipping biber") 
	
	print("\ntypesetting pass 2\n")
	subprocess.run(command,stdout=subprocess.DEVNULL,stderr=subprocess.STDOUT,env=env)
	print("Trying to delete " +filename +".pdf file.  If this gets stuck, delete " +filename +".pdf yourself and the compilation should continue")
	print("If it doesn't, hit ctrl-c, delete " +filename +".pdf and try again")
	while True:
		try:
			if os.path.exists(pdffile):
				os.remove(pdffile)
			break
		except OSError as err:
			continue
	print("\ntypesetting pass 3\n")
	ps = subprocess.run(command,env=env)
	
	# cleanup
	if "NoCleanUp" in config.keys() and not(config.getboolean("NoCleanUp")):
		for file in [filename +".aux",filename +".bbl",filename +".bcf",filename +".blg",filename +".log",filename +".out",filename +".run.xml","biblatex-dm.cfg",filename +".toc","exclusions.tex","timestamp.tex"]:
			try:
				os.remove(file)
			except OSError as err:
				pass


def main(argv = None):
	warnings.filterwarnings('ignore', category=UserWarning, module='openpyxl')
	parser = argparse.ArgumentParser(description='This script creates a cv using python and LaTeX plus provided data')
	add_default_args(parser)
	
	[configuration,args] = read_args(parser,argv)
	
	config = configuration['CV']
	process_default_args(config,args)
	
	stem = config['LaTexFile'][:-4]
	folder = "Tables_" +stem
	make_cv_tables(config,folder)
	if "verbose" in config.keys() and config.getboolean("verbose"):
		typeset(config,stem,['xelatex',config['LaTexFile']])
	else:
		typeset(config,stem,['xelatex','-interaction=batchmode',config['LaTexFile']])

if __name__ == "__main__":
	SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
	sys.path.append(os.path.dirname(SCRIPT_DIR))
	main()
