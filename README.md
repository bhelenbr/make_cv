### make\_cv

make\_cv is a program that uses Python and LaTex to make a faculty curriculum vitae.  For tenure and promotion, faculty need a c.v. that keeps track of everything they have done in their careers.  For most of the data (awards, service, grants, etc…), the basic methodology that make\_cv uses is to keep the data in its most natural format and then process it using Python’s pandas to create LaTeX xltabular tables which are then generated into a c.v.  For scholarship items the system uses a .bib file to store the data and then uses biber to create publications lists (journal articles, conferences, books, etc…).  make\_cv has several features built in to make managing this data easier.  For example, it interfaces with google scholar, scopus, and orcid to update citation counts for each journal article and it uses the provided data on student advisees to mark student authors in the bibliography.   It will also use bibtexautocomplete to fill in missing DOI data for publications.  The following describes its set-up and use.  Additional utilities are provided to make web pages from your data (make\_web), faculty activity reports (make\_far), and an NSF collaborator list (make\_nsfcoa).  make\_far offers a \-y flag to limit the number of years of data that are used to make the activity report and the formatting of the data is always chronological.  The default is 3 years of data.

### Installation & Quick Start:

This assumes you have LaTeX, Python, and Git installed on your system and added the python executable path to your system.  If not see Appendix A for how to install those programs.  To install, use pip:

`pip install make_cv`

Once make\_cv is installed, you need to create the data directories and default files for adding data.  Choose a name for the root folder for keeping your c.v. related data.  To create this folder, execute the command

`make_cv -G <Google ID> -O <ORCID> -S <Scopus ID> -b <folder name>`

