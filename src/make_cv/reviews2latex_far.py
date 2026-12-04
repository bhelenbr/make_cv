#! /usr/bin/env python3
# This script outputs reviewing data to a latex table
# that shows a list of journals reviewed for and the number of papers reviewed for each
# journal in the last 5 years
# 
# To run "reviews2latex_wos.py <filename> <outputname.txt>"

# import modules
import pandas as pd
import os
import sys
import argparse

from datetime import datetime
from datetime import date

from .stringprotect import str2latex
from . import global_prefs

def read_reviews(inputfile):
	source_wos = inputfile +"_wos.xlsx" # web of science data
	source_orcid = inputfile +"_orcid.xlsx" # orcid data
	source_user = inputfile +"_user.xlsx" # user data
	df1 = None
	if os.path.exists(source_wos):
		try:
			df1 = pd.read_excel(source_wos,header=0,sheet_name='Data')
			df1['source'] = 'Web of Science'
		except OSError:
			print("Error reading file: " + source_wos)
			return (None)
	elif os.path.exists(source_orcid):
		try:
			df1 = pd.read_excel(source_orcid,header=0,sheet_name='Data')
			df1['source'] = 'ORCID'
		except OSError:
			print("Error reading file: " + source_orcid)
			return (None)

	df_total = df1
	if os.path.exists(source_user):
		# append excel file 1 to 2 - creates new data file
		# with open(file_path3, encoding="latin-1") as f3:
		try:
			df2 = pd.read_excel(source_user,sheet_name='Data')
			df2['source'] = 'User'
			df_total = pd.concat([df1, df2]) if df1 is not None else df2
		except OSError:
			print("Error reading file: " + source_user)
			df_total = df1

	return(df_total)

def reviews2latex_far(f,years,inputfile,max_rows=-1):
	reviews = read_reviews(inputfile)
	if reviews is None:
		print("No reviews data found in " +inputfile)
		return(0)
	
	if years > 0:
		today = date.today()
		year = today.year
		begin_year = year - years
		reviews = reviews[reviews['Start'].apply(lambda x: x.year) >= begin_year]

	# Find start date
	yearmin = 3000
	for d in reviews["Start"]:
		year = d.year
		yearmin = min([year,yearmin])

	table = reviews.pivot_table(index=['Journal'], values=['Rounds'], aggfunc=('count','sum'),observed=False)
	table.reset_index(inplace=True)
	#print(table)
	
	nrows = table.shape[0] 
			
	if (nrows > 0):		
		table.columns=['Journal','Reviews','Rounds']
		
		# totals over all journals, before any truncation
		nreviews = table["Reviews"].sum()
		nrounds = table["Rounds"].sum()
		
		# keep the max_rows journals with the most reviews, listed alphabetically
		if max_rows > 0 and nrows > max_rows:
			nrows = max_rows
			table = table.sort_values(by=['Reviews'],ascending=False).head(nrows)
			table = table.sort_values(by=['Journal']).reset_index(drop=True)
		f.write("Reviewing activity since " +str(yearmin)+ ": " +str(nreviews) +" reviews (" +str(nrounds) +" total review rounds)\\par\\vspace\\baselineskip\n")

		if global_prefs.usePandoc:
			f.write("\\begin{" + global_prefs.table_env() + "}{\\linewidth}{Xl}\nJournal & Reviews(Rounds) \\\\ \\hline\n")
		else:
			f.write("\\begin{" + global_prefs.table_env() + "}{\\linewidth}{Xl}\nJournal & Reviews(Rounds) \\endfirsthead\n")
			f.write("\\multicolumn{2}{l}{\\conthead{Reviewing Activity}} \\endhead \\hline\n")

		count = 0
		while count < nrows:
			f.write(str2latex(table.loc[count,"Journal"]) + " & " +str(table.loc[count,"Reviews"]) +"(" +str(table.loc[count,"Rounds"]) +")" +"\\\\\n")
			count += 1
		f.write("\\end{" + global_prefs.table_env() + "}\n")
	return(nrows)
	
if __name__ == "__main__":
	parser = argparse.ArgumentParser(description='This script outputs reviewing data to a latex table in the last [YEARS] years')
	parser.add_argument('-y', '--years',default="0",type=int,help='the number of years to output, default is all')
	parser.add_argument('-a', '--append', action='store_const',const="a",default="w")
	parser.add_argument('inputfile',help='the input excel file name')           
	parser.add_argument('outputfile',help='the output latex table name')
	args = parser.parse_args()
	
	f = open(args.outputfile, args.append) # file to write
	nrows = reviews2latex_far(f,args.years,args.inputfile)
	f.close()
	
	if (nrows == 0):
		os.remove(args.outputfile)