import csv
import shutil

from collections import defaultdict
from copy import deepcopy
from itertools import islice, cycle, chain
from pathlib import Path

from helpers_pages import create_scenario_pages, create_survey_page,create_resource_page, create_discrimination_page
from helpers_pages import create_long_pages, create_write_your_own_page, create_video_page
from helpers_utilities import get_strategies, get_tips, clean_up_unicode, has_value, create_puzzle
from helpers_utilities import dir_safe, shuffle, write_output, media_url, lower, get_page_index 
from helpers_utilities import get_reminder_element, get_resources

dir_root = "./make"
dir_csv    = f"{dir_root}/CSV"
dir_out    = f"{dir_root}/~out"

Path(dir_out).mkdir(parents=True,exist_ok=True)

def flat(dictionary, key):
    return dictionary[lower(key)]

def _create_survey_page(row):
    text = clean_up_unicode(row[2])
    title = row[1].strip()

    input_type    = row[3]
    values        = row[4]
    variable_name = row[5]
    condition     = row[6]
    output_name   = row[7]
    media         = media_url(row[8])
    timeout       = row[9]
    image_framed  = "true"
    show_buttons  = None
    is_html       = None

    return create_survey_page(condition=condition, text=text, show_buttons=show_buttons, 
                              media=media, image_framed=image_framed, values=values, 
                              input_type=input_type, variable_name=variable_name, title=title, 
                              output_name=output_name, timeout=timeout, is_html=is_html)


def domain_selection_text():
    return (
        "The domains listed here are some areas that may cause you to feel anxious. " 
        "Please select the one that you'd like to work on during today's training."
        "\n\nWe encourage you to choose different domains to practice thinking "
        "flexibly across areas of your life!"
    )

def create_long_sessions():
    sessions = defaultdict(list)

    with open(f"{dir_csv}/LEIA Interventions, Resources, and Tips - Long Scenarios.csv", "r",encoding="utf-8") as read_file:
        for row in islice(csv.reader(read_file),2,None):

            if not row: continue # Skip empty lines

            domain_1 = row[0].strip()
            domain_2 = row[1].strip() if row[1] else None
            label = row[3]
            image_url = media_url(row[6])
            scenario_description = row[4]
            thoughts = row[7:12]
            feelings = row[12:17]
            behaviors = row[17:22]
            
            if not has_value(scenario_description) or not has_value(label): continue

            dose = create_long_pages(label=label, scenario_description=scenario_description,
                                    thoughts=thoughts, feelings=feelings, behaviors=behaviors, 
                                    image_url=image_url)

            if domain_1: sessions[domain_1].append(dose)
            if domain_2: sessions[domain_2].append(dose)
    
    # shuffle each list of long scenario page groups
    for domain in sessions: shuffle(sessions[domain])

    return {k:iter(cycle(v)) for k,v in sessions.items()}

def create_short_sessions():
    d_sessions  = defaultdict(list)
    d_scenarios = defaultdict(list)

    with open(f"{dir_csv}/LEIA Interventions, Resources, and Tips - Short Scenarios.csv","r", encoding="utf-8", newline='') as read_obj:

        for row in islice(csv.reader(read_obj),1,None):

            domain = row[0].strip()
            title  = row[3]

            if not domain or not title: continue

            scenarios = d_scenarios[domain]
            sessions  = d_sessions[domain]

            # we don't have wyo

            tipe = "unknown" #positive or negative

            image_url = media_url(row[10])
            puzzle1,puzzle2 = map(create_puzzle,row[4:6])

            if puzzle1 == (None,None): continue

            comp_question, choices, answer  = row[6], row[7:9], row[7]

            choices = [c.strip() for c in choices]
            answer = answer.strip()

            if lower(choices[0]).strip() in ['yes','no']: choices = ["Yes","No"]

            shuffle(choices)

            if row[11]: letters_missing = row[11]

            is_first_scenario = len(scenarios) == 0

            scenario = create_scenario_pages(domain=domain, title=title, 
                                            scenario_num=len(d_scenarios[domain]),
                                            puzzle_text_1=puzzle1[0], word_1=puzzle1[1],
                                            comp_question=comp_question, answers=choices,
                                            correct_answer=answer, word_2=puzzle2[1],
                                            puzzle_text_2=puzzle2[0], image_url=image_url,
                                            n_missing=letters_missing,
                                            is_first=is_first_scenario, tipe=tipe)

            scenarios.append(scenario)

            if len(scenarios) == 10:
                sessions.append(list(chain(*scenarios)))
                scenarios.clear()

    return d_sessions

