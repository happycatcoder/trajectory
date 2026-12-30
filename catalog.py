import os
from datetime import timedelta

from supabase import create_client

FIELDS = {
    "guide_programs": "name,provider,route,domains,duration,requirements,opens,deadline,website",
    "guide_pathways": "university,major,activity,percentage",
}


def read_rows(table, mode, today):
    if mode == "demo":
        return examples(table, today)
    if mode != "supabase":
        raise ValueError("Unknown data mode")
    client = create_client(
        os.environ["SUPABASE_URL"], os.environ["SUPABASE_PUBLISHABLE_KEY"]
    )
    query = client.table(table).select(FIELDS[table])
    if table == "guide_programs":
        query = query.eq("guide_year", 2027).order("id")
    else:
        query = query.order("university").order("major").order("activity")
    rows = []
    while True:
        page = query.range(len(rows), len(rows) + 499).execute().data
        rows.extend(page)
        if len(page) < 500:
            return rows


def examples(table, today):
    if table == "guide_pathways":
        return [
            {
                "university": school,
                "major": "Computer Science",
                "activity": activity,
                "percentage": value,
            }
            for school, scores in [
                ("Georgia Tech", (75, 55, 40)),
                ("Purdue University", (70, 60, 35)),
            ]
            for activity, value in zip(
                ("Computing & robotics", "Leadership", "Research"), scores
            )
        ]
    return [
        {
            "name": name,
            "provider": provider,
            "domains": [domain],
            "route": "General",
            "duration": duration,
            "requirements": requirements,
            "website": None,
            "opens": (today + timedelta(days=start)).isoformat(),
            "deadline": (today + timedelta(days=end)).isoformat(),
        }
        for name, provider, domain, duration, requirements, start, end in [
            (
                "Solar Rover Lab",
                "Pine Valley Institute",
                "Engineering",
                "4 weeks",
                "Submit a team project description and a transcript.",
                -12,
                3,
            ),
            (
                "Community Health Internship",
                "Maple Grove Hospital",
                "Medicine",
                "6 weeks",
                "Applicants must be 16 or older. Include a teacher reference.",
                -10,
                18,
            ),
            (
                "Summer AI Studio",
                "Summit Valley College",
                "Computing",
                "3 weeks",
                "Share a short coding sample and a statement of interest.",
                5,
                32,
            ),
        ]
    ]


def upcoming(rows, today, search, domain, week):
    start = today.isoformat()
    end = (today + timedelta(days=7)).isoformat()
    return sorted(
        (
            p
            for p in rows
            if (domain == "All" or domain in p["domains"])
            and search.strip().casefold()
            in (p["name"] + " " + p["provider"]).casefold()
            and (not p["deadline"] or p["deadline"] >= start)
            and (not week or (p["deadline"] and p["deadline"] <= end))
        ),
        key=lambda p: (p["deadline"] or "9999-12-31", p["name"]),
    )
