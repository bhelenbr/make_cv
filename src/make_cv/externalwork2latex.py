#! /usr/bin/env python3

# Outputs consulting or clinical work data (External Work/consulting data.xlsx,
# External Work/clinical work data.xlsx) as LaTeX: CV entries (\consultingentry,
# \clinicalworkentry) or a FAR table.
#
# The Data sheet has the columns
#   Title, Workplace, Address, Supervisor, Hours/Week, Start Date, End Date, Description
# Dates are read as for service (service2latex.parse_period): mm/yyyy, mm/dd/yyyy or an Excel
# date; a blank End Date means only the Start Date (a one-time job); "present" or "current"
# means the work is still going on.

import os
import argparse
from datetime import date

import pandas as pd

from .stringprotect import str2latex
from .service2latex import parse_period
from . import global_prefs

columns = ['Title','Workplace','Address','Supervisor','Hours/Week','Start Date','End Date','Description']

def _text(value):
	if value is None or (not isinstance(value,str) and pd.isna(value)):
		return ""
	return str(value).strip()

def _hours(value):
	"""Hours/Week as written: 6.0 -> 6, 2.5 -> 2.5, text as typed"""
	if value is None or (not isinstance(value,str) and pd.isna(value)):
		return ""
	try:
		number = float(value)
	except (TypeError, ValueError):
		return str(value).strip()
	return '{:g}'.format(number)

def read_external_work(inputfile,years=-1,ExcludeColumn=None):
	"""Rows of the Data sheet, newest Start Date first, with 'Period' (e.g. 09/2023 -- present,
	empty without a valid Start Date).  With years > 0 only the work that went on during the last
	[years] years is kept (rows without a valid Start Date are always kept).
	Returns an empty DataFrame if the file can't be read."""
	try:
		df = pd.read_excel(inputfile,sheet_name="Data")
	except (OSError, ValueError):
		print("Could not open/read file: " + inputfile)
		return pd.DataFrame(columns=columns +['Period'])
	if ExcludeColumn is not None and ExcludeColumn in df.columns:
		df = df[df[ExcludeColumn] != True]
	for col in columns:
		if col not in df.columns:
			df[col] = None
	df = df[[_text(t) != "" for t in df['Title']]].copy()

	periods = []
	starts = []
	ends = []
	for _, row in df.iterrows():
		end = row['End Date']
		if isinstance(end,str) and end.strip() == "":
			end = None
		parsed = parse_period(row['Start Date'],end)
		if parsed is None:
			periods.append("")
			starts.append(pd.NaT)
			ends.append(pd.NaT)
		else:
			starts.append(parsed[0])
			ends.append(parsed[1])
			periods.append(parsed[2])
	df['Period'] = periods
	df['PeriodStart'] = pd.to_datetime(starts)
	df['PeriodEnd'] = pd.to_datetime(ends)

	if years > 0:
		begin_year = date.today().year - years
		df = df[df['PeriodEnd'].isna() | (df['PeriodEnd'].dt.year >= begin_year)]

	df = df.sort_values(by=['PeriodStart','Title'],ascending=[False,True],na_position='last')
	return df.reset_index(drop=True)

def externalwork2latex(f,years,inputfile,macro='consultingentry',max_rows=-1,ExcludeColumn=None):
	"""CV entries, one per row, newest first.  For LaTeX each line is
	\\<macro>{dates}{title}{workplace}{address}{supervisor}{hours per week}{description};
	the layout is set in LaTeXStyles/EntryFormats.sty.  Pandoc does not read .sty files, so for
	pandoc the plain \\entry* line is written instead.  Returns the number of rows written."""
	df = read_external_work(inputfile,years,ExcludeColumn)
	nrows = df.shape[0]
	if max_rows > 0 and nrows > max_rows:
		nrows = max_rows
	for count in range(nrows):
		row = df.loc[count]
		fields = [str2latex(_text(row[c])) for c in ['Title','Workplace','Address','Supervisor']]
		hours = str2latex(_hours(row['Hours/Week']))
		description = str2latex(_text(row['Description']))
		if global_prefs.usePandoc:
			text = ", ".join(x for x in fields[0:3] if x)
			if fields[3]:
				text += " (Supervisor: " +fields[3] +")"
			if hours:
				text += ", " +hours +" hours/week"
			if description:
				text += ". " +description
			f.write("\\entry*[" +row['Period'] +"] " +text +"\n")
		else:
			f.write("\\" +macro +"{" +row['Period'] +"}{" +"}{".join(fields) +"}{" +hours +"}{" +description +"}\n")
	return nrows

def externalwork2latex_far(f,years,inputfile,max_rows=-1):
	"""FAR table: Dates | Title | Workplace (name, address, supervisor) | Hours/Week | Description,
	newest first.  Returns the number of rows written."""
	df = read_external_work(inputfile,years)
	nrows = df.shape[0]
	if max_rows > 0 and nrows > max_rows:
		nrows = max_rows
	if nrows == 0:
		return 0
	f.write("\\begin{" + global_prefs.table_env() + "}{\\linewidth}{llXlX}\nDates & Title & Workplace & Hours/Week & Description \\\\\n\\hline\n")
	newline = ""
	for count in range(nrows):
		row = df.loc[count]
		workplace = ", ".join(x for x in [str2latex(_text(row['Workplace'])),str2latex(_text(row['Address']))] if x)
		supervisor = str2latex(_text(row['Supervisor']))
		if supervisor:
			workplace += ("; " if workplace else "") +"Supervisor: " +supervisor
		f.write(newline)
		f.write(row['Period'] +" & " +str2latex(_text(row['Title'])) +" & " +workplace +" & " +str2latex(_hours(row['Hours/Week'])) +" & " +str2latex(_text(row['Description'])))
		newline = "\\\\\n"
	f.write("\n\\end{" + global_prefs.table_env() + "}\n")
	return nrows

if __name__ == "__main__":
	parser = argparse.ArgumentParser(description='This script outputs consulting or clinical work data to a latex file for the last [YEARS] years')
	parser.add_argument('-y', '--years',default="-1",type=int,help='the number of years to output')
	parser.add_argument('-m', '--macro',default='consultingentry',help='the entry macro (consultingentry or clinicalworkentry)')
	parser.add_argument('--far', help='write a FAR table instead of CV entries', action='store_true')
	parser.add_argument('-p', '--pandoc', help='write LaTeX that pandoc can convert to .docx', action='store_true')
	parser.add_argument('inputfile',help='the input excel file name')
	parser.add_argument('outputfile',help='the output latex file name')
	args = parser.parse_args()
	global_prefs.usePandoc = args.pandoc

	with open(args.outputfile,'w') as f:
		if args.far:
			nrows = externalwork2latex_far(f,args.years,args.inputfile)
		else:
			nrows = externalwork2latex(f,args.years,args.inputfile,macro=args.macro)
	if nrows == 0:
		os.remove(args.outputfile)
