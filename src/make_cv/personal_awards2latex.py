#! /usr/bin/env python3

# Python code to scatter Undergraduate research data to faculty folders
# First argument is file to scatter, second argument is Faculty 
# scatter <file to scatter> <Faculty folder> 
# import modules
import pandas as pd
import os
import sys
import argparse

from datetime import date

from .stringprotect import str2latex
from .stringprotect import years2range
from . import global_prefs

names = ["Department","School","University","Professional","Community"]

def personal_awards2latex(f,years,inputfile,max_rows=-1,ExcludeColumn=None):
	source = inputfile # file to read
	try:
		source_data = pd.read_excel(source,sheet_name="Data")
		if ExcludeColumn is not None and ExcludeColumn in source_data.columns:
			source_data = source_data[source_data[ExcludeColumn] != True]
	except OSError:
		print("Could not open/read file: " + source)
		return(0)

	if 'Organization' not in source_data.columns:
		source_data['Organization'] = ""
	source_data['Organization'] = source_data['Organization'].fillna("").astype(str).str.strip()
	
	if years > 0:
		today = date.today()
		year = today.year
		begin_year = year - years
		source_data = source_data[(source_data['Year'] >= begin_year)]
		if source_data.shape[0] == 0:
			return(0)
	
	#table = source_data.pivot_table(columns=['Year'], values=['Year'], index=['Type', 'Title'], aggfunc={'Year': 'count'},observed=False)
	
	total = 0
	for name in names:
		table = source_data[source_data.Type == name].pivot_table(columns=['Year'], values=['Year'], index=['Type', 'Title', 'Organization'], aggfunc={'Year': 'count'},observed=False)
		df = table.reset_index()
		df = df.fillna(0)
		#print(df)
		#print(df.columns)
		nrows = df.shape[0]
		ncols = df.shape[1]

		df['years_list'] = [[year for year in year_columns if row[year] > 0] for _, row in df.iterrows()]
		df['maxyear'] = [years_list[-1] if years_list else 0 for years_list in df['years_list']]
		df.sort_values(by=["maxyear","Title",'Organization'],inplace=True,ascending=[False,True,True])
		df.reset_index()
		
		if max_rows > 0 and nrows > max_rows:
			nrows = max_rows
			
		total += nrows
		if nrows > 0: 
			f.write("\\subrubric{" +name +"}\n")
			count = 0
			while count < nrows:
				row = df.loc[count]
				# make date string from the actual years with entries
				date_string = years2range(row['years_list'])
				# \awardentry{years}{title}{type}: layout set in LaTeXStyles/EntryFormats.sty (pandoc gets the plain \entry*)
				if global_prefs.usePandoc:
					if row['Organization'] != "":
						f.write("\\entry*[" +date_string +"]" +str2latex(row['Title'])+ ", " +str2latex(row['Organization'])+ "\n")
					else:
						f.write("\\entry*[" +date_string +"]" +str2latex(row['Title'])+ "\n")
				else:
					f.write("\\awardentry{" +date_string +"}{" +str2latex(row['Title']) +"}{" +name +"}{" +str2latex(row['Organization']) + "}\n")
				count += 1
	return(total)
	
if __name__ == "__main__":
	parser = argparse.ArgumentParser(description='This script outputs personal awards data to a latex table for awards received in the last [YEARS] years')
	parser.add_argument('-y', '--years',default="3",type=int,help='the number of years to output, default is all')
	parser.add_argument('-a', '--append', action='store_const',const="a",default="w")
	parser.add_argument('inputfile',help='the input excel file name')           
	parser.add_argument('outputfile',help='the output latex table name')
	args = parser.parse_args()
	
	f = open(args.outputfile, args.append) # file to write
	nrows = personal_awards2latex(f,args.years,args.inputfile)
	f.close()
	
	if (nrows == 0):
		os.remove(args.outputfile)