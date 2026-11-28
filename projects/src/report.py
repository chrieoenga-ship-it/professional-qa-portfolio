"""Builds the downloadable outputs: findings CSV, defect log CSV, summary JSON and an HTML report."""
from __future__ import annotations

import html
import json
from datetime import datetime, timezone

import pandas as pd


def summary_json(dataset: str, score: dict, rule_table: pd.DataFrame, sql_comparison: pd.DataFrame | None,
                 load_info: dict) -> str:
    data = {
        "dataset": dataset,
        "generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "load": load_info,
        "quality": score,
        "rules": rule_table.to_dict("records"),
        "sql_vs_python": None if sql_comparison is None else
        sql_comparison[["rule", "python_findings", "sql_findings", "match"]].to_dict("records"),
    }
    return json.dumps(data, indent=2, ensure_ascii=False, default=lambda o: o.item() if hasattr(o, "item") else str(o))


def _table(df: pd.DataFrame, max_rows: int | None = None) -> str:
    d = df if max_rows is None else df.head(max_rows)
    head = "".join(f"<th>{html.escape(str(c))}</th>" for c in d.columns)
    body = "".join("<tr>" + "".join(f"<td>{html.escape(str(v))}</td>" for v in row) + "</tr>"
                   for row in d.itertuples(index=False))
    return f"<table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>"


def html_report(dataset: str, score: dict, rule_table: pd.DataFrame, defect_log: pd.DataFrame,
                sql_comparison: pd.DataFrame | None) -> str:
    when = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    kpis = [("Records", score["records"]), ("Valid records", score["valid_records"]),
            ("Invalid records", score["invalid_records"]), ("Findings", score["total_findings"]),
            ("Quality score", "n/a" if score["score"] is None else f"{score['score']}/100")]
    dims = pd.DataFrame([{"dimension": k, "records failing": v["failed"], "records checked": v["checked"],
                          "dimension score": f"{v['value']:.2%}", "weight": score["weights"][k]}
                         for k, v in score.get("dimensions", {}).items()])
    sev = defect_log["severity"].value_counts().reindex(["Critical", "High", "Medium", "Low"], fill_value=0) \
        if len(defect_log) else pd.Series(dtype=int)
    sql_html = ("<p>Not run.</p>" if sql_comparison is None else
                _table(sql_comparison[["rule", "python_findings", "sql_findings", "match"]]))
    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<title>Data validation report · {html.escape(dataset)}</title>
<style>body{{font-family:Segoe UI,Arial,sans-serif;margin:32px;color:#1d1f23;max-width:1200px}}
h1{{font-size:24px}}h2{{font-size:18px;margin-top:28px;border-bottom:1px solid #ddd;padding-bottom:6px}}
.kpis{{display:flex;gap:12px;flex-wrap:wrap}}.kpi{{border:1px solid #ddd;border-radius:8px;padding:12px 16px;min-width:140px}}
.kpi b{{display:block;font-size:22px}}table{{border-collapse:collapse;width:100%;font-size:12px;margin-top:8px}}
th,td{{border:1px solid #e3e3e3;padding:5px 7px;text-align:left;vertical-align:top}}th{{background:#f4f5f7}}
.note{{color:#555;font-size:13px}}</style></head><body>
<h1>Data validation report</h1>
<p class="note">Dataset: <b>{html.escape(dataset)}</b> · generated {when} · Data Validation Dashboard (portfolio project 04, Chrie Papi)</p>
<div class="kpis">{''.join(f'<div class="kpi"><b>{html.escape(str(v))}</b>{html.escape(k)}</div>' for k, v in kpis)}</div>
<h2>Quality score</h2>
<p class="note">Score = 100 × Σ(weight × dimension score). Each dimension is the share of records with no problem of
that kind. {html.escape(score.get('note', ''))}</p>
{_table(dims) if len(dims) else '<p>No records.</p>'}
<h2>Defects by severity</h2>{_table(sev.rename_axis('severity').reset_index(name='defects')) if len(sev) else '<p>None.</p>'}
<h2>Validation rules</h2>{_table(rule_table)}
<h2>Python vs SQL validation</h2>{sql_html}
<h2>Defect log ({len(defect_log)} defects)</h2>{_table(defect_log) if len(defect_log) else '<p>No defects found.</p>'}
</body></html>"""
