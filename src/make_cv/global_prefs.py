quiet = False
scrapeGoogle = False
usePandoc = False
odp_api_key = None
pub_categories = ['journal','refereed','conference', 'book', 'patent', 'invited','arXiv','techreport','user1','user2']
other_sections = ['PersonalAwards','StudentAwards','Service','Reviews','GradAdvisees','Theses','ThesisCommittees','UndergradResearch','Teaching','Grants','Proposals','References','Admin','ProfDevelopment','Consulting','ClinicalWork'] 
files = {'ScholarshipFile': 'Scholarship/scholarship.bib',
			'PersonalAwardsFile': 'Awards/personal awards data.xlsx',
			'StudentAwardsFile': 'Awards/student awards data.xlsx',
			'ServiceFile': 'Service/service data.xlsx',
			'ReviewsFile': 'Service/reviews data',
			'ProfDevelopmentFile': 'Service/professional development data.xlsx',
			'CurrentGradAdviseesFile':'Scholarship/current student data.xlsx',
			'GradThesesFile': 'Scholarship/thesis data.xlsx',
			'ThesisCommitteesFile': 'Scholarship/thesis committee data.xlsx',
			'UndergradResearchFile': 'Service/undergraduate research data.xlsx',
			'TeachingFile': 'Teaching/teaching evaluation data.xlsx',
            'GrantsFile': 'Proposals & Grants/grants.xlsx',
			'ProposalsFile': 'Proposals & Grants/proposals & grants.xlsx',
			'ConsultingFile': 'External Work/consulting data.xlsx',
			'ClinicalWorkFile': 'External Work/clinical work data.xlsx'
			} 
def table_env():
	"""LaTeX environment for generated (possibly multi-page) tables.
	xltabular gives page-breaking tabularx tables; pandoc only understands tabularx."""
	return "tabularx" if usePandoc else "xltabular"
