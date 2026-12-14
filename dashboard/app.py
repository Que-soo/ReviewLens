"""ReviewLens - Customer Sentiment Command Center.

A fresh, database-backed Streamlit application for branch managers and analysts.
All dashboard data is read from XAMPP MySQL (`reviewlens`); new raw datasets are
uploaded from the Data Manager tab and published by the analytics pipeline.

Run:
    streamlit run dashboard/app.py
"""
from __future__ import annotations

import sys
from datetime import timedelta
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from wordcloud import STOPWORDS, WordCloud

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import db  # noqa: E402
import ingest_central as ingest  # noqa: E402

# ------------------------------------------------------------------ theme
# One palette for the whole system.
# - Sentiment always uses RED / AMBER / TEAL.
# - Magnitude and categories use one cool blue-teal family.
# - Amber appears only as a "notable" highlight in heatmaps.
NAVY = "#12263f"
BLUE = "#2f6fdb"
DEEP_BLUE = "#1f5597"
TEAL = "#15a37e"
AMBER = "#f2a93b"
RED = "#d94a5e"
SLATE = "#8892a4"
MUTED_BAR = "#cbd2dc"
GRID = "rgba(136,146,164,0.16)"

SENTIMENTS = ["Negative", "Neutral", "Positive"]
SENT_COLORS = {"Negative": RED, "Neutral": AMBER, "Positive": TEAL}
SENT_TINTS = {"Negative": "#fdecee", "Neutral": "#fff4de", "Positive": "#e3f6ef"}

# Sequential blues for density/magnitude.
RAMP = ["#f4efff", "#e4d7ff", "#c9b2fa", "#a884f3", "#8b5cf6", "#6d28d9", "#5b21b6"]
# Light-only purples for the treemap so dark labels stay readable.
VOLUME_RAMP = ["#f6f2ff", "#e9ddff", "#d3bdfb", "#b794f5", "#8b5cf6"]
# Amber ramp reserved for notable heatmap cells.
AMBER_RAMP = ["#fdf0d8", "#f8d79a", "#f2a93b", "#d88715"]
# Cool categorical accents for non-sentiment groups.
CATEGORICAL = ["#2f6fdb", "#15a37e", "#5b6ee1", "#2fa8b8", "#7c66d6", "#4c8bf5"]
# Distinct, colour-blind-friendly hues for complaint themes. Indexed by the
# chain-wide theme order, so a theme keeps the same colour in every visual.
THEME_PALETTE = [
    "#1f77b4",  # Missing item - blue
    "#e07b39",  # Wrong order - orange
    "#1baf7a",  # Late delivery - green
    "#7c66d6",  # Small portion - purple
    "#d94a5e",  # Food quality - red
    "#2fa8b8",  # Staff & service - cyan
    "#a9762f",  # Packaging - brown
    "#5b8c3e",  # Cold food - olive
    "#6b7280",  # Hygiene - grey
]
WORDCLOUD_COLORS = [BLUE, TEAL, "#5b6ee1", "#2fa8b8", AMBER, DEEP_BLUE]

# Board-update design accents
PURPLE = "#8b5cf6"
PURPLE_DARK = "#6d28d9"
RAIL = "#1f2a44"
CANVAS = "#f5f6f8"

