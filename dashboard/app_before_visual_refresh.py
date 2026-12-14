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
import ingest  # noqa: E402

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
RAMP = ["#eaf1fb", "#cfe0f8", "#a9c8f1", "#7faee7", "#5794da", "#3576c0", "#1f5597"]
# Light-only blues for the treemap so dark labels stay readable.
VOLUME_RAMP = ["#eef3fb", "#d7e6fa", "#b3d0f5", "#8fbcef", "#6da7ec"]
# Amber ramp reserved for notable heatmap cells.
AMBER_RAMP = ["#fdf0d8", "#f8d79a", "#f2a93b", "#d88715"]
# Cool categorical accents for non-sentiment groups.
CATEGORICAL = ["#2f6fdb", "#15a37e", "#5b6ee1", "#2fa8b8", "#7c66d6", "#4c8bf5"]
WORDCLOUD_COLORS = [BLUE, TEAL, "#5b6ee1", "#2fa8b8", AMBER, DEEP_BLUE]

st.set_page_config(
    page_title="ReviewLens | Sentiment Command Center",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
<style>
.block-container {padding-top: 1.4rem; padding-bottom: 3rem; max-width: 1500px;}
h1 {font-size: 2.05rem; letter-spacing: -0.02em;}
h2 {font-size: 1.25rem; letter-spacing: -0.01em;}
h3 {font-size: 1.05rem;}
.rl-kpi {background:#f8fafc; border:1px solid #e4eaf2; border-left:4px solid #2f6fdb;
         border-radius:12px; padding:14px 16px; min-height:104px;}
.rl-kpi .label {color:#667085; font-size:0.78rem; text-transform:uppercase;
                letter-spacing:0.06em; font-weight:700;}
.rl-kpi .value {font-size:1.85rem; font-weight:700; color:#12263f; line-height:1.25;}
.rl-kpi .sub {color:#667085; font-size:0.8rem;}
.rl-note {color:#667085; font-size:0.86rem;}
.rl-badge {display:inline-block; background:#e8f4ef; color:#11674f; border-radius:999px;
           padding:3px 10px; font-size:0.76rem; font-weight:700;}
div[data-testid="stMetric"] {background:#f8fafc; border:1px solid #e4eaf2;
                             border-radius:10px; padding:10px 12px;}
</style>
""",
    unsafe_allow_html=True,
)


def kpi(label: str, value: str, sub: str = "", accent: str = BLUE) -> None:
    st.markdown(
        '<div class="rl-kpi" style="border-left-color:' + accent + '">'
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


def bar_height(rows: int, minimum: int = 280, per_row: int = 27) -> int:
    return max(minimum, per_row * rows + 90)


# ------------------------------------------------------------------ data
@st.cache_data(show_spinner=False)
def load_data(stamp: str):
    return db.load_all()


stamp = db.stamp()
data = load_data(stamp)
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
meta = db.meta() or {}

all_branches = sorted(reviews["Branch"].dropna().unique())
dmin = reviews["review_date"].min().date()
dmax = reviews["review_date"].max().date()

# ------------------------------------------------------------------ sidebar / filters
with st.sidebar:
    st.markdown("## ReviewLens")
    note("For branch managers, operations, QA staff and chain owners")
    if "label_source" in reviews.columns:
        manual_share = (reviews["label_source"].eq("Manual label")).mean()
        st.markdown(
            '<span class="rl-badge">● MANUAL LABELS ' + f"{manual_share:.0%}" + '</span>',
            unsafe_allow_html=True,
        )
        note("Training/testing labels come from text-only manual labels, not star ratings.")

    st.divider()
    st.session_state.setdefault("rl_role", "Chain owner")
    role = st.radio(
        "I am a",
        ["Chain owner", "Operations", "Branch manager", "QA staff"],
        key="rl_role",
        horizontal=True,
    )

    st.divider()
    st.subheader("Filters")

    st.session_state.setdefault("rl_branches", [])
    st.session_state.setdefault("rl_cities", [])
    st.session_state.setdefault("rl_dates", (dmin, dmax))
    st.session_state.setdefault("rl_sents", SENTIMENTS)
    st.session_state.setdefault("rl_ratings", [1, 2, 3, 4, 5])
    st.session_state.setdefault("rl_usable", False)
    st.session_state.setdefault("rl_my_branch", all_branches[0])
    st.session_state.setdefault("rl_focus", all_branches[0])

    branch_query = st.text_input("Find a branch", placeholder="type part of a name")
    kept = set(st.session_state["rl_branches"])
    branch_options = (
        sorted(kept | {b for b in all_branches if branch_query.lower() in b.lower()})
        if branch_query else all_branches
    )
    sel_branches = st.multiselect(
        "Branch", branch_options, key="rl_branches", placeholder="All branches"
    )
    my_branch = st.session_state["rl_my_branch"]
    if role == "Branch manager":
        my_branch = st.selectbox("My branch (bookmark)", all_branches, key="rl_my_branch")
        st.caption("Your bookmark drives every tab until you change role or reset.")

    branches_in_view = ([my_branch] if role == "Branch manager"
                        else (sel_branches or all_branches))

    pool = reviews[reviews["Branch"].isin(branches_in_view)]
    city_options = sorted(pool["City"].dropna().unique())
    sel_cities = st.multiselect(
        "City", city_options, key="rl_cities", placeholder="All cities"
    )
    date_range = st.date_input(
        "Date range", key="rl_dates", min_value=dmin, max_value=dmax, format="MM/DD/YYYY"
    )
    sel_sents = st.multiselect("Sentiment label", SENTIMENTS, key="rl_sents")
    sel_ratings = st.multiselect("Star rating", [1, 2, 3, 4, 5], key="rl_ratings")
    only_usable = st.checkbox("Hide branches with < 30 reviews", key="rl_usable")

    if st.button("Reset all filters", width="stretch"):
        st.session_state["rl_branches"] = []
        st.session_state["rl_cities"] = []
        st.session_state["rl_dates"] = (dmin, dmax)
        st.session_state["rl_sents"] = SENTIMENTS
        st.session_state["rl_ratings"] = [1, 2, 3, 4, 5]
        st.session_state["rl_usable"] = False
        st.rerun()

    with st.expander("Glossary / help"):
        st.markdown(
            "**Sentiment label** — from the customer's star rating "
            "(1–2 Negative, 3 Neutral, 4–5 Positive).\n\n"
            "**Model** — what the text-only model predicted. Differences are *not* "
            "automatically corrected.\n\n"
            "**Complaint** — a negative review that is branch-attributable and comes "
            "from a branch with at least 30 reviews.\n\n"
            "**Lift** — how often an issue appears at a branch versus all branches "
            "combined. Above 1.3× is marked as notable.\n\n"
            "**Usable branch** — at least 30 reviews; low-volume branches are shown "
            "but greyed out or hidden by the filter."
        )


# Resolve a safe date window even while the user is mid-selection.
if isinstance(date_range, (tuple, list)) and len(date_range) == 2:
    start, end = date_range
else:
    start, end = dmin, dmax


def apply_filters(frame, s, e, use_branches):
    out = frame[
        frame["Branch"].isin(use_branches)
        & frame["City"].isin(sel_cities or city_options)
        & frame["review_date"].dt.date.between(s, e)
        & frame["sentiment"].isin(sel_sents or SENTIMENTS)
        & frame["rating"].isin(sel_ratings or [1, 2, 3, 4, 5])
    ]
    if only_usable:
        out = out[out["branch_usable"]]
    return out


view = apply_filters(reviews, start, end, branches_in_view)
# Equal-length window immediately before the selected one, for real deltas.
span_days = max((end - start).days + 1, 1)
prev_end = start - timedelta(days=1)
prev_start = prev_end - timedelta(days=span_days - 1)
previous = apply_filters(reviews, prev_start, prev_end, branches_in_view)

neg_view = view[view["sentiment"] == "Negative"]
complaints = view[
    view["sentiment"].eq("Negative")
    & view["branch_attributable"]
    & view["branch_usable"]
]
prev_neg = previous[previous["sentiment"] == "Negative"]
prev_complaints = previous[
    previous["sentiment"].eq("Negative")
    & previous["branch_attributable"]
    & previous["branch_usable"]
]

scope = (
    f"My branch: {my_branch}" if role == "Branch manager" else
    ("All branches" if not sel_branches else
     f"{len(sel_branches)} selected branch" + ("es" if len(sel_branches) != 1 else ""))
)

st.title("Customer Sentiment at a Glance")
note(
    f"{scope} · {start:%b %d, %Y} – {end:%b %d, %Y} · "
    f"{meta.get('source_name', 'dataset')}"
)

TAB_ORDERS = {
    "Chain owner": ["Overview", "Branch Explorer", "Complaints", "Review Explorer",
                    "Quality & Model", "Data Manager"],
    "Operations": ["Complaints", "Branch Explorer", "Overview", "Review Explorer",
                   "Quality & Model", "Data Manager"],
    "Branch manager": ["Branch Explorer", "Overview", "Complaints", "Review Explorer",
                       "Quality & Model", "Data Manager"],
    "QA staff": ["Review Explorer", "Quality & Model", "Complaints", "Branch Explorer",
                 "Overview", "Data Manager"],
}
ordered_tabs = TAB_ORDERS[role]
tabs = st.tabs(ordered_tabs)
tab_overview = tabs[ordered_tabs.index("Overview")]
tab_branches = tabs[ordered_tabs.index("Branch Explorer")]
tab_complaints = tabs[ordered_tabs.index("Complaints")]
tab_reviews = tabs[ordered_tabs.index("Review Explorer")]
tab_quality = tabs[ordered_tabs.index("Quality & Model")]
tab_data = tabs[ordered_tabs.index("Data Manager")]

# ================================================================== 1. OVERVIEW
with tab_overview:
    if view.empty:
        st.info("No reviews match the current filters. Try resetting them.")
    else:
        prev_share = (len(prev_neg) / len(previous)) if len(previous) else float("nan")
        prev_rating = previous["rating"].mean() if len(previous) else float("nan")
        c1, c2, c3, c4 = st.columns(4)
        with c1:
            change = len(view) - len(previous)
            kpi(
                "Reviews in view", f"{len(view):,}",
                f"{view['Branch'].nunique()} branches · {change:+,} vs previous period",
            )
        with c2:
            neg_share = len(neg_view) / len(view)
            delta = "" if np.isnan(prev_share) else f"{(neg_share - prev_share) * 100:+.1f} pts vs previous period"
            kpi("Negative share", f"{neg_share:.1%}",
                f"{len(neg_view):,} negative reviews · {delta}", RED)
        with c3:
            delta = "" if np.isnan(prev_rating) else f"{view['rating'].mean() - prev_rating:+.2f} vs previous period"
            kpi("Average rating", f"{view['rating'].mean():.2f} ★",
                f"of 5 · {delta}", AMBER)
        with c4:
            change = len(complaints) - len(prev_complaints)
            kpi("Branch complaints", f"{len(complaints):,}",
                f"negative, not rider-related · {change:+,} vs previous period", TEAL)

        st.divider()
        left, right = st.columns([1, 2.2])
        with left:
            st.subheader("Sentiment mix")
            counts = view["sentiment"].value_counts().reindex(SENTIMENTS).dropna()
            fig = go.Figure(
                go.Pie(
                    labels=counts.index,
                    values=counts.values,
                    hole=0.64,
                    sort=False,
                    marker=dict(
                        colors=[SENT_COLORS[s] for s in counts.index],
                        line=dict(color="white", width=2),
                    ),
                    textinfo="label+percent",
                    textposition="outside",
                    hovertemplate="%{label}: %{value:,} (%{percent})<extra></extra>",
                )
            )
            st.plotly_chart(style_fig(fig, 330), width="stretch")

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
        fig.update_traces(marker_color=BLUE, textposition="outside", marker_line_width=0)
        st.plotly_chart(style_fig(fig, bar_height(len(top_terms))), width="stretch")

        st.subheader("Where the reviews come from")
        tree = view.groupby(["City", "sentiment"]).size().reset_index(name="Reviews")
        if not tree.empty:
            fig = px.treemap(
                tree,
                path=[px.Constant("All cities"), "City", "sentiment"],
                values="Reviews",
                color="Reviews",
                color_continuous_scale=VOLUME_RAMP,
                hover_data={"Reviews": True},
            )
            # Light blue tiles keep the dark labels readable.
            fig.update_traces(
                marker=dict(line=dict(width=1, color="white")),
                textfont_color=NAVY,
            )
            st.plotly_chart(style_fig(fig, 360), width="stretch")

        st.divider()
        st.subheader("Chain at a glance")
        note("Coverage and complaint rate in the current view — a quick briefing for owners.")
        o1, o2, o3, o4 = st.columns(4)
        o1.metric("Cities", f"{view['City'].nunique():,}")
        o2.metric("Branches in view", f"{view['Branch'].nunique():,}")
        o3.metric("Complaint rate", f"{len(complaints) / len(view):.1%}")
        o4.metric("Low-volume branches (chain)", f"{int((~branches['usable']).sum()):,}")

        st.subheader("Branch extremes")
        note("Highest and lowest negative share in view, with exportable tables for follow-up.")
        ext = (
            view.groupby("Branch")
            .agg(
                Reviews=("uuid", "size"),
                **{"Negative %": ("sentiment", lambda s: (s == "Negative").mean())},
            )
            .reset_index()
        )
        ext = ext[ext["Reviews"] >= 5]
        left, right = st.columns(2)
        panels = (
            (left, "Needs attention (highest negative share)",
             ext.sort_values("Negative %", ascending=False).head(5), "needs_attention"),
            (right, "Best performers (lowest negative share)",
             ext.sort_values("Negative %").head(5), "best_performers"),
        )
        for column, caption, rows, filename in panels:
            with column:
                st.caption(caption)
                if not rows.empty:
                    st.dataframe(
                        rows,
                        hide_index=True,
                        width="stretch",
                        column_config={
                            "Negative %": st.column_config.ProgressColumn(
                                "Negative %", format="%.1f%%", min_value=0, max_value=1
                            )
                        },
                    )
                    st.download_button(
                        "Download table (CSV)",
                        rows.to_csv(index=False).encode("utf-8-sig"),
                        f"reviewlens_{filename}.csv",
                        "text/csv",
                    )

        st.divider()
        st.subheader("Executive summary (export)")
        note("One-page briefing for owners, generated from the current filters.")
        top_themes = (
            data["complaint_themes_branch"].groupby("theme_label")["n_hits"].sum()
            .sort_values(ascending=False).head(3)
        )
        worst_branch = ext.sort_values("Negative %", ascending=False).head(1)
        best_branch = ext.sort_values("Negative %").head(1)
        lines = [
            "# ReviewLens — Executive Summary",
            "",
            f"- Scope: {scope}",
            f"- Period: {start:%b %d, %Y} – {end:%b %d, %Y} ({span_days} days)",
            f"- Dataset: {meta.get('source_name', '—')} (published {meta.get('uploaded_at', '—')})",
            "",
            "## Headline metrics",
            f"- Reviews: {len(view):,} ({len(view) - len(previous):+,} vs previous period)",
            f"- Negative share: {len(neg_view) / len(view):.1%}",
            f"- Average rating: {view['rating'].mean():.2f} ★",
            f"- Branch complaints: {len(complaints):,} ({len(complaints) - len(prev_complaints):+,} vs previous period)",
            "",
            "## Branch extremes",
            f"- Needs attention: {worst_branch['Branch'].iat[0]} "
            f"({worst_branch['Negative %'].iat[0]:.1%} negative)" if not worst_branch.empty else "- Needs attention: n/a",
            f"- Best performer: {best_branch['Branch'].iat[0]} "
            f"({best_branch['Negative %'].iat[0]:.1%} negative)" if not best_branch.empty else "- Best performer: n/a",
            "",
            "## Top complaint themes",
        ]
        lines += [f"- {theme}: {int(n):,} mentions" for theme, n in top_themes.items()]
        lines += ["", "Generated by ReviewLens from MySQL-published data."]
        st.download_button(
            "Download executive summary (.md)",
            "\n".join(lines).encode("utf-8"),
            "reviewlens_executive_summary.md",
            "text/markdown",
        )

# ================================================================== 2. BRANCHES
with tab_branches:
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
                    "Negative %", format="%.1f%%", min_value=0, max_value=1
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
        ramp_orange = [[i / (len(AMBER_RAMP) - 1), c]
                       for i, c in enumerate(AMBER_RAMP)]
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
                textfont_color=NAVY,
                text=np.where(notable.values, np.vectorize(
                    lambda v: f"{v:.0f}%" if pd.notna(v) else "")(rate.values), ""),
                texttemplate="%{text}", showscale=False,
                hovertemplate="<b>%{y}</b> · %{x}<br>%{z:.0f}% (notable)<extra></extra>",
            )
        )
        fig.update_yaxes(autorange="reversed")
        fig.update_xaxes(side="top", showgrid=False)
        focus_options = [b for b in branches_in_view if b in set(view["Branch"])]
        selected = st.plotly_chart(
            style_fig(fig, max(320, 30 * len(branch_order) + 110)),
            on_select="rerun", selection_mode="points", width="stretch",
        )
        points = getattr(getattr(selected, "selection", None), "points", [])
        if points:
            picked = points[0].get("y")
            if picked in focus_options:
                st.session_state["rl_focus"] = picked

    st.divider()
    st.subheader("Negative share by branch")
    chain_neg = branches["n_negative"].sum() / branches["n_reviews"].sum()
    bs = branches[branches["Branch"].isin(branches_in_view)].copy()
    bs = bs.sort_values("pct_negative")
    if not bs.empty:
        fig = px.bar(
            bs, x="pct_negative", y="Branch", orientation="h",
            color=bs["usable"].map({True: "Enough reviews", False: "Low volume"}),
            color_discrete_map={"Enough reviews": BLUE, "Low volume": MUTED_BAR},
            custom_data=["n_negative", "n_reviews"],
            labels={"pct_negative": "Negative share", "Branch": ""},
        )
        fig.update_traces(
            text=bs["pct_negative"].map(lambda v: f"{v:.0%}"),
            textposition="outside",
            hovertemplate="<b>%{y}</b><br>%{x:.1%} negative (%{customdata[0]} of "
                          "%{customdata[1]})<extra></extra>",
        )
        fig.add_vline(
            x=chain_neg, line_color=SLATE, line_width=1.5,
            annotation_text=f"Chain average {chain_neg:.1%}",
            annotation_position="bottom right", annotation_font_color=SLATE,
        )
        fig.update_xaxes(tickformat=".0%", range=[0, max(0.85, bs["pct_negative"].max() + 0.10)])
        st.plotly_chart(style_fig(fig, bar_height(len(bs))), width="stretch")

    st.subheader("City roll-up")
    note("Negative share by city. Counts are all reviews in the current view.")
    city_score = (
        view.groupby("City")
        .agg(Reviews=("uuid", "size"),
             **{"Negative %": ("sentiment", lambda s: (s == "Negative").mean())})
        .reset_index().sort_values("Negative %", ascending=False)
    )
    if not city_score.empty:
        fig = px.bar(
            city_score, x="City", y="Negative %", text="Reviews",
            custom_data=["Reviews"],
            labels={"City": "", "Negative %": "Negative share"},
        )
        fig.update_traces(
            marker_color=BLUE,
            texttemplate="%{text:,}",
            hovertemplate="<b>%{x}</b><br>%{y:.1%} negative (%{customdata[0]:,} reviews)"
                          "<extra></extra>",
        )
        fig.update_yaxes(tickformat=".0%", range=[0, 1])
        st.plotly_chart(style_fig(fig, 330), width="stretch")

    st.divider()
    st.subheader("Single branch deep dive")
    focus_options = [b for b in branches_in_view if b in set(view["Branch"])]
    if focus_options:
        focus = st.selectbox("Choose a branch", focus_options, key="rl_focus")
        fv = view[view["Branch"] == focus]
        chain_rating = reviews["rating"].mean()
        branch_neg = (fv["sentiment"] == "Negative").mean()
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Reviews", f"{len(fv):,}")
        m2.metric(
            "Negative share",
            f"{branch_neg:.1%}",
            f"{(branch_neg - chain_neg) * 100:+.1f} pts vs chain",
            delta_color="inverse",
        )
        m3.metric(
            "Average rating",
            f"{fv['rating'].mean():.2f} ★",
            f"{fv['rating'].mean() - chain_rating:+.2f} vs chain",
        )
        m4.metric("Complaints", f"{len(complaints[complaints['Branch'] == focus]):,}")

        threshold = st.slider(
            "Alert if negative share exceeds chain by (points)", 0, 30, 10,
            key="rl_alert_threshold",
        )
        if branch_neg > chain_neg + threshold / 100:
            st.warning(
                f"**Above threshold.** {focus} is "
                f"{(branch_neg - chain_neg) * 100:+.1f} pts vs the chain average "
                f"(alert at +{threshold} pts). Prioritise this branch."
            )
        else:
            st.caption(f"Within the +{threshold} pt threshold vs chain average.")

        ft = themes[themes["Branch"] == focus].sort_values("n_hits", ascending=False).head(6)
        if not ft.empty:
            fig = px.bar(
                ft.iloc[::-1], x="n_hits", y="theme_label", orientation="h",
                text="n_hits", labels={"n_hits": "Complaints", "theme_label": ""},
            )
            fig.update_traces(marker_color=BLUE, textposition="outside", marker_line_width=0)
            st.plotly_chart(style_fig(fig, bar_height(len(ft))), width="stretch")
            st.download_button(
                f"Download issue detail — {focus} (CSV)",
                ft.to_csv(index=False).encode("utf-8-sig"),
                "reviewlens_branch_issues.csv",
                "text/csv",
            )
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
            st.download_button(
                f"Download branch reviews — {focus} (CSV)",
                fv[["review_date", "rating", "sentiment", "Branch", "text_clean"]]
                .to_csv(index=False).encode("utf-8-sig"),
                "reviewlens_branch_reviews.csv",
                "text/csv",
            )

        report = [
            f"ReviewLens — Branch report: {focus}",
            f"Period: {start:%b %d, %Y} – {end:%b %d, %Y}",
            f"Dataset: {meta.get('source_name', '—')}",
            "",
            f"Reviews: {len(fv):,}",
            f"Negative share: {branch_neg:.1%} (chain {chain_neg:.1%}, "
            f"{(branch_neg - chain_neg) * 100:+.1f} pts)",
            f"Average rating: {fv['rating'].mean():.2f} ★ (chain {chain_rating:.2f})",
            f"Branch complaints: {len(complaints[complaints['Branch'] == focus]):,}",
            "",
            "Top issues:",
        ]
        report += [f"- {r.theme_label}: {int(r.n_hits)} hits "
                   f"({r.rate:.0%} of complaints, {r.lift:.1f}x chain)"
                   for r in ft.itertuples()]
        report += ["", "Latest negative reviews:"]
        report += [f"- {r.review_date:%Y-%m-%d} ({r.rating}★): {str(r.text_clean)[:160]}"
                   for r in recent.itertuples()] if not recent.empty else ["- none"]
        st.download_button(
            f"Download full branch report — {focus} (.txt)",
            "\n".join(report).encode("utf-8"),
            "reviewlens_branch_report.txt",
            "text/plain",
        )

# ================================================================== 3. COMPLAINTS
with tab_complaints:
    st.subheader("What customers complain about")
    note("Theme counts come from the complaint corpus of the selected branches.")
    pri = pd.DataFrame()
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
            fig = go.Figure(
                go.Pie(
                    labels=mix["theme_label"], values=mix["n_hits"], hole=0.55,
                    textinfo="percent", hovertemplate="%{label}: %{value:,}<extra></extra>",
                    marker=dict(
                        colors=[CATEGORICAL[i % len(CATEGORICAL)] for i in range(len(mix))],
                        line=dict(color="white", width=2),
                    ),
                )
            )
            st.plotly_chart(style_fig(fig, 380), width="stretch")
        with col2:
            fig = px.bar(
                mix.iloc[::-1], x="n_hits", y="theme_label", orientation="h",
                text="n_hits", labels={"n_hits": "Theme mentions", "theme_label": ""},
            )
            fig.update_traces(marker_color=BLUE, textposition="outside", marker_line_width=0)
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
            fig.update_traces(line_color=RED, fillcolor="rgba(217,74,94,0.14)")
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
                color_discrete_sequence=CATEGORICAL,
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

    st.divider()
    st.subheader("Theme trend over time")
    note(
        "Chain-wide monthly theme mentions. The monthly theme table is not stored per "
        "branch, so the branch filter does not apply here; the date filter does."
    )
    monthly_themes = data["complaint_themes_month"]
    mt_view = monthly_themes[
        monthly_themes["month"].between(pd.Timestamp(start), pd.Timestamp(end))
    ]
    if mt_view.empty:
        st.info("No monthly theme records in this date range.")
    else:
        fig = px.area(
            mt_view, x="month", y="n_hits", color="theme_label",
            color_discrete_sequence=CATEGORICAL,
            labels={"month": "Month", "n_hits": "Theme mentions", "theme_label": "Theme"},
        )
        fig.update_traces(mode="lines")
        st.plotly_chart(style_fig(fig, 360), width="stretch")

    st.subheader("Action priority list")
    note(
        "Score = complaints × negative share × top-issue lift, each scaled to the "
        "selected set. Higher means investigate sooner."
    )
    act = pri.copy() if not pri.empty else pd.DataFrame()
    if act.empty:
        st.info("No branch priority records for the selected branches.")
    else:
        max_c = max(float(act["n_complaints"].max()), 1)
        max_neg = max(float(act["pct_negative"].max()), 1e-9)
        act["Priority score"] = (
            act["n_complaints"] / max_c
            * act["pct_negative"] / max_neg
            * act["top_issue_1_lift"].fillna(1)
        )
        action_map = {
            "Missing item": "Audit packing checklist for missing items",
            "Wrong order": "Review order accuracy and picking process",
            "Late delivery": "Review dispatch times and rider handoff",
            "Small portion": "Check portion standards with kitchen",
            "Food quality": "Escalate to kitchen QA for consistency",
            "Staff & service": "Coach staff on service recovery",
            "Packaging": "Check packaging seals and container quality",
            "Cold food": "Check holding temperatures and dispatch speed",
            "Hygiene": "Immediate hygiene inspection",
        }
        act["Recommended action"] = act["top_issue_1"].map(
            lambda t: action_map.get(t, f"Investigate {str(t).lower()} complaints")
        )
        act["pct_negative"] = act["pct_negative"] * 100
        show_act = act[[
            "Branch", "Priority score", "n_complaints", "pct_negative",
            "top_issue_1", "top_issue_1_lift", "Recommended action",
        ]].sort_values("Priority score", ascending=False)
        st.dataframe(
            show_act,
            hide_index=True,
            width="stretch",
            column_config={
                "Priority score": st.column_config.ProgressColumn(
                    "Priority score", format="%.2f", min_value=0,
                    max_value=float(show_act["Priority score"].max()),
                ),
                "n_complaints": st.column_config.NumberColumn("Complaints", format="%d"),
                "pct_negative": st.column_config.NumberColumn("Negative %", format="%.1f%%"),
                "top_issue_1_lift": st.column_config.NumberColumn(
                    "Top issue vs chain", format="%.1f×"
                ),
            },
        )
        st.download_button(
            "Download action priority list (CSV)",
            show_act.to_csv(index=False).encode("utf-8-sig"),
            "reviewlens_action_priority.csv",
            "text/csv",
        )

# ================================================================== 4. REVIEWS
with tab_reviews:
    st.subheader("Review explorer")
    note(
        "For QA: inspect individual reviews and compare the star-based label with the "
        "model's reading of the text."
    )
    pred_index = predictions.set_index("uuid")
    qa_view = view.copy()
    qa_view["Model"] = qa_view["uuid"].map(pred_index["predicted"])
    qa_view["Confidence"] = qa_view["uuid"].map(pred_index["confidence"])
    note("**Confidence** is the model's probability for its chosen label (test rows only).")
    mode = st.radio(
        "Review set",
        ["All reviews", "Label disagreements", "Rider-related", "Short reviews"],
        horizontal=True,
        key="rl_review_mode",
    )
    if mode == "Label disagreements":
        qa_view = qa_view[qa_view["Model"].notna()
                          & qa_view["Model"].ne(qa_view["sentiment"])]
        note("Only held-out test reviews where the star label and model prediction differ.")
    elif mode == "Rider-related":
        qa_view = qa_view[qa_view["rider_blamed"]]
        note("Complaints blamed on the rider rather than the branch.")
    elif mode == "Short reviews":
        qa_view = qa_view[qa_view["is_short"]]
        note("Reviews with fewer than three words.")

    search = st.text_input("Search review text", placeholder="e.g. gravy, malamig, late")
    if search:
        qa_view = qa_view[
            qa_view["text_clean"].str.contains(search, case=False, regex=False, na=False)
        ]
    st.caption(f"{len(qa_view):,} reviews · click a column header to sort")
    if qa_view.empty:
        st.info("No reviews match the current filters and search.")
    else:
        shown = pd.DataFrame(
            {
                "Branch": qa_view["Branch"],
                "City": qa_view["City"],
                "Date": qa_view["review_date"],
                "Stars": qa_view["rating"],
                "Label": qa_view["sentiment"],
                "Model": qa_view["Model"].fillna("—"),
                "Confidence": qa_view["Confidence"],
                "Review": qa_view["text_clean"],
            }
        )
        if "label_source" in qa_view.columns:
            shown["Label source"] = qa_view["label_source"]
        shown = shown.sort_values("Date", ascending=False)

        def tint(value):
            return (
                "background-color: " + SENT_TINTS.get(value, "white") + "; color:" + NAVY
            )

        styled = shown.style.map(
            tint, subset=[c for c in ("Label", "Model") if c in shown]
        )
        st.dataframe(
            styled,
            hide_index=True,
            width="stretch",
            height=560,
            column_config={
                "Date": st.column_config.DatetimeColumn("Date", format="MMM D, YYYY h:mm A"),
                "Stars": st.column_config.NumberColumn("Stars", format="%d ★"),
                "Confidence": st.column_config.NumberColumn(
                    "Confidence", format="%.0%",
                    help="Model probability for its chosen label; blank for non-test reviews",
                ),
                "Review": st.column_config.TextColumn("Review text", width="large"),
            },
        )
        st.download_button(
            "Download these reviews (CSV)",
            shown.to_csv(index=False).encode("utf-8-sig"),
            f"reviewlens_{mode.lower().replace(' ', '_')}.csv",
            "text/csv",
        )
        st.download_button(
            "Download full rows — all columns (CSV)",
            qa_view.to_csv(index=False).encode("utf-8-sig"),
            f"reviewlens_{mode.lower().replace(' ', '_')}_full.csv",
            "text/csv",
        )

    with st.expander("Flag a review for the QA queue"):
        options = qa_view["uuid"].tolist()
        if not options:
            st.info("No reviews available to flag under the current filters.")
        else:
            def label_for(u):
                row = qa_view.loc[qa_view["uuid"].eq(u), "text_clean"]
                return str(row.iat[0])[:70] if len(row) else u

            pick = st.selectbox("Review", options, format_func=label_for, key="rl_flag_pick")
            reason = st.selectbox(
                "Reason",
                ["Label disagreement", "Low confidence", "Rider-related", "Other"],
                key="rl_flag_reason",
            )
            notes = st.text_input("Notes (optional)", key="rl_flag_notes")
            if st.button("Add to QA queue", key="rl_add_flag"):
                row = qa_view.loc[qa_view["uuid"].eq(pick)].iloc[0]
                db.add_flag(pick, str(row["Branch"]), reason, notes)
                st.success("Added to the QA queue. See Quality & Model → QA review queue.")

# ================================================================== 5. QUALITY & MODEL
with tab_quality:
    st.subheader("Data quality")
    note("Completeness and flag counts for the published dataset — the QA starting point.")
    q1, q2, q3, q4, q5 = st.columns(5)
    q1.metric("Reviews", f"{len(reviews):,}")
    q2.metric("With review text", f"{reviews['text_clean'].notna().mean():.1%}")
    q3.metric("Missing rider rating", f"{reviews['rider_rating'].isna().mean():.1%}")
    q4.metric("Short reviews", f"{reviews['is_short'].sum():,}")
    q5.metric("Rider-blamed", f"{reviews['rider_blamed'].sum():,}")

    quality = pd.DataFrame(
        [
            {"Check": "Star rating present", "Rows": int(reviews["rating"].notna().sum())},
            {"Check": "Branch attributed", "Rows": int(reviews["branch_attributable"].sum())},
            {"Check": "Usable branch (>= 30 reviews)",
             "Rows": int(reviews["branch_usable"].sum())},
            {"Check": "Rider rating missing",
             "Rows": int(reviews["rider_rating"].isna().sum())},
            {"Check": "Short review (< 3 words)", "Rows": int(reviews["is_short"].sum())},
        ]
    )
    quality["% of reviews"] = quality["Rows"] / len(reviews)
    st.dataframe(
        quality,
        hide_index=True,
        width="stretch",
        column_config={
            "Rows": st.column_config.NumberColumn("Rows", format="%d"),
            "% of reviews": st.column_config.NumberColumn("% of reviews", format="%.1f%%"),
        },
    )

    st.divider()
    st.subheader("Label vs model agreement")
    note(
        "The label comes from the customer's star rating; the model reads only the text. "
        "Disagreements are reviewed by QA — they are not automatically corrected."
    )
    actual = predictions["sentiment"]
    predicted = predictions["predicted"]
    agreement = (actual == predicted).mean()
    d1, d2, d3 = st.columns(3)
    d1.metric("Held-out test reviews", f"{len(predictions):,}")
    d2.metric("Agreement", f"{agreement:.1%}")
    d3.metric("Disagreements", f"{int((actual != predicted).sum()):,}")

    left, right = st.columns([1, 1.4])
    with left:
        st.subheader("Confusion matrix")
        cm = pd.crosstab(actual, predicted).reindex(
            index=SENTIMENTS, columns=SENTIMENTS, fill_value=0
        )
        row_pct = cm.div(cm.sum(axis=1), axis=0)
        text = [
            [f"{n}<br>({r:.0%})" for n, r in zip(nr, rr)]
            for nr, rr in zip(cm.values, row_pct.values)
        ]
        ramp = [[i / (len(RAMP) - 1), c] for i, c in enumerate(RAMP)]
        fig = go.Figure(
            go.Heatmap(
                z=cm.values,
                x=[f"Pred {s}" for s in SENTIMENTS],
                y=[f"Actual {s}" for s in SENTIMENTS],
                text=text, texttemplate="%{text}", textfont_size=14,
                colorscale=ramp, showscale=False, xgap=2, ygap=2,
                hovertemplate="%{y} → %{x}: %{z} reviews<extra></extra>",
            )
        )
        fig.update_yaxes(autorange="reversed")
        fig.update_xaxes(side="top", showgrid=False)
        st.plotly_chart(style_fig(fig, 330), width="stretch")

    with right:
        st.subheader("Per-class precision · recall · F1")
        per_class = []
        for label in SENTIMENTS:
            tp = ((predicted == label) & (actual == label)).sum()
            prec = tp / max((predicted == label).sum(), 1)
            rec = tp / max((actual == label).sum(), 1)
            f1 = 2 * prec * rec / (prec + rec) if prec + rec else 0.0
            per_class.append({"Sentiment": label, "Precision": prec,
                              "Recall": rec, "F1": f1})
        per_class = pd.DataFrame(per_class)
        long = per_class.melt(id_vars="Sentiment", var_name="Metric", value_name="Score")
        fig = px.bar(
            long, x="Sentiment", y="Score", color="Metric", barmode="group",
            text_auto=".2f", color_discrete_sequence=CATEGORICAL[:3],
        )
        fig.update_traces(marker_line_width=0, textposition="outside")
        fig.update_yaxes(range=[0, 1.08])
        st.plotly_chart(style_fig(fig, 330), width="stretch")
        st.warning(
            "Neutral is genuinely weak: 3-star text usually reads mildly positive or "
            "negative, so the model confuses it with both neighbours. Reported as-is."
        )

    disagreements = predictions[actual.ne(predicted)].copy()
    by_branch = (
        disagreements.groupby("Branch").size().rename("Disagreements").reset_index()
    )
    totals = predictions.groupby("Branch").size().rename("Test reviews")
    by_branch = by_branch.join(totals, on="Branch")
    by_branch["Disagreement %"] = (
        by_branch["Disagreements"] / by_branch["Test reviews"]
    )
    by_branch = by_branch.sort_values("Disagreement %", ascending=False)
    st.subheader("Disagreements by branch")
    if not by_branch.empty:
        st.dataframe(
            by_branch.head(15),
            hide_index=True,
            width="stretch",
            column_config={
                "Disagreement %": st.column_config.ProgressColumn(
                    "Disagreement %", format="%.1f%%", min_value=0, max_value=1
                )
            },
        )
        st.download_button(
            "Download disagreement export (CSV)",
            disagreements.to_csv(index=False).encode("utf-8-sig"),
            "reviewlens_label_disagreements.csv",
            "text/csv",
        )

    st.divider()
    st.subheader("Model selection")
    best = cv[cv["is_best"]].iloc[0] if cv["is_best"].any() else cv.iloc[0]
    e1, e2 = st.columns(2)
    e1.metric("Selected model", str(best["config"]))
    e2.metric("CV macro-F1", f"{best['macro_f1_mean']:.3f}",
              f"± {best['macro_f1_std']:.3f}")
    note("5-fold cross-validation over every trained configuration; blue row = selected.")
    cols = [
        "rank", "config", "vectorizer", "ngram_range", "model", "macro_f1_mean",
        "macro_f1_std", "accuracy_mean", "f1_neutral_mean", "fit_seconds",
    ]
    cols = [c for c in cols if c in cv.columns]
    board = cv[cols].sort_values("rank").head(15).copy()
    best_flag = cv.sort_values("rank").head(15)["is_best"].astype(bool)
    def highlight(row):
        return ["background-color:#e8f1fd; font-weight:600"] * len(row) \
            if bool(best_flag.loc[row.name]) else [""] * len(row)
    st.dataframe(
        board.style.apply(highlight, axis=1).format(precision=3),
        hide_index=True,
        width="stretch",
    )

    st.divider()
    st.subheader("Low-confidence disagreements")
    low = disagreements[disagreements["confidence"].fillna(1) < 0.5]
    st.caption(
        f"{len(low):,} of {len(disagreements):,} disagreements had model confidence "
        "below 50% — these are the most worth a human look."
    )
    if not low.empty:
        st.dataframe(
            low[["Branch", "sentiment", "predicted", "confidence", "text_clean"]]
            .sort_values("confidence"),
            hide_index=True,
            width="stretch",
            column_config={
                "sentiment": st.column_config.TextColumn("Label"),
                "predicted": st.column_config.TextColumn("Model"),
                "confidence": st.column_config.NumberColumn("Confidence", format="%.0%"),
                "text_clean": st.column_config.TextColumn("Review", width="large"),
            },
        )

    st.divider()
    st.subheader("Per-branch confusion matrix")
    qa_branches = sorted(predictions["Branch"].dropna().unique())
    if qa_branches:
        qa_branch = st.selectbox("Branch", qa_branches, key="rl_qa_branch")
        bp = predictions[predictions["Branch"] == qa_branch]
        cm = pd.crosstab(bp["sentiment"], bp["predicted"]).reindex(
            index=SENTIMENTS, columns=SENTIMENTS, fill_value=0
        )
        st.caption(
            f"{qa_branch} · {len(bp):,} test reviews · "
            f"accuracy {(bp['sentiment'] == bp['predicted']).mean():.1%}"
        )
        cell_text = [[str(v) for v in row] for row in cm.values]
        ramp = [[i / (len(RAMP) - 1), c] for i, c in enumerate(RAMP)]
        fig = go.Figure(go.Heatmap(
            z=cm.values,
            x=[f"Pred {s}" for s in SENTIMENTS],
            y=[f"Actual {s}" for s in SENTIMENTS],
            text=cell_text, texttemplate="%{text}", textfont_color=NAVY,
            colorscale=ramp, showscale=False, xgap=2, ygap=2,
        ))
        fig.update_yaxes(autorange="reversed")
        fig.update_xaxes(side="top", showgrid=False)
        st.plotly_chart(style_fig(fig, 280), width="stretch")

    st.divider()
    st.subheader("QA review queue")
    open_flags = db.flags("open")
    if open_flags.empty:
        st.caption("No open flags. Flag a review from the Review Explorer tab.")
    else:
        st.dataframe(
            open_flags[["id", "branch", "reason", "notes", "flagged_at"]],
            hide_index=True,
            width="stretch",
        )
        for flag in open_flags.itertuples():
            left, right = st.columns([1, 1])
            if left.button("Resolve", key=f"resolve_{flag.id}"):
                db.set_flag_status(int(flag.id), "resolved")
                st.rerun()
            if right.button("Dismiss", key=f"dismiss_{flag.id}"):
                db.delete_flag(int(flag.id))
                st.rerun()

    st.divider()
    st.subheader("Dataset version comparison")
    note("Latest published dataset versus the one before it, from the stored metric snapshots.")
    versions = db.metrics_history(5)
    if versions.empty:
        st.info("No metric snapshots yet.")
    else:
        st.dataframe(
            versions,
            hide_index=True,
            width="stretch",
            column_config={
                "negative_share": st.column_config.NumberColumn("Negative %", format="%.1f%%"),
                "complaint_rate": st.column_config.NumberColumn("Complaint rate", format="%.1f%%"),
                "avg_rating": st.column_config.NumberColumn("Avg rating", format="%.2f"),
                "test_accuracy": st.column_config.NumberColumn("Accuracy", format="%.1f%%"),
                "test_macro_f1": st.column_config.NumberColumn("Macro-F1", format="%.3f"),
                "neutral_f1": st.column_config.NumberColumn("Neutral F1", format="%.3f"),
            },
        )
        if len(versions) > 1:
            cur, prev = versions.iloc[0], versions.iloc[1]
            st.caption(
                f"Change vs **{prev['source_name']}**: negative share "
                f"{(cur['negative_share'] - prev['negative_share']) * 100:+.1f} pts · "
                f"macro-F1 {cur['test_macro_f1'] - prev['test_macro_f1']:+.3f} · "
                f"Neutral F1 {cur['neutral_f1'] - prev['neutral_f1']:+.3f}"
            )

# ================================================================== 6. DATA MANAGER
with tab_data:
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
            # Let the date picker re-initialise to the new dataset's bounds.
            st.session_state.pop("rl_dates", None)
            st.cache_data.clear()
            st.rerun()
        except Exception as exc:
            st.error(str(exc))

    st.divider()
    st.subheader("Restore the bundled dataset")
    note("Replaces the published dataset with the project's original `output/` results.")
    confirm = st.checkbox("I understand this replaces the currently published dataset")
    if st.button("Restore bundled dataset", disabled=not confirm):
        with st.spinner("Restoring ..."):
            result = ingest.restore_bundled()
        st.success(f"Restored {result['reviews']:,} reviews from output/.")
        st.cache_data.clear()
        st.rerun()

    st.divider()
    st.subheader("Publish history")
    history = db.history(15)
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
