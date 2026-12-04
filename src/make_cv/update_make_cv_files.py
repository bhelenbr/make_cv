#!/usr/bin/env python3
"""Bring a copy of make_cv_files up to date without losing your data.

Run it from inside your make_cv_files data folder (or pass --repo). It

  1. backs up every Excel file, and any other file you changed, to
     make_cv/Backups/update_<date>_<time>/,
  2. pulls the latest make_cv_files from GitHub (your other edits, such as
     .tex files, are set aside with git stash and put back afterwards),
  3. for each Excel file, takes the Notes sheet from the new version and the
     Data sheet from your old file, and saves them together.

Close the Excel files before running it. Nothing is committed.
"""

import argparse
import datetime
import filecmp
import os
import re
import shutil
import subprocess
import sys
import warnings
import zipfile
from copy import copy

import openpyxl
from openpyxl.worksheet.datavalidation import DataValidation

warnings.filterwarnings("ignore", category=UserWarning, module="openpyxl")


def git(repo, *args, check=True):
	r = subprocess.run(["git", *args], cwd=repo, text=True, capture_output=True)
	if check and r.returncode != 0:
		sys.exit("git %s failed:\n%s%s" % (" ".join(args), r.stdout, r.stderr))
	return r


def git_files(repo, *args):
	return [f for f in git(repo, *args).stdout.split("\0") if f]


# ----------------------------------------------------------------------------
# Excel: Notes from the new file, Data from the old one
# ----------------------------------------------------------------------------

def list_validations(path, sheet="Data"):
	"""Drop-down lists that openpyxl can't read (Excel stores the ones that
	point at another sheet, like Notes, in an extension openpyxl drops).
	Returns [(formula, cell range)]."""
	with zipfile.ZipFile(path) as z:
		wb = z.read("xl/workbook.xml").decode()
		rels = z.read("xl/_rels/workbook.xml.rels").decode()
		rid = re.search(r'<sheet [^>]*name="%s"[^>]*r:id="([^"]+)"' % sheet, wb).group(1)
		target = re.search(r'<Relationship [^>]*Id="%s"[^>]*Target="([^"]+)"' % rid, rels) \
			or re.search(r'<Relationship [^>]*Target="([^"]+)"[^>]*Id="%s"' % rid, rels)
		xml = z.read("xl/" + target.group(1).lstrip("/").replace("xl/", "", 1)).decode()
	return re.findall(r'<x14:dataValidation type="list".*?<xm:f>(.*?)</xm:f>.*?<xm:sqref>(.*?)</xm:sqref>', xml, re.S)


def refresh(new_path, old_path):
	"""Save new_path with its Data sheet replaced by the one in old_path."""
	dropdowns = list_validations(new_path)
	new = openpyxl.load_workbook(new_path)
	old = openpyxl.load_workbook(old_path)["Data"]
	data = new["Data"]

	data.delete_rows(1, data.max_row)
	for row in old.iter_rows():
		for c in row:
			d = data.cell(c.row, c.column, c.value)
			if c.has_style:
				d.font, d.fill, d.border = copy(c.font), copy(c.fill), copy(c.border)
				d.alignment, d.number_format = copy(c.alignment), c.number_format
	for formula, cells in dropdowns:
		dv = DataValidation(type="list", formula1=formula, allow_blank=True)
		dv.add(cells)
		data.add_data_validation(dv)
	new.save(new_path)
	return old.max_row - 1


# ----------------------------------------------------------------------------
# Main
# ----------------------------------------------------------------------------