You don’t need any of the IDs to use make\_cv, but to automatically update your published works and find citation counts, you should at least have a Google ID.   To find your Google ID, go to [Google Scholar](https://scholar.google.com) and click on “My profile” in the top left.  (If you don't have a public Google Scholar profile, follow [these instructions](https://scholar.google.com/intl/en/scholar/citations.html)). If you examine the url for your profile page it should have a section that looks like: user=m\_of3wYAAAAJ\&hl=en.  Your user id is the string after the \= sign up to but not including the &.  So in this case it is “m\_of3wYAAAAJ”.   (If your Google ID starts with a “-” you may have to put it in quotation marks or you can just stick it in the personal\_data.txt file yourself) 

For ORCID, go to their [site](https://orcid.org) and search for your last name.  If you don’t have an ORCID,  the instructions are [here](https://support.orcid.org/hc/en-us/articles/360006897454-How-do-I-register-for-an-ORCID-ID) for obtaining one.  If you click on your ORCID number it will take you to your personal information and in the left sidebar it will also list your Scopus ID if that exists.   Note that Scopus requires a subscription which your University may or may not have.  Just eliminate the \-S stuff if you don’t want to use Scopus.

[OpenAlex](https://openalex.org) is a free, open index of scholarly works and is a good alternative when Google Scholar blocks requests.  make\_cv finds you in OpenAlex using your ORCID, so it needs no extra ID (if OpenAlex has no ORCID for you, search for yourself at [openalex.org](https://openalex.org) and put the author ID, e.g. `A5023888391`, after `openalexid =` in “`personal_data.txt`” or use \-A).  OpenAlex asks for a free API key ([openalex.org/settings/api](https://openalex.org/settings/api)); the first time you use \-a make\_cv asks for it and stores it in `~/.cache/openalex_api_key.txt`.

The `-b` flag tells make\_cv to create a new data directory.  For example “`make_cv -b myData”` creates the default data folders and files in a folder called `myData` in the current working directory.  The folder “`make_cv”`in the `myData` folder contains subfolders for several different outputs.  To make the example cv, cd to “`<folder name>/make_cv/CV”`. In this folder is a text file called “`make_cv.cfg”.` This is a text file that can be edited with any text editor and can be used to control things like what sections are included and limiting the number of entries in each section either by year or by number of entries.  To make the folder, a `”git clone”`  command is used so if there are updates to the template files in the folder, they can be retrieved by executing the command `”git pull”` in the `myData` folder.

Look through the folders and files created and add any additional data that you would like or leave it blank and that section will be ignored.  If you have a current CV, claude is really good at filling in all the templates with your current data.  Give Claude access to the folder and upload your cv, then ask it to fill in the templates.  The format and usage of the files is described below.  All of the excel files has a “Notes” tab which also explains the format.

Edit the personal data in the files in the folder “`make_cv/PersonalData”.` At the top of the file “`ContactInfo.tex”` change the command `\boldname{Lastname}{F}` to your last name and first initial to have your name bolded in the bibliography.  The files “`Education.tex”`  and “`Employment.tex”` are where you add your education and employment history.  The file “`personal_data.txt`” is where make\_cv stores your id numbers.

Now (still in the make\_cv/CV folder) use Google Scholar/ORCID/Scopus to get the bibliographic and citation information for your scholarly works using any or all of the following:

`make_cv -g -1 -o -1 -s -1`

This will use all three to find bibliographic entries (add `-a -1` to also search OpenAlex).  The \-n means start the search \|n\| years prior to the last entry found from that service.  If you have no entries from that service it will search all years.  A positive number will search n years prior to the current year. Using \-1 when you have no previous searches will get everything and might take a while if you have a lot of publications.  There are other import options that are faster ([see below](#bookmark=id.z5xk4spi2w62)), especially if you already have a database of your publications but this is the easiest.  It will first start asking you what entries you want to import and then how to classify them.  Classification determines under what category the entry appears in the c.v.  When it is finished it will create the file `CV/cv.pdf` that you should open to see the results.

### The Data

The files created within the `mydata/make_cv/` folder are  
`PersonalData/ContactInfo.tex` – personal info for cv creation *(fill in your data)*  
`PersonalData/Education.tex` – educational history  *(fill in your data)*  
`PersonalData/Employment.tex` – employment history  *(fill in your data)*  
`PersonalData/photo.jpg` – personal photo *(provide photo or set usePhoto to false in ContactInfo.tex)*  
`PersonalData/reference.tex` – file to include list of references  
`PersonalData/personal_data.txt` – stores your ID numbers

`make_cv/CV/cv.tex` – LaTeX file used by `make_cv` to create cv  
`make_cv/FAR/far.tex` – LaTeX file used by `make_far` to create a pdf activity report  
`FAR_docx/far.tex` – LaTeX file used with `make_far -p`  to create docx activity report  
`Web/web.tex` –  LaTeX file used to create web pages using `make_web`  
`Collaborator/` folder to create an NSF collaborator list using `make_nsfcoa`

`make_cv.cfg` – configuration file (in each folder).  

The data files created within the `myData` folder are  
`Awards/personal awards data.xlsx`  
`Awards/student awards data.xlsx`  
`Proposals & Grants/proposals & grants.xlsx`  
`Scholarship/scholarship.bib`  
`Scholarship/thesis data.xlsx`  
`Scholarship/current student data.xlsx`  
`Scholarship/professional development data.xlsx`  
`Service/undergraduate research data.xlsx`  
`Service/service data.xlsx`  
`Teaching/teaching evaluation data.xlsx`

The following describes how to maintain all of the data files in your data folder.  You do not need to use all components of make\_cv if you don’t want to.  See the section Customization to learn how to turn on and off components.  Most people will definitely want to use the Scholarship components, but it may be more convenient to keep other sections using your own personal system.  This is easy to accommodate with make\_cv and modifying the `cv.tex` file.  (As an aside, a lot of this was designed to be used with PeopleSoft to get data directly from the University.)

Awards

1. There are two excel files, one for personal awards and one for student awards.  The files are `student awards.xlsx` and `personal awards.xlsx`.   The notes tab of each excel sheet explains what data should be included.   If you receive the same award multiple times, make\_cv will create a single entry for that award with a date string such as: “πτσ Teaching Award 2007-2014”

Proposals & Grants

2. There is one excel file here `proposals & grants.xlsx`.  The Notes tab describes the fields.  The only necessary fields for the cv are “Sponsor”, “Allocated Amt”, “Total Cost”, “Funded?”, “Title”, and “Begin Date”.  For activity reporting the “End Date” and “Submission Date” are also used.  The field “Principal Investigators” is necessary if you want to make a NSF collaborator list.  The proposals are organized by proposal begin date in the c.v. and faculty activity report.   make\_cv will sum up your allocated and total grant dollars and put that at the bottom of the grant section of the c.v.  It will do the same for the proposal dollars.  Depending on what is most convenient for you, you can also make a separate “grants.xlsx” file and keep grants & proposals separately.  If “grants.xlsx” exists it will be used to make the grant list.  If not, make\_cv uses all proposals with a funded status of “Y” to make the grant list.

Scholarship

3. There are three files in this folder  
     
   1. `current student data.xlsx` contains a list of your currently active graduate students.  
        
   2. `thesis data.xlsx` contains a list of theses your students have produced.  If the student has not finished the degree yet they should be listed in the `current student data.xlsx` file not in this file.  If you co-advised a student, add that to the title in parentheses i.e. “Life, The Universe, and Everything (co-advised w/D. Adams)”  
        
   3. `scholarship.bib` is a bibliography file in a BibTex “.bib” format that contains all of your scholarly output.   make\_cv uses the keyword field to help categorize the entries (categorized as: journals, refereed conference papers, conference presentations, books and book chapters, technical reports, patents, invited talks, arXiv papers).   To view and manage a .bib file, download the free program “Jabref” [https\://www\.jabref.org](https://www.jabref.org/) (Mac & Windows) or on the Mac you can also use “Bibdesk” [https\://bibdesk.sourceforge.io](https://bibdesk.sourceforge.io/).  (For the Mac I prefer BibDesk, as it is more stable, but Jabref has a few features that BibDesk does not. See Appendix F for Jabref hints).   Even if you already have a bibliography file,  it is recommended that you create a Google Scholar profile because make\_cv uses Google Scholar to get citation counts.  
        
      If you have a lot of publications it may be easier to use Google Scholar to get started making your scholarship.bib file rather than using `-g -1`.  To do this:  
        
      1. Go to [https\://scholar.google.com](https://scholar.google.com)  
      2. Click “My Profile” on top left of page  
      3. Click the button above the publications to select all of them.  
      4. Click on export \-\> bibtex  
      5. Save the file –  right-click-\>save as  (depends a bit on your browser, might be File-\>save as).  Open the file you saved and the default file scholarship.bib created above using BibDesk/Jabref and drag the entries into the scholarship.bib file.

      

      Other search engines (GoogleScholar, Web of Science, Scopus, etc..) will also allow BibTex records to be downloaded.

      

      Invited talks are generally not picked up by any searches so these must be entered manually.  These are stored using the “Misc” BibTex record type.  You can use BibDesk / Jabref to add these by creating a new entry.  The fields needed are the following:

      

        @misc{Helenbrook:2009a,

        author \= {B. T. Helenbrook},

        address \= {Clarkson University Physics Club Meeting},

        date \= {2009-11-22},

        keywords \= {invited},

        title \= {Why is Fluid Mechanics Interesting?}}

      Patents use the “Misc” type as well.  The titles are found from Google Scholar with bibliographic data pulled from the USPTO’s open data portal repository.  To look up patent data from the USPTO you will need an application key for the Open Data Portal.  Follow the instructions here for that: [https\://data.uspto.gov/home](https://data.uspto.gov/home). 

Service

4. This folder contains 3 files  
     
   1. `undergraduate research data.xlsx`.  See the notes sheet in this file for an explanation of the categories.  
        
   2. `service data.xlsx`.   Use this file to keep track of your service data.   The categories are “Description”, “Type”-(University,Department,Professional,Community), “Position”-(Member,Chair), “Term”, “Calendar Year”, “Hours/Semester”.  “Hours/Semester” is not used when making the c.v. only for activity reports.  If you have repeated service each term, you should copy and paste the lines from the previous term and make a new entry for each term that you are on an assignment.   make\_cv will gather all like entries into a single entry in the c.v. with a year sequence.  For example, “Science fair judge 2018-2021,2023”  
        
   3. `reviews data.xlsx`. I recommend that you let Web of Science keep your paper reviewing activity records for you.  To use the service do the following  
        
      1. Sign up for an account at [Web of Science](https://clarivate.com/products/scientific-and-academic-research/research-publishing-solutions/reviewer-recognition-service/)  
      2. Forward any email receipts you receive from journals when you review a paper to [reviews@webofscience.com](mailto:reviews@webofscience.com). Web of Science will store this information for you, providing a certified log of your reviewing activities. (Many journals are doing this for you automatically now).

      

      To get the most recent data from Web of Science for your c.v.

      

      1. Log in to web of science at the link above using your account information  
      2. Click “View My Researcher Profile”  
      3. Click on "Export CV "  
      4. Leave start and end dates as is.  Change format to JSON.  
      5. Unclick “List your papers published in selected period  
      6. Under Reviews click “List the manuscripts you reviewed in the selected period”  
      7. Click the Download Icon (down arrow thingy)  
      8. Rename the downloaded json file `reviews data.json` and put it in your `mydata/Service` folder on the s-drive.  The .json file will get converted to `reviews data.xlsx` when the cv is created.     
      9. If you have your own reviewing records from before you started using Web of Science you can add them to a separate file called `reviews_nonpublons.xlsx`   Use the same format as the `reviews data.xlsx` file i.e. ”Journal, Date, Rounds” and that will automatically get added to the reviews data whenever your c.v. or FAR is generated.

      

      make\_cv will gather the reviews by journal and list the number reviews for each journal in the c.v.   it will also sum up the total number of reviews performed over the time period where records were kept and list that in the c.v. as well.  Your ORCID can also be used to get reviewing data but this is typically less complete.

Teaching

5. `teaching data.xlsx`.  See the notes tab for the format of this file.  make\_cv assumes there will be entries in this file under the column headings: “term, combined\_course\_num, combined\_num\_sec, course\_title, enrollment, count\_19, mean\_19,  count\_20, mean\_20”.  ‘Combined\_course\_num’ is the course catalog number i.e. something like “ME515/CE538” for a cross-listed class or just ME515 for a normal class.  ‘term’ is the text name of the term i.e. ‘Summer 2024’.  ‘combined\_num\_sec’ is a combined course & section number i.e “ME515-01” for a normal class or “ME515-01/CE538-01” for a cross-listed class.  This is used to count the number of sections taught for a given class.  An optional column is “component” which can take values like “LEC”,“LAB”,”DIS”, or “TUT”  for classes with both a lab, lecture, discussion, or tutorial components.  This forces those sections to be treated as separate entries.   ‘course\_title’ is the title i.e. “Intro. to Finite Element Methods”.  ‘count\_XX’ is an integer associated with the question number XX on the teaching evaluation and ‘mean\_XX’ is the evaluation value for that question.  make\_cv currently only uses the responses to question 19 and 20\.  These are the evaluations that go into the cv.  There are two output formats for teaching: a long format that lists every class taught for each semester and a short format which just lists the classes taught and how many semesters they were taught.  The flags in the configuration file that control teaching format are

| Configuration flag | Values | Meaning |
| :---- | :---- | :---- |
| shortteachingtable | true/false | Use condensed teaching format |
| hideteachingevals | true/false | Hide teaching evaluation numbers |
| sortbycourse | true/false | For the long format sort by course then date versus date then course |

   

### Configuration & Customization

The file `CV/make_cv.cfg` contains all of the configuration information.  This file can be used to set the defaults for what sections of the cv make\_cv creates.  These are controlled by the entries under “CV”.  If a data file is empty or missing, make\_cv will automatically exclude it so you don’t need to turn off empty sections.  I often leave all the sections on, then use command line options (discussed below) to create a shorter c.v. when I need that.

Further configurations can be done by editing `cv.tex` and the style files in the folder `make_cv/LaTeXStyles`. These are normal LaTeX files so you can modify them as you like.

### Command Line Options

The `make_cv` tool provides a range of command-line options to customize and automate CV generation. Below is a list of the most useful options. Run `make_cv -h` to see the full list.

| Option | Description |
| :---- | :---- |
| `-G {GOOGLEID}` | Override/Specify `GoogleID` (stored in “personal\_data.txt”) |
| `-g {NUMBER OF YEARS}` | Search for and add new entries from Google Scholar to the `.bib` file. For n \< 0 it search \|n\| years before the most recent previous entry found from Google.  For n\>0  it searches the n previous years from now. Defaults to `1` if `-g` is used without specifying a number. |
| `-O {ORCID}` | Override/Specify `ORCID` (stored in “personal\_data.txt”) |
| `-o {NUMBER OF YEARS}` | Search for and add new entries from ORCID to the `.bib` file.  For n \< 0 it searches \|n\| years before the most recent previous entry found from ORCID (marked with an `orcid_put_code` field).  For n\>0  it searches the n previous years from now. Defaults to `1` if `-o` is used without specifying a number. |
| `-S {Scopus ID}` | Override/Specify `Scopus ID` (stored in “personal\_data.txt”) |
| `-s {NUMBER OF YEARS}` | Search for and add new entries from Scopus to the `.bib` file. For n \< 0 it search \|n\| years before the most recent previous entry found from Scopus.  For n\>0  it searches the n previous years from now. Defaults to `1` if `-g` is used without specifying a number. |
| `-A {OpenAlex ID}` | Override/Specify the OpenAlex author ID (stored as `openalexid` in “personal\_data.txt”).  If it is blank the ORCID is used to find the author in OpenAlex. |
| `-a {NUMBER OF YEARS}` | Search for and add new entries from OpenAlex to the `.bib` file. For n \< 0 it searches \|n\| years before the most recent previous entry found from OpenAlex.  For n\>0  it searches the n previous years from now. Defaults to `1` if `-a` is used without specifying a number.  Entries found from OpenAlex get an `openalex` field with the OpenAlex work ID. |
| `-c {false,Google,Scopus,OpenAlex}` | Update citation counts stored in the `.bib` file using Google, Scopus, or OpenAlex (OpenAlex finds you by ORCID or the `openalexid` in “personal\_data.txt”).  This overwrites existing citation counts if a matching paper is found and leaves the pre-existing data otherwise. |
| `-m {true,false}` | Update student author markers in the `.bib` file. |
| `-I {true,false}` | Use `bibtexautocomplete` to search for and add missing DOIs to the `.bib` file. |
| `-e {SECTION}` | Exclude a section from the CV. Sections include: `Grants`, `PersonalAwards`, `Conference`, `GradAdvisees`, `Proposals`, `UndergradResearch`, `Reviews`, `Refereed`, `Invited`, `Service`, `Teaching`, `Book`, `Patent`, `StudentAwards`, `Journal`. |
| `-E {column name}` | Title of the column that will be used to control the exclusion of individual entries from `personal awards data.xlsx, student awards data.xlsx, service data.xlsx,`and `teaching data.xlsx`.   The column should be a list of True / False statements in the .`xlsx`  files.  If the column doesn’t exist it will include all entries |
| `-d {PATH TO DATA DIRECTORY}` | Override the default data directory location specified in the config file. |
| `-f {PATH TO CONFIGURATION FILE}` | Specify a configuration file. Defaults to `make_cv.cfg`. |
| `-F {NAME}` | Override data file location in config file for specific sections.  Format is `-F NAME=<file name>` where NAME can be `Scholarship`, `PersonalAwards`, `StudentAwards`, `Service`, `Reviews`, `CurrentGradAdvisees`, `GradTheses`, `UndergradResearch`, `Teaching`, `Proposals`, `Grants`. |
| `-W {Web Scraper ID}` | Specify the `ScraperID` (optional, but helps avoid Google blocking requests). |
| `-w {true,false}` | Use scraper to avoid Google blocking. |
| `-C {true,false}` | Include citation counts in the CV. |
| `-M {true,false}` | Include student author markers in the CV. |
| `-T`  | Include the last update timestamp at the bottom of the CV. If the flag is passed, it adds a timestamp to indicate the last update of the CV. |
| `-p` | This is for make\_far only, to output a docx file instead of a pdf for the activity report. |
| `-y` | Set number of years of data to use in generating cv or far or collaborator list |
| `-q` | Quiet \- when importing data make\_cv will not ask for confirmations and just makes its best guess as to how to import data from Google Scholar, ORCID, and Scopus. |
| `-n` | No clean up \- leave files generated by XeLaTeX (for debugging purposes) |
| `-v` | Verbose output (use when make\_cv gets stuck but is not showing the error) |

For example, the following will look for any new google scholar entries in the 4 last years, help you categorize them, then update the citation counts using google scholar, update the student markers, and exclude the proposals and conferences section when making a c.v.

`make_cv -g 4 -c Google -m true -e Conference -e Proposals`

Most of the advanced features are by default off, but you can turn them on by default by editing the make\_cv.cfg file in your CV folder.   I usually only use the advanced features intermittently so I leave the advanced features off by default and then use the command line options when I need to use them.  make\_cv.cfg also gives more fine-grained control of the number of items that appear in each section if you need to shorten the c.v.  

The first time you run make\_cv it will find unclassified entries in your .bib file and ask you to classify them.  This will also happen if you add an entry from some other search source and it is not classified.  This modifies the keywords in the .bib file.  The categories determine in what sections that item will appear in the c.v.  If there is something appearing in the wrong section, use Bibdesk or Jabref to put the entry in the correct category.  (A drag and drop operation in BibDesk.  See Appendix F for Jabref instructions).  One of the categories is ignore, which should be chosen if you want to keep the entry in the .bib file but you don’t want it to appear in the c.v.

If you add `-g`, it will use Google Scholar to find any entries that have appeared in the last year and ask you if you want to add them.  Everything in google scholar has an id, so it keeps track of these in the .bib file and will never ask you to add an entry twice.  It also uses these id tags when it updates the number of citations an entry has.  It will use bibtexautocomplete to add doi information to the new entries.  The doi’s appear as hyperlinks in the c.v. so people can click on an entry in your c.v. and be taken to the corresponding web location for that item.

If you add `-m true`, it uses the files “undergraduate research data.xlsx”, “thesis data.xlsx” and “current student data.xlsx” to find the first initial and last names of all of your student advisees.  It then adds a marker after those names in the .bib file.  The two markers are \\us for undergraduate student and \\gs for graduate student.  The actual symbol that these commands create is defined in the `settings.sty` file.  Currently, make\_cv is configured to mark these authors in perpetuity, meaning that if you have a student who was an undergraduate advisee that became a graduate advisee, then you published with them 10 years later, that author will still receive both an undergraduate and a graduate advisee student marker.  On occasion, you may have students with the same last name & first initial.  To disambiguate these situations, you can append the latex command \\un{\<letter\>} to the last name wherever it appears (typically in the bib file & the above .xls files) where letter is just a unique letter.  This will disappear on typesetting but allows one to force a unique match i.e J Smith\\un{a} will only match to lastnames of Smith\\un{a} in the .bib file.

If you add `-M false`, it will redefine the \\us and \\gs markers so that no markers are produced in the file. This is also configurable in the `make_cv.cfg` file with the entry includestudentmarkers.

If you add `-c Google`, it will use google scholar to update/add the field “citations” in the .bib file.  This is the number of times this article has been cited.  It will appear in brackets after the bibliographic entry in the c.v.  i.e.

19. N. Bagheri-Sadeghi+, B. T. Helenbrook, and K. D. Visser. “Ducted Wind Turbine Optimization and Sensitivity to Rotor Position”, Wind Energy Science 3, no. 1 (Apr. 2018), pp. 221–229. doi: 10.5194/wes-3-221-2018. \[42\]

This can also be turned on and off with `-C` flag or by using the entry includecitationcounts in the `make_cv.cfg` file.

`-I true` will use bibtexautocomplete to search for DOI’s that are missing from the .bib file.  It will add the doi then add a record btacqueried to the .bib file so it will never try to find the doi for that entry again.

### make\_nsfcoa \- NSF Collaborator List

When applying for grants from the National Science Foundation (NSF), faculty members are often required to submit information regarding their PhD Advisees and Collaborators.

- **PhD Advisees**: A list of doctoral students supervised by the faculty member, including names and start dates.  
    
- **Collaborators**: A list of researchers with whom the faculty member has collaborated on publications within a specified time frame.

make\_nsfcoa can generate these lists by using the following command in the `make_cv/Collaborators` folder.

`make_nsfcoa -y 4 -fmt xlsx`

- **`-y`**: Specifies the number of **years** for which collaborators are listed. The default is 4 years, but this can be adjusted to include collaborators from the last n years.  
    
- **`-fmt`**: Determines the output format, which can be either `xlsx` or `csv`. The default output format is `xlsx`.

### make\_far \- Activity Reporting

`make_far` generates a faculty activity report by using the following command (in the  `make_cv/FAR` folder.

`make_far -y 1`

- **`-y`**: Specifies the number of **years** of activity included. The default is 1 year, but this can be adjusted to include activity from the last n years.  
- **`-p`**: Use pandoc to make a .docx file instead of a pdf file.  You must use the `far.tex` file in the `make_cv/FAR_docx` folder for this to work i.e. execute the command `make_far -p` in that folder.  Pandoc must be installed on the system for this to work.  Follow the instructions from their [site](https://pandoc.org) to install.

### make\_web \- Web Pages

`make_web` generates web pages based on the same data used in the cv.  In the `make_cv/Web` folder issue the following command

`make_web`

It will create linked web pages with your data.  Open the file `web.html` with a web browser to see the result.  The easiest way to configure the web pages is the exclude sections using the `make_cv.cfg` file in that folder

### Appendix A: Python & LaTex Installation Instructions

##### Mac Installation

To install LaTeX: [https\://www\.tug.org/mactex/](https://www.tug.org/mactex/)

Install python using homebrew, by entering the following two commands in a terminal.app window:  
`/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"`  
`brew install python`

Make a virtual environment for python scripts so they can be separate from system stuff  
`mkdir ~/.venv`  
`python3 -m venv ~/.venv`  
`source ~/.venv/bin/activate`

To make this python installation works every time you open a new terminal window:  
`echo “source ~/.venv/bin/activate” >> .zprofile`

##### Windows Installation

Install python from Windows App Store

Install LaTeX from [https\://miktex.org/download](https://miktex.org/download).  When installing LaTeX change the default paper size to letter and also click “automatically install missing packages” (something like that anyway).  If you choose to only install for yourself you will have to open the MikTeX Console program and click “Settings” in the left side bar, then the “Directories” tab,  copy the “Link target directory” and add it to the path. (See below for modifying the Windows path).  Probably easier to install for all users but that has not been tested.

Install git from [https\://git-scm.com/install/windows](https://git-scm.com/install/windows). You can accept all of the installation defaults.

Add the python scripts path to your environment variables as well.  The path should have printed out when you installed make\_cv (at the end of the long spew of text. If you can’t find it, pip uninstall make\_cv and then pip install make\_cv and it should print again).  It should be something like: `C:\Users\<username>\AppData\Local\Programs\Python\Python38\Scripts`

 If you don’t want to do this, you can also just type `python -m make_cv.make_cv` or `python -m make_cv.make_far` etc... 

This is how to add to the path in Windows:

1. Type “Environment Variables” in the search bar (bottom left) and click on “Edit the system environment variables”  
2. Click the “Environment Variables” button  
3. In the list click on the “PATH” variable  
4. Click “Edit…”  
5. Click “New” and then paste the path you want to add

### Appendix B: Instructions for modifying your scholarship.bib file with Jabref

If you use the scholarship.bib template file, Jabref will show you the categorization of all entries in the left sidebar by default.  If it is not showing, under the “View” menu make sure “Groups” has a check mark next to it.  Right click on the “All Entries” group in the left side bar.  Choose “Add subgroup”, give the group the name “Categories”, Choose “Collect By” “Specified Keywords” dialog, then “Generate groups from keywords in the following field” and type “keywords” for the field to group by.  For the delimiter put a semicolon, then hit ok.   This should make your current categories show in the left side bar.  Save the file so you won’t have to do this again the next time you open it. 

To edit the category of an entry (journal,conference,refereed conference…), select the entry by left clicking on it, then right click on the category in the left hand side bar you would like to either add or remove the entry from. You will then see options to “Add selected entries to this group” or “Remove selected entries from this group”.

To change the bibtex type of an entry (This is different than the group, these are defined by bibtex and are things like “article,inproceedings,conference,miscellaneous, etc…  It tells bibtex what type of data to expect for this entry,) click on the intended entry and wait for the bottom window to update. On the left hand side of the bottom window you will see a small pencil symbol, click on that and hover over the words “BibTeX” or “IEEETran”. Under these two sections you will see the different types of entries show up, select the choose entry type by left clicking on the word.

To edit an entry itself, all you need to do is click on the entry, wait for the bottom window to update, and click through the different sections to edit them. Be sure to click on the “Generate” button next to the Citation Key section (under “Required Fields”) after updating an entry to ensure that the key is up to date.

Jabref can try to import entries from a text citation list.  It's a little sketchy but can save a lot of work if you have a list of invited talks you want converted.  There is a menu entry under the “Library” menu called “New entry from plain text”  Follow the instructions from there.

### Appendix C: Upgrading

`make_cv` is under active development.  To upgrade your installation of make\_cv use the command:  `pip install --upgrade make_cv.`  This gets you halfway there.  It’s important to upgrade your LaTeX files in your personal directory as well otherwise the files will be incompatible with the new version of make\_cv.  To upgrade your files to the most current version, `cd` to your data folder, then issue the command `git pull.` Every make\_cv folder is created as a git repository so this will attempt to pull changes to the files.  If you have modified any of the standard distribution files, this may refuse to pull changes because it doesn’t want to overwrite your personal changes.  It will say something like  
error: Your local changes to the following files would be overwritten by merge:  
	make\_cv/CV/cv.tex  
	make\_cv/CV/make\_cv.cfg  
	.  
.  
.  
Please commit your changes or stash them before you merge.  
Aborting  
In that case, read the list of files that are causing problems and make backups of those files.  Then do a `git checkout <file>` for each file that caused problems (and you backed up).  When this is done, issue the `git pull` command again and this should pull all the changes.  If you have customized files, you will have to copy your customizations from your backup files into the newly upgraded files. 