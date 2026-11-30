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

def read_service_data(inputfile,years,ExcludeColumn=None):
	"""Read the Data sheet of a service-style excel file (Description, Type, Term, Calendar Year)
	and keep only the last [years] years.  Returns None if the file can't be read."""
	try:
		source_data = pd.read_excel(inputfile,sheet_name="Data")
		if ExcludeColumn is not None and ExcludeColumn in source_data.columns:
			source_data = source_data[source_data[ExcludeColumn] != True]
	except OSError:
		print("Could not open/read file: " + inputfile)
		return(None)

	if years > 0:
		today = date.today()
		year = today.year
		begin_year = year - years
		source_data = source_data[source_data['Calendar Year'].apply(lambda x: int(x)) >= begin_year]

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
	For LaTeX each line is \\<macro>{years}{description}{position}{organization} from the
	Position and Organization columns (empty if the file has none).  The layout of that macro is set in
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
	df.sort_values(by=["maxyear","Description"],inplace=True,ascending=[False,True])
	df.reset_index(drop=True,inplace=True)

	if max_rows > 0 and nrows > max_rows:
		nrows = max_rows

	for count in range(nrows):
		row = df.loc[count]
		date_string = years2range(row['years_list'])
		if global_prefs.usePandoc:
			f.write("\\entry*[" +date_string +"] " +str2latex(row['Description']) +"\n")
		else:
			f.write("\\" +macro +"{" +date_string +"}{" +str2latex(row['Description']) +"}{" +str2latex(row['Position']) +"}{" +str2latex(row['Organization']) +"}\n")
	return(nrows)

def service2latex(f,years,inputfile,max_rows=-1,ExcludeColumn=None,macro='serviceentry'):
	"""Write the body of a rubric with all service activities: a \\subrubric for each Type followed
	by its entries.  The \\begin{rubric}{title} wrapper is supplied by \\makerubricbody in cv.tex."""
	source_data = read_service_data(inputfile,years,ExcludeColumn)
	if source_data is None or source_data.shape[0] == 0:
		return(0)

	totalrows = 0
	for type_name in source_data.Type.unique():
		entries = io.StringIO()
		nrows = write_service_entries(entries,source_data,type_name,max_rows=max_rows,macro=macro)
		if nrows > 0:
			f.write("\\subrubric{" +type_name +"}\n")
			f.write(entries.getvalue())
		totalrows += nrows
	return(totalrows)

def type2filename(type_name):
	"""File-name stem for a Type: letters and digits only (e.g. 'Committee Work' -> 'CommitteeWork')"""
	return(re.sub(r'[^A-Za-z0-9]', '', type_name))

def service2latex_separate(table_dir,stem,years,inputfile,max_rows=-1,ExcludeColumn=None,macro='serviceentry'):
	"""Write the entries of each Type to its own rubric-body file <table_dir>/<stem>_<Type>.tex
	(no \\begin{rubric}, no \\subrubric).  Type names are reduced to letters and digits for the file name.
	Also writes <table_dir>/<stem>-types.tex, which defines \\servicetypelist as the list of the files
	written, e.g. {Professional}=Service_Professional,{Committee Work}=Service_CommitteeWork, so a cv.tex
	can find every Type (CAPTE.sty uses it for \\capteotherservice).
	Returns the total number of rows written."""
	source_data = read_service_data(inputfile,years,ExcludeColumn)
	written = []
	totalrows = 0
	if source_data is None or source_data.shape[0] == 0:
		write_type_list(table_dir,stem,written)
		return(0)

	for type_name in source_data.Type.unique():
		if not isinstance(type_name,str) or type2filename(type_name) == "":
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