def main():
	p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
	p.add_argument("--repo", default=os.getcwd(), help="your make_cv_files folder (default: current folder)")
	repo = git(p.parse_args().repo, "rev-parse", "--show-toplevel").stdout.strip()

	stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
	backup = os.path.join(repo, "make_cv", "Backups", "update_" + stamp)

	def save(f):
		os.makedirs(os.path.dirname(os.path.join(backup, f)), exist_ok=True)
		shutil.copy2(os.path.join(repo, f), os.path.join(backup, f))

	def restore(f):
		os.makedirs(os.path.dirname(os.path.join(repo, f)), exist_ok=True)
		shutil.copy2(os.path.join(backup, f), os.path.join(repo, f))

	# 1. Back up. Excel files are then reset so git never has to merge them.
	git(repo, "fetch")
	upstream = "@{u}"
	changed = git_files(repo, "diff", "-z", "--name-only", "HEAD")
	xlsx = [f for f in git_files(repo, "ls-files", "-z", "*.xlsx") if os.path.isfile(os.path.join(repo, f))]
	# Untracked files of yours that the update adds would block it.
	added = git_files(repo, "diff", "-z", "--name-only", "--no-renames", "--diff-filter=A", "HEAD", upstream)
	in_the_way = [f for f in added if os.path.isfile(os.path.join(repo, f))]
	for f in set(xlsx + changed + in_the_way):
		if os.path.isfile(os.path.join(repo, f)):
			save(f)
	print("Backed up your files to", os.path.relpath(backup, repo))
	for f in in_the_way:
		os.remove(os.path.join(repo, f))
	changed_xlsx = [f for f in changed if f.endswith(".xlsx")]
	deleted_xlsx = [f for f in changed_xlsx if not os.path.exists(os.path.join(repo, f))]
	if changed_xlsx:
		git(repo, "checkout", "HEAD", "--", *changed_xlsx)

	# 2. Pull, with your other edits set aside.
	stashed = bool(git(repo, "status", "--porcelain", "--untracked-files=no").stdout.strip())
	if stashed:
		git(repo, "stash", "push", "-m", "update_make_cv_files " + stamp)
	if git(repo, "merge", "--ff-only", upstream, check=False).returncode != 0:
		if stashed:
			git(repo, "stash", "pop")
		for f in xlsx + in_the_way:
			restore(f)
		sys.exit("Your copy has commits of its own, so it can't simply be updated. Nothing was changed.")
	print("Updated from GitHub.")

	conflicts = []
	if stashed and git(repo, "stash", "pop", check=False).returncode != 0:
		# Keep your version of binary files and files GitHub deleted; keep
		# GitHub's version of files you deleted; leave text conflicts to you.
		for f in git_files(repo, "diff", "-z", "--name-only", "--diff-filter=U"):
			mine = subprocess.run(["git", "show", "stash@{0}:" + f], cwd=repo, capture_output=True)
			theirs = subprocess.run(["git", "show", "HEAD:" + f], cwd=repo, capture_output=True)
			if mine.returncode != 0:
				git(repo, "checkout", "HEAD", "--", f)
			elif theirs.returncode != 0 or b"\0" in mine.stdout or b"\0" in theirs.stdout:
				with open(os.path.join(repo, f), "wb") as fh:
					fh.write(mine.stdout)
			else:
				conflicts.append(f)
				continue
			git(repo, "reset", "-q", "--", f)
		if not conflicts:
			git(repo, "stash", "drop", "-q")

	# 3. Notes from the new Excel files, Data from your old ones.
	for f in xlsx + [f for f in in_the_way if f.endswith(".xlsx")]:
		path = os.path.join(repo, f)
		if not os.path.isfile(path):
			restore(f)
			print("%s: no longer in make_cv_files; kept yours." % f)
			continue
		if filecmp.cmp(path, os.path.join(backup, f), shallow=False):
			continue  # unchanged on both sides
		try:
			n = refresh(path, os.path.join(backup, f))
			print("%s: %d rows copied" % (f, n))
		except Exception as e:
			restore(f)
			print("%s: kept yours unchanged (%s)" % (f, e))
	for f in in_the_way:
		if not f.endswith(".xlsx"):
			restore(f)
	for f in deleted_xlsx:
		if os.path.exists(os.path.join(repo, f)):
			os.remove(os.path.join(repo, f))

	if conflicts:
		print("\nBoth you and the update changed these files; git marked both versions\n"
			"inside them (<<<<<<< ... >>>>>>>), so edit them to keep what you want:\n    "
			+ "\n    ".join(conflicts))
		return 1
	print("Done.")
	return 0


if __name__ == "__main__":
	sys.exit(main())
