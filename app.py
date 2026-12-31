import os
from base64 import b64encode
from datetime import date, datetime, timedelta
from html import escape
from pathlib import Path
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
assets = Path(__file__).parent / "assets"
PAGE_SIZE = 20


@st.cache_data(ttl=60, show_spinner=False)
def public_rows(table, source, day, project):
    return read_rows(table, source, day)


def reset_page():
    st.session_state.limit = PAGE_SIZE


def clear():
    st.session_state.update(search="", domain=None, week=False)
    reset_page()


def more():
    st.session_state.limit += PAGE_SIZE


def domain_options(rows):
    return sorted({label for p in rows for label in p["domains"]})


def remove_domain():
    st.session_state.domain = None
    reset_page()


@st.dialog("Browse domains", position="left")
def domain_menu(domains):
    selected = st.session_state.get("domain")
    filtered = st.session_state.get("search") or st.session_state.get("week")
    with st.container(key="domain_drawer", gap=None):
        for domain in [None, *domains]:
            if st.button(
                domain or "All",
                key=f"pick_{domain or 'all'}",
                type="primary"
                if domain == selected and (domain or not filtered)
                else "tertiary",
                width="stretch",
            ):
                # Apply the choice before the main view's widgets are created.
                st.session_state.drawer_choice = domain
                st.rerun()


def header():
    with st.container(key="mast"):
        brand, middle, nav = st.columns([1.15, 2.8, 1.2], vertical_alignment="center")
        if brand.button("Browse domains", icon=":material/menu:", key="menu"):
            domain_menu(domain_options(load_catalog("guide_programs")))
        brand.html("""<div class="wordmark">Trajectory</div>""")
        view = nav.segmented_control(
            "View",
            ["Explore", "Pathways"],
            default="Explore",
            label_visibility="collapsed",
            required=True,
            key="views",
            width="stretch",
        )
        if view == "Explore":
            middle.text_input(
                "Search for program",
                type="search",
                live="180ms",
                placeholder="Search for program",
                label_visibility="collapsed",
                key="search",
                on_change=reset_page,
                icon=":material/search:",
            )
            if active := st.session_state.get("domain"):
                middle.button(f"{active}  ✕", key="chip", on_click=remove_domain)
        else:
            # Keep Explore filters while its widgets are absent on Pathways.
            for key in ("search", "domain", "week"):
                if key in st.session_state:
                    st.session_state[key] = st.session_state[key]
    return view


def hero(view):
    if view == "Explore":
        label = "High school opportunities &nbsp; / &nbsp; 2027"
        title = "Explore summer opportunities"
        intro = "Find internships, research and programs for high school students."
    else:
        label = "Explore high school pathways"
        title = "What did students do before college?"
        intro = "Explore the courses, activities and projects students pursued in high school."
    photo = b64encode((assets / f"{view.lower()}.jpg").read_bytes()).decode()
    st.html(f"""<section class="hero">
        <img alt="" src="data:image/jpeg;base64,{photo}">
        <div class="kicker">{label}</div><h1>{title}</h1><p>{intro}</p>
        </section>""")


def program_card(p, day):
    deadline = date.fromisoformat(p["deadline"]) if p["deadline"] else None
    opening = date.fromisoformat(p["opens"]) if p["opens"] else None
    tone, label = "pending", "Deadline pending"
    if opening and opening > day:
        tone, label = "opening", f"Opens {opening:%b %d}"
    elif deadline:
        tone = "urgent" if deadline <= day + timedelta(days=7) else "deadline"
        label = f"Deadline {deadline:%b %d}"
    name = escape(p["name"])
    if p["route"] != "General":
        name += " · " + escape(p["route"])
    link = ""
    if p["website"] and p["website"].startswith("https://"):
        link = f"""<a href="{escape(p["website"])}" target="_blank" rel="noopener noreferrer"
        aria-label="Open {name} website" title="Program website"></a>"""
    dates = "".join(
        f"<div><dt>{key}</dt><dd>{value:%b %d, %Y}</dd></div>"
        for key, value in [("Opens", opening), ("Deadline", deadline)]
        if value
    )
    return f"""<div class="program">
      <details name="programs"><summary><strong>{name}</strong>
      <span class="provider">{escape(p["provider"])} <span class="stamp {tone}">{label}</span></span>
      </summary><div class="info"><dl><div><dt>Duration</dt><dd>{escape(p["duration"])}</dd></div>{dates}</dl>
      <div class="kicker">Application requirements</div><p>{escape(p["requirements"])}</p>
      <small>{escape(" · ".join(p["domains"]))}</small></div></details>{link}</div>"""


def explore(rows):
    search = st.session_state.search
    left, right = st.columns([1, 3.25], gap="medium")
    domains = domain_options(rows)
    with left, st.container(key="domains"):
        all_active = not (
            search or st.session_state.get("domain") or st.session_state.get("week")
        )
        st.button(
            "All",
            key="all_domains",
            on_click=clear,
            width="stretch",
            type="primary" if all_active else "secondary",
            icon=":material/grid_view:",
        )
        domain = st.radio(
            "Domain",
            domains,
            index=None,
            key="domain",
            label_visibility="collapsed",
            on_change=reset_page,
        )
    with right, st.container(key="guide"):
        with st.container(
            horizontal=True,
            vertical_alignment="center",
            horizontal_alignment="distribute",
            key="tools",
        ):
            st.html('<h2 class="guideTitle">2027 Program Guide</h2>', width="content")
            week = st.checkbox("Next 7 days", key="week", on_change=reset_page)
        matches = upcoming(rows, today, search, domain or "All", week)
        if not matches:
            st.info("No matching programs. Select All to clear your filters.")
            return
        limit = st.session_state.setdefault("limit", PAGE_SIZE)
        cards = "".join(program_card(p, today) for p in matches[:limit])
        st.html(f'<div class="programs">{cards}</div>')
        if len(matches) > limit:
            st.button(
                "Show more programs",
                key="more_programs",
                on_click=more,
                width="stretch",
                icon=":material/expand_more:",
            )


def pathways(rows):
    st.title("Explore high school experiences")
    school, field = st.columns(2)
    university = school.selectbox("University", sorted({p["university"] for p in rows}))
    selected = [p for p in rows if p["university"] == university]
    major = field.selectbox("Major", sorted({p["major"] for p in selected}))
    for p in selected:
        if p["major"] == major:
            st.progress(p["percentage"], text=f"{p['activity']} · {p['percentage']}%")


def load_catalog(table):
    try:
        return public_rows(table, mode, today, os.getenv("SUPABASE_URL"))
    except (ValueError, KeyError, HTTPError, SupabaseException, PostgrestAPIError):
        st.error(
            "Unable to load the guide. Check the server configuration and Supabase connection."
        )
        st.stop()


if "drawer_choice" in st.session_state:
    choice = st.session_state.pop("drawer_choice")
    st.session_state.views = "Explore"
    if choice is None:
        clear()
    else:
        st.session_state.domain = choice
        reset_page()

st.html(assets / "style.css")
view = header()
hero(view)
if mode == "demo":
    st.caption("Local demo · Fictional programs and illustrative percentages")
table = "guide_programs" if view == "Explore" else "guide_pathways"
rows = load_catalog(table)
if not rows:
    st.info("No published entries yet.")
elif view == "Explore":
    explore(rows)
else:
    pathways(rows)
st.html(f'<div class="copyright">© {today.year} Trajectory. All rights reserved.</div>')
