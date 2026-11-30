#! /usr/bin/env python3

# Python code to scatter Undergraduate research data to faculty folders
# First argument is file to scatter, second argument is Faculty 
# scatter <file to scatter> <Faculty folder> 
# import modules
import pandas as pd
import os
import sys
import argparse
import io

from datetime import date

from .stringprotect import str2latex
from .stringprotect import years2range
from . import global_prefs
from .student_awards2latex import add_award_dates
from .service2latex import order_types

# default order of the Types when PersonalAwardsTypeOrder in make_cv.cfg is blank (others follow)
names = ["Department","School","University","Professional","Community"]

def personal_awards2latex(f,years,inputfile,max_rows=-1,ExcludeColumn=None,type_order=""):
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
	# optional Date column (printed as mm/yyyy, or mm/dd/yyyy if it has a day); a blank Year comes from the Date
	source_data = add_award_dates(source_data)
	
	if years > 0:
		today = date.today()
		year = today.year
		begin_year = year - years
		source_data = source_data[(source_data['Year'] >= begin_year)]
		if source_data.shape[0] == 0:
			return(0)
	
	# dates string (e.g. 09/2023, 10/2024) for each award that has a Date
	dated = source_data[source_data['Dates'] != ""].sort_values(by='DateValue').drop_duplicates(subset=['Type','Title','Organization','Dates'])
	periods = dated.groupby(['Type','Title','Organization'])['Dates'].agg(", ".join).to_dict()

	#table = source_data.pivot_table(columns=['Year'], values=['Year'], index=['Type', 'Title'], aggfunc={'Year': 'count'},observed=False)
	
	total = 0
	sections = []  # (type name, entries) for each type with at least one award
	# Types in the order set by PersonalAwardsTypeOrder in make_cv.cfg (see service2latex.order_types)
	for name in order_types(source_data['Type'],type_order,default_order=names):
		table = source_data[source_data.Type == name].pivot_table(columns=['Year'], index=['Type', 'Title', 'Organization'], aggfunc='size',observed=False)
		df = table.reset_index()
		df = df.fillna(0)
		nrows = df.shape[0]

		year_columns = list(table.columns)  # ascending
		df['years_list'] = [[year for year in year_columns if row[year] > 0] for _, row in df.iterrows()]
		df['maxyear'] = [years_list[-1] if years_list else 0 for years_list in df['years_list']]
		df.sort_values(by=["maxyear","Title",'Organization'],inplace=True,ascending=[False,True,True])
		df.reset_index(inplace=True)
		
		if max_rows > 0 and nrows > max_rows:
			nrows = max_rows
			
		total += nrows
		if nrows > 0: 
			out = io.StringIO()
			sections.append((name,out))
			count = 0
			while count < nrows:
				row = df.loc[count]
				# make date string from the actual years with entries
				date_string = years2range(row['years_list'])
				dates = periods.get((row['Type'],row['Title'],row['Organization']),"")
				# \awardentry{years}{title}{organization}{dates}: layout set in LaTeXStyles/EntryFormats.sty (pandoc gets the plain \entry*)
				if global_prefs.usePandoc:
					if row['Organization'] != "":
						out.write("\\entry*[" +date_string +"]" +str2latex(row['Title'])+ ", " +str2latex(row['Organization'])+ "\n")
					else:
						out.write("\\entry*[" +date_string +"]" +str2latex(row['Title'])+ "\n")
				else:
					out.write("\\awardentry{" +date_string +"}{" +str2latex(row['Title']) +"}{" +str2latex(row['Organization']) +"}{" +dates + "}\n")
				count += 1

	# a \\subrubric heading for each type only when there is more than one type
	for name, out in sections:
		if len(sections) > 1:
			f.write("\\subrubric{" +name +"}\n")
		f.write(out.getvalue())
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