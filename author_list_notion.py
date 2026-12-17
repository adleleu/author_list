# created on the 10th of October 2020 by Adrien Leleu
# updated on the 18th of January 2021 by Adrien Leleu 
# updated on the 19th of February 2021 by Adrien Leleu 
# updated on the 22nd of May 2021 by Adrien Leleu : now using the csv from the Notion page
# updated on the 2nd of June by C. Broeg: Now allowing for multiple entries in the ID column. 
#                                         Working with full name instead of surname to allow duplicates of surnames
#                                         fully in line with publication policy: added ESAPA, EO (ex officio), MA (mission architect)
#                                         works with MA nominees in Notion table
# updated in January 2022 by C. Broeg and L. Serrano: Adding ORCID ID
#                                                     Orcid ID can be switched on / off by setting flag_oricid = True / False
#                                                     institute command can be given (\inst or \affil or $^)
#                                                     institute list now done using \label{inst:nn} if set with new flag flag_inst_label = True
#                                                     institute list is concatenated with \and instead of \\
# Updated March 2023 by C. Broeg: including use of fields joined and Departed for CST, Associates, 
#                                                     Board, MA to allow for variable team composition.
#                                                     adding variable paper_date to specify timestamp
# updated Sep 2023: read Notion directly from API
#           dependency notion_client added; Install with pip install notion_client
#           User can choose if he/she wants to get the data from Notion, CSV, or both (new configuration option Source_of_author_data)
#           CSV takes preference in case of duplicate Ref_Name entries (use with care, a warning will be given in case of duplicates)
#           CSV file reduced to one line example
#           created configuration file author_list_config.yaml to store all settings and author lists
#           created configuration file notion-server-details.yaml to store private key for Notion access (Get it from plone.)


####################################################################################
#
#       USAGE
#
#  - place file notion-server-details.yaml in same directory (can be obtained from CHEOPS plone site)
#  - edit the configuration file author_list_config.yaml for your choice of authors and preferences
#  - If you use additional authors in a CSV file, edit the example file additional_authors.csv and add your authors
#  - Run the script using python3: >python author_list.py
#
#  The Script will output a number of text files that you can copy into your latex manuscript
#
#
#       PREREQUISITES
#
#   The script depends on the python modules numpy, pandas, notion_client, yaml
#   When using the CSV file, the format of the example must be strictly adhered to 
#   and first name, surname, and address shall not be empty
#
####################################################################################


import numpy as np
import pandas as pd
import unicodedata
import notion_client
from notion_client import Client 
from notion_client.helpers import collect_paginated_api
import yaml, re 
from importlib.metadata import version
from packaging.version import Version

# Please inform C. Broeg or D. Ehrenreich for updates to the Notion page


# Date of the paper (relevant to know which CST members to include automatically)
#
# author_config = {}
# paper_date = datetime(year=2023, month=7, day=3)  # <<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<   SET PAPER DATE HERE <<<<<<<<<<<<<<<<<<<<<<<<<<<<<<

# # Lead Author 
# lead_author='Andrea Fortier'

# # up to 4 Major contributors 
# major_contributors_list=['Attila Simon', 'Christopher Broeg', 'Göran Olofsson', 'Adrien Deline']

# # exactly 4 Science Enablers - rotating from the full list of SE
# science_enablers_list=['Thomas Wilson', 'Pierre Maxted', 'Alexis Brandeker', 'Andrew Collier Cameron'] 

# # for your reference: List of SE as of 8.9.2023 (see Notion page for full list of SE)                    
# science_enablers_list_full=[['Adrien Deline', 'Alexis Brandeker', 'Andrea Fortier', 'Andrew Collier Cameron', 'Anja Bekkelien', 'Attila Simon',
#  'Christopher Broeg', 'David Ehrenreich', 'Didier Queloz', 'Göran Olofsson', 'Hans-Gustav Florén', 'Mathias Beck', 'Monika Lendl',
#  'Nicolas Billot', 'Pascal Guterman', 'Pierre Maxted', 'Sergio Hoyer', 'Sérgio Sousa', 'Thomas Wilson', 'Willy Benz']]

