#!/usr/bin/env python3
# -*- coding: utf-8 -*-

# writes a latex table of the theses on which the faculty member served on the committee
# Usually run from the FAR/Tables folder like this
# thesis_committee2latex_far.py "../../Scholarship/thesis committee data.xlsx" ThesisCommittees.tex

import os
import argparse
from datetime import date
import pandas as pd

from .stringprotect import abbreviate_name
from .stringprotect import str2latex
from . import global_prefs

columns = ["Student", "Title", "Year", "Degree", "Advisor 1", "Advisor 2"]

def read_thesis_committee_excel(committeefile):
	"""Read thesis committee data from the "Data" sheet of an Excel file"""
	try:
		df = pd.read_excel(committeefile, sheet_name="Data")
	except (OSError, ValueError):
		print("Could not open/read file: " + committeefile)
		return pd.DataFrame(columns=columns)

	for col in columns:
		if col not in df.columns:
			df[col] = ""
	df = df.dropna(subset=["Student"])
	df["Year"] = pd.to_numeric(df["Year"], errors="coerce").fillna(date.today().year).astype(int)
	df = df.fillna({"Title": "", "Degree": "", "Advisor 1": "", "Advisor 2": ""})
	return df

def advisors(row):
	"""Join the advisor columns into one string"""
	names = [str(row[col]).strip() for col in ["Advisor 1", "Advisor 2"] if str(row[col]).strip()]
	return ", ".join(names)

def thesis_committee2latex_far(f, years, committeefile, max_rows=-1):
	df = read_thesis_committee_excel(committeefile)

	if years > 0:
		begin_year = date.today().year - years
		df = df[df["Year"] >= begin_year]

	df = df.sort_values(by=["Year", "Degree", "Student"], ascending=[False, True, True]).reset_index(drop=True)

	nrows = df.shape[0]
	if max_rows > 0 and nrows > max_rows:
		nrows = max_rows

	if nrows == 0:
		return 0

	if global_prefs.usePandoc:
		# FAR.docx: one column each for student, advisor(s), title and year
		f.write("\\begin{" + global_prefs.table_env() + "}{\\linewidth}{llXl}\nStudent & Advisor(s) & Title & Year \\\\\n")
	else:
		f.write("\\begin{" + global_prefs.table_env() + "}{\\linewidth}{>{\\rownum}rXll}\n & Name: Title & Advisor(s) & Year \\tablehead\n")
		f.write("\\tablecontinue{Thesis Committees}\n")

	newline = ""
	for count in range(nrows):
		row = df.loc[count]
		f.write(newline)
		student = abbreviate_name(str(row["Student"]))
		title = str2latex(str(row["Title"]).strip())
		advisor = str2latex(advisors(row))
		year = '{0:d}'.format(int(row["Year"]))
		if global_prefs.usePandoc:
			f.write(student + " & " + advisor + " & " + title + " & " + year)
		else:
			f.write(" & " + student + ": " + title + " & " + advisor + " & " + year)
		newline = "\\\\\n"

	f.write("\n\\end{" + global_prefs.table_env() + "}\n")

	return nrows

if __name__ == "__main__":
	parser = argparse.ArgumentParser(description='This script outputs thesis committee data to a latex table for the last [YEARS] years')
	parser.add_argument('-y', '--years', default="3", type=int, help='the number of years to output')
	parser.add_argument('-a', '--append', action='store_const', const="a", default="w")
	parser.add_argument('-p', '--pandoc', help='write a table pandoc can convert to .docx', action='store_true')
	parser.add_argument('committeefile', help='the thesis committee excel file name')
	parser.add_argument('outputfile', help='the output latex table name')
	args = parser.parse_args()
	global_prefs.usePandoc = args.pandoc

	f = open(args.outputfile, args.append) # file to write
	nrows = thesis_committee2latex_far(f, args.years, args.committeefile)
	f.close()

	if (nrows == 0):
		os.remove(args.outputfile)