st.set_page_config(
    page_title="ReviewLens | Sentiment Command Center",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
<style>
.stApp, .block-container {background:#f5f6f8;}
.block-container {padding-top: 1.2rem; padding-bottom: 3rem; max-width: 1600px;}
h1 {font-size: 1.85rem; letter-spacing: -0.02em; color:#12263f;}
h2 {font-size: 1.2rem; letter-spacing: -0.01em; color:#12263f;}
h3 {font-size: 1.02rem; color:#12263f;}
section[data-testid="stSidebar"] {background:#1f2a44; border-right:1px solid #111827;}
section[data-testid="stSidebar"] h1,
section[data-testid="stSidebar"] h2,
section[data-testid="stSidebar"] h3,
section[data-testid="stSidebar"] label,
section[data-testid="stSidebar"] p,
section[data-testid="stSidebar"] span {color:#eef2ff !important;}
section[data-testid="stSidebar"] .stMultiSelect,
section[data-testid="stSidebar"] .stDateInput,
section[data-testid="stSidebar"] .stTextInput {background:#f8fafc; border-radius:8px;}
.rl-header {display:flex; justify-content:space-between; align-items:center;
            background:#ffffff; border:1px solid #e6e8ee; border-radius:12px;
            padding:14px 20px; margin-bottom:16px; box-shadow:0 1px 3px rgba(16,24,40,.05);}
.rl-header h1 {margin:0; font-size:1.7rem;}
.rl-header .meta {color:#667085; font-size:0.82rem;}
.rl-card {background:#ffffff; border:1px solid #e6e8ee; border-radius:12px;
          box-shadow:0 1px 3px rgba(16,24,40,.06); padding:16px; margin-bottom:14px;}
.rl-card-purple {background:linear-gradient(120deg,#8b5cf6,#a855f7); color:#ffffff;
                 border-radius:12px 12px 0 0; padding:12px 16px; margin:-16px -16px 14px;
                 display:flex; justify-content:space-between; align-items:center;}
.rl-card-purple .big {font-size:1.5rem; font-weight:700;}
.rl-kpi {background:#ffffff; border:1px solid #e6e8ee; border-top:4px solid #8b5cf6;
         border-radius:12px; padding:14px 16px; min-height:104px;
         box-shadow:0 1px 3px rgba(16,24,40,.06);}
.rl-kpi .label {color:#667085; font-size:0.78rem; text-transform:uppercase;
                letter-spacing:0.06em; font-weight:700;}
.rl-kpi .value {font-size:1.85rem; font-weight:700; color:#12263f; line-height:1.25;}
.rl-kpi .sub {color:#667085; font-size:0.8rem;}
.rl-note {color:#667085; font-size:0.86rem;}
.rl-badge {display:inline-block; background:#ede9fe; color:#6d28d9; border-radius:999px;
           padding:3px 10px; font-size:0.76rem; font-weight:700;}
.rl-risk {background:#ffffff; border-left:3px solid #f59e0b; border-radius:8px;
          padding:9px 12px; margin-bottom:8px; box-shadow:0 1px 2px rgba(16,24,40,.05);}
.rl-risk .issue {font-weight:600; color:#12263f; font-size:0.88rem;}
.rl-risk .meta {color:#667085; font-size:0.76rem;}
div[data-testid="stMetric"] {background:#ffffff; border:1px solid #e6e8ee;
                             border-radius:10px; padding:10px 12px;}

/* Filter controls on the navy rail */
section[data-testid="stSidebar"] input,
section[data-testid="stSidebar"] textarea {color:#12263f !important;}
section[data-testid="stSidebar"] div[data-testid="stRadio"] label {
    background:#f8fafc; border-radius:8px; padding:6px 10px; color:#12263f !important;
    font-size:0.82rem; margin-right:4px;
}
section[data-testid="stSidebar"] button {border-radius:8px !important;}
section[data-testid="stSidebar"] button[kind="secondary"] {
    background:#d94a5e !important; color:#ffffff !important; border:none !important;
}
section[data-testid="stSidebar"] button[kind="secondary"]:hover {background:#b91c3c !important;}
section[data-testid="stSidebar"] hr {border-color:#3b4a6b !important;}

/* All dropdown filters */
section[data-testid="stSidebar"] div[data-testid="stMultiSelect"] > div,
section[data-testid="stSidebar"] div[data-testid="stDateInput"] > div {
    background:#f8fafc; border:1px solid #d8dce5; border-radius:8px;
}
/* Chips inside dropdowns are buttons in Streamlit, so override the red button rule. */
section[data-testid="stSidebar"] div[data-testid="stMultiSelect"] button,
section[data-testid="stSidebar"] div[data-testid="stMultiSelect"] span {
    background:#ede9fe !important; color:#6d28d9 !important;
    border-color:#ede9fe !important; border-radius:6px !important;
}
section[data-testid="stSidebar"] div[data-testid="stCheckbox"] {
    background:transparent !important;
}
section[data-testid="stSidebar"] div[data-testid="stCheckbox"] label {
    background:transparent !important; color:#eef2ff !important;
}
section[data-testid="stSidebar"] div[data-testid="stCheckbox"] label * {
    color:#eef2ff !important;
}
section[data-testid="stSidebar"] div[data-testid="stCheckbox"] label > div:has(svg),
section[data-testid="stSidebar"] div[data-testid="stCheckbox"] label > div:has(svg) * {
    background:#8b5cf6 !important; color:#ffffff !important;
    border-color:#8b5cf6 !important;
}

/* Date range: override the red calendar button and make the placeholder readable. */
section[data-testid="stSidebar"] div[data-testid="stDateInput"] > div {
    background:#ffffff; border:1px solid #d8dce5; border-radius:8px;
}
section[data-testid="stSidebar"] div[data-testid="stDateInput"] button {
    background:#f8fafc !important; color:#6d28d9 !important;
    border:none !important; border-radius:6px !important;
}
section[data-testid="stSidebar"] div[data-testid="stDateInput"] button:hover {
    background:#ede9fe !important;
}
section[data-testid="stSidebar"] div[data-testid="stDateInput"] input,
section[data-testid="stSidebar"] div[data-testid="stDateInput"] input::placeholder,
section[data-testid="stSidebar"] div[data-testid="stDateInput"] span {
    color:#475569 !important; opacity:1 !important;
}
section[data-testid="stSidebar"] div[data-testid="stDateInput"] input:focus {
    outline:none !important; box-shadow:0 0 0 2px rgba(139,92,246,.28) !important;
    border-color:#8b5cf6 !important;
}

/* Calendar popup renders outside the sidebar, so style it globally. */
::selection {background:#ede9fe !important; color:#6d28d9 !important;}
.react-datepicker {border:1px solid #e6e8ee !important; border-radius:12px !important;
                   box-shadow:0 8px 24px rgba(16,24,40,.14) !important;}
.react-datepicker__header {background:#ede9fe !important; border-bottom:1px solid #d8dce5 !important;}
.react-datepicker__current-month, .react-datepicker__day-name {color:#6d28d9 !important;}
.react-datepicker__day--selected, .react-datepicker__day--keyboard-selected {
    background:#8b5cf6 !important; color:#ffffff !important; border-radius:6px !important;
}
.react-datepicker__day--in-range, .react-datepicker__day--in-selecting-range {
    background:#ede9fe !important; color:#6d28d9 !important;
}
.react-datepicker__day:hover {background:#ddd6fe !important; border-radius:6px !important;}
.react-datepicker__navigation-icon::before {border-color:#6d28d9 !important;}
button[aria-label*="date" i], button[aria-label*="calendar" i] {
    background:#f8fafc !important; color:#6d28d9 !important; border:none !important;
}
[data-testid="stDateInputCalendarButton"] {
    background:#f8fafc !important; color:#6d28d9 !important; border:none !important;
}
[data-testid="stDateInputCalendarButton"]:hover {background:#ede9fe !important;}

/* Exact selectors for Streamlit's generated filter chips and date picker. */
[data-testid="stMultiSelectTagsContainer"] span {
    background:#ede9fe !important; color:#6d28d9 !important;
    border:1px solid #ddd6fe !important;
}
[data-testid="stMultiSelectTagsContainer"] button {
    background:transparent !important; color:#6d28d9 !important;
}
.react-aria-SelectionIndicator {background:#8b5cf6 !important;}
[role="button"][aria-label*="selected"] {
    background:rgba(139,92,246,0.18) !important; color:#6d28d9 !important;
}
[data-testid="stTabs"] [role="tab"][aria-selected="true"],
[data-testid="stTabs"] [role="tab"][aria-selected="true"] * {
    color:#6d28d9 !important; border-color:#8b5cf6 !important;
}

/* Selected range endpoints use data attributes, not stable classes. */
[data-selected="true"] {
    background:#ede9fe !important; color:#6d28d9 !important;
    border-color:#8b5cf6 !important; outline-color:#8b5cf6 !important;
}
[data-selection-start="true"], [data-selection-end="true"] {
    background:#8b5cf6 !important; color:#ffffff !important;
    border-color:#8b5cf6 !important; outline-color:#8b5cf6 !important;
    border-radius:6px !important;
}
td[aria-selected="true"] {background:transparent !important;}
/* Highlighted segment of the date text. */
[data-testid="stDateInputField"] span {
    background:transparent !important; color:#475569 !important;
}
::selection, ::-moz-selection {background:#ede9fe !important; color:#6d28d9 !important;}

/* Tables */
div[data-testid="stDataFrame"] {
    border:1px solid #e6e8ee; border-radius:12px; overflow:hidden;
    box-shadow:0 1px 3px rgba(16,24,40,.06);
}
div[data-testid="stDataFrame"] thead tr th {
    background:#ede9fe !important; color:#6d28d9 !important; font-weight:700 !important;
}
div[data-testid="stDataFrame"] tbody tr:hover {background:#faf8ff !important;}

/* Tabs, buttons and expanders */
div[data-testid="stTabs"] button[aria-selected="true"] {
    color:#6d28d9 !important; border-bottom:2px solid #8b5cf6 !important;
}
div[data-testid="stExpander"] {
    background:#ffffff; border:1px solid #e6e8ee; border-radius:10px;
}
.stButton > button {border-radius:8px !important;}
.stButton > button[kind="primary"] {
    background:#8b5cf6 !important; border:1px solid #8b5cf6 !important; color:#ffffff !important;
}
.stButton > button[kind="primary"]:hover {background:#6d28d9 !important;}
</style>
""",
    unsafe_allow_html=True,
)


def kpi(label: str, value: str, sub: str = "", accent: str = PURPLE) -> None:
    st.markdown(
        '<div class="rl-kpi">'
        + '<div class="label">' + label + "</div>"
        + '<div class="value">' + value + "</div>"
        + '<div class="sub">' + sub + "</div></div>",
        unsafe_allow_html=True,
    )


def note(text: str) -> None:
    st.markdown('<div class="rl-note">' + text + "</div>", unsafe_allow_html=True)


def style_fig(fig, height: int = 340):
    fig.update_layout(
        height=height,
        margin=dict(l=6, r=6, t=10, b=6),
        paper_bgcolor="white",
        plot_bgcolor="white",
        font=dict(color="#344054", size=12),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0, title=None),
        hoverlabel=dict(font_size=12, bgcolor="white"),
    )
    fig.update_xaxes(showgrid=True, gridcolor=GRID, zeroline=False)
    fig.update_yaxes(showgrid=False, zeroline=False)
    return fig


def style_donut(fig, height: int, legend_title: str, bottom: int = 120):
    """Donut layout with a bordered legend below the chart and room for all labels."""
    fig.update_layout(
        height=height,
        margin=dict(l=20, r=20, t=20, b=bottom),
        paper_bgcolor="white",
        plot_bgcolor="white",
        font=dict(color=NAVY, size=13),
        legend=dict(
            title=dict(text=legend_title, font=dict(size=12, color=NAVY)),
            orientation="h", yanchor="top", y=-0.02, xanchor="left", x=0,
            bgcolor="rgba(255,255,255,0.96)",
            bordercolor="#cfd7e3", borderwidth=1,
            font=dict(size=13, color=NAVY),
            itemsizing="constant", tracegroupgap=6,
        ),
        hoverlabel=dict(font_size=12, bgcolor="white"),
    )
    return fig


def bar_height(rows: int, minimum: int = 280, per_row: int = 27) -> int:
    return max(minimum, per_row * rows + 90)


# ------------------------------------------------------------------ data
@st.cache_data(show_spinner=False)
def load_data(stamp: str, dataset_id: int):
    return db.load_all(dataset_id)


all_datasets = db.datasets()
if all_datasets.empty:
    st.title("ReviewLens")
    st.error("No dataset has been published to MySQL yet.")
    st.info(
        "Start XAMPP's MySQL service, then run `python dashboard/setup_central.py` "
        "from the project folder. After that, refresh this page."
    )
    st.stop()

if "rl_dataset_id" not in st.session_state:
    st.session_state["rl_dataset_id"] = int(all_datasets.iloc[0]["id"])
dataset_id = int(st.session_state["rl_dataset_id"])

stamp = db.stamp(dataset_id)
data = load_data(stamp, dataset_id)
if data is None:
    st.title("ReviewLens")
    st.error("No dataset has been published to MySQL yet.")
    st.info(
        "Start XAMPP's MySQL service, then run `python dashboard/setup_database.py` "
        "from the project folder. After that, refresh this page."
    )
    st.stop()

reviews = data["reviews"]
predictions = data["predictions"]
cv = data["cv_results"]
terms_chain = data["complaint_terms_chain"]
terms_branch = data["complaint_terms_branch"]
themes = data["complaint_themes_branch"]
priorities = data["branch_priorities"]
branches = data["branch_summary"]
meta = db.meta(dataset_id) or {}

all_branches = sorted(reviews["Branch"].dropna().unique())
dmin = reviews["review_date"].min().date()
dmax = reviews["review_date"].max().date()


FILTER_KEYS = ["rl_branches", "rl_cities", "rl_dates", "rl_sents",
               "rl_ratings", "rl_usable"]


def clear_filters():
    for key in FILTER_KEYS:
        st.session_state.pop(key, None)


def reset_filters():
    """Runs before the widgets are instantiated, so Streamlit allows the writes."""
    st.session_state["rl_branches"] = []
    st.session_state["rl_cities"] = []
    st.session_state["rl_dates"] = (dmin, dmax)
    st.session_state["rl_sents"] = SENTIMENTS
    st.session_state["rl_ratings"] = [1, 2, 3, 4, 5]
    st.session_state["rl_usable"] = False


# A new publish (or dataset switch) starts from fresh filters and new date bounds.
dataset_stamp_key = f"{dataset_id}:{stamp}"
if st.session_state.get("rl_last_dataset_stamp") != dataset_stamp_key:
    clear_filters()
    st.session_state["rl_last_dataset_stamp"] = dataset_stamp_key


# ------------------------------------------------------------------ sidebar / filters
with st.sidebar:
    st.markdown("## ReviewLens")
    note("Customer sentiment command center")

    st.divider()
    st.subheader("Dataset")

    def dataset_label(did: int) -> str:
        row = all_datasets[all_datasets["id"].astype(int).eq(int(did))].iloc[0]
        stamp_text = str(row["published_at"])[:10]
        return f"{row['brand']} — {row['source_name']} ({stamp_text})"

    st.selectbox(
        "Brand / upload",
        [int(x) for x in all_datasets["id"].tolist()],
        key="rl_dataset_id",
        format_func=dataset_label,
    )
    note("Switching datasets reloads every chart and filter.")

    st.divider()
    st.subheader("Filters")

    st.session_state.setdefault("rl_branches", [])
    st.session_state.setdefault("rl_cities", [])
    st.session_state.setdefault("rl_dates", (dmin, dmax))
    st.session_state.setdefault("rl_sents", SENTIMENTS)
    st.session_state.setdefault("rl_ratings", [1, 2, 3, 4, 5])
    st.session_state.setdefault("rl_usable", False)

    st.markdown("**Data selection**")
    sel_branches = st.multiselect(
        "Branch", all_branches, key="rl_branches", placeholder="All branches"
    )
    pool = reviews[reviews["Branch"].isin(sel_branches or all_branches)]
    city_options = sorted(pool["City"].dropna().unique())
    sel_cities = st.multiselect(
        "City", city_options, key="rl_cities", placeholder="All cities"
    )
    date_range = st.date_input(
        "Date range", key="rl_dates", min_value=dmin, max_value=dmax, format="MM/DD/YYYY"
    )
    st.markdown("**Label filters**")
    sel_sents = st.multiselect("Sentiment label", SENTIMENTS, key="rl_sents")
    sel_ratings = st.multiselect("Star rating", [1, 2, 3, 4, 5], key="rl_ratings")
    only_usable = st.checkbox("Hide branches with < 30 reviews", key="rl_usable")

    st.button(
        "Reset all filters", width="stretch", on_click=reset_filters
    )

    

# Resolve a safe date window even while the user is mid-selection.
if isinstance(date_range, (tuple, list)) and len(date_range) == 2:
    start, end = date_range
else:
    start, end = dmin, dmax

branches_in_view = sel_branches or all_branches
view = reviews[
    reviews["Branch"].isin(branches_in_view)
    & reviews["City"].isin(sel_cities or city_options)
    & reviews["review_date"].dt.date.between(start, end)
    & reviews["sentiment"].isin(sel_sents or SENTIMENTS)
    & reviews["rating"].isin(sel_ratings or [1, 2, 3, 4, 5])
]
if only_usable:
    view = view[view["branch_usable"]]

neg_view = view[view["sentiment"] == "Negative"]
complaints = view[
    view["sentiment"].eq("Negative")
    & view["branch_attributable"]
    & view["branch_usable"]
]

scope = (
    "All branches"
    if not sel_branches
    else f"{len(sel_branches)} selected branch" + ("es" if len(sel_branches) != 1 else "")
)

st.markdown(
    '<div class="rl-header"><div><h1>ReviewLens - Customer Sentiment at a Glance</h1>'
    + '<div class="meta">' + scope + " · " + f"{start:%b %d, %Y} – {end:%b %d, %Y}"
    + " · " + str(meta.get("brand", "")) + " · " + str(meta.get("source_name", ""))
    + "</div>",
    unsafe_allow_html=True,
)

tabs = st.tabs(
    [
        "Overview",
        "Branch Explorer",
        "Complaints",
        "Review Explorer",
        "Data Manager",
    ]
)

# ================================================================== 1. OVERVIEW
with tabs[0]:
    if view.empty:
        st.info("No reviews match the current filters. Try resetting them.")
    else:
        st.markdown("**Board overview**")
        b1, b2, b3 = st.columns([1.05, 1.5, 1])
        with b1:
            with st.container(border=True):
                st.markdown("**Branch pressure**")
                note("Highest negative share in the current view")
                topb = (branches[branches["Branch"].isin(branches_in_view)]
                        .sort_values("pct_negative", ascending=False).head(6).iloc[::-1])
                if not topb.empty:
                    fig = px.bar(topb, x="pct_negative", y="Branch", orientation="h",
                                 text=topb["pct_negative"].map(lambda v: f"{v:.0%}"))
                    fig.update_traces(marker_color=PURPLE, textposition="outside",
                                      marker_line_width=0)
                    fig.update_xaxes(tickformat=".0%", range=[0, min(1, topb["pct_negative"].max() * 1.25)])
                    st.plotly_chart(style_fig(fig, 265), width="stretch")
        with b2:
            with st.container(border=True):
                st.markdown(
                    '<div class="rl-card-purple"><b>Review volume</b>'
                    '<span class="big">' + f"{len(view):,}" + '</span></div>',
                    unsafe_allow_html=True,
                )
                note("Reviews per month in the selected period")
                mvol = view.groupby("month").size().reset_index(name="Reviews")
                if not mvol.empty:
                    fig = px.area(mvol, x="month", y="Reviews")
                    fig.update_traces(line_color=PURPLE, fillcolor="rgba(139,92,246,0.16)")
                    st.plotly_chart(style_fig(fig, 265), width="stretch")
        with b3:
            with st.container(border=True):
                st.markdown("**Focus areas**")
                note("Share of each sentiment label")
                cnt = view["sentiment"].value_counts().reindex(SENTIMENTS, fill_value=0)
                fig = go.Figure(go.Pie(
                    labels=[f"{s} · {int(cnt[s]):,}" for s in SENTIMENTS],
                    values=cnt.values, hole=0.6, sort=False,
                    marker=dict(colors=[SENT_COLORS[s] for s in SENTIMENTS],
                                line=dict(color="white", width=2)),
                    textinfo="percent", textposition="inside",
                    textfont=dict(color="white", size=10),
                ))
                st.plotly_chart(style_donut(fig, 310, "Sentiment", bottom=95), width="stretch")

        st.divider()
        d1, d2 = st.columns([1.8, 1])
        with d1:
            st.subheader("Objective summary")
            note("Branch goals tracked by negative share and complaint volume")
            objective = (
                view.groupby("Branch")
                .agg(Reviews=("uuid", "size"),
                     **{"Negative %": ("sentiment", lambda s: (s == "Negative").mean())})
                .reset_index()
            )
            objective["Complaints"] = objective["Branch"].map(
                complaints.groupby("Branch").size()).fillna(0).astype(int)
            objective["Top issue"] = objective["Branch"].map(
                priorities.set_index("Branch")["top_issue_1"]).fillna("—")
            objective = objective.sort_values("Negative %", ascending=False)
            st.dataframe(
                objective,
                hide_index=True,
                width="stretch",
                column_config={
                    "Negative %": st.column_config.ProgressColumn(
                        "Negative %", format="%.1f%%", min_value=0, max_value=1,
                        color=PURPLE),
                    "Complaints": st.column_config.NumberColumn("Complaints", format="%d"),
                },
            )
        with d2:
            st.subheader("Active risks")
            note("Branches where an issue is most above the chain average")
            risks = (priorities[priorities["Branch"].isin(branches_in_view)]
                     .sort_values("top_issue_1_lift", ascending=False).head(5))
            if risks.empty:
                st.info("No active risks for the selected branches.")
            else:
                for r in risks.itertuples():
                    st.markdown(
                        '<div class="rl-risk"><div class="issue">⚠ ' + str(r.Branch)
                        + '</div><div class="meta">' + str(r.top_issue_1)
                        + f" · {r.top_issue_1_lift:.1f}× chain · {int(r.n_complaints)} complaints"
                        + '</div></div>',
                        unsafe_allow_html=True,
                    )

        st.divider()
        c1, c2, c3, c4 = st.columns(4)
        with c1:
            kpi("Reviews in view", f"{len(view):,}", f"{view['Branch'].nunique()} branches")
        with c2:
            neg_share = len(neg_view) / len(view)
            kpi(
                "Negative share",
                f"{neg_share:.1%}",
                f"{len(neg_view):,} negative reviews",
                RED,
            )
        with c3:
            kpi(
                "Average rating",
                f"{view['rating'].mean():.2f} ★",
                f"of 5 · {len(view):,} ratings",
                AMBER,
            )
        with c4:
            kpi(
                "Branch complaints",
                f"{len(complaints):,}",
                "negative, not rider-related",
                TEAL,
            )

        st.divider()
        left, right = st.columns([1, 2.2])
        with left:
            st.subheader("Sentiment mix")
            counts = view["sentiment"].value_counts().reindex(SENTIMENTS, fill_value=0)
            total = max(int(counts.sum()), 1)
            labels = [
                f"{s} · {int(counts[s]):,} ({counts[s] / total:.1%})" for s in SENTIMENTS
            ]
            fig = go.Figure(
                go.Pie(
                    labels=labels,
                    values=counts.values,
                    hole=0.64,
                    sort=False,
                    marker=dict(
                        colors=[SENT_COLORS[s] for s in SENTIMENTS],
                        line=dict(color="white", width=2),
                    ),
                    textinfo="percent",
                    textposition="inside",
                    insidetextorientation="radial",
                    textfont=dict(color="white", size=12),
                    hovertemplate="%{label} (%{percent})<extra></extra>",
                )
            )
            fig.add_annotation(
                x=0.5, y=0.61, xref="paper", yref="paper", showarrow=False,
                text=f"<b>{len(view):,}</b><br>reviews", font=dict(size=15, color=NAVY),
                align="center",
            )
            st.plotly_chart(style_donut(fig, 420, "Sentiment label · count", bottom=115),
                            width="stretch")

        with right:
            st.subheader("Review volume over time")
            note("Monthly review counts split by the star-rating sentiment label.")
            monthly = (
                view.groupby(["month", "sentiment"]).size().unstack(fill_value=0)
                .reindex(columns=SENTIMENTS, fill_value=0).reset_index()
            )
            fig = px.bar(
                monthly,
                x="month",
                y=SENTIMENTS,
                color_discrete_map=SENT_COLORS,
                labels={"month": "Month", "value": "Reviews", "variable": "Sentiment"},
            )
            fig.update_traces(marker_line_width=0)
            fig.update_layout(barmode="stack")
            st.plotly_chart(style_fig(fig, 330), width="stretch")

        st.divider()
        left, right = st.columns([1, 1.6])
        with left:
            st.subheader("Star ratings")
            rating_counts = view["rating"].value_counts().sort_index()
            fig = px.bar(
                x=[f"{r} ★" for r in rating_counts.index],
                y=rating_counts.values,
                color=[SENT_COLORS["Negative"] if r <= 2 else
                       SENT_COLORS["Neutral"] if r == 3 else SENT_COLORS["Positive"]
                       for r in rating_counts.index],
                text=rating_counts.values,
                labels={"x": "Rating", "y": "Reviews"},
            )
            fig.update_traces(textposition="outside", marker_line_width=0)
            st.plotly_chart(style_fig(fig, 300), width="stretch")

        with right:
            st.subheader("Words customers use")
            note(
                "From negative reviews when available, otherwise all reviews in view. "
                "Larger words appear more often."
            )
            text_series = (
                neg_view["text_clean"] if not neg_view.empty else view["text_clean"]
            ).dropna().astype(str)
            text_series = text_series[text_series.str.strip().ne("")]
            if text_series.empty:
                st.info("No review text in view.")
            else:
                stop = set(STOPWORDS) | {
                    "jollibee", "foodpanda", "order", "ordered", "ordering",
                    "delivery", "delivered", "please", "thank", "thanks",
                    "food", "item", "items", "branch", "store", "rider", "app",
                }
                def cloud_color(word, font_size, position, orientation,
                                random_state=None, **kwargs):
                    # Deterministic per word, so reloads keep the same colours.
                    index = sum(ord(char) for char in word.lower()) % len(WORDCLOUD_COLORS)
                    return WORDCLOUD_COLORS[index]

                cloud = WordCloud(
                    width=1000, height=440, background_color="white", stopwords=stop,
                    collocations=False, max_words=90, prefer_horizontal=0.9,
                    color_func=cloud_color,
                ).generate(" ".join(text_series))
                fig, ax = plt.subplots(figsize=(12, 5))
                ax.imshow(cloud, interpolation="bilinear")
                ax.axis("off")
                st.pyplot(fig, width="stretch")
                plt.close(fig)

        st.divider()
        st.subheader("Most mentioned complaint terms")
        if len(sel_branches) == 1:
            top_terms = (
                terms_branch[terms_branch["Branch"].isin(branches_in_view)]
                .groupby("term", as_index=False)["n_reviews"].sum()
                .sort_values("n_reviews", ascending=False).head(12).iloc[::-1]
            )
            term_source = "selected branch"
        elif len(sel_branches) > 1:
            top_terms = (
                terms_branch[terms_branch["Branch"].isin(branches_in_view)]
                .groupby("term", as_index=False)["n_reviews"].sum()
                .sort_values("n_reviews", ascending=False).head(12).iloc[::-1]
            )
            term_source = "selected branches"
        else:
            top_terms = terms_chain.head(12).iloc[::-1]
            term_source = "all branches"
        note(f"Source: {term_source} · count is the number of complaints mentioning the term.")
        fig = px.bar(
            top_terms,
            x="n_reviews",
            y="term",
            orientation="h",
            text="n_reviews",
            labels={"n_reviews": "Complaints", "term": ""},
        )
        fig.update_traces(marker_color=PURPLE, textposition="outside", marker_line_width=0)
        st.plotly_chart(style_fig(fig, bar_height(len(top_terms))), width="stretch")

        st.subheader("Where the reviews come from")
        tree = view.groupby(["City", "sentiment"]).size().reset_index(name="Reviews")
        if not tree.empty:
            fig = px.treemap(
                tree,
                path=[px.Constant("All cities"), "City", "sentiment"],
                values="Reviews",
                color="sentiment",
                color_discrete_map=SENT_COLORS,
            )
            fig.update_traces(marker=dict(line=dict(width=1, color="white")))
            st.plotly_chart(style_fig(fig, 360), width="stretch")

# ================================================================== 2. BRANCHES
with tabs[1]:
    st.subheader("Branch scorecard")
    note("Sorted by negative share. Complaints exclude rider-blamed and low-volume branches.")
    score = (
        view.groupby("Branch")
        .agg(
            Reviews=("uuid", "size"),
            **{
                "Negative %": ("sentiment", lambda s: (s == "Negative").mean()),
                "Avg rating": ("rating", "mean"),
            },
        )
        .reset_index()
    )
    comp_counts = complaints.groupby("Branch").size().rename("Complaints")
    score = score.merge(comp_counts, on="Branch", how="left")
    score["Complaints"] = score["Complaints"].fillna(0).astype(int)
    top_issue = priorities.set_index("Branch")["top_issue_1"]
    score["Top issue"] = score["Branch"].map(top_issue).fillna("—")
    score = score.sort_values("Negative %", ascending=False)
    if score.empty:
        st.info("No branches in view.")
    else:
        st.dataframe(
            score,
            hide_index=True,
            width="stretch",
            column_config={
                "Branch": st.column_config.TextColumn("Branch", width="medium"),
                "Reviews": st.column_config.NumberColumn("Reviews", format="%d"),
                "Negative %": st.column_config.ProgressColumn(
                    "Negative %", format="%.1f%%", min_value=0, max_value=1,
                    color=PURPLE
                ),
                "Avg rating": st.column_config.NumberColumn("Avg rating", format="%.2f ★"),
                "Complaints": st.column_config.NumberColumn("Complaints", format="%d"),
            },
        )
        st.download_button(
            "Download branch scorecard (CSV)",
            score.to_csv(index=False).encode("utf-8-sig"),
            "reviewlens_branch_scorecard.csv",
            "text/csv",
        )

    st.divider()
    st.subheader("Issue mix by branch")
    note(
        "Share of each branch's complaints that mention an issue. Darker cells = more common; "
        "orange = notably above the chain average."
    )
    th = themes[themes["Branch"].isin(branches_in_view)]
    if th.empty:
        st.info("No complaint themes for the selected branches.")
    else:
        theme_order = (
            themes.groupby("theme_label")["chain_rate"].first()
            .sort_values(ascending=False).index.tolist()
        )
        branch_order = (
            th.groupby("Branch")["n_complaints"].first()
            .sort_values(ascending=False).index.tolist()
        )
        pivot = lambda col: th.pivot(index="Branch", columns="theme_label", values=col) \
            .reindex(index=branch_order, columns=theme_order)
        rate = pivot("rate") * 100
        lift = pivot("lift")
        notable = pivot("notable").astype(bool)
        zmax = float(np.nanmax(rate.values))
        ramp_blue = [[i / (len(RAMP) - 1), c] for i, c in enumerate(RAMP)]
        ramp_orange = [[0, "#fdeada"], [1, "#e07b39"]]
        fig = go.Figure()
        fig.add_trace(
            go.Heatmap(
                z=rate.values, x=theme_order, y=branch_order,
                colorscale=ramp_blue, zmin=0, zmax=zmax, xgap=2, ygap=2,
                text=np.where(notable.values, "", np.vectorize(
                    lambda v: f"{v:.0f}%" if pd.notna(v) else "")(rate.values)),
                texttemplate="%{text}",
                hovertemplate="<b>%{y}</b> · %{x}<br>%{z:.0f}% of complaints<extra></extra>",
                colorbar=dict(title="% of complaints", ticksuffix="%", thickness=12),
            )
        )
        fig.add_trace(
            go.Heatmap(
                z=np.where(notable.values, rate.values, np.nan),
                x=theme_order, y=branch_order,
                colorscale=ramp_orange, zmin=0, zmax=zmax, xgap=2, ygap=2,
                text=np.where(notable.values, np.vectorize(
                    lambda v: f"{v:.0f}%" if pd.notna(v) else "")(rate.values), ""),
                texttemplate="%{text}", showscale=False,
                hovertemplate="<b>%{y}</b> · %{x}<br>%{z:.0f}% (notable)<extra></extra>",
            )
        )
        fig.update_yaxes(autorange="reversed")
        fig.update_xaxes(side="top", showgrid=False)
        st.plotly_chart(style_fig(fig, max(320, 30 * len(branch_order) + 110)),
                        width="stretch")

    st.divider()
    st.subheader("Negative share by branch")
    chain_neg = branches["n_negative"].sum() / branches["n_reviews"].sum()
    bs = branches[branches["Branch"].isin(branches_in_view)].copy()
    bs = bs.sort_values("pct_negative")
    if not bs.empty:
        fig = px.bar(
            bs, x="pct_negative", y="Branch", orientation="h",
            color=bs["usable"].map({True: "Enough reviews", False: "Low volume"}),
            color_discrete_map={"Enough reviews": PURPLE, "Low volume": "#cbd2dc"},
            custom_data=["n_negative", "n_reviews"],
            labels={"pct_negative": "Negative share", "Branch": ""},
        )
        fig.update_traces(
            hovertemplate="<b>%{y}</b><br>%{x:.1%} negative (%{customdata[0]} of "
                          "%{customdata[1]})<extra></extra>"
        )
        fig.add_vline(
            x=chain_neg, line_color=SLATE, line_width=1.5,
            annotation_text=f"Chain average {chain_neg:.1%}",
            annotation_position="bottom right", annotation_font_color=SLATE,
        )
        fig.update_xaxes(tickformat=".0%", range=[0, max(0.75, bs["pct_negative"].max() + 0.05)])
        st.plotly_chart(style_fig(fig, bar_height(len(bs))), width="stretch")

    st.divider()
    st.subheader("Single branch deep dive")
    focus_options = [b for b in branches_in_view if b in set(view["Branch"])]
    if focus_options:
        focus = st.selectbox("Choose a branch", focus_options, key="rl_focus")
        fv = view[view["Branch"] == focus]
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Reviews", f"{len(fv):,}")
        m2.metric("Negative share", f"{(fv['sentiment'] == 'Negative').mean():.1%}")
        m3.metric("Average rating", f"{fv['rating'].mean():.2f} ★")
        m4.metric("Complaints", f"{len(complaints[complaints['Branch'] == focus]):,}")
        ft = themes[themes["Branch"] == focus].sort_values("n_hits", ascending=False).head(6)
        if not ft.empty:
            fig = px.bar(
                ft.iloc[::-1], x="n_hits", y="theme_label", orientation="h",
                text="n_hits", labels={"n_hits": "Complaints", "theme_label": ""},
            )
            fig.update_traces(marker_color=PURPLE, textposition="outside", marker_line_width=0)
            st.plotly_chart(style_fig(fig, bar_height(len(ft))), width="stretch")
        recent = (
            fv[fv["sentiment"] == "Negative"]
            .sort_values("review_date", ascending=False)
            .head(5)[["review_date", "rating", "text_clean"]]
        )
        if not recent.empty:
            st.caption("Latest negative reviews")
            st.dataframe(
                recent.rename(columns={"review_date": "Date", "rating": "Rating",
                                       "text_clean": "Review"}),
                hide_index=True, width="stretch",
            )

# ================================================================== 3. COMPLAINTS
with tabs[2]:
    st.subheader("What customers complain about")
    note("Theme counts come from the complaint corpus of the selected branches.")
    th = themes[themes["Branch"].isin(branches_in_view)]
    if th.empty:
        st.info("No complaint records for the selected branches.")
    else:
        mix = (
            th.groupby("theme_label", as_index=False)["n_hits"].sum()
            .sort_values("n_hits", ascending=False)
        )
        col1, col2 = st.columns([1, 1.5])
        with col1:
            theme_order = (
                themes.groupby("theme_label")["chain_rate"].first()
                .sort_values(ascending=False).index.tolist()
            )
            color_map = {
                t: THEME_PALETTE[i % len(THEME_PALETTE)]
                for i, t in enumerate(theme_order)
            }
            total_hits = max(int(mix["n_hits"].sum()), 1)
            labels = [
                f"{t} · {int(n):,} ({n / total_hits:.1%})"
                for t, n in zip(mix["theme_label"], mix["n_hits"])
            ]
            slice_text = [
                f"{t}<br>{n / total_hits:.0%}"
                for t, n in zip(mix["theme_label"], mix["n_hits"])
            ]
            fig = go.Figure(
                go.Pie(
                    labels=labels,
                    values=mix["n_hits"],
                    hole=0.55,
                    marker=dict(
                        colors=[color_map.get(t, PURPLE) for t in mix["theme_label"]],
                        line=dict(color="white", width=2),
                    ),
                    text=slice_text,
                    textinfo="text",
                    textposition="inside",
                    insidetextorientation="radial",
                    textfont=dict(color="white", size=10),
                    hovertemplate="%{label}<extra></extra>",
                )
            )
            fig.add_annotation(
                x=0.5, y=0.67, xref="paper", yref="paper", showarrow=False,
                text=f"<b>{int(mix['n_hits'].sum()):,}</b><br>mentions",
                font=dict(size=15, color=NAVY), align="center",
            )
            st.plotly_chart(style_donut(fig, 500, "Complaint theme · count", bottom=190),
                            width="stretch")
        with col2:
            fig = px.bar(
                mix.iloc[::-1], x="n_hits", y="theme_label", orientation="h",
                color="theme_label", color_discrete_map=color_map,
                text="n_hits", labels={"n_hits": "Theme mentions", "theme_label": ""},
            )
            fig.update_traces(textposition="outside", marker_line_width=0)
            fig.update_layout(showlegend=False)
            st.plotly_chart(style_fig(fig, max(380, 30 * len(mix) + 80)),
                            width="stretch")

        st.divider()
        st.subheader("Complaint volume over time")
        note("Negative, branch-attributable reviews per month in the current view.")
        trend = (
            complaints.groupby("month").size().reset_index(name="Complaints")
        )
        if not trend.empty:
            fig = px.area(
                trend, x="month", y="Complaints",
                labels={"month": "Month", "Complaints": "Complaints"},
            )
            fig.update_traces(line_color=PURPLE, fillcolor="rgba(139,92,246,0.16)")
            st.plotly_chart(style_fig(fig, 300), width="stretch")

        st.divider()
        st.subheader("Priority matrix")
        note(
            "Bubble size = total reviews. Top-right branches have many complaints AND a high "
            "negative share — investigate those first."
        )
        pri = priorities[priorities["Branch"].isin(branches_in_view)].copy()
        pri = pri.merge(
            branches[["Branch", "pct_negative", "n_reviews"]], on="Branch", how="left"
        )
        if not pri.empty:
            fig = px.scatter(
                pri, x="n_complaints", y="pct_negative", size="n_reviews",
                color="top_issue_1", hover_name="Branch",
                size_max=45,
                labels={
                    "n_complaints": "Number of complaints",
                    "pct_negative": "Negative share of reviews",
                    "top_issue_1": "Top issue",
                },
            )
            fig.update_traces(marker=dict(line=dict(width=1, color="white"), opacity=0.85))
            fig.update_yaxes(tickformat=".0%")
            st.plotly_chart(style_fig(fig, 420), width="stretch")

        st.subheader("Branch priority table")
        show_pri = pri.copy()
        if not show_pri.empty:
            show_pri["pct_negative"] = show_pri["pct_negative"] * 100
            show_pri["share_of_chain_complaints"] = show_pri["share_of_chain_complaints"] * 100
            st.dataframe(
                show_pri[[
                    "Branch", "n_complaints", "pct_negative", "top_issue_1",
                    "top_issue_1_lift", "top_issue_2", "top_issue_2_lift",
                    "share_of_chain_complaints",
                ]].sort_values("n_complaints", ascending=False),
                hide_index=True,
                width="stretch",
                column_config={
                    "Branch": st.column_config.TextColumn("Branch"),
                    "n_complaints": st.column_config.NumberColumn("Complaints", format="%d"),
                    "pct_negative": st.column_config.NumberColumn("Negative %", format="%.1f%%"),
                    "top_issue_1": "Top issue",
                    "top_issue_1_lift": st.column_config.NumberColumn(
                        "Top issue vs chain", format="%.1f×"
                    ),
                    "top_issue_2": "Second issue",
                    "top_issue_2_lift": st.column_config.NumberColumn(
                        "Second issue vs chain", format="%.1f×"
                    ),
                    "share_of_chain_complaints": st.column_config.NumberColumn(
                        "Share of all complaints", format="%.1f%%"
                    ),
                },
            )

# ================================================================== 4. REVIEWS
with tabs[3]:
    st.subheader("Review explorer")
    note("Every row is a customer review in the current filter view.")
    search = st.text_input("Search review text", placeholder="e.g. gravy, malamig, late")
    table = view
    if search:
        table = table[table["text_clean"].str.contains(search, case=False, regex=False, na=False)]
    st.caption(f"{len(table):,} reviews · click a column header to sort")
    if table.empty:
        st.info("No reviews match the search.")
    else:
        shown = pd.DataFrame(
            {
                "Branch": table["Branch"],
                "Date": table["review_date"],
                "Stars": table["rating"],
                "Sentiment": table["sentiment"],
                "Model": table["predicted"] if "predicted" in table else np.nan,
                "Review": table["text_clean"],
            }
        ).sort_values("Date", ascending=False)
        if "Model" not in shown or shown["Model"].isna().all():
            shown = shown.drop(columns=["Model"])
        sent_tints = {
            "Negative": "#fde8ea", "Neutral": "#fff3d9", "Positive": "#e2f6ee",
        }
        def tint(value):
            return (
                "background-color: " + sent_tints.get(value, "white") + "; color:#12263f"
            )
        styled = shown.style.map(
            tint, subset=[c for c in ("Sentiment", "Model") if c in shown]
        )
        st.dataframe(
            styled,
            hide_index=True,
            width="stretch",
            height=560,
            column_config={
                "Date": st.column_config.DatetimeColumn("Date", format="MMM D, YYYY h:mm A"),
                "Stars": st.column_config.NumberColumn("Stars", format="%d ★"),
                "Review": st.column_config.TextColumn("Review text", width="large"),
            },
        )
        st.download_button(
            "Download these reviews (CSV)",
            shown.to_csv(index=False).encode("utf-8-sig"),
            "reviewlens_filtered_reviews.csv",
            "text/csv",
        )

# ================================================================== 5. DATA MANAGER
with tabs[4]:
    st.subheader("Database status")
    if meta:
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Status", str(meta.get("status", "—")).upper())
        m2.metric("Published rows", f"{int(meta.get('n_reviews') or 0):,}")
        m3.metric("Test rows", f"{int(meta.get('n_test') or 0):,}")
        m4.metric("Published", str(meta.get("uploaded_at", "—"))[:19])

    st.divider()
    st.subheader("Publish a new dataset")
    note(
        "Upload a raw Foodpanda-style reviews CSV. Required columns: "
        "`StoreId`, `uuid`, `createdAt`, `text`, `overall`. "
        "The existing restaurant/branch list and Tagalog lexicons are reused automatically."
    )
    uploaded = st.file_uploader("Choose a raw reviews CSV", type=["csv"])
    if uploaded is not None:
        try:
            preview = ingest.read_upload(uploaded.getvalue())
            st.caption(f"{len(preview):,} rows · {len(preview.columns)} columns")
            st.dataframe(preview.head(5), hide_index=True, width="stretch")
            st.session_state["rl_upload_bytes"] = uploaded.getvalue()
            st.session_state["rl_upload_name"] = uploaded.name
        except Exception as exc:
            st.error(str(exc))

    go_button = st.button(
        "Process & publish to dashboard",
        type="primary",
        disabled="rl_upload_bytes" not in st.session_state,
    )
    if go_button:
        progress = st.progress(0.0, text="Starting ...")
        status = st.empty()
        def report(message: str, pct: int):
            progress.progress(min(pct, 99) / 100, text=message)
            status.caption(message)
        try:
            result = ingest.ingest(
                st.session_state["rl_upload_bytes"],
                st.session_state["rl_upload_name"],
                brand=str(meta.get("brand", "Jollibee")),
                dataset_id=dataset_id,
                progress=report,
            )
            progress.progress(1.0, text="Done")
            st.success(
                f"Published **{result['reviews']:,}** reviews from "
                f"**{result['source_name']}** ({result['branches']} branches). "
                "Dashboard is now using the new dataset."
            )
            with st.expander("Processing log"):
                st.code(result["log"][-6000:], language="text")
            st.session_state.pop("rl_upload_bytes", None)
            st.session_state.pop("rl_upload_name", None)
            st.cache_data.clear()
            st.rerun()
        except Exception as exc:
            st.error(str(exc))

    st.divider()
    st.subheader("Restore the bundled dataset")
    note(
        f"Replaces the selected dataset ({meta.get('brand', '—')}) with its bundled "
        "pipeline results. Other datasets are untouched."
    )
    confirm = st.checkbox("I understand this replaces the currently published dataset")
    if st.button("Restore bundled dataset", disabled=not confirm):
        with st.spinner("Restoring ..."):
            result = ingest.restore_bundled(
                brand=str(meta.get("brand", "Jollibee")),
                dataset_id=dataset_id,
            )
        st.success(f"Restored {result['reviews']:,} reviews from output/.")
        st.cache_data.clear()
        st.rerun()

    st.divider()
    st.subheader("Publish history")
    history = db.history(15, dataset_id)
    if history.empty:
        st.info("No publish events yet.")
    else:
        st.dataframe(history, hide_index=True, width="stretch")

    st.divider()
    st.subheader("Work with phpMyAdmin")
    note(
        "**Database:** `reviewlens` · **User:** `root` · **Password:** blank (XAMPP default). "
        "Open http://localhost/phpmyadmin to inspect or edit the tables directly. "
        "The dashboard reads these tables on every refresh, so changes appear immediately. "
        "Tables: `reviews`, `predictions`, `cv_results`, `complaint_terms_chain`, "
        "`complaint_terms_branch`, `complaint_themes_branch`, `branch_priorities`, "
        "`branch_summary`, `dataset_meta`, `ingestion_log`."
    )
    st.download_button(
        "Download all published reviews (CSV)",
        reviews.to_csv(index=False).encode("utf-8-sig"),
        "reviewlens_published_reviews.csv",
        "text/csv",
    )