# #significant contributors (max 15%) 
# significant_contributors_list=['Mathias Beck', 'Anja Bekkelien', 'Nicolas Billot', 'Andrea Bonfanti', 'Giovanni Bruno', 'Laetitia Delrez', 'Brice-Olivier Demory', 
#                                'David Futyan', 'Hans-Gustav Florén', 'Maximilian Günther', 'Alexis Heitzmann', 'Sergio Hoyer', 'Kate G. Isaak', 'Sérgio Sousa', 
#                                'Manu Stalport', 'Arnaud Turin', 'Peter Verhoeve'  ]
                               
# # Additional people to add in the alphabetical order (this is an example)
# selected_list=['Gisbert Peter', 'Roland Ottensamer', 'Demetrio Magrin', 'Matteo Munari', 'Amador Lopez Pina', 'David Modrego', 'Pascal Guterman','test man'] 

# # separate list for people nominated by the mission architects:
# MA_nominees = ['Federico Biondi', 'Francesco Ratti', 'Francesco Verrecchia', 'Maximilian Buder', 'Bernd Ulmer']


# # Author information can be taken from Notion DB, From CSV, or from both
# # Use Notion and CSV option to add special authors that are not part of the science team and will not be added to Notion

# Source_of_author_data = 'Notion and CSV'            # 'Notion', 'CSV', 'Notion and CSV'
# filename_CSV = 'CHEOPS_Science_Team.csv' # used for CSV options

# # BEGIN FLAGS to modify output style ===============================================================

# flag_initials    = True # set to False if you want to print full Names, not initials
# flag_orcid       = True # set to False if you don't want the link to orcid ID in the author list
# author_separator = r", " # separator used between authors: ", " or r"\and" 
#                    # latex command for affiliation (choose the one suitable for your journal):
# affil            = r"\inst"   #or one of the following examples:  affil = r"\affil";   affil = r"$^"

# flag_inst_label  = True # how to enumerate the institutes: True: uses \label{inst:nn}, False uses $^{nn}$


# END FLAGS to modify output style ===============================================================


# author_config['flags'] = {}
# author_config['authors'] = {}
# author_config['filenames'] = {}
# author_config['paper_date'] = paper_date
# author_config['authors']['lead_author'] = lead_author
# author_config['authors']['major_contirbutors_list'] = major_contirbutors_list
# author_config['authors']['science_enablers_list'] = science_enablers_list
# author_config['authors']['significant_contributors_list'] = significant_contributors_list
# author_config['authors']['selected_list'] = selected_list
# author_config['authors']['MA_nominees'] = MA_nominees
# author_config['filenames']['Source_of_author_data'] = Source_of_author_data
# author_config['filenames']['filename_CSV'] = filename_CSV
# author_config['flags']['flag_initials'] = flag_initials
# author_config['flags']['flag_orcid'] = flag_orcid
# author_config['flags']['author_separator'] = author_separator
# author_config['flags']['affil'] = affil
# with open("author_list_config.yaml","w") as file_object:
#     yaml.safe_dump(author_config,file_object, allow_unicode=True, default_flow_style=False )

# ID to add to all papers
List_of_ID_to_add = ['CST','Associate','Board', 'EO', 'MA', 'ESAPS', 'SE']   # all of these IDs are added if paper date is within Joined and Departed date


with open("author_list_config.yaml","r") as file_object:
    author_config = yaml.load(file_object, Loader=yaml.SafeLoader )

paper_date                      = pd.Timestamp(author_config['paper_date'] )
lead_author                     = author_config['authors']['lead_author'] 
major_contributors_list         = author_config['authors']['major_contributors_list'] 
science_enablers_list           = author_config['authors']['science_enablers_list'] 
significant_contributors_list   = author_config['authors']['significant_contributors_list']
selected_list                   = author_config['authors']['selected_list'] 
MA_nominees                     = author_config['authors']['MA_nominees']
Source_of_author_data           = author_config['filenames']['Source_of_author_data']
filename_CSV                    = author_config['filenames']['filename_CSV']
flag_initials                   = author_config['flags']['flag_initials']
flag_orcid                      = author_config['flags']['flag_orcid']
author_separator                = author_config['flags']['author_separator']
affil                           = author_config['flags']['affil']
flag_inst_label                 = author_config['flags']['flag_inst_label']
selected_list.extend(MA_nominees)

notion_client_new_api = Version(version("notion-client")) >= Version("2.7.0")


def affil_close():
    if affil[0] == '$':
        return r"$"
    else:
        return ""



