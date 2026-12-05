#! /usr/bin/env python3

# Python code to output service data in nice latex table

# import modules
import pandas as pd
import os
import sys
import argparse
import re
import io
from datetime import date

from .stringprotect import str2latex
from .stringprotect import years2range
from . import global_prefs

def parse_date(value):
	"""(timestamp, has_day) for a date cell, or None if it is blank or not a date.  A text cell
	written as mm/yyyy (09/2023), mm/yy (09/23) or yyyy-mm has no day; other text (09/15/2023,
	09/15/23) has one.  Two-digit years are 2000 + yy.  An Excel
	date cell always holds a day, so it counts as having one unless it is the 1st (Excel stores a
	typed 9/2023 as 9/1/2023); type a text 09/01/2023 to print a 1st."""
	if value is None or (not isinstance(value,str) and pd.isna(value)):
		return(None)
	if isinstance(value,str):
		text = value.strip()
		match = re.fullmatch(r'(\d{1,2})/(\d{4}|\d{2})',text) or re.fullmatch(r'(\d{4})-(\d{1,2})',text)
		if match:
			first, second = match.groups()
			month, year = (first, second) if '/' in text else (second, first)
			if len(year) == 2:
				year = 2000 +int(year)
			try:
				return(pd.Timestamp(int(year),int(month),1),False)
			except ValueError:
				return(None)
		stamp = pd.to_datetime(text,errors='coerce')
		return(None if pd.isna(stamp) else (stamp,True))
	stamp = pd.to_datetime(value,errors='coerce')
	if pd.isna(stamp):
		return(None)
	return(stamp,stamp.day != 1)

def format_date(stamp,has_day):
	"""mm/dd/yyyy if the date has a day, else mm/yyyy"""
	return(stamp.strftime("%m/%d/%Y" if has_day else "%m/%Y"))

def date_period(start,end,ongoing,start_day=False,end_day=False):
	"""string for a dated row: 09/2023, 09/15/2023, 09/2023 -- 05/2025 or 09/2023 -- present"""
	if ongoing:
		return(format_date(start,start_day) +" -- present")
	if format_date(start,start_day) == format_date(end,end_day) or (not start_day and not end_day and (end.year,end.month) == (start.year,start.month)):
		return(format_date(start,start_day))
	return(format_date(start,start_day) +" -- " +format_date(end,end_day))

def parse_period(start_value,end_value):
	"""(start, end, period string) for Start Date / End Date cell values, or None if there is no
	valid Start Date.  End Date blank means a one-time event on the Start Date; End Date "present"
	or "current" means ongoing (end = today).  Dates print with the day only if they have one (see parse_date)."""
	parsed_start = parse_date(start_value)
	if parsed_start is None:
		return(None)
	start, start_day = parsed_start
	ongoing = isinstance(end_value,str) and end_value.strip().lower() in ("present","current")
	if ongoing:
		return(start,pd.Timestamp(date.today()),date_period(start,None,True,start_day))
	parsed_end = parse_date(end_value)
	end, end_day = parsed_end if parsed_end is not None else (start, start_day)
	return(start,end,date_period(start,end,False,start_day,end_day))

def expand_dated_rows(source_data,year_column='Calendar Year'):
	"""Rows with a Start Date (optional Start Date / End Date columns) become one row per calendar
	year they cover (in year_column), so they group and count like the year-based rows.  See
	parse_period for blank and "present"/"current" End Dates.  Each row gets Period (e.g. 09/2023 -- 05/2025,
	empty for rows without a Start Date) and PeriodStart."""
	source_data = source_data.copy()
	source_data['Period'] = ""
	source_data['PeriodStart'] = pd.NaT
	if 'Start Date' not in source_data.columns:
		return(source_data)

	end_column = source_data['End Date'] if 'End Date' in source_data.columns else pd.Series(None,index=source_data.index,dtype=object)
	rows = []
	for (index, row), end_value in zip(source_data.iterrows(),end_column):
		parsed = parse_period(row['Start Date'],end_value)
		if parsed is None:
			rows.append(row)
			continue
		start, end, period = parsed
		for year in range(start.year,max(end.year,start.year)+1):
			new = row.copy()
			new[year_column] = year
			if 'Term' in new.index and pd.isna(new['Term']):
				new['Term'] = ""
			new['Period'] = period
			new['PeriodStart'] = start
			rows.append(new)
	return(pd.DataFrame(rows).reset_index(drop=True))

