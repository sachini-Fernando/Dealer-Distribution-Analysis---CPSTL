from __future__ import annotations

import base64
import csv
import html
import io
import json
import math
import re
from pathlib import Path

import pandas as pd
import plotly.express as px
import requests
import streamlit as st
import streamlit.components.v1 as components
from streamlit_autorefresh import st_autorefresh

SHEET_ID = "1i0AqpTsZ4TkzJPzh6Be5aQqbT9vAjAfrqo6plAP96rs"
GVIZ_URL = f"https://docs.google.com/spreadsheets/d/{SHEET_ID}/gviz/tq"
FIELDS = [
    "Record_Type", "Year", "Season", "Season_Year", "Month", "Region",
    "Sales_District", "Sold_to_Party_ID", "Sold_to_Party", "Sold_to_Party_Type",
    "Distributor_Channel", "Material_Code", "Material_Name", "Invoiced_Quantity",
    "Pack_Size", "Net_Sales_LKR", "Tax_Amount_LKR",
]
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
MAP_FILE = Path(__file__).parent / "sri-lanka-districts.geojson"
LOGO_FILE = Path(__file__).parent / "ceypetco-logo.jpeg"
PRODUCT_CATALOG_FILE = Path(__file__).parent / "product_catalog.json"
NAVY = "#173a55"
TEAL = "#299d90"

st.set_page_config(page_title="CPC Agro | Distribution Intelligence", layout="wide")
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,600;12..96,700&family=DM+Sans:wght@400;500;600;700&display=swap');

/* Palette: deep paddy greens, pale leaf surfaces, logo red used sparingly */
:root{
  --forest:#06251a; --field:#0b3a28; --leaf:#f3f7f3; --mist:#b7ccbd;
  --ink:#143324; --muted:#587062; --sprout:#8fdc8a; --red:#d9363e;
  --head:'Bricolage Grotesque',sans-serif;
}