########################################################################
########################################################################
########################################################################
def warn_about_unusual_characters(author_data):
    """Show the location and surrounding text of each flagged character."""
    allowed_characters = re.compile(
        r"[\x20-\x7E\xA1-\xFF’”\u201C\u201D\u201E\u2018\u2016\u2017"
        r"ĄąĆćĘęŁłŃńŚśŹźŻż"  # Polish letters outside Latin-1
        r"ČčĎďĚěŇňŘřŠšŤťŮůŽž]"  # Czech letters outside Latin-1
    )
    control_names = {"\t": "CHARACTER TABULATION", "\n": "LINE FEED", "\r": "CARRIAGE RETURN"}
    columns = author_data.columns
    ref_name_index = columns.get_loc("Ref_Name")

    for row in author_data.itertuples(index=False, name=None):
        author = row[ref_name_index]
        for field, value in zip(columns, row):
            if not isinstance(value, str):
                continue

            for offset, char in enumerate(value):
                if not char.isprintable():
                    issue = "Non-printable character"
                elif not allowed_characters.fullmatch(char):
                    issue = "Printable character outside the allowed range"
                else:
                    continue

                code_point = f"U+{ord(char):04X}"
                name = unicodedata.name(char, control_names.get(char, "UNNAMED CHARACTER"))
                line = value.count("\n", 0, offset) + 1
                column = offset - value.rfind("\n", 0, offset)
                start = max(0, offset - 20)
                end = offset + 21
                before = ("…" if start else "") + value[start:offset]
                after = value[offset + 1:end] + ("…" if end < len(value) else "")
                context = f"{before}[{code_point}]{after}"
                print(f"Warning: {issue} {code_point} {name} in {author!r}, "
                      f"field {field!r}, line {line}, column {column}.\n"
                      f"  {context!r}")


def notion_plain_text(fragments):
    return "".join(fragment["plain_text"] for fragment in fragments)


def get_CST_DB():

    print("Contacting Notion DB...")
    with open("notion-server-details.yaml","r") as file_object:
        config_dict = yaml.load(file_object, Loader=yaml.SafeLoader)

    client = Client(auth=config_dict['server']['notion_token_cheops']) 

    # dbs = client.databases.retrieve(database_id=config_dict['server']['cheops_db_id'])
   


    if notion_client_new_api:
        page_response = collect_paginated_api( client.data_sources.query,data_source_id=config_dict['server']['stm_source_id'])
    else:
        page_response = collect_paginated_api( client.databases.query,database_id=config_dict['server']['cheops_db_id'])

    

    print("Data retrieved from Notion.\n")

    Ref_Name = []
    ID = []
    Surname = []
    First_Name = []
    Address = []
    Acknow = []
    Country = []
    EMAIL = []
    Institute = []
    Joined = []
    Departed = []
    ORCID = []
    ID_1 = [] # unique number ID
    id = []   # unique hash ID, used for sponsor crossref
    sponsor = [] # unique hash ID of sponsor, could be multiple

    i=1
    for page in (page_response):
        #ref column
        # print(i, end=' ')
        info = page['properties']['Ref name']['title']
        if len(info)==0: continue
        Ref_Name.append(notion_plain_text(info))
        # print(Ref_Name[-1])
        
        #mulit select
        ID.append([i['name'] for i in page['properties']['ID']['multi_select']])
        Country.append([i['name'] for i in page['properties']['Country']['multi_select']])

        # Notion can split a single value across several rich-text fragments.
        Surname.append(notion_plain_text(page['properties']['Surname']['rich_text']))
        First_Name.append(notion_plain_text(page['properties']['First Name']['rich_text']))
        Address.append(notion_plain_text(page['properties']['Address']['rich_text']))
        Acknow.append(notion_plain_text(page['properties']['Acknow']['rich_text']))
        Institute.append(notion_plain_text(page['properties']['Institute']['rich_text']))
        ORCID.append(notion_plain_text(page['properties']['ORCID']['rich_text']) or None)

        #email
        entry =  page['properties']['EMAIL']['email']
        EMAIL.append(entry)

        #dates
        entry = page['properties']['Departed']['date']
        if entry is None:
            Departed.append (entry)
        else:
            Departed.append (entry['start'])

        entry = page['properties']['Joined']['date']
        if entry is None:
            Joined.append (entry)
        else:
            Joined.append (entry['start'])    

        #numbers
        ID_1.append( page['properties']['ID 1']['unique_id']['number'])

        # unique IDs
        id.append(page['id'])

        entry = page['properties']['Sponsor']['relation']
        if entry == []:
            sponsor.append("")
        else:
            sponsor.append([ i['id'] for i in entry])
        i+=1

    table = dict(Ref_Name=Ref_Name, First_Name = First_Name, ID=ID, Surname=Surname, Address=Address, Acknow=Acknow, Country=Country,EMAIL=EMAIL,INSTITUT=Institute, 
    Departed=Departed, Joined=Joined, ORCID=ORCID, ID_1=ID_1, id=id, sponsor=sponsor)
    db= pd.DataFrame.from_dict(table)
    db['Departed'] = pd.to_datetime(db['Departed'])
    db['Joined'] = pd.to_datetime(db['Joined'])



    return db

