#! /usr/bin/env python3

# Python code to create latex form of Undergraduate Research Data - for the three most recent 3 years
# First argument is excel file to read (including path), and second argument is what you want to name output file, as .tex

# import modules
from datetime import date
import pandas as pd
import os
import argparse

from .stringprotect import str2latex
from . import global_prefs
from .stringprotect import abbreviate_name_list
from .teaching2latex_far import terms

def UR2latex_far(f,years,inputfile):
	source = inputfile # file to read
	try:
		df = pd.read_excel(source,sheet_name="Data")
	except OSError:
		print("Could not open/read file: " + source)
		return 0

	df.fillna('',inplace=True)
	if years > 0:
		today = date.today()
		year = today.year
		begin_year = year - years
		df = df[(df['Calendar Year'] >= begin_year)]
		
	# Newest year first; within a year the later term (by its position in
	# teaching2latex_far.terms) first; blank or unlisted terms last.
	term_order = {name.lower(): num for num, name in terms}
	df['_term_order'] = df['Term'].apply(lambda t: term_order.get(str(t).strip().lower(), -1))
	df.sort_values(by=['Calendar Year','_term_order'], inplace=True, ascending = [False,False])
	df.reset_index(inplace=True)
	
	nrows = df.shape[0]
	if (nrows > 0):	
		f.write("\\begin{" + global_prefs.table_env() + "}{\\linewidth}{>{\\rownum}rXll}\n & Name: Title  & Program & Term \\\\\n\\hline\n")
		count = 0
		newline=""
		while count < nrows:
			f.write(newline)
			f.write(" & " +abbreviate_name_list(df.loc[count,"Students"])+": " +str2latex(df.loc[count,"Title"]) + " & " +df.loc[count,"Program Type"] + " & " +df.loc[count,"Term"] +" " +str(df.loc[count,"Calendar Year"]))
			newline="\\\\\n"
			count += 1
		f.write("\n\\end{" + global_prefs.table_env() + "}\n")
		
	return(nrows)

if __name__ == "__main__":
	parser = argparse.ArgumentParser(description='This script outputs undergraduate research data to a latex table that shows the last [YEARS] years')
	parser.add_argument('-y', '--years',default="3",type=int,help='the number of years to output')
	parser.add_argument('-a', '--append', action='store_const',const="a",default="w")
	parser.add_argument('inputfile',help='the input excel file name')           
	parser.add_argument('outputfile',help='the output latex table name')
	args = parser.parse_args()
	
	f = open(args.outputfile, args.append) # file to write
	nrows = UR2latex_far(f,args.years,args.inputfile)
	f.close()
	
	if (nrows == 0):
		os.remove(args.outputfile)