/* Canvas */
.stApp,.stApp p,.stApp label,.stApp input,.stApp button{font-family:'DM Sans',sans-serif}
[data-testid="stAppViewContainer"]{background:radial-gradient(900px 500px at 85% -10%,#14603f55,transparent 70%),var(--forest)}
[data-testid="stHeader"]{background:transparent}
.block-container{padding-top:2.5rem;padding-bottom:3rem;max-width:1560px}
[data-testid="stMain"] h1,[data-testid="stMain"] h2,[data-testid="stMain"] h3,[data-testid="stMain"] h4{font-family:var(--head);color:#f1f8f2;letter-spacing:-.01em}
[data-testid="stMain"] h3{font-size:1.3rem;margin-top:.6rem}
[data-testid="stMain"] [data-testid="stMarkdownContainer"],[data-testid="stMain"] [data-testid="stWidgetLabel"] p{color:#e3efe5}
[data-testid="stCaptionContainer"],[data-testid="stCaptionContainer"] p{color:#8fa897!important}

/* Hero: contour lines of a terraced field */
.hero{position:relative;overflow:hidden;border-radius:20px;padding:34px 36px;margin:0 0 24px;border:1px solid #ffffff1a;
  background:repeating-radial-gradient(ellipse at 100% 120%,transparent 0 22px,#8fdc8a2b 22px 23px),linear-gradient(110deg,#0d4a31,#12663f)}
.hero::before{content:"";position:absolute;left:0;top:28px;bottom:28px;width:5px;border-radius:0 5px 5px 0;background:var(--red)}
.hero-copy{max-width:calc(100% - 150px)}
.hero-logo{position:absolute;right:26px;top:50%;transform:translateY(-50%);width:118px;height:118px;object-fit:contain;border-radius:10px}
.hero small{color:var(--sprout);font-weight:600;font-size:.75rem;letter-spacing:.06em}
.stApp .hero h1{color:#fff;font:700 clamp(1.7rem,3vw,2.5rem)/1.1 var(--head);margin:.5rem 0;padding:0}
.stApp .hero p{color:#d4e8da;margin:0;font-size:.95rem;max-width:62ch}

/* KPI cards */
.kpi-grid{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:14px;margin:10px 0 20px}
.kpi-grid.eight{grid-template-columns:repeat(4,minmax(0,1fr))}
.kpi-card,[data-testid="stMetric"]{min-width:0;min-height:96px;background:var(--leaf);border:1px solid #cfe0d3;border-radius:14px;padding:18px 20px;box-shadow:0 10px 24px -16px #000c}
.stApp .kpi-label,[data-testid="stMetricLabel"] p{color:var(--muted);font-size:.8rem;font-weight:500;margin-bottom:8px}
.stApp .kpi-value,[data-testid="stMetricValue"]{color:var(--ink);font:700 clamp(17px,1.6vw,26px)/1.25 var(--head);overflow-wrap:anywhere;font-variant-numeric:tabular-nums}

/* Clickable coverage cards */
[data-testid="stMain"] [data-testid="stButton"] button{min-height:96px;background:var(--leaf);border:1px solid #cfe0d3;border-bottom:4px solid #2f9e5b;border-radius:14px;box-shadow:0 10px 24px -16px #000c;transition:background .15s,border-color .15s}
[data-testid="stMain"] [data-testid="stButton"] button p{color:var(--ink);font-weight:600;line-height:1.5}
[data-testid="stMain"] [data-testid="stButton"] button:hover{background:#e3f1e6;border-color:var(--red)}

/* Sidebar */
[data-testid="stSidebar"]{background:#041a12;border-right:1px solid #ffffff14}
[data-testid="stSidebar"] h2{font-family:var(--head);color:#fff;font-size:1.7rem;padding-bottom:0}
[data-testid="stSidebar"] h3{font-family:var(--head);color:#eaf5ec;font-size:1.05rem}
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p,[data-testid="stSidebar"] [data-testid="stWidgetLabel"] p{color:#c9dbce}
[data-testid="stSidebar"] [role="radiogroup"]{gap:3px}
[data-testid="stSidebar"] [role="radiogroup"] label{width:100%;padding:9px 12px;border-radius:10px;transition:background .15s}
[data-testid="stSidebar"] [role="radiogroup"] label:hover{background:#ffffff0f}
[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked){background:var(--field);box-shadow:inset 3px 0 0 var(--red)}
[data-testid="stSidebar"] [data-testid="stButton"] button{background:transparent;border:1px solid #4d7a5f;border-radius:10px}
[data-testid="stSidebar"] [data-testid="stButton"] button p{color:#e3efe5;font-weight:600}
[data-testid="stSidebar"] [data-testid="stButton"] button:hover{background:var(--field);border-color:var(--sprout)}

/* Inputs and menus */
[data-baseweb="select"] > div{background:#edf4ee!important;border-color:#a8c2ae!important;border-radius:10px!important;color:var(--ink)!important}
[data-baseweb="select"] input,[data-baseweb="select"] span,[data-baseweb="select"] div{color:var(--ink)!important}
[data-baseweb="select"] [data-baseweb="tag"]{background:#cfe6d4!important}
[role="listbox"],[role="option"]{background:#edf4ee!important;color:var(--ink)!important}
[role="option"]:hover,[role="option"][aria-selected="true"]{background:#d3e7d8!important}

/* Charts, tables, map and messages */
[data-testid="stPlotlyChart"],[data-testid="stDataFrame"],[data-testid="stIFrame"],iframe[title="st.iframe"]{border-radius:14px;overflow:hidden}
[data-testid="stPlotlyChart"]{background:var(--leaf);box-shadow:0 10px 24px -16px #000c}
[data-testid="stDataFrame"]{background:#edf4ee;border:1px solid #a8c2ae}
[data-testid="stAlert"]{background:#edf4ee;border-radius:12px}
[data-testid="stAlert"] [data-testid="stMarkdownContainer"] p{color:var(--ink)}

/* Keyboard focus and small screens */
.stApp button:focus-visible{outline:3px solid var(--sprout);outline-offset:2px}
@media(max-width:900px){.kpi-grid,.kpi-grid.eight{grid-template-columns:repeat(2,minmax(0,1fr))!important}.hero{padding:26px 22px}.hero-copy{max-width:calc(100% - 86px)}.hero-logo{right:15px;width:68px;height:68px}.stApp .kpi-value{font-size:16px}}
@media(prefers-reduced-motion:reduce){.stApp *{transition:none!important}}
/* Equal-height cards with red borders */
.stApp .kpi-card,[data-testid="stMain"] [data-testid="stButton"] button{box-sizing:border-box;min-height:116px;height:auto;border:2px solid var(--red)}
.stApp .kpi-card{display:flex;flex-direction:column;justify-content:center;align-items:center;text-align:center;padding:12px}
.stApp .kpi-value{font-size:clamp(16px,1.35vw,22px)}
[data-testid="stMain"] [data-testid="stButton"] button{padding:12px}
[data-testid="stMain"] [data-testid="stButton"] button p{font-size:.82rem;color:var(--muted)}
[data-testid="stMain"] [data-testid="stButton"] button strong{font:700 clamp(15px,1.25vw,22px)/1.25 var(--head);color:var(--ink);white-space:nowrap;overflow-wrap:normal}
[data-testid="stMain"] [data-testid="stButton"] button:hover{background:#fdecec;border-color:#ff5a61}

/* Red borders on dropdown and filter boxes */
.stApp [data-baseweb="select"] > div{border:2px solid var(--red)!important}

/* Solid top bar so content no longer shows through it */
[data-testid="stHeader"]{background:var(--forest)}
[data-testid="stSidebar"] [data-testid="stCaptionContainer"] p{color:#a9c2b0!important}
/* Lists opened from the coverage cards */
.detail-panel{background:var(--leaf);border:2px solid var(--red);border-radius:14px;padding:16px 18px;margin-bottom:20px}
.stApp .detail-count{color:var(--muted);font-size:.82rem;font-weight:600;margin-bottom:12px}
.stApp ul.detail-list{display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:8px;max-height:420px;overflow-y:auto;list-style:none;margin:0;padding:0 6px 0 0}
.stApp ul.detail-list li{display:flex;align-items:center;margin:0;padding:10px 14px;background:#fff;border:1px solid #d3e3d7;border-radius:9px;color:var(--ink);font-size:.86rem;line-height:1.35;overflow-wrap:anywhere}
.stApp ul.detail-list li:hover{background:#e3f1e6;border-color:#2f9e5b}

/* Keep long card labels on one line */
[data-testid="stMain"] [data-testid="stButton"] button p{font-size:.76rem}

/* Tab labels on the dark canvas */
.stApp [data-baseweb="tab"] p{color:#c9dbce;font-weight:600}
.stApp [data-baseweb="tab"][aria-selected="true"]{background:transparent!important}
.stApp [data-baseweb="tab"][aria-selected="true"] p{color:#fff}

/* Selector colours: change these two values to restyle every dropdown */
:root{--select-bg:#d9f2df; --select-hover:#bfe6c9}
.stApp [data-baseweb="select"] > div{background:var(--select-bg)!important}
.stApp [data-baseweb="select"] div:not([data-baseweb="tag"] *),.stApp [data-baseweb="select"] input,.stApp [data-baseweb="select"] span{color:var(--ink)!important}
.stApp [data-baseweb="select"] svg{fill:var(--ink)!important;color:var(--ink)!important}
.stApp [data-baseweb="select"] [data-baseweb="tag"]{background:#fff!important}
.stApp [data-baseweb="select"] [data-baseweb="tag"] *{color:var(--ink)!important;fill:var(--ink)!important}
[data-baseweb="popover"] [role="listbox"],[data-baseweb="popover"] [role="option"]{background:var(--select-bg)!important;color:var(--ink)!important}
[data-baseweb="popover"] [role="option"] *{color:var(--ink)!important}
[data-baseweb="popover"] [role="option"]:hover,[data-baseweb="popover"] [role="option"][aria-selected="true"]{background:var(--select-hover)!important}
</style>
""", unsafe_allow_html=True)


def number(value) -> float:
    try:
        return float("".join(c for c in str(value) if c.isdigit() or c in ".-"))
    except (TypeError, ValueError):
        return 0.0


@st.cache_data(ttl=300, show_spinner=False)
def load_source() -> tuple[pd.DataFrame, str]:
    workbook = requests.get(f"https://docs.google.com/spreadsheets/d/{SHEET_ID}/edit", timeout=40)
    workbook.raise_for_status()
    sheet_names = list(dict.fromkeys(html.unescape(name).strip() for name in re.findall(
        r'<div\b[^>]*class="[^"]*\bdocs-sheet-tab-caption\b[^"]*"[^>]*>([^<]*)</div>', workbook.text
    ) if name.strip()))
    if not sheet_names:
        raise ValueError("Could not discover the workbook tabs. Confirm the Google Sheet is shared as a viewer.")
    result = []
    loaded_tabs = []
    for sheet_name in sheet_names:
        response = requests.get(
            GVIZ_URL,
            params={"tqx": "out:csv", "sheet": sheet_name},
            timeout=40,
            headers={"Cache-Control": "no-cache"},
        )
        response.raise_for_status()
        text = response.content.decode("utf-8-sig", errors="replace")
        rows = list(csv.reader(io.StringIO(text)))
        header_at = next((i for i, row in enumerate(rows) if "Record_Type" in row and "Net_Sales_LKR" in row), None)
        if header_at is None:
            continue
        loaded_tabs.append(sheet_name)
        header = [x.strip() for x in rows[header_at]]
        last = [""] * len(header)
        for raw in rows[header_at + 1:]:
            cells = [(raw[i].strip() if i < len(raw) else "") for i in range(len(header))]
            if not any(cells):
                continue
            record_type_index = header.index("Record_Type")
            current_type = cells[record_type_index].strip().casefold()
            previous_type = last[record_type_index].strip().casefold()
            if current_type and previous_type and current_type != previous_type:
                # Do not carry merged year/season/month or dealer fields across record-type sections.
                last = [""] * len(header)
            for i in range(min(11, len(cells))):
                if cells[i]:
                    last[i] = cells[i]
            item = {key: (cells[header.index(key)] or last[header.index(key)]) if header.index(key) < 11 else cells[header.index(key)] for key in FIELDS if key in header}
            if not item.get("Material_Code") or not item.get("Sold_to_Party_ID"):
                continue
            item["_source_sheet"] = sheet_name
            result.append(item)
    if not result:
        raise ValueError("No workbook tabs with the expected columns contained usable material rows.")
    df = pd.DataFrame(result)
    for col in FIELDS:
        if col not in df:
            df[col] = ""
    for col in ["Invoiced_Quantity", "Net_Sales_LKR", "Tax_Amount_LKR"]:
        df[col] = df[col].map(number)
    df["Record_Type"] = df["Record_Type"].fillna("").astype(str).str.strip().str.casefold()
    df["Year"] = df["Year"].astype(str).str.strip()
    seasonal = df["Record_Type"].eq("seasonal")
    # Preserve seasonal sales whose source rows do not have season metadata.
    # In the current sheet this applies to 2025; labels must not be guessed.
    missing_season = seasonal & df["Season"].astype(str).str.strip().isin(["", "nan", "None"])
    df.loc[missing_season, "Season"] = "Season not specified"
    missing_season_year = seasonal & df["Season_Year"].astype(str).str.strip().isin(["", "nan", "None"])
    df.loc[missing_season_year, "Season_Year"] = df.loc[missing_season_year, "Year"].map(
        lambda year: f"Season not specified {year}" if year else "Season not specified"
    )
    kinds = ", ".join(sorted(df["Record_Type"].dropna().astype(str).unique()))
    return df, f"{kinds} Â· tabs: {', '.join(loaded_tabs)}"


def money(v) -> str:
    return f"LKR {float(v or 0):,.0f}"


def quantity(v) -> str:
    return f"{float(v or 0):,.0f}"


def unique_count(df: pd.DataFrame, column: str) -> int:
    return int(df[column].replace("", pd.NA).dropna().nunique()) if column in df else 0


def kpis(df: pd.DataFrame, eight=False, key_prefix="main"):
    sales = df["Net_Sales_LKR"].sum()
    dealers = unique_count(df, "Sold_to_Party_ID")
    # Executive dashboard uses an intentional 3-card financial row and 5-card coverage row.
    if not eight:
        cards = [("Total net sales", money(sales)),
                 ("Total tax", money(df["Tax_Amount_LKR"].sum())),
                 ("Total sales", money(sales + df["Tax_Amount_LKR"].sum()))]
        st.markdown('<div class="kpi-grid" style="grid-template-columns:repeat(3,minmax(0,1fr))">' + "".join(
            f'<div class="kpi-card"><div class="kpi-label">{html.escape(label)}</div><div class="kpi-value">{html.escape(value)}</div></div>' for label, value in cards
        ) + '</div>', unsafe_allow_html=True)
        coverage = [
            ("Active dealers", f"{dealers:,}", "Sold_to_Party"),
            ("Materials distributed", f"{unique_count(df, 'Material_Code'):,}", "Material_Name"),
            ("Regions covered", f"{unique_count(df, 'Region'):,}", "Region"),
            ("Sales districts", f"{unique_count(df, 'Sales_District'):,}", "Sales_District"),
            ("Average sales per dealer", money(sales / dealers if dealers else 0), None),
        ]
        for start in range(0, len(coverage), 3):
            cols = st.columns(min(3, len(coverage) - start))
            for col, (label, value, key) in zip(cols, coverage[start:start + 3]):
                with col:
                    if key:
                        if st.button(f"{label} ▾  \n**{value}**", key=f"kpi_{key_prefix}_{key}", use_container_width=True):
                            st.session_state["dashboard_detail"] = None if st.session_state.get("dashboard_detail") == key else key
                    else:
                        st.markdown(f'<div class="kpi-card"><div class="kpi-label">{html.escape(label)}</div><div class="kpi-value">{html.escape(value)}</div></div>', unsafe_allow_html=True)
        selected = st.session_state.get("dashboard_detail")
        if selected:
            label = {"Sold_to_Party": "Active dealers", "Material_Name": "Materials distributed", "Region": "Regions covered", "Sales_District": "Sales districts"}[selected]
            st.markdown(f"#### {label}")
            list_col = "Sold_to_Party" if selected == "Sold_to_Party" else selected
            entries = sorted(df[list_col].dropna().astype(str).loc[lambda s: s.str.strip().ne("")].unique().tolist(), key=str.casefold)
            items = "".join(f"<li>{html.escape(e).replace('$', '&#36;')}</li>" for e in entries)
            st.markdown(f'<div class="detail-panel"><div class="detail-count">{len(entries):,} listed</div><ul class="detail-list">{items}</ul></div>', unsafe_allow_html=True)
        return
    values = [("Total net sales", money(sales)), ("Invoiced quantity", quantity(df["Invoiced_Quantity"].sum())),
              ("Total tax", money(df["Tax_Amount_LKR"].sum())), ("Active dealers", f"{dealers:,}"),
              ("Materials distributed", f"{unique_count(df, 'Material_Code'):,}")]
    cards = "".join(f'<div class="kpi-card"><div class="kpi-label">{html.escape(label)}</div><div class="kpi-value">{html.escape(value)}</div></div>' for label, value in values)
    st.markdown(f'<div class="kpi-grid">{cards}</div>', unsafe_allow_html=True)


def aggregate(df, by: str, metric="Net_Sales_LKR", limit=None):
    if df.empty:
        return pd.DataFrame(columns=[by, metric])
    out = df.groupby(by, dropna=False, as_index=False)[metric].sum().sort_values(metric, ascending=False)
    return out.head(limit) if limit else out


def bar(df, category, metric="Net_Sales_LKR", title="", horizontal=False, color="#157a45", bar_width=None):
    if df.empty:
        st.info("No records match these filters.")
        return
    view = aggregate(df, category, metric, 15 if horizontal else None)
    category_orders = None
    if category == "Year":
        view = view.sort_values(category, key=lambda s: pd.to_numeric(s, errors="coerce"))
        category_orders = {category: view[category].astype(str).tolist()}
    fig = px.bar(view, x=metric if horizontal else category, y=category if horizontal else metric,
                 orientation="h" if horizontal else "v", color_discrete_sequence=[color], title=title,
                 category_orders=category_orders,
                 labels={metric: "Net sales (LKR)" if metric == "Net_Sales_LKR" else metric.replace("_", " "), category: category.replace("_", " ")})
    fig.update_layout(template="plotly_white", paper_bgcolor="#f3f7f3", plot_bgcolor="#f3f7f3", height=330, margin=dict(l=10, r=15, t=52, b=35), showlegend=False,
                      font=dict(family="DM Sans, sans-serif", color="#173a2a", size=15),
                      title_font=dict(color="#173a2a", size=20),
                      xaxis=dict(gridcolor="#cfddd1", linecolor="#607b67", tickfont=dict(color="#294b34", size=14), title_font=dict(color="#173a2a", size=15), zerolinecolor="#9ab09e"),
                      yaxis=dict(gridcolor="#cfddd1", linecolor="#607b67", tickfont=dict(color="#294b34", size=14), title_font=dict(color="#173a2a", size=15), zerolinecolor="#9ab09e"))
    fig.update_traces(marker_line_width=0, hovertemplate="%{y}<br>LKR %{x:,.2f}<extra></extra>" if horizontal and metric == "Net_Sales_LKR" else None)
    if bar_width is not None:
        fig.update_traces(width=bar_width)
    st.plotly_chart(fig, use_container_width=True)


def horizontal_bar_chart(df, category, metric="Net_Sales_LKR", title=""):
    if df.empty:
        st.info("No records match these filters.")
        return
    view = aggregate(df, category, metric)
    if category == "Year":
        view = view.sort_values(category, key=lambda s: pd.to_numeric(s, errors="coerce"))
    elif category == "Month":
        view["_order"] = view[category].map({name: i for i, name in enumerate(MONTHS)})
        view = view.sort_values("_order")
    ordered = view[category].astype(str).tolist()
    fig = px.bar(view, x=metric, y=category, orientation="h", title=title,
                 category_orders={category: ordered}, labels={metric: "Net sales (LKR)"},
                 color_discrete_sequence=[TEAL])
    fig.update_layout(template="plotly_white", paper_bgcolor="#f3f7f3", plot_bgcolor="#f3f7f3",
                      height=max(330, 42 * len(view) + 100), margin=dict(l=10, r=15, t=52, b=35), showlegend=False,
                      font=dict(family="DM Sans, sans-serif", color="#173a2a", size=15),
                      title_font=dict(color="#173a2a", size=20),
                      xaxis=dict(title="Net sales (LKR)", gridcolor="#cfddd1", linecolor="#607b67", tickfont=dict(color="#294b34", size=14), title_font=dict(color="#173a2a", size=15), zerolinecolor="#9ab09e"),
                      yaxis=dict(title=category.replace("_", " "), categoryorder="array", categoryarray=ordered,
                                 autorange="reversed", gridcolor="#cfddd1", linecolor="#607b67",
                                 tickfont=dict(color="#294b34", size=14), title_font=dict(color="#173a2a", size=15), zerolinecolor="#9ab09e"),
                      bargap=0.3)
    fig.update_traces(marker_line_width=0, hovertemplate="%{y}<br>LKR %{x:,.0f}<extra></extra>")
    st.plotly_chart(fig, use_container_width=True)


def monthly_performance(df, title, compare_years=False):
    """Show month-by-month sales, optionally with a separate line for each year."""
    if df.empty:
        st.info("No monthly records are available for this selection.")
        return
    view = df.copy()
    view["Month"] = view["Month"].astype(str).str.strip()
    view = view[view["Month"].isin(MONTHS)]
    if view.empty:
        st.info("Monthly records need recognized month names to show this trend.")
        return
    view["Year"] = view["Year"].astype(str).str.strip()
    group_cols = ["Month", "Year"]
    view = view.groupby(group_cols, as_index=False)["Net_Sales_LKR"].sum()
    view["_month_order"] = view["Month"].map({name: i for i, name in enumerate(MONTHS)})
    view["_year_order"] = pd.to_numeric(view["Year"], errors="coerce")
    view = view.sort_values(["_year_order", "_month_order"])
    view["Period"] = view["Month"] + " " + view["Year"]
    periods = view["Period"].drop_duplicates().tolist()
    fig = px.bar(view, x="Net_Sales_LKR", y="Period", color="Year" if compare_years else None,
                  orientation="h", barmode="group", category_orders={"Period": periods}, title=title,
                  labels={"Period": "Month and year", "Net_Sales_LKR": "Net sales (LKR)", "Year": "Year"},
                  color_discrete_sequence=px.colors.qualitative.Safe)
    fig.update_layout(template="plotly_white", paper_bgcolor="#f3f7f3", plot_bgcolor="#f3f7f3",
                      height=max(360, 40 * len(periods) + 110), margin=dict(l=10, r=15, t=52, b=35),
                      font=dict(family="DM Sans, sans-serif", color="#173a2a", size=15), title_font=dict(color="#173a2a", size=20),
                      xaxis=dict(title="Net sales (LKR)", tickfont=dict(color="#294b34", size=14), title_font=dict(color="#173a2a", size=15), gridcolor="#cfddd1"),
                      yaxis=dict(title="Month and year", categoryorder="array", categoryarray=periods, autorange="reversed",
                                 tickfont=dict(color="#294b34", size=13), title_font=dict(color="#173a2a", size=15), gridcolor="#cfddd1"),
                      legend=dict(font=dict(color="#294b34", size=14), title_font=dict(color="#173a2a", size=15)), bargap=0.3)
    fig.update_traces(hovertemplate="%{y}<br>LKR %{x:,.0f}<extra></extra>")
    st.plotly_chart(fig, use_container_width=True)


def seasonal_comparison(df):
    if df.empty:
        st.info("No seasonal records are available for this selection.")
        return
    view = df.groupby(["Season", "Season_Year"], as_index=False)["Net_Sales_LKR"].sum()
    season_order = [s for s in ["Maha", "Yala"] if s in view["Season"].astype(str).unique()]
    season_order += [s for s in sorted(view["Season"].dropna().astype(str).unique()) if s not in season_order]
    fig = px.bar(view, x="Season", y="Net_Sales_LKR", color="Season_Year", barmode="group",
                 title="Season comparison across years",
                 category_orders={"Season": season_order},
                 labels={"Season": "Season", "Season_Year": "Season-year", "Net_Sales_LKR": "Net sales (LKR)"},
                 color_discrete_sequence=px.colors.qualitative.Safe)
    fig.update_layout(template="plotly_white", paper_bgcolor="#f3f7f3", plot_bgcolor="#f3f7f3", height=340,
                      margin=dict(l=10, r=15, t=52, b=35), font=dict(family="DM Sans, sans-serif", color="#173a2a", size=15),
                      title_font=dict(color="#173a2a", size=20),
                      xaxis=dict(title="Season", type="category", categoryorder="array", categoryarray=season_order,
                                 tickmode="array", tickvals=season_order, ticktext=season_order,
                                 tickfont=dict(color="#294b34", size=14), title_font=dict(color="#173a2a", size=15), gridcolor="#cfddd1"),
                      yaxis=dict(title="Net sales (LKR)", tickfont=dict(color="#294b34", size=14),
                                 title_font=dict(color="#173a2a", size=15), gridcolor="#cfddd1"),
                      showlegend=True,
                      legend=dict(title="Season-year", font=dict(color="#173a2a", size=14),
                                  title_font=dict(color="#173a2a", size=15), bgcolor="rgba(243,247,243,0.9)"))
    fig.update_traces(hovertemplate="%{x}<br>%{fullData.name}<br>LKR %{y:,.0f}<extra></extra>")
    st.plotly_chart(fig, use_container_width=True)


def top_table(df, category, limit=10):
    if df.empty:
        st.info("No records match these filters.")
        return
    view = df.groupby(category, as_index=False).agg(
        Net_Sales_LKR=("Net_Sales_LKR", "sum"),
        Invoiced_Quantity=("Invoiced_Quantity", "sum"),
        Dealers=("Sold_to_Party_ID", "nunique"),
        Materials=("Material_Code", "nunique"),
    ).sort_values("Net_Sales_LKR", ascending=False).head(limit)
    view["Sales contribution"] = (view["Net_Sales_LKR"] / max(df["Net_Sales_LKR"].sum(), 1) * 100).map(lambda n: f"{n:.1f}%")
    display = view.rename(columns={category: category.replace("_", " "), "Net_Sales_LKR": "Net sales (LKR)"})
    styled = display.style.set_properties(**{"background-color": "#edf4ee", "color": "#173a2a", "border-color": "#d2e1d5"}).set_table_styles([{"selector": "th", "props": [("background-color", "#d8e8db"), ("color", "#173a2a"), ("border-color", "#a8c2ae")] }])
    styled = styled.format({c: "{:,.0f}" for c in ["Net sales (LKR)", "Invoiced_Quantity"]})
    st.dataframe(styled, hide_index=True, use_container_width=True)


def dealer_sales_explorer(rows, season_rows, selected):
    """Interactive views of total sales (net sales + tax) for every dealer."""
    def with_total(frame):
        return frame.assign(Total_Sales_LKR=frame["Net_Sales_LKR"] + frame["Tax_Amount_LKR"])

    def style(fig, height=520):
        fig.update_layout(template="plotly_white", paper_bgcolor="#f3f7f3", plot_bgcolor="#f3f7f3", height=height,
                          margin=dict(l=10, r=15, t=45, b=35), font=dict(family="DM Sans, sans-serif", color="#173a2a", size=15),
                          title_font=dict(color="#173a2a", size=20),
                          xaxis=dict(tickfont=dict(color="#294b34", size=14), title_font=dict(color="#173a2a", size=15)),
                          yaxis=dict(tickfont=dict(color="#294b34", size=14), title_font=dict(color="#173a2a", size=15)),
                          hoverlabel=dict(bgcolor="#ffffff", bordercolor="#d9363e", font_color="#173a2a"))
        st.plotly_chart(fig, use_container_width=True, theme=None)

    rows = with_total(rows)
    st.subheader("How each dealer's total sales are going")
    trend_tab, share_tab, spread_tab = st.tabs(["Trend over time", "Share of sales", "Sales vs quantity"])

    with trend_tab:
        period = st.radio("View by", ["Year", "Season"], horizontal=True, key="trend_period")
        source, column = (rows, "Year") if period == "Year" else (with_total(season_rows), "Season_Year")
        source = source[source[column].astype(str).str.strip().ne("")]
        if source.empty:
            st.info("No records for this view with the current filters.")
        else:
            order = source.groupby("Sold_to_Party")["Total_Sales_LKR"].sum().sort_values(ascending=False)
            defaults = list(dict.fromkeys(([selected] if selected in order.index else []) + order.index[:5].tolist()))
            picked = st.multiselect("Dealers to compare (type to search)", order.index.tolist(), default=defaults)
            if picked:
                table = source.pivot_table(index=column, columns="Sold_to_Party", values="Total_Sales_LKR", aggfunc="sum", fill_value=0).sort_index()
                table = table.reindex(columns=picked, fill_value=0)
                trend = table.reset_index().melt(id_vars=column, var_name="Dealer", value_name="Total sales (LKR)")
                period_order = trend[column].astype(str).drop_duplicates().tolist()
                trend[column] = trend[column].astype(str)
                fig = px.bar(trend, x="Total sales (LKR)", y=column, color="Dealer", orientation="h", barmode="group",
                              category_orders={column: period_order},
                              labels={column: period},
                              color_discrete_sequence=["#d9363e", "#157a45", "#1f6f9f", "#b7791f", "#6b4c9a", "#2b8a8a", "#8a5a3b", "#4d7c0f"])
                fig.update_traces(hovertemplate="%{y}<br>LKR %{x:,.0f}<extra>%{fullData.name}</extra>")
                fig.update_layout(hovermode="closest", bargap=0.28,
                                  xaxis=dict(title="Total sales (LKR)"),
                                  yaxis=dict(title=period, categoryorder="array", categoryarray=period_order, autorange="reversed"),
                                  legend=dict(orientation="h", y=-0.18, title_text=""))
                style(fig)

    totals = rows.fillna({"Region": "", "Sales_District": ""}).replace({"Region": {"": "No region"}, "Sales_District": {"": "No district"}})
    totals = totals.groupby(["Region", "Sales_District", "Sold_to_Party"], as_index=False).agg(
        Total_Sales_LKR=("Total_Sales_LKR", "sum"), Quantity=("Invoiced_Quantity", "sum"), Materials=("Material_Code", "nunique"))
    positive = totals[totals["Total_Sales_LKR"] > 0]

    with share_tab:
        st.caption("Box size shows total sales. Click a region, then a district, to zoom in. Use the top bar to go back.")
        if positive.empty:
            st.info("No positive sales to show.")
        else:
            fig = px.treemap(positive, path=[px.Constant("All dealers"), "Region", "Sales_District", "Sold_to_Party"], values="Total_Sales_LKR",
                             color="Region", color_discrete_sequence=["#157a45", "#0f5c63", "#4d7c0f", "#8a5a3b", "#1f6f9f", "#6b4c9a", "#a3632a", "#2f6b4f"])
            fig.update_traces(texttemplate="%{label}<br>%{percentRoot:.1%}", marker_cornerradius=6,
                              hovertemplate="<b>%{label}</b><br>LKR %{value:,.0f}<br>%{percentRoot:.2%} of all sales<extra></extra>")
            style(fig, 600)

    with spread_tab:
        st.caption("Each bubble is a dealer. Higher means more sales, further right means more units, and a bigger bubble means more materials. The red bubble is your selected dealer.")
        points = positive[positive["Quantity"] > 0]
        points = points.groupby("Sold_to_Party", as_index=False)[["Total_Sales_LKR", "Quantity", "Materials"]].agg({"Total_Sales_LKR": "sum", "Quantity": "sum", "Materials": "max"})
        if points.empty:
            st.info("No dealers with both sales and quantity to show.")
        else:
            points["Dealer"] = points["Sold_to_Party"].eq(selected).map({True: "Selected", False: "Others"})
            fig = px.scatter(points, x="Quantity", y="Total_Sales_LKR", size="Materials", color="Dealer", size_max=28, log_x=True, log_y=True,
                             hover_name="Sold_to_Party", hover_data={"Dealer": False, "Total_Sales_LKR": ":,.0f", "Quantity": ":,.0f", "Materials": True},
                             color_discrete_map={"Selected": "#d9363e", "Others": "#157a45"},
                             labels={"Total_Sales_LKR": "Total sales (LKR, log scale)", "Quantity": "Invoiced quantity (log scale)"})
            fig.update_traces(marker=dict(opacity=.75, line=dict(width=1, color="#ffffff")))
            fig.update_layout(showlegend=False)
            style(fig)


def district_map(df, metric, material_details=False):
    if not MAP_FILE.exists():
        st.warning("The bundled Sri Lankan district boundary file is missing.")
        return
    geo = json.loads(MAP_FILE.read_text(encoding="utf-8-sig"))
    map_metric = {"Net sales (LKR)": "Net_Sales_LKR", "Invoiced quantity": "Invoiced_Quantity", "Number of dealers": "Sold_to_Party_ID", "Materials distributed": "Material_Code", "Tax amount (LKR)": "Tax_Amount_LKR"}[metric]
    # Spellings in the sheet that differ from the boundary file
    aliases = {"amapara": "ampara", "killinochchi": "kilinochchi"}
    keyed = df.assign(district_key=df["Sales_District"].astype(str).str.casefold().str.strip().replace(aliases))
    stats = keyed.groupby("district_key").agg(
        Net_Sales_LKR=("Net_Sales_LKR", "sum"), Invoiced_Quantity=("Invoiced_Quantity", "sum"),
        Tax_Amount_LKR=("Tax_Amount_LKR", "sum"), Sold_to_Party_ID=("Sold_to_Party_ID", "nunique"),
        Material_Code=("Material_Code", "nunique"),
    ).to_dict("index")
    material_payload = {}
    if material_details:
        catalog = json.loads(PRODUCT_CATALOG_FILE.read_text(encoding="utf-8")) if PRODUCT_CATALOG_FILE.exists() else {}
        category_order = ["Biopesticide", "Fungicide", "Insecticide", "Weedicide"]
        material_rows = keyed.copy()
        for column in ["Material_Name", "Material_Code", "Pack_Size", "Sold_to_Party"]:
            material_rows[column] = material_rows[column].fillna("").astype(str).str.strip()
            material_rows.loc[material_rows[column].eq(""), column] = "Unspecified"
        material_rows["Product_Code_Key"] = material_rows["Material_Code"].str.upper().map(lambda code: re.sub(r"[^A-Z0-9]", "", code)[:5])
        material_rows["Catalog_Product"] = material_rows["Product_Code_Key"].map(lambda code: catalog.get(code, {}).get("product_name"))
        material_rows["Product_Category"] = material_rows["Product_Code_Key"].map(lambda code: catalog.get(code, {}).get("category"))
        material_rows["Catalog_Product"] = material_rows["Catalog_Product"].fillna(material_rows["Material_Name"])
        material_rows["Product_Category"] = material_rows["Product_Category"].fillna("Other / uncategorized")
        if material_rows["Product_Category"].eq("Other / uncategorized").any():
            category_order.append("Other / uncategorized")
        category_rows = material_rows.groupby(["district_key", "Product_Category"], as_index=False).agg(
            Count=("Invoiced_Quantity", "sum"),
        )
        pack_rows = material_rows.groupby(["district_key", "Product_Category", "Catalog_Product", "Pack_Size"], as_index=False).agg(
            Count=("Invoiced_Quantity", "sum"),
        )
        named_recipients = material_rows[material_rows["Sold_to_Party"].ne("Unspecified")]
        recipient_rows = named_recipients.groupby(
            ["district_key", "Product_Category", "Catalog_Product", "Sold_to_Party"], as_index=False
        ).agg(Count=("Invoiced_Quantity", "sum"), Sales=("Net_Sales_LKR", "sum"))
        for key in category_rows["district_key"].unique():
            categories = category_rows[category_rows["district_key"].eq(key)].set_index("Product_Category")["Count"].to_dict()
            products = []
            for category in category_order:
                packs = pack_rows[(pack_rows["district_key"].eq(key)) & (pack_rows["Product_Category"].eq(category))]
                recipients = recipient_rows[(recipient_rows["district_key"].eq(key)) & (recipient_rows["Product_Category"].eq(category))]
                products.append({
                    "name": category,
                    "count": float(categories.get(category, 0)),
                    "packs": [{"product": p.Catalog_Product, "size": p.Pack_Size, "count": float(p.Count)} for p in packs.sort_values("Count", ascending=False).itertuples(index=False)],
                    "recipients": [{"product": r.Catalog_Product, "party": r.Sold_to_Party, "count": float(r.Count), "sales": float(r.Sales)} for r in recipients.sort_values("Sales", ascending=False).itertuples(index=False)],
                })
            material_payload[str(key)] = products

    def polygon_rings(geometry):
        if geometry.get("type") == "Polygon":
            return geometry.get("coordinates", [])
        if geometry.get("type") == "MultiPolygon":
            return [ring for polygon in geometry.get("coordinates", []) for ring in polygon]
        return []

    shapes = []
    for feature in geo["features"]:
        name = str(feature.get("properties", {}).get("shapeName", "")).strip()
        rings = [ring for ring in polygon_rings(feature.get("geometry", {})) if ring]
        if rings:
            shapes.append((name, name.casefold().removesuffix(" district"), rings))
    all_points = [point for _, _, rings in shapes for ring in rings for point in ring]
    cos_lat = math.cos(math.radians(sum(p[1] for p in all_points) / len(all_points)))
    min_x, max_x = min(p[0] for p in all_points) * cos_lat, max(p[0] for p in all_points) * cos_lat
    min_y, max_y = min(p[1] for p in all_points), max(p[1] for p in all_points)
    width, height, pad = 520, 670, 20
    scale = min((width - pad * 2) / (max_x - min_x), (height - pad * 2) / (max_y - min_y))
    offset_x, offset_y = (width - (max_x - min_x) * scale) / 2, (height - (max_y - min_y) * scale) / 2

    def xy(point):
        return offset_x + (point[0] * cos_lat - min_x) * scale, height - offset_y - (point[1] - min_y) * scale

    values = {key: float(stats.get(key, {}).get(map_metric, 0)) for _, key, _ in shapes}
    top = max(max(values.values(), default=0), 1)
    ranked = sorted(shapes, key=lambda s: (-values[s[1]], s[0]))
    rank = {s[1]: i + 1 for i, s in enumerate(ranked)}
    stops = ["#1d5a40", "#24784b", "#3a9a55", "#6bbd5c", "#a6dd6c", "#d9f58a"]

    def shade(value):
        if value <= 0:
            return "#173528"
        return stops[min(int(math.sqrt(value / top) * len(stops)), len(stops) - 1)]

    def short(value):
        for size, suffix in ((1e9, "B"), (1e6, "M"), (1e3, "K")):
            if value >= size:
                return f"{value / size:,.1f}{suffix}"
        return f"{value:,.0f}"

    paths, labels, rows = [], [], []
    for name, key, rings in shapes:
        d = " ".join("M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in map(xy, ring)) + " Z" for ring in rings)
        item = stats.get(key, {})
        attrs = " ".join(f'data-{k}="{html.escape(str(v))}"' for k, v in {
            "key": key, "name": name, "value": f"{values[key]:,.0f}",
            "rank": f"Rank {rank[key]} of {len(shapes)}" if values[key] > 0 else "No records",
            "sales": f"LKR {short(float(item.get('Net_Sales_LKR', 0)))}",
            "dealers": f"{int(item.get('Sold_to_Party_ID', 0)):,}",
            "materials": f"{int(item.get('Material_Code', 0)):,}",
        }.items())
        paths.append(f'<path class="district" tabindex="0" aria-label="{html.escape(name)}" d="{d}" fill="{shade(values[key])}" {attrs}/>')
        # Label sits at the middle of the largest ring's bounding box
        main = [xy(p) for p in max(rings, key=len)]
        cx = (min(x for x, _ in main) + max(x for x, _ in main)) / 2
        cy = (min(y for _, y in main) + max(y for _, y in main)) / 2
        labels.append(f'<text x="{cx:.1f}" y="{cy:.1f}">{html.escape(name.removesuffix(" District"))}</text>')
    for name, key, _ in ranked:
        rows.append(f'<li data-key="{html.escape(key)}"><span class="pos">{rank[key]}</span><span>{html.escape(name.removesuffix(" District"))}</span><b>{short(values[key])}</b><i style="width:{values[key] / top * 100:.1f}%;background:{shade(values[key])}"></i></li>')

    page = """<style>
@import url('https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:wght@700&family=DM+Sans:wght@400;500;700&display=swap');
*{box-sizing:border-box}body{margin:0;font-family:'DM Sans',sans-serif;color:#e8f3ea}
.wrap{position:relative;display:flex;gap:18px;height:700px;padding:14px;border:2px solid #d9363e;border-radius:18px;
 background:repeating-radial-gradient(circle at 34% 48%,transparent 0 38px,#8fdc8a12 38px 39px),#08291c;overflow:hidden}
svg{flex:1;min-width:0;height:100%}
.district{stroke:#08291c;stroke-width:1.4;cursor:pointer;outline:none;transition:opacity .15s,filter .15s}
svg.hovering .district{opacity:.45}
svg.hovering .district.on{opacity:1;stroke:#ff4d55;stroke-width:3;filter:drop-shadow(0 6px 8px #000a)}
text{font-size:9px;font-weight:700;fill:#fff;stroke:#06251a;stroke-width:2.6px;paint-order:stroke;text-anchor:middle;dominant-baseline:middle;pointer-events:none}
aside{width:350px;flex:0 0 350px;display:flex;flex-direction:column;min-height:0}
h4{font:700 17px 'Bricolage Grotesque',sans-serif;margin:4px 0 2px}small{color:#9dbba7}
.scale{height:8px;border-radius:8px;margin:12px 0 3px;background:linear-gradient(90deg,#1d5a40,#3a9a55,#a6dd6c,#d9f58a)}
.ends{display:flex;justify-content:space-between;margin-bottom:10px}
ol{list-style:none;margin:0;padding:0 6px 0 0;overflow-y:auto;flex:1}
li{position:relative;display:grid;grid-template-columns:24px 1fr auto;gap:6px;padding:7px 8px 10px;border-radius:8px;font-size:13px;cursor:pointer}
li.on{background:#ffffff17;box-shadow:inset 3px 0 0 #ff4d55}.pos{color:#8aa895}
li i{position:absolute;left:38px;bottom:3px;height:3px;border-radius:3px;max-width:calc(100% - 46px)}
#tip{position:absolute;display:none;width:360px;max-width:calc(100% - 16px);padding:14px 16px;border-radius:14px;background:#f5faf5;color:#143324;border-top:5px solid #d9363e;box-shadow:0 18px 40px #000a;pointer-events:none;z-index:5}
#tip h5{font:700 18px 'Bricolage Grotesque',sans-serif;margin:0}#tip .rank{font-size:12px;color:#587062}
#tip .big{font:700 24px 'Bricolage Grotesque',sans-serif;margin:10px 0 0;overflow-wrap:anywhere}
#tip .what{font-size:12px;color:#587062;margin-bottom:10px}
#tip dl{display:grid;grid-template-columns:1fr auto;gap:5px;margin:0;padding-top:9px;border-top:1px solid #d3e3d7;font-size:12px}
#tip dd{margin:0;font-weight:700}
#tip dd.detail{grid-column:1/-1;white-space:pre-line;max-height:300px;overflow:auto;font-weight:400;line-height:1.5;padding:8px 10px;border-radius:8px;background:#eaf2eb}
.district-panel{height:100%;padding:10px 14px 14px;border:1px solid #ffffff24;border-radius:12px;background:#0b3524;overflow:auto}
.district-panel h4{font-size:20px;margin:2px 0 8px}.district-panel .hint{font-size:13px;color:#a9c4b1;margin-bottom:14px}
.district-detail{padding:12px 0;border-top:1px solid #ffffff20}.district-detail strong{display:block;color:#f0f8f1;font-size:14px;line-height:1.4}
.district-detail span{display:block;color:#b8d0be;font-size:12px;margin-top:4px}.district-empty{color:#b8d0be;font-size:14px;line-height:1.5;padding:12px;background:#ffffff0a;border-radius:8px}
#district-details{white-space:pre-line;color:#eaf5ec;font-size:13px;line-height:1.55}
.district-legend{height:100%;padding:16px;border:1px solid #ffffff24;border-radius:12px;background:#0b3524;color:#b8d0be;line-height:1.55}
.district-legend strong{display:block;color:#f0f8f1;font:700 18px 'Bricolage Grotesque',sans-serif;margin-bottom:8px}
#district-modal{position:absolute;inset:18px;z-index:20;background:#edf4ee;color:#173a2a;border:2px solid #d9363e;border-radius:16px;box-shadow:0 22px 60px #000b;padding:18px;overflow:auto}
#district-modal.hidden{display:none}
.modal-head{display:flex;align-items:center;justify-content:space-between;gap:14px;margin-bottom:14px}
.modal-kicker{margin:0 0 2px;color:#587062;font-size:11px;font-weight:700;letter-spacing:.08em;text-transform:uppercase}
#district-modal h3{margin:0;color:#143324;font:700 25px 'Bricolage Grotesque',sans-serif}
.modal-close{width:38px;height:38px;border:0;border-radius:10px;background:#d9363e;color:#fff;font-size:23px;cursor:pointer}
.modal-grid{display:grid;grid-template-columns:minmax(0,1fr);gap:14px;min-height:0}
.modal-panel{min-width:0;padding:16px;border:1px solid #d3e3d7;border-radius:13px;background:#fff;box-shadow:0 8px 24px -20px #000}
.modal-panel h4{margin:0 0 5px;color:#173a2a;font:700 18px 'Bricolage Grotesque',sans-serif}
.modal-hint{margin:0 0 12px;color:#587062;font-size:12px;line-height:1.45}
.chart-scroll{overflow-x:auto;padding:12px 0 2px}
.bar-chart{display:flex;align-items:flex-end;gap:10px;width:max-content;min-width:100%;height:300px;padding:0 6px}
.bar-column{position:relative;display:flex;flex:0 0 62px;flex-direction:column;align-items:center;justify-content:flex-end;height:100%;outline:none}
.bar-count{height:22px;color:#173a2a;font-size:11px;font-weight:700;white-space:nowrap}
.bar-track{display:flex;align-items:flex-end;width:38px;height:215px;border-bottom:1px solid #a8c2ae;background:linear-gradient(#f7faf7,#eef5ef);border-radius:5px 5px 0 0}
.bar-fill{width:100%;min-height:2px;border-radius:5px 5px 0 0;background:linear-gradient(180deg,#56b46b,#157a45);transition:filter .15s,transform .15s}
.bar-column:hover .bar-fill,.bar-column:focus .bar-fill{filter:brightness(1.12);transform:scaleX(1.08)}
.bar-label{width:62px;margin-top:7px;color:#294b34;font-size:10px;line-height:1.25;text-align:center;overflow-wrap:anywhere}
#pack-tooltip{position:absolute;display:none;z-index:25;width:min(310px,calc(100% - 24px));max-height:250px;overflow:auto;padding:12px;background:#fff;border:1px solid #9ab09e;border-top:4px solid #d9363e;border-radius:10px;box-shadow:0 14px 32px #0003;color:#173a2a}
#pack-tooltip strong{display:block;margin-bottom:8px;font-size:13px}
.mini-table,.recipient-table{width:100%;border-collapse:collapse;color:#173a2a;font-size:12px}
.mini-table th,.mini-table td,.recipient-table th,.recipient-table td{padding:8px 9px;border-bottom:1px solid #e0e9e1;text-align:left;vertical-align:top}
.mini-table th,.recipient-table th{position:sticky;top:0;background:#e8f2e9;color:#294b34;font-weight:700}
.mini-table td:last-child,.mini-table th:last-child,.recipient-table td:nth-last-child(-n+2),.recipient-table th:nth-last-child(-n+2){text-align:right;white-space:nowrap}
.recipient-scroll{max-height:420px;overflow:auto;border:1px solid #e0e9e1;border-radius:9px}
.recipient-table td:first-child{font-weight:600}
.empty-data{padding:18px;border-radius:9px;background:#f3f7f3;color:#587062;font-size:13px}
@media(max-width:620px){aside{display:none}.modal-grid{grid-template-columns:1fr}.bar-chart{height:250px}.bar-track{height:170px}#district-modal{inset:8px;padding:12px}}
@media(prefers-reduced-motion:reduce){*{transition:none!important}}
</style>
<div class="wrap">
<svg viewBox="0 0 520 670" role="img" aria-label="Sri Lanka districts shaded by __METRIC__">__PATHS____LABELS__</svg>
<aside>__ASIDE_CONTENT__</aside>
__MODAL__
<div id="tip"><h5 id="t-name"></h5><div class="rank" id="t-rank"></div><div class="big" id="t-value"></div><div class="what">__METRIC__</div>
<dl><dt>Net sales</dt><dd id="t-sales"></dd><dt>Dealers</dt><dd id="t-dealers"></dd><dt>Materials</dt><dd id="t-materials"></dd>__DETAIL_ROW__</dl></div>
</div>
<script>
const wrap=document.querySelector('.wrap'),svg=wrap.querySelector('svg'),tip=document.getElementById('tip');
const materialMode=__MATERIAL_MODE__,materialData=__MATERIAL_DATA__;
let pinned=__PIN_INITIAL__;
const paths=[...svg.querySelectorAll('.district')],items=[...wrap.querySelectorAll('li')];
function move(x,y){const box=wrap.getBoundingClientRect();let l=x-box.left+18,t=y-box.top+18;
 if(l+tip.offsetWidth>box.width-8)l-=tip.offsetWidth+36;
 if(t+tip.offsetHeight>box.height-8)t-=tip.offsetHeight+36;
 tip.style.left=Math.max(8,l)+'px';tip.style.top=Math.max(8,t)+'px'}
function show(key,x,y){if(materialMode)return;const p=paths.find(e=>e.dataset.key===key);if(!p)return;
 svg.classList.add('hovering');paths.forEach(e=>e.classList.toggle('on',e===p));
 items.forEach(e=>e.classList.toggle('on',e.dataset.key===key));
 svg.insertBefore(p,svg.querySelector('text'));
 for(const f of ['name','rank','value','sales','dealers','materials'])document.getElementById('t-'+f).textContent=p.dataset[f];
 const detail=document.getElementById('t-details');if(detail)detail.textContent=p.dataset.details;
 tip.style.display='block';
 if(x===undefined){const r=p.getBoundingClientRect();x=r.left+r.width/2;y=r.top+r.height/2}move(x,y)}
function hide(){if(pinned)return;svg.classList.remove('hovering');[...paths,...items].forEach(e=>e.classList.remove('on'));tip.style.display='none'}
function escapeText(value){return String(value??'').replace(/[&<>\"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','\"':'&quot;',"'":'&#39;'}[c]))}
function formatCount(value){return new Intl.NumberFormat('en',{maximumFractionDigits:0}).format(Number(value)||0)}
function closeDistrict(){const modal=document.getElementById('district-modal');if(modal)modal.classList.add('hidden')}
function showPacks(product,anchor){const target=document.getElementById('pack-tooltip');if(!target)return;
 const packs=product.packs||[];target.innerHTML='<strong>'+escapeText(product.name)+' · pack sizes</strong>'+
  (packs.length?'<table class="mini-table"><thead><tr><th>Product</th><th>Pack size</th><th>Count</th></tr></thead><tbody>'+packs.map(x=>'<tr><td>'+escapeText(x.product)+'</td><td>'+escapeText(x.size)+'</td><td>'+formatCount(x.count)+'</td></tr>').join('')+'</tbody></table>':'<div class="empty-data">No pack-size records for this category in this district.</div>');
 const box=wrap.getBoundingClientRect(),r=anchor.getBoundingClientRect();let left=r.right-box.left+8,top=r.top-box.top;
 if(left+target.offsetWidth>box.width-8)left=Math.max(8,r.left-box.left-target.offsetWidth-8);
 if(top+target.offsetHeight>box.height-8)top=Math.max(8,box.height-target.offsetHeight-8);
 target.style.left=left+'px';target.style.top=top+'px';target.style.display='block'}
let activePackIndex=null;
function hidePacks(){const target=document.getElementById('pack-tooltip');if(target)target.style.display='none';activePackIndex=null}
function openDistrict(key,name){const modal=document.getElementById('district-modal');if(!modal)return;
 const products=materialData[key]||[];document.getElementById('district-modal-title').textContent=name+' district';
 document.getElementById('recipient-district').textContent='Recipients recorded in '+name+' district only.';
 const chart=document.getElementById('product-bars'),table=document.getElementById('recipient-rows');
 if(!products.length){chart.innerHTML='<div class="empty-data">No material records match this district and the current filters.</div>';table.innerHTML='<tr><td colspan="4">No recipient records available.</td></tr>'}
 else{const max=Math.max(...products.map(x=>Number(x.count)||0),1);
  chart.innerHTML='<div class="bar-chart">'+products.map((p,i)=>'<div class="bar-column" tabindex="0" data-index="'+i+'"><span class="bar-count">'+formatCount(p.count)+'</span><div class="bar-track"><div class="bar-fill" style="height:'+Math.max(2,Math.round((Number(p.count)||0)/max*100))+'%"></div></div><span class="bar-label">'+escapeText(p.name)+'</span></div>').join('')+'</div>';
  table.innerHTML=products.flatMap(p=>(p.recipients||[]).map(r=>'<tr><td>'+escapeText(r.product)+'</td><td>'+escapeText(r.party)+'</td><td>'+formatCount(r.count)+'</td><td>LKR '+formatCount(r.sales)+'</td></tr>')).join('')||'<tr><td colspan="4">No recipient records available.</td></tr>';
  chart.querySelectorAll('.bar-column').forEach(el=>{const product=products[Number(el.dataset.index)];const open=event=>{event.stopPropagation();const index=Number(el.dataset.index);if(activePackIndex===index){hidePacks()}else{activePackIndex=index;showPacks(product,el)}};el.addEventListener('click',open);el.addEventListener('keydown',event=>{if(event.key==='Enter'||event.key===' '){event.preventDefault();open(event)}})})}
 modal.classList.remove('hidden');tip.style.display='none';pinned=true}
const closeButton=document.getElementById('district-modal-close');if(closeButton)closeButton.addEventListener('click',closeDistrict);
const districtModal=document.getElementById('district-modal');if(districtModal)districtModal.addEventListener('click',e=>{if(e.target===districtModal)closeDistrict();else if(!e.target.closest('.bar-column')&&!e.target.closest('#pack-tooltip'))hidePacks()});
document.addEventListener('keydown',e=>{if(e.key==='Escape')closeDistrict()});
paths.forEach(p=>{p.addEventListener('mouseenter',e=>{if(!pinned)show(p.dataset.key,e.clientX,e.clientY)});
 p.addEventListener('mousemove',e=>{if(!pinned)move(e.clientX,e.clientY)});p.addEventListener('mouseleave',hide);
 p.addEventListener('click',e=>{__CLICK_ACTION__});
 p.addEventListener('focus',()=>{if(!pinned)show(p.dataset.key)});p.addEventListener('blur',hide)});
items.forEach(i=>{i.addEventListener('mouseenter',()=>show(i.dataset.key));i.addEventListener('mouseleave',hide)});
</script>"""
    detail_row = ""
    modal_markup = ""
    if material_details:
        aside_content = '<div class="district-legend"><strong>District material map</strong>Click a district to open its product categories, pack-size counts, recipients, and sales.</div>'
        modal_markup = '''<div id="district-modal" class="hidden" role="dialog" aria-modal="true" aria-labelledby="district-modal-title">
<div class="modal-head"><div><p class="modal-kicker">District distribution details</p><h3 id="district-modal-title"></h3></div><button id="district-modal-close" class="modal-close" aria-label="Close district details">×</button></div>
<div class="modal-grid">
<section class="modal-panel"><h4>Main product categories</h4><p class="modal-hint">Categories follow the Product Details catalog. Count is total invoiced quantity. Click a bar to inspect every pack size.</p><div class="chart-scroll" id="product-bars"></div><div id="pack-tooltip"></div></section>
<section class="modal-panel"><h4>Material recipients</h4><p class="modal-hint" id="recipient-district">Recipients are filtered to the selected district.</p><div class="recipient-scroll"><table class="recipient-table"><thead><tr><th>Material</th><th>Sold-to-party</th><th>Count</th><th>Sales</th></tr></thead><tbody id="recipient-rows"></tbody></table></div></section>
</div></div>'''
        click_action = "e.stopPropagation();paths.forEach(x=>x.classList.toggle('on',x===p));svg.classList.add('hovering');svg.insertBefore(p,svg.querySelector('text'));openDistrict(p.dataset.key,p.dataset.name)"
    else:
        aside_content = f'<h4>{html.escape(metric)}</h4><small>Hover a district to see details</small><div class="scale"></div><div class="ends"><small>Lower</small><small>Higher</small></div><ol>{"".join(rows)}</ol>'
        click_action = ""
    material_json = json.dumps(material_payload, ensure_ascii=False, separators=(",", ":"))
    material_json = material_json.replace("<", r"\u003c").replace(">", r"\u003e").replace("&", r"\u0026")
    page = (page.replace("__METRIC__", html.escape(metric)).replace("__PATHS__", "".join(paths))
            .replace("__LABELS__", "".join(labels)).replace("__ROWS__", "".join(rows))
            .replace("__DETAIL_ROW__", detail_row).replace("__CLICK_ACTION__", click_action)
            .replace("__ASIDE_CONTENT__", aside_content).replace("__MODAL__", modal_markup)
            .replace("__MATERIAL_DATA__", material_json).replace("__MATERIAL_MODE__", "true" if material_details else "false")
            .replace("__PIN_INITIAL__", "true" if material_details else "false"))
    components.html(page, height=705, scrolling=False)
    unmatched = sorted(set(keyed.loc[~keyed["district_key"].isin(values), "Sales_District"].astype(str)) - {""})
    if unmatched:
        st.caption("Unmatched sheet district labels (not assigned to a map polygon): " + ", ".join(unmatched))


def apply_filters(df, filters):
    out = df
    for col, values in filters.items():
        if values:
            out = out[out[col].astype(str).isin(values)]
    return out


st.sidebar.caption("DISTRIBUTION INTELLIGENCE - SRI LANKA")
page = st.sidebar.radio("WORKSPACE", ["Executive overview", "Yearly analysis", "Seasonal analysis", "Monthly analysis", "Dealer intelligence", "Material & pack size", "Region intelligence"], label_visibility="collapsed")
st.sidebar.divider()
st.sidebar.markdown("### Global filters")

st_autorefresh(interval=300_000, key="google_sheet_refresh")
try:
    data, record_types = load_source()
except Exception as exc:
    st.error(f"Could not load the Google Sheet: {exc}")
    st.info("Confirm the sheet is shared with Anyone with the link as a Viewer, then reload this page.")
    st.stop()

page_record_type = "seasonal" if page == "Seasonal analysis" else "monthly" if page == "Monthly analysis" else "yearly"
base = data[data["Record_Type"].eq(page_record_type)].copy()
if base.empty and page_record_type == "yearly":
    st.warning("No yearly records are available in the Google Sheet. Yearly views will not fall back to monthly or seasonal records.")
    st.stop()
if page == "Seasonal analysis" and "Season_Year" in base:
    # Seasonal sheets often store the year only in labels such as "Yala 2025".
    missing_year = base["Year"].astype(str).str.strip().isin(["", "nan", "None"])
    season_years = base["Season_Year"].astype(str).str.findall(r"(?:19|20)\d{2}").map(lambda years: years[-1] if years else "")
    base.loc[missing_year, "Year"] = season_years[missing_year]
filter_cols = ["Year", "Season", "Season_Year", "Month", "Region", "Sales_District", "Sold_to_Party_Type", "Distributor_Channel", "Material_Name", "Pack_Size"]
chosen = {}
for col in filter_cols:
    vals = sorted(base[col].dropna().astype(str).loc[lambda x: x.ne("")].unique().tolist())
    if col == "Year":
        vals.sort(key=lambda x: (not x.isdigit(), int(x) if x.isdigit() else x))
    if col == "Month":
        vals.sort(key=lambda x: MONTHS.index(x) if x in MONTHS else 99)
    chosen[col] = st.sidebar.multiselect(col.replace("_", " "), vals, key=f"filter_{page}_{col}")
filtered = apply_filters(base, chosen)
st.sidebar.divider()
if st.sidebar.button("Refresh Google Sheet", use_container_width=True):
    load_source.clear()
    st.rerun()
last_refresh = pd.Timestamp.now().strftime("%d %b %Y  %H:%M:%S")
st.sidebar.caption(f"Auto refresh every 5 minutes. last page load {last_refresh}")

logo_html = ""
if LOGO_FILE.exists():
    logo_data = base64.b64encode(LOGO_FILE.read_bytes()).decode("ascii")
    logo_html = f'<img class="hero-logo" src="data:image/jpeg;base64,{logo_data}" alt="Ceypetco Lanka Agro Solutions logo">'
st.markdown(
    '<div class="hero"><div class="hero-copy"><small>SRI LANKA AGRO CHEMICALS</small>'
    '<h1>Distribution &amp; sales intelligence</h1>'
    '<p>Explore dealer distribution, material demand and commercial performance from the live CPC Agro Google Sheet.</p>'
    f'</div>{logo_html}</div>',
    unsafe_allow_html=True,
)
page_topics = {
    "Executive overview": "All-Time Business Summary",
    "Yearly analysis": "Yearly Analysis",
    "Seasonal analysis": "Seasonal Analysis",
    "Monthly analysis": "Monthly Analysis",
    "Dealer intelligence": "Dealer Intelligence",
    "Material & pack size": "Material & Pack Size",
    "Region intelligence": "Region Intelligence",
}
st.subheader(page_topics.get(page, page))

if page == "Executive overview":
    kpis(filtered)
    bar(filtered, "Year", title="Yearly Net Sales")
    monthly_rows = data[data["Record_Type"].astype(str).str.casefold().eq("monthly")]
    trend_filters = {col: vals for col, vals in chosen.items() if col not in {"Month", "Season_Year"}}
    monthly_performance(apply_filters(monthly_rows, trend_filters), "Monthly sales trend by year", compare_years=True)
    st.subheader("Sri Lanka Distribution Map")
    metric = st.selectbox("Map metric", ["Net sales (LKR)", "Invoiced quantity", "Number of dealers", "Materials distributed", "Tax amount (LKR)"], key="overview_metric")
    district_map(filtered, metric)
    st.subheader("Stockist List")
    stockist_rows = filtered[
        filtered["Sold_to_Party_Type"].fillna("").astype(str).str.contains("stockist", case=False, na=False)
    ]
    if stockist_rows.empty:
        st.info("No stockists match the selected filters.")
    else:
        top_table(stockist_rows, "Sold_to_Party", limit=max(1, stockist_rows["Sold_to_Party"].nunique()))
    st.subheader("Top 10 Sold-to-Parties")
    party_types = sorted(filtered["Sold_to_Party_Type"].dropna().astype(str).unique())
    if party_types:
        for party_type in party_types:
            st.markdown(f"#### {party_type}")
            top_table(filtered[filtered["Sold_to_Party_Type"].astype(str).eq(party_type)], "Sold_to_Party")
    else:
        st.info("No sold-to-party types are available for the selected filters.")
    st.subheader("Top 10 Materials by Net Sales")
    top_table(filtered, "Material_Name")

elif page == "Yearly analysis":
    years = sorted(base["Year"].dropna().unique(), key=lambda x: int(x) if str(x).isdigit() else 0)
    year = st.selectbox("Select year", years)
    view = filtered[filtered["Year"].eq(str(year))]
    kpis(view)
    bar(view, "Region", title="Regional net sales", horizontal=True)
    monthly_rows = data[data["Record_Type"].astype(str).str.casefold().eq("monthly")]
    trend_filters = {col: vals for col, vals in chosen.items() if col not in {"Year", "Month", "Season_Year"}}
    monthly_view = apply_filters(monthly_rows, trend_filters)
    monthly_view = monthly_view[monthly_view["Year"].astype(str).eq(str(year))]
    monthly_performance(monthly_view, f"Monthly sales changes: {year}")
    st.subheader("Sold-to-party type ranking")
    top_table(view, "Sold_to_Party_Type")
    st.subheader("Top sold-to-parties")
    party_types = sorted(view["Sold_to_Party_Type"].dropna().astype(str).unique())
    for party_type in party_types:
        st.markdown(f"#### {party_type}")
        type_rows = view[view["Sold_to_Party_Type"].astype(str).eq(party_type)]
        top_table(type_rows, "Sold_to_Party")
    st.subheader("Material Performance")
    top_table(view, "Material_Name", 20)

elif page == "Seasonal analysis":
    if filtered.empty:
        st.warning("No seasonal records match the selected filters.")
    else:
        kpis(filtered)
        horizontal_bar_chart(filtered, "Season_Year", title="Seasonal net sales trend")
        left, right = st.columns(2)
        with left:
            seasonal_comparison(filtered)
        with right:
            bar(filtered, "Region", title="Regional seasonal sales", horizontal=True)
        st.subheader("Top seasonal sold-to-party types")
        top_table(filtered, "Sold_to_Party_Type")
        st.subheader("Top seasonal Sold-to-Parties")
        party_types = sorted(filtered["Sold_to_Party_Type"].dropna().astype(str).unique())
        for party_type in party_types:
            st.markdown(f"#### {party_type}")
            type_rows = filtered[filtered["Sold_to_Party_Type"].astype(str).eq(party_type)]
            top_table(type_rows, "Sold_to_Party")
        st.subheader("Top seasonal materials")
        top_table(filtered, "Material_Name")


elif page == "Monthly analysis":
    monthly = data[data["Record_Type"].astype(str).str.casefold().eq("monthly")].copy()
    if monthly.empty:
        st.warning("Monthly analysis needs monthly records with Year and Month values in the Google Sheet. No monthly records are currently available.")
    else:
        years = sorted(monthly["Year"].dropna().astype(str).unique(), key=lambda x: (not x.isdigit(), int(x) if x.isdigit() else x))
        months = sorted(monthly["Month"].dropna().astype(str).unique(), key=lambda x: MONTHS.index(x) if x in MONTHS else 99)
        if not years or not months:
            st.warning("Monthly records need both Year and Month values before periods can be selected.")
        else:
            st.markdown("Select two year and month combinations to compare.")
            left_select, right_select = st.columns(2)
            with left_select:
                st.markdown("#### First period")
                year_a = st.selectbox("Year", years, key="monthly_year_a")
                month_a = st.selectbox("Month", months, key="monthly_month_a")
            with right_select:
                st.markdown("#### Second period")
                year_b = st.selectbox("Year", years, index=min(1, len(years) - 1), key="monthly_year_b")
                month_b = st.selectbox("Month", months, index=min(1, len(months) - 1), key="monthly_month_b")

            other_filters = {col: values for col, values in chosen.items() if col not in {"Year", "Month"}}
            monthly = apply_filters(monthly, other_filters)
            period_a = monthly[monthly["Year"].astype(str).eq(str(year_a)) & monthly["Month"].astype(str).eq(str(month_a))]
            period_b = monthly[monthly["Year"].astype(str).eq(str(year_b)) & monthly["Month"].astype(str).eq(str(month_b))]
            labels = [f"{month_a} {year_a}", f"{month_b} {year_b}"]
            periods = [period_a, period_b]
            result_tabs = st.tabs([f"📊 {label}" for label in labels])
            for index, (tab, label, period) in enumerate(zip(result_tabs, labels, periods)):
                with tab:
                    st.markdown(f"### {label} summary")
                    if period.empty:
                        st.info("No monthly records match this period and the selected filters.")
                        continue
                    kpis(period, key_prefix=f"monthly_period_{index}")
                    st.markdown("### Sold-to-party type ranking")
                    top_table(period, "Sold_to_Party_Type")
                    party_types = sorted(period["Sold_to_Party_Type"].dropna().astype(str).unique())
                    with st.expander("Top sold-to-parties by type", expanded=False):
                        if not party_types:
                            st.info("No sold-to-party types are available for this period.")
                        for party_type in party_types:
                            st.markdown(f"#### {party_type}")
                            top_table(period[period["Sold_to_Party_Type"].astype(str).eq(party_type)], "Sold_to_Party")
                    with st.expander("Top materials", expanded=False):
                        top_table(period, "Material_Name")

elif page == "Dealer intelligence":
    parties = filtered[["Sold_to_Party_ID", "Sold_to_Party"]].dropna().drop_duplicates()
    parties = parties[parties["Sold_to_Party"].astype(str).str.strip().ne("")]
    if parties.empty:
        st.info("No dealer rows match the current filters.")
    else:
        select_by = st.radio("Select dealer by", ["Name", "Code"], horizontal=True, key="dealer_select_mode")
        if select_by == "Code":
            codes = sorted(parties["Sold_to_Party_ID"].astype(str).unique())
            dealer_code = st.selectbox("Select dealer code", codes, key="dealer_code_select")
            dealer = parties.loc[parties["Sold_to_Party_ID"].astype(str).eq(dealer_code), "Sold_to_Party"].iloc[0]
        else:
            names = sorted(parties["Sold_to_Party"].astype(str).unique(), key=str.casefold)
            dealer = st.selectbox("Select dealer", names, key="dealer_name_select")
            dealer_code = parties.loc[parties["Sold_to_Party"].astype(str).eq(dealer), "Sold_to_Party_ID"].iloc[0]
        profile_rows = filtered[filtered["Sold_to_Party"].astype(str).eq(str(dealer))]
        profile = profile_rows.iloc[0]
        st.markdown(f"**Dealer code:** {dealer_code} &nbsp;  &nbsp; **Region / district:** {profile['Region']} / {profile['Sales_District']} &nbsp;  &nbsp; **Type:** {profile['Sold_to_Party_Type']} &nbsp;  &nbsp; **Channel:** {profile['Distributor_Channel']}")
        temporal = {"Year", "Season", "Season_Year", "Month"}
        trend_filters = {col: values for col, values in chosen.items() if col not in temporal}
        dealer_rows = data[data["Record_Type"].astype(str).str.casefold().eq("yearly")]
        dealer_rows = apply_filters(dealer_rows, trend_filters)
        dealer_rows = dealer_rows[dealer_rows["Sold_to_Party"].astype(str).eq(str(dealer))]
        net_sales = dealer_rows["Net_Sales_LKR"].sum()
        tax = dealer_rows["Tax_Amount_LKR"].sum()
        total_sales = net_sales + tax
        party_count = dealer_rows["Sold_to_Party_ID"].replace("", pd.NA).dropna().nunique()
        cards = [("Total net sales", money(net_sales)), ("Total tax", money(tax)),
                 ("Total sales", money(total_sales)),
                 ("Average sales per sold-to-party", money(total_sales / party_count if party_count else 0))]
        st.markdown('<div class="kpi-grid" style="grid-template-columns:repeat(4,minmax(0,1fr))">' + "".join(
            f'<div class="kpi-card"><div class="kpi-label">{html.escape(label)}</div><div class="kpi-value">{html.escape(value)}</div></div>' for label, value in cards
        ) + "</div>", unsafe_allow_html=True)

        st.subheader(f"Performance over time: {dealer}")
        yearly_rows = dealer_rows
        if yearly_rows.empty:
            st.info("No yearly records are available for this sold-to-party.")
        else:
            bar(yearly_rows, "Year", title=f"Yearly net sales: {dealer}", color="#157a45", bar_width=0.48)

        seasonal_rows = data[data["Record_Type"].astype(str).str.casefold().eq("seasonal")]
        seasonal_rows = apply_filters(seasonal_rows, trend_filters)
        seasonal_rows = seasonal_rows[seasonal_rows["Sold_to_Party"].astype(str).eq(str(dealer))]
        if seasonal_rows.empty:
            st.info("No seasonal records are available for this sold-to-party.")
        else:
            bar(seasonal_rows, "Season_Year", title=f"Seasonal net sales: {dealer}", color="#d9363e", bar_width=0.48)

        monthly_rows = data[data["Record_Type"].astype(str).str.casefold().eq("monthly")]
        monthly_rows = apply_filters(monthly_rows, trend_filters)
        monthly_rows = monthly_rows[monthly_rows["Sold_to_Party"].astype(str).eq(str(dealer))]
        if monthly_rows.empty:
            st.info("No monthly records are available for this sold-to-party.")
        else:
            st.subheader("Monthly net sales trend")
            month_order = {month: i for i, month in enumerate(MONTHS)}
            monthly_rows = monthly_rows.assign(_month_order=monthly_rows["Month"].map(month_order))
            monthly_view = monthly_rows.groupby(["Year", "Month", "_month_order"], as_index=False)["Net_Sales_LKR"].sum()
            monthly_view["Period"] = monthly_view["Month"].astype(str) + " " + monthly_view["Year"].astype(str)
            monthly_view = monthly_view.sort_values(["Year", "_month_order"])
            monthly_view["Point_Label"] = monthly_view["Net_Sales_LKR"].map(lambda value: f"{value:,.0f}")
            fig = px.bar(monthly_view, x="Net_Sales_LKR", y="Period", color="Year", text="Point_Label", orientation="h", barmode="group",
                          title=f"Monthly net sales trend · {dealer}",
                          labels={"Period": "Month and year", "Net_Sales_LKR": "Net sales (LKR)", "Year": "Year"},
                          category_orders={"Period": monthly_view["Period"].tolist()},
                          color_discrete_sequence=[TEAL, "#d9363e", "#ba8b23", "#6b4c9a"])
            fig.update_layout(template="plotly_white", paper_bgcolor="#f3f7f3", plot_bgcolor="#f3f7f3",
                              height=max(390, 46 * len(monthly_view) + 120), margin=dict(l=10, r=25, t=100, b=50),
                              font=dict(family="DM Sans, sans-serif", color="#173a2a", size=15),
                              title_font=dict(color="#173a2a", size=22),
                              xaxis=dict(title="Net sales (LKR)", tickfont=dict(color="#294b34", size=16), title_font=dict(color="#173a2a", size=17), gridcolor="#d5e2d7"),
                              yaxis=dict(title="Month and year", categoryorder="array", categoryarray=monthly_view["Period"].tolist(),
                                         autorange="reversed", tickfont=dict(color="#294b34", size=16), title_font=dict(color="#173a2a", size=17), gridcolor="#d5e2d7"),
                              legend=dict(title="Year", font=dict(color="#173a2a", size=16), title_font=dict(color="#173a2a", size=17),
                                          orientation="h", x=0.5, xanchor="center", y=1.02, yanchor="bottom"), bargap=0.3)
            fig.update_traces(textposition="outside", textfont=dict(color="#173a2a", size=18), cliponaxis=False,
                              hovertemplate="%{y}<br>Net sales: LKR %{x:,.0f}<extra>%{fullData.name}</extra>")
            st.plotly_chart(fig, use_container_width=True)

        st.subheader("Materials purchased by pack size")
        material_rows = dealer_rows.groupby(["Material_Code", "Material_Name", "Pack_Size"], as_index=False).agg(
            Purchase_Count=("Material_Code", "size"), Invoiced_Quantity=("Invoiced_Quantity", "sum"),
            Net_Sales_LKR=("Net_Sales_LKR", "sum"),
        ).sort_values("Net_Sales_LKR", ascending=False)
        st.dataframe(material_rows, hide_index=True, use_container_width=True)

elif page == "Material & pack size":
    yearly_tab, monthly_tab = st.tabs(["Yearly records", "Monthly records"])
    with yearly_tab:
        kpis(filtered)
        st.subheader("District material distribution")
        st.caption("Click a district to open its product categories, pack-size counts, recipients, and sales.")
        district_map(filtered, "Invoiced quantity", material_details=True)
        horizontal_bar_chart(filtered, "Year", title="Yearly Net Sales Trend")
        bar(filtered, "Material_Name", title="Materials by Net Sales", horizontal=True)
        bar(filtered, "Pack_Size", title="Pack-Size Distribution")
        st.subheader("Material Intelligence")
        top_table(filtered, "Material_Name", 100)

    with monthly_tab:
        monthly_material = data[data["Record_Type"].astype(str).str.strip().str.casefold().eq("monthly")].copy()
        temporal = {"Year", "Season", "Season_Year", "Month"}
        monthly_filters = {col: values for col, values in chosen.items() if col not in temporal}
        monthly_material = apply_filters(monthly_material, monthly_filters)
        if monthly_material.empty:
            st.info("No monthly material records match the current non-date filters.")
        else:
            years = sorted(monthly_material["Year"].dropna().astype(str).unique(),
                           key=lambda value: (not value.isdigit(), int(value) if value.isdigit() else value))
            year_col, month_col = st.columns(2)
            with year_col:
                monthly_year = st.selectbox("Monthly record year", years, key="material_monthly_year")
            year_rows = monthly_material[monthly_material["Year"].astype(str).eq(str(monthly_year))]
            months = sorted(year_rows["Month"].dropna().astype(str).unique(),
                            key=lambda value: MONTHS.index(value) if value in MONTHS else 99)
            if not months:
                st.info(f"No monthly material records are available for {monthly_year}.")
            else:
                with month_col:
                    monthly_month = st.selectbox("Month", months, index=len(months) - 1, key="material_monthly_month")
                monthly_view = year_rows[year_rows["Month"].astype(str).eq(str(monthly_month))]
                st.markdown(f"### {monthly_month} {monthly_year}")
                kpis(monthly_view, key_prefix="material_monthly")
                st.subheader("District material distribution · monthly records")
                st.caption("Click a district to inspect monthly product categories, pack sizes, recipients, and sales.")
                district_map(monthly_view, "Invoiced quantity", material_details=True)
                bar(monthly_view, "Material_Name", title="Monthly materials by net sales", horizontal=True)
                bar(monthly_view, "Pack_Size", title="Monthly pack-size distribution")
                st.subheader("Monthly material and pack-size records")
                monthly_detail = monthly_view.groupby(["Material_Code", "Material_Name", "Pack_Size"], as_index=False).agg(
                    Purchase_Count=("Material_Code", "size"),
                    Invoiced_Quantity=("Invoiced_Quantity", "sum"),
                    Net_Sales_LKR=("Net_Sales_LKR", "sum"),
                ).sort_values("Net_Sales_LKR", ascending=False)
                st.dataframe(monthly_detail, hide_index=True, use_container_width=True)

else:
    yearly_tab, monthly_tab = st.tabs(["Yearly records", "Monthly records"])
    with yearly_tab:
        kpis(filtered)
        horizontal_bar_chart(filtered, "Year", title="Yearly Net Sales Trend")
        metric = st.selectbox("Map metric", ["Net sales (LKR)", "Invoiced quantity", "Number of dealers", "Materials distributed", "Tax amount (LKR)"], key="geo_metric")
        district_map(filtered, metric)
        bar(filtered, "Region", title="Business Region Performance", horizontal=True)
        st.subheader("Sales District Performance")
        top_table(filtered, "Sales_District", 30)

    with monthly_tab:
        monthly_regions = data[data["Record_Type"].astype(str).str.strip().str.casefold().eq("monthly")].copy()
        temporal = {"Year", "Season", "Season_Year", "Month"}
        monthly_filters = {col: values for col, values in chosen.items() if col not in temporal}
        monthly_regions = apply_filters(monthly_regions, monthly_filters)
        if monthly_regions.empty:
            st.info("No monthly regional records match the current non-date filters.")
        else:
            years = sorted(monthly_regions["Year"].dropna().astype(str).unique(),
                           key=lambda value: (not value.isdigit(), int(value) if value.isdigit() else value))
            year_col, month_col = st.columns(2)
            with year_col:
                monthly_year = st.selectbox("Monthly record year", years, key="region_monthly_year")
            year_rows = monthly_regions[monthly_regions["Year"].astype(str).eq(str(monthly_year))]
            months = sorted(year_rows["Month"].dropna().astype(str).unique(),
                            key=lambda value: MONTHS.index(value) if value in MONTHS else 99)
            if not months:
                st.info(f"No monthly regional records are available for {monthly_year}.")
            else:
                with month_col:
                    monthly_month = st.selectbox("Month", months, index=len(months) - 1, key="region_monthly_month")
                monthly_view = year_rows[year_rows["Month"].astype(str).eq(str(monthly_month))]
                st.markdown(f"### {monthly_month} {monthly_year}")
                kpis(monthly_view, key_prefix="region_monthly")
                monthly_metric = st.selectbox(
                    "Monthly map metric",
                    ["Net sales (LKR)", "Invoiced quantity", "Number of dealers", "Materials distributed", "Tax amount (LKR)"],
                    key="geo_monthly_metric",
                )
                district_map(monthly_view, monthly_metric)
                bar(monthly_view, "Region", title="Monthly business region performance", horizontal=True)
                st.subheader("Monthly sales district performance")
                top_table(monthly_view, "Sales_District", 30)