def load_author_data_from_Notion():
    df = get_CST_DB()
    return df

def load_author_data_from_CSV(filename='CHEOPS_Science_Team.csv'):
    #load the spreadsheet, parse some columns as datetime
    dates = ['Departed', 'Joined']

    df_list1 = pd.read_csv(filename, parse_dates=dates)

    df_list1['ID'] = df_list1['ID'].fillna('').map(
        lambda value: [role.strip() for role in re.split(r'[;,]', value) if role.strip()]
    )
    df_list1['Address'] = df_list1['Address'].fillna('')
    df_list1['Acknow'] = df_list1['Acknow'].fillna('')

    df_list1.rename(columns={'Ref name': 'Ref_Name', 'First Name': 'First_Name'}, inplace=True)
    # df_list1.rename(columns={'Ref name': 'Ref_Name', 'Adress': 'Address', 'First Name': 'First_Name'}, inplace=True)
    return df_list1

def get_initials(fullname):
    """Return the initials of a given name for LaTeX."""
    digraphs = {'sz', 'gy', 'cs', 'dz', 'zs'}
    initials = []
    for name in fullname.split():
        if '-' not in name and '.' in name:
            initials.append(name)
            continue

        parts = []
        for part in filter(None, name.split('-')):
            if part[:2].lower() in digraphs:
                parts.append(part[0].upper() + part[1] + '.')
            else:
                parts.append(part[0].upper() + '.')
        if parts:
            initials.append('-'.join(parts))

    return '~'.join(initials)


# Validate Inputs

print("\n\nWelcome to the author_list tool. \nUsing author data from ", Source_of_author_data,". Writing files to include in LaTeX source ...\n" )

# check if there are duplicate names

assert lead_author not in major_contributors_list, "The lead author should not be in major contributors list"
assert lead_author not in science_enablers_list, "The lead author should not be in science_enablers_list"
assert lead_author not in significant_contributors_list, "The lead author should not be in significant_contributors_list"

assert len(set(major_contributors_list) & set(science_enablers_list))==0, "There must be no common elements in major_contirbutors_list and science_enablers_list"
assert len(set(major_contributors_list) & set(significant_contributors_list))==0, "There must be no common elements in major_contirbutors_list and significant_contributors_list"
assert len(set(science_enablers_list) & set(significant_contributors_list))==0, "There must be no common elements in science_enablers_list and significant_contributors_list"

#initialisation of the lists
first_names=[]
institutes=[]
Family_names=[]
authors_emails=[]
authors_institutes=[]
acknowledgements_always=["CHEOPS is an ESA mission in partnership with Switzerland with important contributions to the payload and the ground segment "+
                   "from Austria, Belgium, France, Germany, Hungary, Italy, Portugal, Spain, Sweden, and the United Kingdom. "+
                   "The CHEOPS Consortium would like to gratefully acknowledge the support received by all the agencies, offices, "+
                   "universities, and industries involved. Their flexibility and willingness to explore new approaches were essential to the success of this mission."
                   +" CHEOPS data analysed in this article will be made available in the CHEOPS mission archive (\\url{https://cheops.unige.ch/archive_browser/})."]
acknowledgements = acknowledgements_always.copy()
institutes_Id=[]


# Non-alphabetical list
authors_nonalpha=[lead_author,]
authors_nonalpha.extend(major_contributors_list)
authors_nonalpha.extend(science_enablers_list)
authors_nonalpha.extend(significant_contributors_list)

flatten = lambda l: [item for sublist in l for item in sublist]

