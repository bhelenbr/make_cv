#! /usr/bin/env python3

# Python code to scatter Undergraduate research data to faculty folders
# First argument is file to scatter, second argument is Faculty 
# scatter <file to scatter> <Faculty folder> 

# import modules
import pandas as pd
import os
import sys
from datetime import date

from .stringprotect import str2latex
from .stringprotect import abbreviate_name_list
from . import global_prefs
from .service2latex import parse_date, format_date
import argparse

def add_award_dates(source_data):
	"""Optional Date column: adds Dates (mm/yyyy or mm/dd/yyyy, see parse_date; empty without a Date)
	and DateValue (for sorting), and fills a blank Year from the Date.  Year becomes numeric."""
	source_data = source_data.copy()
	source_data['Dates'] = ""
	source_data['DateValue'] = pd.NaT
	if 'Date' in source_data.columns:
		parsed = [parse_date(value) for value in source_data['Date']]
		dates = pd.Series([p[0] if p is not None else pd.NaT for p in parsed],index=source_data.index,dtype='datetime64[ns]')
		source_data['DateValue'] = dates
		source_data['Dates'] = [format_date(*p) if p is not None else "" for p in parsed]
		years = pd.to_numeric(source_data['Year'],errors='coerce') if 'Year' in source_data.columns else pd.Series(float('nan'),index=source_data.index)
		source_data['Year'] = years.where(years.notna(),dates.dt.year)
	source_data['Year'] = pd.to_numeric(source_data['Year'],errors='coerce')
	source_data = source_data[source_data['Year'].notna()]
	source_data['Year'] = source_data['Year'].astype(int)
	return(source_data)

def student_awards2latex(f,years,inputfile,max_rows=-1,ExcludeColumn=None):
	source = inputfile # file to read
	try:
		source_data = pd.read_excel(source,sheet_name="Data")
		if ExcludeColumn is not None and ExcludeColumn in source_data.columns:
			source_data = source_data[source_data[ExcludeColumn] != True]
	except OSError:
		print("Could not open/read file: " + source)
		return(0)

	source_data = add_award_dates(source_data)

	if years > 0:
		today = date.today()
		year = today.year
		begin_year = year - years
		source_data = source_data[(source_data['Year'] >= begin_year)]
		if source_data.shape[0] == 0:
			return(0)
	
	df = source_data.fillna(value={'Title': '', 'Student': ''}, inplace=True)
	df.sort_values(by=['Year','Title','Student'], inplace=True, ascending = [False,True,True])
	df.reset_index(drop=True,inplace=True)
	nrows = df.shape[0]
	
	if max_rows > 0 and nrows > max_rows:
		nrows = max_rows

	if (nrows > 0):
		#print(df.columns)

		count = 0
		while count < nrows:
			year_string = str(df.loc[count,"Year"])
			if year_string.endswith(".0"):
				year_string = year_string[:-2]
			# \studentawardentry{year}{title}{students}{dates}: layout set in LaTeXStyles/EntryFormats.sty (pandoc gets the plain \entry*)
			if global_prefs.usePandoc:
				f.write("\\entry*[" +str2latex(year_string) +"] {\\em " +str2latex(df.loc[count,"Title"]) + "} " +abbreviate_name_list(df.loc[count,"Student"]) +"\n")
			else:
				f.write("\\studentawardentry{" +str2latex(year_string) +"}{" +str2latex(df.loc[count,"Title"]) + "}{" +abbreviate_name_list(df.loc[count,"Student"]) +"}{" +df.loc[count,"Dates"] +"}\n")
			count += 1
	
	
	return(nrows)

if __name__ == "__main__":
	parser = argparse.ArgumentParser(description='This script outputs student awards data to a latex table for awards received in the last [YEARS] years')
	parser.add_argument('-y', '--years',default="0",type=int,help='the number of years to output, default is all')
	parser.add_argument('-a', '--append', action='store_const',const="a",default="w")
	parser.add_argument('inputfile',help='the input excel file name')           
	parser.add_argument('outputfile',help='the output latex table name')
	args = parser.parse_args()
	
	f = open(args.outputfile, args.append) # file to write
	nrows = student_awards2latex(f,args.years,args.inputfile)
	f.close()
	
	if (nrows == 0):
		os.remove(args.outputfile)