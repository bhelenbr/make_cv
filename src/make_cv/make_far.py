#!/usr/bin/env python
# Script to create cv
# must be executed from Faculty/CV folder
# script folder must be in path

import os
import re
import sys
import subprocess
import glob
import pandas as pd
import platform
import shutil
import configparser
import argparse
import warnings
from pathlib import Path

from .bib2latex_far import bib2latex_far

from .make_cv import make_cv_tables
from .make_cv import typeset
from .make_cv import add_default_args
from .make_cv import process_default_args
from .make_cv import read_args

from .UR2latex_far import UR2latex_far
from .personal_awards2latex_far import personal_awards2latex_far
from .student_awards2latex_far import student_awards2latex_far
from .service2latex_far import service2latex_far
from .teaching2latex_far import teaching2latex_far
from .teaching2latex_short import teaching2latex_short
from .advising2latex_far import advising2latex_far	
from .externalwork2latex import externalwork2latex_far

from . import global_prefs

def make_far_tables(config,table_dir):
	# default to writing entire history
	years = config.getint('years')
	
	make_cv_tables(config,table_dir)
	
	# override faculty source to be relative to CV folder
	faculty_source = config['data_dir']

	# Personal Awards
	if config.getboolean('PersonalAwards'):
		print('Updating personal awards table')
		fpawards = open(table_dir +os.sep +'PersonalAwards.tex', 'w') # file to write
		filename = os.path.join(faculty_source,config['PersonalAwardsFile'])
		nrows = personal_awards2latex_far(fpawards,years,filename)
		fpawards.close()
		if not(nrows):
			os.remove(table_dir+os.sep +'PersonalAwards.tex')
	
	# Student Awards
	if config.getboolean('StudentAwards'):
		print('Updating student awards table')
		fsawards = open(table_dir +os.sep +'StudentAwards.tex', 'w') # file to write
		filename = os.path.join(faculty_source,config['StudentAwardsFile'])
		nrows = student_awards2latex_far(fsawards,years,filename)	
		fsawards.close()
		if not(nrows):
			os.remove(table_dir+os.sep +'StudentAwards.tex')
	
	# Service Activities
	if config.getboolean('Service'):
		print('Updating service table')
		fservice = open(table_dir +os.sep +'Service.tex', 'w') # file to write
		filename = os.path.join(faculty_source,config['ServiceFile'])
		nrows = service2latex_far(fservice,years,filename)	
		fservice.close()
		if not(nrows):
			os.remove(table_dir+os.sep +'Service.tex')
	
	# Professional Development
	if config.getboolean('ProfDevelopment'):
		print('Updating professional development table')
		fprof_development = open(table_dir +os.sep +'ProfDevelopment.tex', 'w') # file to write
		filename = os.path.join(faculty_source,config['ProfDevelopmentFile'])
		nrows = service2latex_far(fprof_development,years,filename)	
		fprof_development.close()
		if not(nrows):
			os.remove(table_dir+os.sep +'ProfDevelopment.tex')

	# Consulting and Clinical Work: FAR tables instead of the CV entries
	for name in ['Consulting','ClinicalWork']:
		if config.getboolean(name,fallback=True) and name +'File' in config.keys():
			filename = os.path.join(faculty_source,config[name +'File'])
			if os.path.isfile(filename):
				print('Updating ' +name +' table')
				with open(table_dir +os.sep +name +'.tex', 'w') as fext:
					nrows = externalwork2latex_far(fext,years,filename)
				if not(nrows):
					os.remove(table_dir +os.sep +name +'.tex')

	# Undergraduate Advising Counts
	filename = faculty_source +os.sep +"Service" +os.sep + "advisee counts.xlsx"
	if Path(filename).is_file():
		print('Updating advisee counts')
		df = pd.read_excel(filename,skiprows=0)
		nadvisees = df["Count"].iloc[-1]
		fadv = open(table_dir +os.sep +'AdviseeCounts.tex', 'w') # file to write
		fadv.write("Current undergraduate advisees: " +str(nadvisees) +" \\par\n")
		fadv.close()

	#Undergraduate Advising Evaluations
	filename = faculty_source +os.sep +"Service" +os.sep + "advising evaluation data.xlsx"
	if Path(filename).is_file():
		print('Updating advisee evals')
		f = open(table_dir +os.sep +'AdvisingEvals.tex', 'w') # file to write
		advising2latex_far(f,years,filename,private=False)
		f.close()
		
	filename = faculty_source +os.sep +"Proposals & Grants" +os.sep + "expenditures.xlsx"
	# Expenditures
	if Path(filename).is_file():
		print('Updating expenditures')
		df = pd.read_excel(filename,skiprows=0)
		expenditures = df["Expenditure"].iloc[-1]
		indirect = df["Indirect"].iloc[-1]
		tuition = df["Tuition"].iloc[-1]
		recovery = df["Salary Recovery"].iloc[-1]
		year = df["Year"].iloc[-1]
		f = open(table_dir +os.sep +'Expenditures.tex', 'w') # file to write
		f.write(f"{year}: expenditures \\${expenditures:.2f}, indirect \\${indirect:.2f}, tuition \\${tuition:.2f}, salary recovery \\${recovery:.2f} \\par\n")
		f.close()
		
	# Prospective Visit Counts
	filename = faculty_source +os.sep +"Service" +os.sep + "prospective visit data.xlsx"
	if Path(filename).is_file():
		print('Updating prospective visit counts')
		df = pd.read_excel(filename,skiprows=0)
		nvisits = df["Visits"].iloc[-1]
		napps = df["Applications"].iloc[-1]
		nadmits = df["Admits"].iloc[-1]
		ndeposits = df["Deposits"].iloc[-1]
		nyear = df["Year"].iloc[-1]
		f = open(table_dir +os.sep +'ProspectiveVisits.tex', 'w') # file to write
		f.write(f"Prospective visits in {nyear}: {nvisits} with {napps} applications and {nadmits} admits and {ndeposits} deposits \\par\n")
		f.close()
	
	# Undergraduate Research
	if config.getboolean('UndergradResearch'):
		print('Updating undergraduate research table')
		fur = open(table_dir +os.sep +'UndergradResearch.tex', 'w') # file to write
		filename = os.path.join(faculty_source,config['UndergradResearchFile'])
		nrows = UR2latex_far(fur,years,filename)	
		fur.close()
		if not(nrows):
			os.remove(table_dir +os.sep +'UndergradResearch.tex')
	
	# Teaching
	if config.getboolean('Teaching'):
		print('Updating teaching table')
		fteaching = open(table_dir +os.sep +'Teaching.tex', 'w') # file to write
		filename = os.path.join(faculty_source,config['TeachingFile'])
		hide_evals = config.getboolean('HideTeachingEvals')
		if config.getboolean('ShortTeachingTable'):
			nrows = teaching2latex_short(fteaching,years,filename,private=hide_evals)
		else:
			nrows = teaching2latex_far(fteaching,years,filename,sortbycourse=False,private=hide_evals)
		fteaching.close()
		if not(nrows):
			os.remove(table_dir+os.sep +'Teaching.tex')