def create_surveys():
    accepted = ["ema_pre", "forced_ema_pre", "ema_mid", "ema_post", "int_1", "int_2", "int_3", "int_4", "int_5"]
    accepted = [lower(a) for a in accepted]
    surveys  = defaultdict(lambda: defaultdict(list))

    # Open the file with all the content
    with open(f"{dir_csv}/LEIA Interventions, Resources, and Tips - Surveys.csv", "r", encoding="utf-8") as read_obj:
        for row in islice(csv.reader(read_obj),1,None):
            lookup_id = row[0].lower()
            group_id = row[5].lower()

            if lookup_id in accepted:
                survey_page = _create_survey_page(row)
                
                if(lookup_id in ["int_1","int_2","int_3","int_4","int_5"]):
                    del survey_page["condition"]

                if(lookup_id in ["int_1", "int_2", "int_3"]):
                    surveys[lookup_id][group_id].append(survey_page)
                else:
                    surveys[lookup_id]['default'].append(survey_page)
                
    return surveys

def create_write_your_own_session():
    pages = []
    with open(f"{dir_csv}/MTM_write_your_own.csv", "r", encoding="utf-8") as f:
        for row in islice(csv.reader(f),1,None):
            text = clean_up_unicode(row[4])
            if text:
                title = row[1]
                input_1 = row[5]
                input_name = row[18]
                pages.append(create_write_your_own_page(text, input_1, title, input_name))
    return pages

def create_resource_dose_creator():
    strategies  = get_strategies(file_path=f"{dir_csv}/LEIA Interventions, Resources, and Tips - Strategies.csv")
    tips        = get_tips(file_path=f"{dir_csv}/LEIA Interventions, Resources, and Tips - Tips.csv")
    resources   = get_resources(file_path=f"{dir_csv}/LEIA Interventions, Resources, and Tips - Resources.csv")

    return lambda domain: [create_resource_page(tips, strategies, resources, domain)]

def create_discrimination_resource_page():
    with open(f"{dir_csv}/LEIA Interventions, Resources, and Tips - Discrimination Resources.csv", "r", encoding="utf-8") as f:

        page = {
            "header_text": "Resources",
            "elements": []
                }

        for row in islice(csv.reader(f),3, None):
            subdomain = row[0]
            name = row[1]
            link = row[2]
            text = row[3]

            page['elements'].append({"type": "Text", "html": True, "text": f"<b><font color=\"#9769ED\" size=6>{name}</font></b><br/><br/>{text}<br/><br/><a href=\"{link}\">{link}</a><br/><br/><br/><br/>"})

    return page

def create_discrimination_domain():
    pages = defaultdict(list)
    with open(f"{dir_csv}/LEIA Interventions, Resources, and Tips - Discrimination Options.csv", "r", encoding="utf-8") as f:
        for row in islice(csv.reader(f),1,None):
            session = row[1].strip()
            input = row[3].strip()

            if lower(input) == 'resources':
                text = row[4].strip()
                page = create_discrimination_resource_page()
                page["elements"].insert(0, {"type": "Text", "html": True, "text": f"<b>{text}</b><br/><br/><br/><br/>"})
                page["condition"] = ["discrim_choice","=",2]
            
            elif session != '':
                page = create_discrimination_page(row)

                if lower(input) == 'puzzle':
                    page["elements"][0]["text"] = page["elements"][0]["text"].rsplit(" ", 1)[0]
                    page["elements"][1]["words"] = [row[5]]
                    page["elements"][1]["missing_letter_count"] = 1

            else: continue

            if lower(session)=='all':
                pages["1"].append(page)
                pages["2"].append(page)

            else:
                pages[session].append(page)


    return pages