def read_service_data(inputfile,years,ExcludeColumn=None):
	"""Read the Data sheet of a service-style excel file (Description, Type, Term, Calendar Year,
	optional Position, Organization, Start Date, End Date) and keep only the last [years] years.
	Rows with a Start Date are expanded into one row per calendar year (see expand_dated_rows).
	Returns None if the file can't be read."""
	try:
		source_data = pd.read_excel(inputfile,sheet_name="Data")
		if ExcludeColumn is not None and ExcludeColumn in source_data.columns:
			source_data = source_data[source_data[ExcludeColumn] != True]
	except OSError:
		print("Could not open/read file: " + inputfile)
		return(None)

	source_data = expand_dated_rows(source_data)

	if years > 0:
		today = date.today()
		year = today.year
		begin_year = year - years
		source_data = source_data[pd.to_numeric(source_data['Calendar Year'],errors='coerce') >= begin_year]

	source_data = source_data.copy()
	source_data['Type'] = source_data['Type'].str.strip()
	# Position and Organization are part of the grouping in write_service_entries; files without
	# them (e.g. professional development) get empty ones, and blanks are kept (pivot_table drops
	# NaN keys)
	for column in ['Position','Organization']:
		if column not in source_data.columns:
			source_data[column] = ""
		source_data[column] = source_data[column].fillna("").astype(str).str.strip()
	return(source_data)

def write_service_entries(f,source_data,name,max_rows=-1,macro='serviceentry'):
	"""Write one line per activity of one Type, most recent first.  Returns the number of rows written.
	Rows with the same Description but a different Position or Organization are separate entries.
	For LaTeX each line is \\<macro>{years}{description}{position}{organization}{dates} from the
	Position and Organization columns (empty if the file has none); dates holds the periods of
	the rows that have a Start Date, oldest first (e.g. 09/2023 -- 05/2025, 04/2026 -- present),
	and is empty for Term/Calendar Year rows.  The layout of that macro is set in
	LaTeXStyles/EntryFormats.sty and can be changed with \\renewcommand.  Pandoc does not read .sty
	files, so for pandoc the plain \\entry* line is written instead."""
	# one row per (Description, Position, Organization) with a column per Calendar Year holding the
	# number of terms in that year; columns are looked up by name so the column order doesn't matter
	index_columns = ['Type','Description','Position','Organization']
	table = source_data[source_data.Type == name].pivot_table(columns='Calendar Year', values='Term', index=index_columns, aggfunc='count', observed=False)
	table = table.fillna(0)
	year_columns = list(table.columns)  # ascending
	df = table.reset_index()
	nrows = df.shape[0]
	if nrows == 0:
		return(0)

	# the years with at least one term, and the latest of them for sorting
	df['years_list'] = [[year for year in year_columns if row[year] > 0] for _, row in df.iterrows()]
	df['maxyear'] = [years_list[-1] if years_list else 0 for years_list in df['years_list']]

	# periods of the dated rows for each entry, oldest first, and the latest Start Date for sorting
	periods = {}
	latest = {}
	dated = source_data[(source_data.Type == name) & (source_data['Period'] != "")]
	for key, group in dated.groupby(index_columns,sort=False):
		group = group.drop_duplicates(subset=['Period']).sort_values(by='PeriodStart')
		periods[key] = ", ".join(group['Period'])
		latest[key] = group['PeriodStart'].max()

	# most recent year first; within a year, newest Start Date first (entries without dates after
	# the dated ones), then by Description
	df['latest'] = pd.to_datetime([latest.get(tuple(row[c] for c in index_columns),pd.NaT) for _, row in df.iterrows()])
	df.sort_values(by=["maxyear","latest","Description"],inplace=True,ascending=[False,False,True],na_position='last')
	df.reset_index(drop=True,inplace=True)

	if max_rows > 0 and nrows > max_rows:
		nrows = max_rows

	for count in range(nrows):
		row = df.loc[count]
		date_string = years2range(row['years_list'])
		dates = periods.get(tuple(row[c] for c in index_columns),"")
		if global_prefs.usePandoc:
			f.write("\\entry*[" +date_string +"] " +str2latex(row['Description']) +"\n")
		else:
			f.write("\\" +macro +"{" +date_string +"}{" +str2latex(row['Description']) +"}{" +str2latex(row['Position']) +"}{" +str2latex(row['Organization']) +"}{" +dates +"}\n")
	return(nrows)