#ensure that all written authors are in the list
manual_author_list = authors_nonalpha.copy()
manual_author_list.extend(selected_list)


#  READ the data of all CHEOPS authors
if Source_of_author_data == 'Notion':
    df_author_information_DB = load_author_data_from_Notion()
elif Source_of_author_data == 'CSV':
    df_author_information_DB = load_author_data_from_CSV(filename=filename_CSV)
elif Source_of_author_data == 'Notion and CSV':
    df_author_information_DB_Notion = load_author_data_from_Notion()
    df_author_information_DB_CSV = load_author_data_from_CSV(filename=filename_CSV)
    
    df= pd.concat([df_author_information_DB_Notion,df_author_information_DB_CSV])
    df=df[df.duplicated(['Ref_Name'])]
    count_row = df.shape[0]
    if count_row>0: print ("Warning: there are ", count_row, " duplicates in CSV. CSV verison is used. It is your responsibility to give correct data.\n" )

    df_author_information_DB= pd.concat([df_author_information_DB_Notion,df_author_information_DB_CSV]).drop_duplicates(subset="Ref_Name", keep='last') # set to 'fist'if you want to give preference to Notion
else:
    assert False, "Please set Source_of_author_data to one of 'Notion', 'CSV', 'Notion_and_CSV'"


warn_about_unusual_characters(df_author_information_DB)


# warn for empty entries:
for author in df_author_information_DB['Ref_Name'].tolist():
    # Check if the 'First Name' is NaN for the current author
    mask = (df_author_information_DB['Ref_Name'] == author) & (df_author_information_DB['First_Name'].isna())
    if mask.any():
        # Print a warning message and replace NaN with an empty string
        print(f"Warning: The first name of author {author} is NaN, replacing by ''\n")
    mask = (df_author_information_DB['Ref_Name'] == author) & (df_author_information_DB['Surname'].isna())
    if mask.any():
        # Print a warning message and replace NaN with an empty string
        print(f"Warning: The surname of author {author} is NaN, replacing by ''\n")
# convert empty entries in CSV to ""
# df_author_information_DB['Surname'].fillna('', inplace=True)
# df_author_information_DB['First_Name'].fillna('', inplace=True)
df_author_information_DB['Surname'] = df_author_information_DB['Surname'].fillna('')
df_author_information_DB['First_Name'] = df_author_information_DB['First_Name'].fillna('')

# for i,row in (df_author_information_DB.iterrows()):
#     print(row['Ref_Name'])

# check that science enablers are in the science enablers list
science_enablers_list_full = df_author_information_DB[['SE' in ids for ids in df_author_information_DB['ID'].to_list()]]['Ref_Name'].to_list()
if not set(science_enablers_list).issubset (science_enablers_list_full):
    print("Warning: you have selected a science enabler that is not in the official science enabler list.\n")

df_manual_selected = df_author_information_DB[df_author_information_DB['Ref_Name'].isin(manual_author_list)]

#check if all entries were found
available_names = set(df_author_information_DB['Ref_Name'])
for refname in manual_author_list:
    if refname not in available_names:
        raise SystemExit(f'Missing author "{refname}" in the database.')

#add all the members of the listed IDs (for exemple : CST, Board, etc.)

mask = np.zeros(df_author_information_DB.shape[0], dtype=bool)    
for id in List_of_ID_to_add: # check all IDs in the "always in paper id list"  using the dataframe method .apply would have been cleaner...
     mask2 = [] 
     for i,r in df_author_information_DB.iterrows(): 
         mask2.append( (id in r['ID']) and r['Departed'] > paper_date and r['Joined'] < paper_date   )  # add AND with date JOINED and DEPARTED values
     # now OR the mask for each run of IDs to add:
     mask = mask | np.array(mask2) 
# use this mask to get a list of all authors that should be added to every paper and add it to the manually selected authors (there will be duplicates!):
df_manual_selected_plus_all_ST = pd.concat([ df_manual_selected, df_author_information_DB[mask]])   

#create the list of all authors of the paper - in arbitrary sort
all_authors=df_manual_selected_plus_all_ST['Ref_Name'].tolist()




# sort all authors from the spreadsheet and notion in alphabetical order, thanks to P. Maxted!
for ref_name in all_authors:
    name = df_author_information_DB[df_author_information_DB['Ref_Name'] == ref_name].Surname.tolist()[0]
    Family_names.append(name.split('.')[-1])
    