surveys         = create_surveys()
short_sessions  = create_short_sessions()         # dict of short session iter by domain
long_sessions   = create_long_sessions()          # dict of long session cycle by domain
resources       = create_resource_dose_creator()  # lambda that takes a domain and returns a dose
discrimination  = create_discrimination_domain()

domains  = short_sessions.keys()
sessions = defaultdict(list)

for domain in domains:
    for short_session in short_sessions[domain]:
        if sessions[domain] and len(sessions[domain]) % 5 == 0:
            sessions[domain].append(next(long_sessions[domain]))
        else:
            sessions[domain].append(short_session)

internal_selections = {
    "Academics/Work/Career Development" : "academics",
    "Family & Home Life"                : "family",
    "Romantic Relationships"            : "dating",
    "Finances"                          : "finances",
    "Mental Health"                     : "mental",
    "Physical Health"                   : "physical",
    "Social Situations"                 : "social",
    "Discrimination"                    : "discrimination"
}
shown_selections = {
    "Academics/Work/Career" : "academics",
    "Family & Home Life"    : "family",
    "Romantic Relationships": "dating",
    "Finances"              : "finances",
    "Mental Health"         : "mental",
    "Physical Health"       : "physical",
    "Social Situations"     : "social",
    "Discrimination"        : "discrimination"
}

surveys["int_1-2"] = surveys["int_1"]
surveys["int_1-2"].update(surveys["int_2"])

shuffle(surveys["int_1-2"], "int_1-2")
del surveys["int_1"]

# Define folders
folders = {}

folders['sessions/__flow__.json'] = {"mode":"sequential", "order": ["ema_pre","int_1-2","int_2","ema_mid","domains","int_3","int_4","int_5","ema_post"] }
folders['sessions/ema_pre'] = flat(surveys, "ema_pre")
folders['sessions/forced_ema_pre'] = flat(surveys, "forced_ema_pre")
folders['sessions/int_1-2'] = flat(surveys,"int_1-2")
folders['sessions/int_2'] = flat(surveys, "int_2")
folders['sessions/int_1-2/__flow__.json'] = {"mode":"sequential", "take": 1, "condition": ["interest","=",0,"&&","socialcontext","in",[0,1],"&&","preanxious",">","2","||","preanxious_forced","in",[3,4,5,6,7]], "repeat":True }
folders['sessions/int_2/__flow__.json'] = {"mode":"sequential", "take": 1, "condition": ["interest","=",0,"&&","socialcontext","=",2,"&&","preanxious",">","2","||","preanxious_forced","in",[3,4,5,6,7]], "repeat":True }
folders['sessions/ema_mid'] = flat(surveys,"ema_mid")

folders['sessions/domains/discrimination'] = discrimination
folders['sessions/domains/discrimination/__flow__.json'] = {"mode": "sequential", "take": 1, "repeat": True}

folders['sessions/domains/__flow__.json'] = {"mode":"select", "column_count":2, "text": domain_selection_text(), "title":"MindTrails", "selections": shown_selections, "condition": ["interest","=",0,"||","preanxious_forced","in",[1,2,3,4,5,6,7]] }
for domain, doses in sessions.items():
        folders[f'sessions/domains/{internal_selections[domain]}/__flow__.json'] ={"mode":"sequential", "take":1, "repeat":True }
        for i, dose in enumerate(doses,1):
            folders[f'sessions/domains/{internal_selections[domain]}/{i}'] = dose

