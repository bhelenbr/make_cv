#!/usr/bin/env python3

# import modules
import pandas as pd
import os
import sys
from datetime import date
import datetime as dt
import argparse

from .stringprotect import str2latex
from . import global_prefs

def dollars2latex(dollars):
	if dollars > 1000000:
		return("\\${:,.1f}M".format(dollars/1000000))
	elif dollars > 1000:
		return("\\${:,.0f}k".format(dollars/1000))
	else:
		return("\\${:,.0f}".format(dollars))


def grants2latex_far(f,years,inputfile,max_rows=-1,ExcludeColumn=None):
	try:
		props = pd.read_excel(inputfile,sheet_name="Data",header=0)
		if 'Total Cost' in props.columns:
			props['Total Cost'] = pd.to_numeric(props['Total Cost'], errors='coerce').fillna(0)
		else:
			props['Total Cost'] = 0
		# a blank (or non-numeric) Allocated Amt defaults to the Total Cost
		if 'Allocated Amt' in props.columns:
			props['Allocated Amt'] = pd.to_numeric(props['Allocated Amt'], errors='coerce').fillna(props['Total Cost'])
		else:
			props['Allocated Amt'] = props['Total Cost']
	except OSError:
		print("Could not open/read file: " + inputfile)
		return(0)
	
	# This allows us to either use a proposals file with a Y/N or a separate grants file that has similar columns but no Funded? column
	if not "Funded?" in props.columns:
		props["Funded?"] = "Y"
	props.fillna(value={"Sponsor": "", "Title": "", "Allocated Amt": 0, "Total Cost": 0, "Funded?": "N", "Begin Date": dt.datetime(1900,1,1),"End Date": dt.datetime(1900,1,1)},inplace=True)
	grants = props[props['Funded?'].str.match('Y')]
	
	total = grants["Total Cost"].sum()
	allocated = grants["Allocated Amt"].sum()

	if ExcludeColumn is not None and ExcludeColumn in props.columns:
		grants = grants[grants[ExcludeColumn] != True]

	if (not(grants.shape[0] > 0)):
		return(0)

	if years > 0:
		today = date.today()
		year = today.year
		begin_year = year - years	
		grants = grants[grants['End Date'].apply(lambda x: x.year) >= begin_year]
		
	grants = grants.sort_values(by=['Begin Date'],ascending = [False])
	grants.reset_index(inplace=True,drop=True)
	nrows = grants.shape[0]
	
	if max_rows > 0 and nrows > max_rows:
		nrows = max_rows

	if (nrows > 0):
		if global_prefs.usePandoc:
			# pandoc does not read .sty files, so write the finished table
			f.write("Personal Allocation: " +dollars2latex(allocated) +"  Total: " +dollars2latex(total)+"\n")
			f.write("\\begin{" + global_prefs.table_env() + "}{\\linewidth}{lXll}\n& Sponsor: Title & Alloc/Total & Dates  \\\\\n")
			count = 0
			newline=""
			while count < nrows:
				f.write(newline)
				f.write(str(count+1) +".")
				f.write(" & " +str2latex(grants.loc[count,"Sponsor"].upper())+": " +str2latex(grants.loc[count,"Title"]) + " & " + dollars2latex(grants.loc[count,"Allocated Amt"]) + "/" + dollars2latex(grants.loc[count,"Total Cost"]))
				f.write(" & " +grants.loc[count,"Begin Date"].strftime("%m/%Y") +"-" +grants.loc[count,"End Date"].strftime("%m/%Y"))
				newline="\\\\\n"
				count += 1
			f.write("\n\\end{" + global_prefs.table_env() + "}\n")
		else:
			# Semantic macros; their layout is set in LaTeXStyles/EntryFormats.sty and can be
			# changed with \renewcommand / \renewenvironment:
			#   \grantssummary{allocated}{total}
			#   \begin{grantstable} \grantsheader
			#   \grantentry{sponsor}{title}{allocated}{total}{begin mm/yyyy}{end mm/yyyy}{role}{investigators}\\
			#   \end{grantstable}
			# Dollar amounts are already formatted by dollars2latex (e.g. \$56k).
			f.write("\\grantssummary{" +dollars2latex(allocated) +"}{" +dollars2latex(total) +"}\n")
			f.write("\\begin{grantstable}\n\\grantsheader\n")
			count = 0
			newline=""
			while count < nrows:
				f.write(newline)
				role = grants.loc[count,"Role"] if "Role" in grants.columns else ""
				investigators = grants.loc[count,"Principal Investigators"] if "Principal Investigators" in grants.columns else ""
				role = "" if pd.isna(role) else str(role)
				investigators = "" if pd.isna(investigators) else " ".join(str(investigators).split())
				f.write("\\grantentry{" +str2latex(grants.loc[count,"Sponsor"]) +"}{" +str2latex(grants.loc[count,"Title"]) +"}{" +dollars2latex(grants.loc[count,"Allocated Amt"]) +"}{" +dollars2latex(grants.loc[count,"Total Cost"]) +"}{" +grants.loc[count,"Begin Date"].strftime("%m/%Y") +"}{" +grants.loc[count,"End Date"].strftime("%m/%Y") +"}{" +str2latex(role) +"}{" +str2latex(investigators) +"}")
				newline="\\\\\n"
				count += 1
			f.write("\n\\end{grantstable}\n")
	
	return(nrows)
	

if __name__ == "__main__":
	parser = argparse.ArgumentParser(description='This script outputs grants data to a latex table that shows a list of grants received in the last [YEARS] years')
	parser.add_argument('-y', '--years',default="3",type=int,help='the number of years to output')
	parser.add_argument('-a', '--append', action='store_const',const="a",default="w")
	parser.add_argument('inputfile',help='the input excel file name')           
	parser.add_argument('outputfile',help='the output latex table name')
	args = parser.parse_args()
	
	f = open(args.outputfile, args.append) # file to write
	nrows = grants2latex_far(f,args.years,args.inputfile)
	f.close()
	
	if (nrows == 0):
		os.remove(args.outputfile)