def pandoc_bib(config,table_dir):
	"""Write a copy of the .bib with the student markers spelled out for pandoc.

	\\gs and \\us are defined in LaTeXStyles/BibModifications.sty, which pandoc
	never reads, so citeproc drops them. The copy replaces them with + and *
	(or removes them if IncludeStudentMarkers is false). Passing it with
	--bibliography overrides the \\addbibresource in the .tex file."""
	bibfile = os.path.join(config['data_dir'],config['ScholarshipFile'])
	if not Path(bibfile).is_file():
		return None
	if config.getboolean('IncludeStudentMarkers',fallback=True):
		gs, us = '\\textsuperscript{+}', '\\textsuperscript{*}'
	else:
		gs, us = '', ''
	with open(bibfile,encoding='utf-8') as f:
		text = f.read()
	text = re.sub(r'\\gs(?![A-Za-z])(\{\})?',lambda m: gs,text)
	text = re.sub(r'\\us(?![A-Za-z])(\{\})?',lambda m: us,text)
	outfile = os.path.join(table_dir,'scholarship_pandoc.bib')
	with open(outfile,'w',encoding='utf-8') as f:
		f.write(text)
	return outfile

def _brace_group(text,i):
	"""Return (contents, index after the closing brace) of the {...} group
	starting at text[i] (skipping blanks), or None if there isn't one."""
	while i < len(text) and text[i] in ' \t\n':
		i += 1
	if i >= len(text) or text[i] != '{':
		return None
	depth = 0
	j = i
	while j < len(text):
		c = text[j]
		if c == '\\':
			j += 2
			continue
		if c == '{':
			depth += 1
		elif c == '}':
			depth -= 1
			if depth == 0:
				return text[i+1:j], j+1
		j += 1
	return None

