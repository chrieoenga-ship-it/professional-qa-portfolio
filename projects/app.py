"""Data Validation Dashboard · Streamlit app.

Run:  streamlit run app.py
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from src import report
from src.data_loader import DataLoadError, load_rules
from src.pipeline import MANIFEST, analyse
from src.validators import RULES

ROOT = Path(__file__).resolve().parent
SAMPLES = {"Defective sample (1,003 records)": ("defective_customers.csv", MANIFEST),
           "Clean sample (1,000 records)": ("clean_customers.csv", None)}
SEVERITIES = ["Critical", "High", "Medium", "Low"]
BLUE, GOOD, BAD, INK, MUTED, GRID = "#338ced", "#0aac23", "#dc3c3d", "#F5F7FA", "#9AA3AF", "#2A2D33"

st.set_page_config(page_title="Data Validation Dashboard", page_icon="✅", layout="wide")
st.markdown("""
<style>
.block-container{padding-top:2rem;max-width:1300px}
.kpi{background:#141518;border:1px solid #23262B;border-radius:12px;padding:14px 16px;height:100%}
.kpi small{display:block;color:#9AA3AF;font-size:.78rem;text-transform:uppercase;letter-spacing:.05em}
.kpi b{display:block;font-size:1.7rem;margin-top:4px;color:#F5F7FA}
.kpi span{color:#9AA3AF;font-size:.8rem}
.sub{color:#9AA3AF;margin-top:-.6rem}
</style>""", unsafe_allow_html=True)


# ----------------------------------------------------------------------------- data
@st.cache_data(show_spinner="Validating…")
def run(data: bytes, name: str, filename: str | None, use_manifest: bool):
    a = analyse(data, name, load_rules(), filename=filename, manifest_path=MANIFEST if use_manifest else None)
    return {"name": a.name, "data": a.data, "load": a.load_info(), "findings": a.findings, "rules": a.rules_table,
            "score": a.score, "log": a.defect_log, "sql": a.sql_comparison}


def sample(label: str):
    file, manifest = SAMPLES[label]
    return run((ROOT / "data" / file).read_bytes(), label, None, manifest is not None)


def kpi(col, label, value, note=""):
    col.markdown(f'<div class="kpi"><small>{label}</small><b>{value}</b><span>{note}</span></div>', unsafe_allow_html=True)


def style(fig, height=340):
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=40, b=10), paper_bgcolor="rgba(0,0,0,0)",
                      plot_bgcolor="rgba(0,0,0,0)", font=dict(color=INK), title_font=dict(size=15),
                      showlegend=fig.layout.showlegend if fig.layout.showlegend is not None else False)
    fig.update_xaxes(gridcolor=GRID, zeroline=False)
    fig.update_yaxes(gridcolor=GRID, zeroline=False)
    return fig


def hbar(series: pd.Series, title: str, xlabel: str):
    s = series.sort_values()
    fig = go.Figure(go.Bar(x=s.values, y=s.index, orientation="h", marker_color=BLUE, text=s.values,
                           textposition="outside", hovertemplate="%{y}: %{x}<extra></extra>",
                           marker_line=dict(color="#0A0A0B", width=2), cliponaxis=False))
    fig.update_layout(title=title, xaxis_title=xlabel, xaxis=dict(range=[0, max(1, s.max()) * 1.18]))
    return style(fig, height=max(260, 34 * len(s) + 80))


# ----------------------------------------------------------------------------- sidebar
st.sidebar.title("Data Validation Dashboard")
st.sidebar.caption("Portfolio project 04 · Chrie Papi")
options = list(SAMPLES) + (["Uploaded: " + st.session_state["upload_name"]] if "upload" in st.session_state else [])
choice = st.sidebar.selectbox("Dataset", options, index=options.index(st.session_state.get("choice", options[0]))
                              if st.session_state.get("choice") in options else 0)
st.session_state["choice"] = choice
page = st.sidebar.radio("Page", ["Overview", "Data quality", "Defect analysis", "Data explorer", "Validate a file",
                                 "Reports"], key="page")
st.sidebar.divider()
st.sidebar.caption("All sample data is synthetic. Emails use the reserved example.com/.org/.net domains.")

R = st.session_state["upload"] if choice.startswith("Uploaded: ") else sample(choice)
S, F, LOG = R["score"], R["findings"], R["log"]


# ----------------------------------------------------------------------------- pages
def overview():
    st.title("Overview")
    st.markdown(f'<p class="sub">{R["name"]}</p>', unsafe_allow_html=True)
    c = st.columns(5)
    kpi(c[0], "Total records", f"{S['records']:,}")
    kpi(c[1], "Valid records", f"{S['valid_records']:,}",
        f"{S['valid_record_rate']:.1%} of records" if S["records"] else "")
    kpi(c[2], "Invalid records", f"{S['invalid_records']:,}", "at least one finding")
    kpi(c[3], "Total defects", f"{S['total_findings']:,}", f"{F['rule'].nunique()} rules failed" if len(F) else "no rule failed")
    kpi(c[4], "Data quality score", "n/a" if S["score"] is None else f"{S['score']}", "out of 100 · see below")
    if not S["records"]:
        st.info("This dataset has no records, so there is nothing to score.")
        return
    st.write("")
    left, right = st.columns(2)
    sev = LOG["severity"].value_counts() if len(LOG) else pd.Series(dtype=int)
    worst = (F.assign(o=F["severity"].map({s: i for i, s in enumerate(SEVERITIES)}))
             .groupby("row_number")["o"].min().map(dict(enumerate(SEVERITIES))).value_counts()) if len(F) else pd.Series(dtype=int)
    dist = pd.Series({"Valid (no findings)": S["valid_records"],
                      **{f"Worst finding: {s}": int(worst.get(s, 0)) for s in SEVERITIES}})
    fig = go.Figure(go.Bar(x=dist.values, y=dist.index, orientation="h", text=dist.values, textposition="outside",
                           marker_color=[GOOD if k.startswith("Valid") else BAD for k in dist.index],
                           marker_line=dict(color="#0A0A0B", width=2), cliponaxis=False,
                           hovertemplate="%{y}: %{x} records<extra></extra>"))
    fig.update_layout(title="Data quality distribution (records)", xaxis_title="Records",
                      yaxis=dict(autorange="reversed"), xaxis=dict(range=[0, dist.max() * 1.18]))
    left.plotly_chart(style(fig), width="stretch")
    rt = R["rules"].copy()
    rt["label"] = rt["rule"].str.replace(r"^(R\d+)_", r"\1 ", regex=True).str.replace("_", " ")
    fig = go.Figure(go.Bar(x=rt["failures"], y=rt["label"], orientation="h", text=rt["status"] + " · " + rt["failures"].astype(str),
                           textposition="outside", marker_color=[BAD if s == "FAIL" else GOOD for s in rt["status"]],
                           hovertemplate="%{y}: %{x} findings<extra></extra>"))
    fig.update_layout(title="Validation results by rule", xaxis_title="Findings", yaxis=dict(autorange="reversed"),
                      xaxis=dict(range=[0, max(1, rt["failures"].max()) * 1.35]))
    right.plotly_chart(style(fig, height=520), width="stretch")

    with st.expander("How the data quality score is calculated", expanded=True):
        st.markdown("**Score = 100 × Σ (weight × dimension score)**. Each dimension score is the share of records "
                    "with no problem of that kind. " + S["note"])
        dims = pd.DataFrame([{"Dimension": k.title(), "Rules": {"completeness": "R01", "uniqueness": "R02–R04",
                              "validity": "R05–R11, R13–R15", "consistency": "R12"}[k],
                              "Records failing": v["failed"], "Records checked": v["checked"],
                              "Dimension score": f"{v['value']:.2%}", "Weight": S["weights"][k],
                              "Contribution": f"{100 * S['weights'][k] * v['value']:.2f}"}
                             for k, v in S["dimensions"].items()])
        st.dataframe(dims, hide_index=True, width="stretch")
        st.caption(f"Sum of contributions = {S['score']}. A record with several problems counts once per dimension, "
                   "so missing values, duplicates and invalid values each lower a different part of the score.")


def data_quality():
    st.title("Data quality analysis")
    st.markdown(f'<p class="sub">{R["name"]}</p>', unsafe_allow_html=True)
    groups = {"Missing values": ["Completeness"], "Duplicate records / IDs / emails": ["Uniqueness"],
              "Invalid formats & categories": ["Validity"], "Data type errors": ["Data type"],
              "Range violations": ["Range"], "Business rule & reference violations": ["Business rule", "Referential integrity"],
              "Formatting inconsistencies": ["Consistency"]}
    cols = st.columns(len(groups))
    for c, (label, cats) in zip(cols, groups.items()):
        sub = F[F["category"].isin(cats)]
        kpi(c, label, len(sub), f"{sub['row_number'].nunique()} records")
    st.write("")
    left, right = st.columns(2)
    if len(F):
        by_col = F[F["column"] != "*"].groupby("column")["row_number"].nunique()
        left.plotly_chart(hbar(by_col, "Invalid records by column", "Records with a finding"), width="stretch")
        miss = F[F["category"] == "Completeness"]["column"].value_counts()
        if len(miss):
            right.plotly_chart(hbar(miss, "Missing required values by column", "Empty cells"), width="stretch")
    else:
        left.success("No findings: every rule passed.")
    st.subheader("Rule-by-rule results")
    st.dataframe(R["rules"], hide_index=True, width="stretch",
                 column_config={"status": st.column_config.TextColumn("status", help="PASS = no findings")})
    st.subheader("Python vs SQL validation")
    st.caption("The same rules were run as SQL queries on a SQLite copy of the data. A match means both found exactly the same records.")
    st.dataframe(R["sql"][["rule", "python_findings", "sql_findings", "match"]], hide_index=True, width="stretch")


def defect_analysis():
    st.title("Defect analysis")
    st.markdown(f'<p class="sub">{R["name"]} · {len(LOG)} defects</p>', unsafe_allow_html=True)
    if not len(LOG):
        st.success("No defects found in this dataset.")
        return
    a, b = st.columns(2)
    a.plotly_chart(hbar(LOG["category"].value_counts(), "Defects by category", "Defects"), width="stretch")
    sev = LOG["severity"].value_counts().reindex(SEVERITIES, fill_value=0)
    fig = go.Figure(go.Bar(x=sev.index, y=sev.values, text=sev.values, textposition="outside", marker_color=BLUE,
                           marker_line=dict(color="#0A0A0B", width=2), hovertemplate="%{x}: %{y}<extra></extra>"))
    fig.update_layout(title="Defects by severity", yaxis_title="Defects")
    b.plotly_chart(style(fig), width="stretch")
    st.subheader("Defect log")
    f1, f2, f3 = st.columns(3)
    sv = f1.multiselect("Severity", SEVERITIES, default=[s for s in SEVERITIES if s in set(LOG["severity"])])
    ct = f2.multiselect("Category", sorted(LOG["category"].unique()))
    origin = f3.selectbox("Origin", ["All"] + sorted(LOG["origin"].str.replace(r" \(INJ-\d+\)", "", regex=True).unique()))
    view = LOG[LOG["severity"].isin(sv)]
    if ct:
        view = view[view["category"].isin(ct)]
    if origin != "All":
        view = view[view["origin"].str.startswith(origin)]
    st.dataframe(view, hide_index=True, width="stretch", height=420)
    st.caption(f"{len(view)} of {len(LOG)} defects shown.")


def explorer():
    st.title("Data explorer")
    df = R["data"].copy()
    counts = F.groupby("row_number").size()
    df.insert(0, "defects", df.index.map(counts).fillna(0).astype(int))
    c1, c2, c3 = st.columns([2, 1, 1])
    q = c1.text_input("Search records", placeholder="e.g. CUST-00147, Nairobi, example.org")
    only_bad = c2.checkbox("Only records with defects", value=False)
    rule = c3.selectbox("Rule", ["Any"] + sorted(F["rule"].unique()) if len(F) else ["Any"])
    view = df
    if q:
        mask = view.astype(str).apply(lambda col: col.str.contains(q, case=False, regex=False)).any(axis=1)
        view = view[mask]
    if only_bad:
        view = view[view["defects"] > 0]
    if rule != "Any":
        view = view[view.index.isin(F[F["rule"] == rule]["row_number"])]
    st.caption(f"{len(view):,} of {len(df):,} records")
    st.dataframe(view, width="stretch", height=360)

    st.subheader("Record detail")
    if len(view):
        row = st.selectbox("Record number", list(view.index), format_func=lambda r: f"{r} · {df.at[r, 'customer_id'] or '(no ID)'}")
        d = F[F["row_number"] == row][["rule", "column", "invalid_value", "description", "severity"]]
        if len(d):
            st.dataframe(d, hide_index=True, width="stretch")
        else:
            st.success("This record passed every rule.")

    st.subheader("Compare clean and defective samples")
    clean, bad = sample(list(SAMPLES)[1]), sample(list(SAMPLES)[0])
    st.dataframe(pd.DataFrame({"Measure": ["Records", "Valid records", "Findings", "Quality score"],
                               "Clean sample": [clean["score"]["records"], clean["score"]["valid_records"],
                                                clean["score"]["total_findings"], clean["score"]["score"]],
                               "Defective sample": [bad["score"]["records"], bad["score"]["valid_records"],
                                                    bad["score"]["total_findings"], bad["score"]["score"]]}),
                 hide_index=True, width="stretch")
    changed = sorted(set(bad["findings"]["row_number"]))
    n = st.selectbox("Record with an injected defect", changed, format_func=lambda r: f"record {r}")
    cols = [c for c in clean["data"].columns]
    cdat = clean["data"].loc[n, cols] if n in clean["data"].index else pd.Series({c: "(not in clean sample)" for c in cols})
    comp = pd.DataFrame({"field": cols, "clean": cdat.values, "defective": bad["data"].loc[n, cols].values})
    comp["changed"] = comp["clean"] != comp["defective"]
    st.dataframe(comp, hide_index=True, width="stretch", height=35 * (len(comp) + 1) + 3)


def upload_page():
    st.title("Validate a file")
    st.write("Upload a CSV with the 12 customer columns (any order; header case and spaces don't matter). "
             "Extra columns are kept but not validated.")
    st.caption("Expected columns: " + ", ".join(load_rules()["expected_columns"]))
    up = st.file_uploader("CSV file", type=None, accept_multiple_files=False)
    if up is None:
        return
    try:
        res = run(up.getvalue(), up.name, up.name, False)
    except DataLoadError as exc:
        st.error(f"**{up.name} can't be validated.** {exc}")
        return
    st.session_state["upload"], st.session_state["upload_name"] = res, up.name
    s = res["score"]
    st.success(f"**{up.name}** validated: {s['records']:,} records, {s['valid_records']:,} valid, "
               f"{s['total_findings']:,} findings, score {s['score'] if s['score'] is not None else 'n/a'}.")
    if res["load"]["unexpected_columns"]:
        st.warning("Columns not validated: " + ", ".join(res["load"]["unexpected_columns"]))
    if res["load"]["renamed_columns"]:
        st.info("Headers normalised: " + ", ".join(f"'{a}' → {b}" for a, b in res["load"]["renamed_columns"].items()))
    st.dataframe(res["rules"][["rule", "status", "failures", "severity"]], hide_index=True, width="stretch")
    if st.button("Open this file in the dashboard", type="primary"):
        st.session_state["choice"] = "Uploaded: " + up.name
        st.rerun()


def reports_page():
    st.title("Reports")
    st.markdown(f'<p class="sub">{R["name"]}</p>', unsafe_allow_html=True)
    if choice.startswith("Uploaded: "):
        stem = Path(st.session_state["upload_name"]).stem
    else:
        stem = "defective_sample" if choice.startswith("Defective") else "clean_sample"
    stem = "".join(ch if ch.isalnum() or ch in "-_" else "_" for ch in stem)[:40]
    c = st.columns(4)
    c[0].download_button("Validation results (CSV)", F.to_csv(index=False).encode("utf-8"),
                         f"{stem}_validation_results.csv", "text/csv", width="stretch")
    c[1].download_button("Defect log (CSV)", LOG.to_csv(index=False).encode("utf-8"),
                         f"{stem}_defect_log.csv", "text/csv", width="stretch")
    c[2].download_button("Quality summary (JSON)",
                         report.summary_json(R["name"], S, R["rules"], R["sql"], R["load"]).encode("utf-8"),
                         f"{stem}_quality_summary.json", "application/json", width="stretch")
    c[3].download_button("Full report (HTML)", report.html_report(R["name"], S, R["rules"], LOG, R["sql"]).encode("utf-8"),
                         f"{stem}_validation_report.html", "text/html", width="stretch")
    st.write("")
    st.markdown("| File | Contents |\n|---|---|\n"
                "| Validation results | One row per failed check: rule, record, column, invalid value, description, severity, status |\n"
                "| Defect log | One defect per finding with expected/actual result, recommended correction, status and origin |\n"
                "| Quality summary | Score, dimension scores and weights, rule summary, Python vs SQL comparison |\n"
                "| Full report | Everything above in one HTML page you can open or print |")
    st.subheader("Preview: validation results")
    st.dataframe(F.head(50), hide_index=True, width="stretch")


{"Overview": overview, "Data quality": data_quality, "Defect analysis": defect_analysis, "Data explorer": explorer,
 "Validate a file": upload_page, "Reports": reports_page}[page]()
