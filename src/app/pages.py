# The seven Explore pages, in story order. Each page asks one question and shows 4-6 charts about it.
# Every chart: (key in views.py, title, one-line "how to read", wide = spans the full width).
# "tasks" = the analysis tasks (TASKS below) the page supports; see reports/task_view_map.md.
# Own code. Library used: Dash.

from dash import html

TASKS = {
    "T1": "Explore which human activities and victim characteristics co-occur with which species and regions",
    "T2": "Compare two user-defined groups of attacks (scenarios A vs B)",
    "T3": "Investigate how the fatal share varies across species, activity, scenario and region",
    "T4": "Explore associations between country context (income, forest, farmland, rural population, internet) and attacks",
    "T5": "Discover seasonal and long-term temporal patterns",
    "T6": "Locate where attacks happen",
    "T7": "Judge how much evidence supports a pattern (n, unknowns, confidence intervals)",
    "T8": "Look up individual cases",
}


def task_lines(keys):
    """One small grey line per task, shown under a page title."""
    return html.Div([html.Div(f"{k} – {TASKS[k]}") for k in keys],
                    style={"fontSize": "12px", "color": "#777", "margin": "2px 0 8px"})


PAGES = [
    {
        "title": "Who attacks, and why?",
        "tasks": ["T1", "T3"],
        "intro": "12 species from 3 animal families. Every attack has a reason: was the animal hunting, "
                 "surprised, or defending its cubs? Click a bar or a matrix cell to select those attacks.",
        "charts": [
            ("species_bars", "Which animals attack?", "Bar length = reported attacks. Colour = animal family.", False),
            ("radar_profile", "Profile of your selection", "Each axis = % of attacks. Grey = all attacks, blue = your selection.", False),
            ("sankey", "From animal, to reason, to outcome", "Follow the bands: width = number of attacks. Grey = unknown.", True),
            ("matrix", "Any two attributes against each other",
             "Choose rows and columns on the left. Square size = attacks, colour = share that was fatal.", True),
        ],
    },
    {
        "title": "When does an attack turn deadly?",
        "tasks": ["T3", "T7"],
        "intro": "About one in three reported attacks was fatal, but this changes a lot with the situation. "
                 "Click a dot or a country to see how the other charts change.",
        "charts": [
            ("waffle", "Out of 100 attacks, how many died?", "Each square is one attack, red = the person died.", False),
            ("fatal_scenario", "Deadliness by reason for the attack",
             "Dot = % fatal, grey line = 95% confidence interval (wider = less certain), n = attacks.", False),
            ("fatal_species", "Deadliness by animal", "Same reading. Dotted line = overall fatal share.", False),
            ("fatal_daytime", "Deadliness by time of day", "Same reading. Only attacks where the time of day is known.", False),
            ("fatal_map", "Deadliness by country", "Darker red = larger share fatal. Grey = fewer than 10 known outcomes.", True),
        ],
    },
    {
        "title": "Where do attacks happen?",
        "tasks": ["T6"],
        "intro": "Attacks are recorded in 37 countries, but very unevenly: India alone has more than half of the "
                 "records. Click a country to select it.",
        "charts": [
            ("count_map", "How many attacks per country?", "Darker blue = more reported attacks (log scale: 1, 10, 100, 1000).", False),
            ("point_map", "Exact locations", "One dot per attack with coordinates. Colour = family. Open circle = only the area centre is known.", False),
            ("top_scenario_map", "The most common reason, per country", "Colour = most common reason, same colours as page 1.", False),
            ("country_radar", "Same animal, different country",
             "Profile of one species in its top countries. Select a species in the matrix below to change it.", False),
            ("region_species_matrix", "Which animals, in which region?", "Square size = attacks, colour = share fatal.", True),
        ],
    },
    {
        "title": "What were people doing?",
        "tasks": ["T1"],
        "intro": "What a person was doing when the attack happened differs strongly between poorer and richer "
                 "countries. Click a coloured block, bar or cell to select.",
        "charts": [
            ("marimekko", "Activity by country income class",
             "Column width = number of attacks, colours = what the victims were doing.", True),
            ("activity_bars", "Detailed activities", "Bar = % of selected attacks; black tick = % of all attacks.", False),
            ("top_activity_map", "The most common activity, per country", "Colour = most common activity (same colours as above).", False),
            ("activity_species_matrix", "Which activity, which animal?", "Square size = attacks, colour = share fatal.", True),
        ],
    },
    {
        "title": "Who are the victims?",
        "tasks": ["T1", "T3"],
        "intro": "Most victims are adults, but children are the main victims of a few species. "
                 "Click a dot, bar or country to select.",
        "charts": [
            ("sunburst", "Children: which animals, which activities?",
             "Centre = victim age, ring = animal, outer ring = activity. Click the centre to see adults too.", False),
            ("child_share", "Share of victims that were children", "One dot per animal (where age is known). Colour = family.", False),
            ("party_bars", "Was the victim alone or in a group?", "Bar = % of selected attacks; black tick = % of all attacks.", False),
            ("child_map", "Child victims per country", "Darker orange = larger share of children. Only countries with 10+ known ages.", False),
        ],
    },
    {
        "title": "When do attacks happen?",
        "tasks": ["T5"],
        "intro": "Season, year and time of day. Click a month, a calendar cell or a year to select it.",
        "charts": [
            ("month_rose", "Which months?", "Petal length = % of attacks in that month. December sits next to January.", False),
            ("daytime_species", "Day or night?", "Share of each animal's attacks by day, twilight and night.", False),
            ("calendar", "Month by year", "Each cell = one month in one year; darker = more attacks.", True),
            ("year_area", "Attacks per year", "Stacked by family. Later years also have more reporting, not only more attacks.", True),
        ],
    },
    {
        "title": "Rich and poor countries",
        "tasks": ["T4", "T3"],
        "intro": "Countries are grouped by the World Bank income class in 2010 (average income per person). "
                 "In poorer countries people are attacked while working, and most deaths happen there. "
                 "Click a bar, dot, line or country to select.",
        "charts": [
            ("deaths_income", "Where did the people who died live?",
             "Bar = people killed, colours = animal family. Most deaths: lower-income countries, mostly by big cats.", False),
            ("fatal_income", "How deadly is an attack, per income class?",
             "Dot = % fatal, grey line = 95% confidence interval, n = attacks with known outcome.", False),
            ("work_vs_leisure", "Working or on a day out?",
             "Brown = % of victims who were working, blue = % on a recreational trip. They swap between poor and rich.", False),
            ("income_map", "Income class of each country", "Colour = World Bank income class (2010). Only countries with attacks.", False),
            ("income_trend", "Attacks per decade", "One line per income class (exact years only). Ups and downs also reflect how much was reported and collected.", False),
            ("child_income", "Are children attacked more in poorer countries?",
             "Bar = % of victims who were children, line = 95% interval. Poorest and richest countries are about equal.", False),
        ],
    },
]