def resolve_file_checks(text):
	"""Expand \\IfFileExists{file}{yes}{no} before the text goes to pandoc.

	pandoc's LaTeX reader drops \\IfFileExists and both of its branches, so
	the FAR_docx template could not leave out a heading whose table file was
	not written (make_far deletes a table file when it has no entries).
	Here each test is decided by whether the file exists, relative to the
	current folder, with or without .tex added, as LaTeX does."""
	out = []
	pos = 0
	pattern = re.compile(r'(?<!\\)\\IfFileExists(?![A-Za-z])')
	while True:
		m = pattern.search(text,pos)
		if m is None:
			out.append(text[pos:])
			break
		# leave the command alone if it is on a commented-out line
		linestart = text.rfind('\n',0,m.start()) +1
		if re.search(r'(?<!\\)%',text[linestart:m.start()]):
			out.append(text[pos:m.end()])
			pos = m.end()
			continue
		args = []
		i = m.end()
		for k in range(3):
			group = _brace_group(text,i)
			if group is None:
				break
			args.append(group[0])
			i = group[1]
		if len(args) < 3:
			out.append(text[pos:m.end()])
			pos = m.end()
			continue
		fname = args[0].strip()
		exists = os.path.isfile(fname) or os.path.isfile(fname +'.tex')
		out.append(text[pos:m.start()])
		out.append(resolve_file_checks(args[1] if exists else args[2]))
		pos = i
	return ''.join(out)

def main(argv = None):
	warnings.filterwarnings('ignore', category=UserWarning, module='openpyxl')
	parser = argparse.ArgumentParser(description='This script creates a far using python and LaTeX plus provided data')
	add_default_args(parser)
	parser.add_argument('-p','--pandoc', help='Create a .docx far using pandoc', action='store_true')

	[configuration,args] = read_args(parser,argv)
	config = configuration['CV']
	process_default_args(config,args)
	global_prefs.usePandoc = (args.pandoc or config.getboolean('UsePandoc'))

	stem = config['LaTexFile'][:-4]
	folder = "Tables_" +stem
	make_far_tables(config,folder)

	if global_prefs.usePandoc:
		docxfile = config['LaTexFile'][0:-4] +".docx"
		command = ['pandoc','--citeproc','--csl=no-bib-full.csl','--toc']
		bibfile = pandoc_bib(config,folder)
		if bibfile is not None:
			command += ['--bibliography=' +bibfile]
		with open(config['LaTexFile'],encoding='utf-8') as f:
			text = resolve_file_checks(f.read())
		subprocess.run(command +['-f','latex','-o',docxfile],input=text,encoding='utf-8',check=True)
	else:
		if "verbose" in config.keys() and config.getboolean("verbose"):
			typeset(config,stem,['xelatex',config['LaTexFile']])
		else:
			typeset(config,stem,['xelatex','-interaction=batchmode',config['LaTexFile']])

if __name__ == "__main__":
	main()