def order_types(types,type_order="",default_order=None):
	"""Order the Type values found in the data.  type_order is the <Section>TypeOrder entry of
	make_cv.cfg (ServiceTypeOrder, ProfDevelopmentTypeOrder, ...): a comma-separated list (e.g.
	Professional, University, Department) gives the order; blank uses default_order if there is one.
	"Alpha", a blank entry with no default_order, or a list that is missing any Type found in the
	data sorts all the Types alphabetically."""
	types = [t for t in dict.fromkeys(types) if isinstance(t,str) and t.strip() != ""]
	alpha = sorted(types,key=str.lower)
	type_order = "" if type_order is None else str(type_order).strip()
	if type_order.lower() == 'alpha':
		return(alpha)
	listed = [t.strip() for t in type_order.split(',') if t.strip() != ""] if type_order else (default_order or [])
	missing = [t for t in types if t not in listed]
	if missing:
		if listed and not global_prefs.quiet:
			print("Type order ignored, listing the Types alphabetically: not in the list: " +", ".join(missing))
		return(alpha)
	return([t for t in listed if t in types])

def service2latex(f,years,inputfile,max_rows=-1,ExcludeColumn=None,macro='serviceentry',type_order=""):
	"""Write the body of a rubric with all service activities: a \\subrubric for each Type followed
	by its entries (no \\subrubric when there is only one Type).  The Types are ordered by
	order_types (type_order is ServiceTypeOrder or ProfDevelopmentTypeOrder in make_cv.cfg).  The \\begin{rubric}{title} wrapper
	is supplied by \\makerubricbody in cv.tex."""
	source_data = read_service_data(inputfile,years,ExcludeColumn)
	if source_data is None or source_data.shape[0] == 0:
		return(0)

	totalrows = 0
	sections = []  # (Type, entries) for each Type with at least one entry
	for type_name in order_types(source_data.Type,type_order):
		entries = io.StringIO()
		nrows = write_service_entries(entries,source_data,type_name,max_rows=max_rows,macro=macro)
		if nrows > 0:
			sections.append((type_name,entries.getvalue()))
		totalrows += nrows
	for type_name, entries in sections:
		if len(sections) > 1:
			f.write("\\subrubric{" +type_name +"}\n")
		f.write(entries)
	return(totalrows)

def type2filename(type_name):
	"""File-name stem for a Type: letters and digits only (e.g. 'Committee Work' -> 'CommitteeWork')"""
	return(re.sub(r'[^A-Za-z0-9]', '', type_name))

def service2latex_separate(table_dir,stem,years,inputfile,max_rows=-1,ExcludeColumn=None,macro='serviceentry',type_order=""):
	"""Write the entries of each Type to its own rubric-body file <table_dir>/<stem>_<Type>.tex
	(no \\begin{rubric}, no \\subrubric).  Type names are reduced to letters and digits for the file name.
	Also writes <table_dir>/<stem>-types.tex, which defines \\servicetypelist as the list of the files
	written, e.g. {Professional}=Service_Professional,{Committee Work}=Service_CommitteeWork, so a cv.tex
	can find every Type (CAPTE.sty uses it for \\capteotherservice), in the order set by type_order.
	Returns the total number of rows written."""
	source_data = read_service_data(inputfile,years,ExcludeColumn)
	written = []
	totalrows = 0
	if source_data is None or source_data.shape[0] == 0:
		write_type_list(table_dir,stem,written)
		return(0)

	for type_name in order_types(source_data.Type,type_order):
		if type2filename(type_name) == "":
			continue
		filename = os.path.join(table_dir,stem +"_" +type2filename(type_name) +".tex")
		with open(filename,'w') as f:
			nrows = write_service_entries(f,source_data,type_name,max_rows=max_rows,macro=macro)
		if nrows == 0:
			os.remove(filename)
		else:
			written.append((type_name,stem +"_" +type2filename(type_name)))
		totalrows += nrows
	write_type_list(table_dir,stem,written)
	return(totalrows)

def write_type_list(table_dir,stem,written):
	"""Write <table_dir>/<stem>-types.tex defining \\servicetypelist as {Type}=<file stem> pairs.
	The '-' keeps it from clashing with a <stem>_<Type>.tex file."""
	with open(os.path.join(table_dir,stem +"-types.tex"),'w') as f:
		f.write("% Service Types written by make_cv: {Type}=<file in this folder, without .tex>\n")
		f.write("\\def\\servicetypelist{" +",".join("{" +str2latex(type_name) +"}=" +filestem for type_name, filestem in written) +"}\n")

if __name__ == "__main__":
	parser = argparse.ArgumentParser(description='This script outputs service data to a latex table that shows a list of service activities in the last [YEARS] years')
	parser.add_argument('-y', '--years',default="0",type=int,help='the number of years to output, default is all')
	parser.add_argument('-a', '--append', action='store_const',const="a",default="w")
	parser.add_argument('inputfile',help='the input excel file name')           
	parser.add_argument('outputfile',help='the output latex table name')
	args = parser.parse_args()
	
	f = open(args.outputfile, args.append) # file to write
	nrows = service2latex(f,args.years,args.inputfile)
	f.close()
	
	if (nrows == 0):
		os.remove(args.outputfile)
