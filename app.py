import os
from datetime import date, datetime
from zoneinfo import ZoneInfo

import streamlit as st
from dotenv import load_dotenv
from httpx import HTTPError

from catalog import read_rows, upcoming
from supabase import PostgrestAPIError, SupabaseException

load_dotenv()
st.set_page_config(page_title="Trajectory", layout="wide")
mode = os.getenv("TRAJECTORY_MODE", "demo")
today = datetime.now(ZoneInfo("America/Los_Angeles")).date()


def clear():
    st.session_state.update(search="", domain=None, week=False)


def explore(rows):
    st.title("Explore summer opportunities")
    search = st.text_input(
        "Search for program",
        placeholder="Search for program",
        label_visibility="collapsed",
        key="search",
    )
    left, right = st.columns([1, 3], gap="large")
    with left:
        st.subheader("Explore by domain")
        st.button("All", on_click=clear, width="stretch")
        domain = st.radio(
            "Domain",
            sorted({label for p in rows for label in p["domains"]}),
            index=None,
            key="domain",
            label_visibility="collapsed",
        )
        week = st.checkbox("Next 7 days", key="week")
    with right:
        st.subheader("2027 Program Guide")
        matches = upcoming(rows, today, search, domain or "All", week)
        if not matches:
            st.info("No programs match these filters.")
        for p in matches:
            deadline = date.fromisoformat(p["deadline"]) if p["deadline"] else None
            opening = date.fromisoformat(p["opens"]) if p["opens"] else None
            stamp = "Deadline pending"
            if opening and opening > today:
                stamp = f":blue[Opens {opening:%b %d}]"
            elif deadline:
                color = "orange" if (deadline - today).days <= 7 else "green"
                stamp = f":{color}[Deadline {deadline:%b %d}]"
            title = (
                p["name"] if p["route"] == "General" else f"{p['name']} · {p['route']}"
            )
            with st.expander(f"**{title}** · {p['provider']} · {stamp}"):
                st.write(" · ".join(p["domains"]), "·", p["duration"])
                st.write(p["requirements"])
                if opening and opening > today and deadline:
                    st.write(f"Deadline {deadline:%b %d, %Y}")
                if p["website"]:
                    st.link_button("Program website", p["website"])


def pathways(rows):
    st.title("Explore high school experiences")
    school, field = st.columns(2)
    university = school.selectbox("University", sorted({p["university"] for p in rows}))
    selected = [p for p in rows if p["university"] == university]
    major = field.selectbox("Major", sorted({p["major"] for p in selected}))
    for p in selected:
        if p["major"] == major:
            st.progress(p["percentage"], text=f"{p['activity']} · {p['percentage']}%")


brand, nav = st.columns([1, 2])
brand.subheader("Trajectory")
view = nav.segmented_control(
    "View",
    ["Explore", "Pathways"],
    default="Explore",
    label_visibility="collapsed",
    required=True,
)
if mode == "demo":
    st.caption("Local demo · Fictional programs and illustrative percentages")
table = "guide_programs" if view == "Explore" else "guide_pathways"
try:
    rows = read_rows(table, mode, today)
except (ValueError, KeyError, HTTPError, SupabaseException, PostgrestAPIError):
    st.error(
        "Unable to load the guide. Check the server configuration and Supabase connection."
    )
    st.stop()
if not rows:
    st.info("No published entries yet.")
elif view == "Explore":
    explore(rows)
else:
    pathways(rows)
st.divider()
st.caption(f"© {today.year} Trajectory. All rights reserved.")