df_manual_selected_plus_all_ST['ORCID'] = df_manual_selected_plus_all_ST['ORCID'].fillna('missing')

nfkd = [unicodedata.normalize('NFKD', s) for s in Family_names] 
no_diacrit = [s.encode('ASCII', 'ignore') for s in nfkd]
Id_sort=sorted(range(len(Family_names)), key=lambda k: no_diacrit[k])
all_authors_sorted=[all_authors[i] for i in Id_sort]

# create the author list: add alphabetical list after the manually placed authors (if they are not already there); this removes all duplicates
authors=authors_nonalpha
for author in all_authors_sorted:
    if author not in authors:
        authors.append(author)

author_ack = {}

for author in authors:
    # Check if the 'First Name' is NaN for the current author
    mask = (df_manual_selected_plus_all_ST['Ref_Name'] == author) & (df_manual_selected_plus_all_ST['First_Name'].isna())
    if mask.any():
        # Print a warning message and replace NaN with an empty string
        print(f"The first name of author {author} is NaN, replacing by ''")
        df_manual_selected_plus_all_ST.loc[mask, 'First_Name'] = ''

    mask = (df_manual_selected_plus_all_ST['Ref_Name'] == author) & (df_manual_selected_plus_all_ST['Surname'].isna())
    if mask.any():
        # Print a warning message and replace NaN with an empty string
        print(f"The surname of author {author} is NaN, replacing by ''")
        df_manual_selected_plus_all_ST.loc[mask, 'Surname'] = ''


for author in authors:
    df_current_author_only=df_manual_selected_plus_all_ST[df_manual_selected_plus_all_ST['Ref_Name']==author]

    if  isinstance(df_current_author_only.iloc[0]['First_Name'],str):
        if (df_current_author_only.iloc[0]['First_Name']).strip()=="": 
            print("Warning: author ",  author, " does not have first name.")

      
for author in authors:
    df_current_author_only=df_manual_selected_plus_all_ST[df_manual_selected_plus_all_ST['Ref_Name']==author]

    
    if flag_initials:
        first_names.append(get_initials(df_current_author_only.iloc[0]['First_Name']))
    else:
        first_names.append(re.sub(r"\s+","~",df_current_author_only.iloc[0]['First_Name']))
    
    author_institutes_list=df_current_author_only.iloc[0]['Address']
    #print(author_institutes_list)
    author_institutes_fnn = author_institutes_list.split(';')
   
    #create the list for the institute indices next to the name
    author_institutes=[]
    for institute in author_institutes_fnn:
        # if the institute is already in the list, add its index next to the author name
        if institute.strip() in institutes: 
            author_institutes.append(institutes.index(institute.strip()))
        #if not, create a new entry in the institute list
        elif institute.strip()!="":
            institutes.append(institute.strip())
            author_institutes.append(institutes.index(institute.strip()))
            
    authors_institutes.append(author_institutes)
    
    # Acknowledgements follow the order of the author list.
    for acknowledgement in df_current_author_only.iloc[0]['Acknow'].split(';'):
        acknowledgement = acknowledgement.strip()
        if not acknowledgement or acknowledgement in acknowledgements_always:
            continue
        if acknowledgement not in author_ack:
            acknowledgements.append(acknowledgement)
        recipients = author_ack.setdefault(acknowledgement, [])
        if author not in recipients:
            recipients.append(author)

    # List of emails
    author_email=df_current_author_only.iloc[0]['EMAIL']
    authors_emails.append(author_email)

def magic_merge_acknowledgements(author_ack):
    """Merge simple single-author credits with identical funding text."""
    single_credit = re.compile(
        r"(?P<initials>(?:[A-Z]\.\s*)+[A-Z]?|[A-Z]{2,}[a-z]?)"
        r"\s+acknowledges?\s+(?P<funding>.+)"
    )
    by_funding = {}
    for acknowledgement in author_ack:
        match = single_credit.fullmatch(acknowledgement)
        if match:
            funding = match['funding']
            if not funding.endswith('.'):
                funding += '.'
            initials = match['initials'].strip()
            by_funding.setdefault(funding, []).append((acknowledgement, initials))

    merged = {}
    consumed = set()
    for funding, credits in by_funding.items():
        initials = list(dict.fromkeys(label for _, label in credits))
        if len(initials) < 2:
            continue

        if len(initials) == 2:
            attribution = " and ".join(initials)
        else:
            attribution = ", ".join(initials[:-1]) + ", and " + initials[-1]

        statements = [statement for statement, _ in credits]
        merged[f"{attribution} acknowledge {funding}"] = list(dict.fromkeys(
            author for statement in statements for author in author_ack[statement]
        ))
        consumed.update(statements)

    return {
        **merged,
        **{statement: authors for statement, authors in author_ack.items() if statement not in consumed},
    }