folders['sessions/int_3/__flow__.json'] = {"mode":"sequential", "take": 1, "condition": ["interest","=",0,"&&","socialcontext","=",1,"&&","preanxious","<",3,"||","preanxious_forced","<",3], "repeat":True }
folders['sessions/int_3'] = flat(surveys,"int_3")
folders['sessions/int_4/__flow__.json'] = {"mode":"sequential", "take": 1, "condition": ["interest","=",1,"&&","socialcontext","in",[1,2],"&&","interest_forced","!=",0,"&&","interest_forced","!=",1], "repeat":True }
folders['sessions/int_4'] = flat(surveys,"int_4")
folders['sessions/int_5/__flow__.json'] = {"mode":"sequential", "take": 1, "condition": ["interest","=",1,"&&","socialcontext","=",0,"&&","interest_forced","!=",0,"&&","interest_forced","!=",1], "repeat":True }
folders['sessions/int_5'] = flat(surveys,"int_5")
folders['sessions/ema_post'] = flat(surveys,"ema_post")
folders['sessions/ema_post/__flow__.json'] = {"condition":["interest","=",0]}

folders['sessions_testing/ema_pre'] = flat(surveys,"ema_pre")
folders['sessions_testing/forced_ema_pre'] = flat(surveys, "forced_ema_pre")
folders['sessions_testing/int_1-2'] = flat(surveys,"int_1-2")
folders['sessions_testing/ema_mid'] = flat(surveys,"ema_mid")
folders['sessions_testing/int_1-2/__flow__.json'] = {"mode":"sequential", "take": 1, "repeat":True }
folders['sessions/ema_mid'] = flat(surveys,"ema_mid")
folders['sessions_testing/domains/discrimination'] = discrimination
folders['sessions_testing/domains/discrimination/__flow__.json'] = {"mode": "sequential", "take": 1, "repeat": True}
folders['sessions_testing/domains/__flow__.json'] = {"mode":"select", "column_count":2, "text": domain_selection_text(), "title":"MindTrails", "selections": shown_selections }
for domain, doses in sessions.items():
        folders[f'sessions_testing/domains/{internal_selections[domain]}/__flow__.json'] ={"mode":"sequential", "take":1, "repeat":True }
        for i, dose in enumerate(doses,1):
            folders[f'sessions_testing/domains/{internal_selections[domain]}/{i}'] = dose
folders['sessions_testing/int_3'] = flat(surveys,"int_3")
folders['sessions_testing/int_4'] = flat(surveys,"int_4")
folders['sessions_testing/int_5'] = flat(surveys,"int_5")
folders['sessions_testing/ema_post'] = flat(surveys,"ema_post")

# The testing menu opens EMA mid on its own, with no earlier answers set, so its pages carry no condition.
folders['sessions_testing/ema_mid'] = deepcopy(folders['sessions_testing/ema_mid'])
for pages in folders['sessions_testing/ema_mid'].values():
    for page in pages: page.pop("condition", None)

#SESSION
    #EMA_PRE (always do this and follow conditions within)
    #INT_1&2 (randomly shuffled; do 1; only do if interest = 0 & socialcontext in 0 1  & preanxious > 2)
    #INT_2 (do if interest = 0 & socialcontext = 2 & preanxious > 2)
    #EMA_MID (do if INT_1 or INT_2 conditions are met)
    #DOMAIN (only do this if interest = 0)
    #INT_3 (only do 1; do it in order; only do this if #interest = 0 & socialcontext = 1 & preanxious < 3)
    #INT_4 (only do 1; do it in order; only do this if interest = 1 & socialcontext in 1 2)
    #INT_5 (only do 1; do it in order; only do this if interest = 1 & socialcontext = 0)
    #EMA_POST (always do this and follow conditions within)

# Delete old JSON
shutil.rmtree(f"{dir_out}/sessions",ignore_errors=True)
shutil.rmtree(f"{dir_out}/sessions_testing",ignore_errors=True)

# Write new JSON
write_output(f"{dir_out}", folders)