author_ack = magic_merge_acknowledgements(author_ack)


# get all surnames

surnames = []    
orcid    = [] 

for ref_name in authors:
    name = df_author_information_DB[df_author_information_DB['Ref_Name'] == ref_name].Surname.tolist()[0].strip()
    surnames.append(re.sub(r"\s+","~",name))

    orcid_number = df_manual_selected_plus_all_ST[df_manual_selected_plus_all_ST['Ref_Name'] == ref_name].ORCID.tolist()[0]
    #print(orcid_number)
    orcid.append(orcid_number)
   

 
# write the author list, with the institutes indexes, on a column
outF = open("authors.txt", "w")
last_author_idx = len(authors) - 1

for l,line in enumerate(authors): 
  institute_numbers = [str(index + 1) for index in authors_institutes[l]]
  if flag_inst_label:
      institute_numbers = [rf"\ref{{inst:{number}}}" for number in institute_numbers]
  markers = ",".join(institute_numbers) if institute_numbers else "0"
  line_str = f"{first_names[l]}~{surnames[l]}{affil}{{{markers}}}" + affil_close()

  if (orcid[l] != 'missing' and flag_orcid):
      line_str += r"\,$^{\href{https://orcid.org/" + str(orcid[l]) + r"}{\protect\includegraphics[height=0.19cm]{figures/orcid.pdf}}}$"

  if l != last_author_idx:
      line_str+=   author_separator
  if l == last_author_idx - 1: 
    #special treatment for second to last author: write , and not ,
    if author_separator[:4]!= r"\and":
        line_str+=   "and"
  outF.writelines(line_str)
  outF.write("\n")

outF.close()
print("File authors.txt written.")
 
# write the author list
outF = open("authors_lin.txt", "w")
for l,name in enumerate(surnames):
  outF.writelines(f"{first_names[l]} {name},\n")
outF.close()
print("File authors_lin.txt written.")


# write the institute list
outF = open("institutes.txt", "w")
# for l,line in zip(range(len(institutes)),institutes):
last_inst_idx = len(institutes) - 1
for l,line in enumerate(institutes):
  if flag_inst_label:
    line_str = rf"\label{{inst:{l + 1}}} " + line.rstrip()
  else:
    line_str="$^{"+str(l+1)+"}$ "+line.rstrip()
  if l != last_inst_idx: line_str = line_str +r" \and"
  outF.writelines(line_str)
  outF.write("\n")

outF.close()
print("File institutes.txt written.")


# write the acknowledgement list
outF = open("acknowledgements_magic_merge.txt", "w")
for line in acknowledgements_always:
  toprint=line.rstrip()
  if toprint[-1]=='.':
      outF.writelines(line.rstrip()+" ")
  else:
      outF.writelines(line.rstrip()+". ")
  outF.write("\n")

for ack, author in author_ack.items():
  toprint = ack
  if toprint[-1]=='.':
      outF.writelines(toprint+" ")
  else:
      outF.writelines(toprint+". ")
  outF.write("\n")

outF.close()
print("File acknowledgements_magic_merge.txt written.")

# write the acknowledgement list
outF = open("acknowledgements.txt", "w")
for l,line in zip(range(len(acknowledgements)),acknowledgements):
  toprint=line.rstrip()
  if toprint[-1]=='.':
      outF.writelines(line.rstrip()+" ")
  else:
      outF.writelines(line.rstrip()+". ")
  outF.write("\n")

outF.close()
print("File acknowledgements.txt written.")

# write a list of email addresses
outF = open("emails.txt", "w")
for l,line in zip(range(len(authors_emails)),authors_emails):
  if isinstance(line, str):
    toprint=line.rstrip()
    outF.writelines(toprint+", ")

  #outF.write("\n")

outF.close()
print("File emails.txt written.")
print("Done.")
