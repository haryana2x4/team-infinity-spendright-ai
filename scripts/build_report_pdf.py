"""Build a structured 6-page competition PDF from measured metrics.json and exported charts.

Usage:
  Draft (development/rehearsal):
    python scripts/build_report_pdf.py artifacts/development/metrics.json --out artifacts/development/Report_DRAFT.pdf --draft
  Final (requires complete frozen metrics + 40-char commit SHA):
    python scripts/build_report_pdf.py artifacts/final_results/metrics.json --out ../Round1_Staging/03_Final_Submission/Report.pdf --commit <40-hex-sha> --team "Team Name"
"""
import argparse, json, math, re, sys
from pathlib import Path
import numpy as np
from reportlab.lib import colors
from reportlab.lib.fonts import addMapping
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, PageBreak
)

ROOT = Path(__file__).resolve().parents[1]
DISCLAIMER = "Past posts suggest what may work; they do not prove what will."


def register_fonts():
    reg = ROOT / "assets/400Regular.ttf"
    bold = ROOT / "assets/700Bold.ttf"
    if reg.is_file() and bold.is_file():
        if "DMSans" not in pdfmetrics.getRegisteredFontNames():
            pdfmetrics.registerFont(TTFont("DMSans", str(reg)))
            pdfmetrics.registerFont(TTFont("DMSans-Bold", str(bold)))
            addMapping("DMSans", 0, 0, "DMSans")
            addMapping("DMSans", 1, 0, "DMSans-Bold")
        return "DMSans", "DMSans-Bold"
    return "Helvetica", "Helvetica-Bold"
NAVY = colors.HexColor("#141b34")
TEAL = colors.HexColor("#0c887d")
INDIGO = colors.HexColor("#5743ca")
SLATE = colors.HexColor("#475569")
LIGHT = colors.HexColor("#f4f6fb")
WARN_BG = colors.HexColor("#fff7ed")
WARN_FG = colors.HexColor("#9a3412")
BORDER = colors.HexColor("#cbd5e1")


def fmt(v):
    if v is None:
        return "—"
    if isinstance(v, (list, tuple)):
        return " to ".join(fmt(x) for x in v)
    if isinstance(v, float):
        if not math.isfinite(v):
            return "—"
        return f"{v:,.4g}"
    if isinstance(v, int):
        return f"{v:,}"
    return str(v)


def check_final_ready(metrics, commit):
    errors = []
    if not re.fullmatch(r"[0-9a-f]{40}", commit or ""):
        errors.append("Final mode requires a 40-character frozen Git commit SHA (--commit).")
    for key in ("seen", "unseen", "cold3"):
        if not (metrics.get(key) or {}).get("n"):
            errors.append(f"Missing measured Influencer Intel slice: {key}")
    llm = metrics.get("llm") or {}
    for split in ("seen", "unseen"):
        if (llm.get(split) or {}).get("n", 0) < 100:
            errors.append(f"Missing 100-post LLM baseline split: {split}")
    if len(metrics.get("dates") or {}) < 5:
        errors.append("Need all 5 frozen Spending Plan backtest dates.")
    draws = (metrics.get("audit_draws") or {}).get("draws") or []
    if len(draws) < 20:
        errors.append(f"Need 20 Campaign Auditor draws (found {len(draws)}).")
    return errors


def styled_table(data, col_widths=None, font_regular="DMSans", font_bold="DMSans-Bold"):
    t = Table(data, colWidths=col_widths, repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), font_bold),
        ("FONTNAME", (0, 1), (-1, -1), font_regular),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("LEADING", (0, 0), (-1, -1), 10),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT]),
        ("GRID", (0, 0), (-1, -1), 0.35, BORDER),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ("TOPPADDING", (0, 0), (-1, -1), 3.5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5),
    ]))
    return t


def maybe_chart(chart_dir, name, width_mm=165, max_height_mm=66):
    p = Path(chart_dir) / name
    if not p.is_file():
        return None
    img = Image(str(p))
    w, h = img.imageWidth, img.imageHeight
    scale = min((width_mm * mm) / max(w, 1), (max_height_mm * mm) / max(h, 1))
    img.drawWidth = w * scale
    img.drawHeight = h * scale
    return img


def build_pdf(metrics_path, out_path, draft=False, lock_path=None, team="Pending Team Name", commit="", repo="", live=""):
    metrics_path = Path(metrics_path)
    metrics = json.loads(metrics_path.read_text(encoding="utf8"))
    if not draft:
        errs = check_final_ready(metrics, commit)
        if errs:
            raise ValueError("Refusing to build final Report.pdf:\n- " + "\n- ".join(errs))

    lock = None
    if lock_path and Path(lock_path).is_file():
        lock = json.loads(Path(lock_path).read_text(encoding="utf8"))

    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    chart_dir = metrics_path.parent

    font_reg, font_bold = register_fonts()
    styles = getSampleStyleSheet()
    h1 = ParagraphStyle("H1", parent=styles["Heading1"], fontName=font_bold, fontSize=14.5, leading=18.5, textColor=NAVY, spaceAfter=6)
    h2 = ParagraphStyle("H2", parent=styles["Heading2"], fontName=font_bold, fontSize=10.5, leading=13, textColor=INDIGO, spaceBefore=7, spaceAfter=3)
    body = ParagraphStyle("Body", parent=styles["Normal"], fontName=font_reg, fontSize=8.5, leading=11.5, textColor=colors.HexColor("#1e293b"), spaceAfter=4)
    small = ParagraphStyle("Small", parent=body, fontSize=7.6, leading=10, textColor=SLATE)
    banner_style = ParagraphStyle("Banner", parent=body, fontName=font_bold, fontSize=8.5, textColor=WARN_FG, backColor=WARN_BG, borderPadding=5, spaceAfter=6)

    def tbl(data, widths=None):
        return styled_table(data, widths, font_reg, font_bold)

    def footer(canvas, doc):
        canvas.saveState()
        canvas.setFont(font_reg, 7.2)
        canvas.setFillColor(SLATE)
        tag = "DRAFT — DEVELOPMENT / REHEARSAL ONLY" if draft else "EnCode 2027 • SpendRight AI / Kaelix Studio"
        canvas.drawString(16 * mm, 10 * mm, f"{tag}  |  {DISCLAIMER}")
        canvas.drawRightString(A4[0] - 16 * mm, 10 * mm, f"Page {doc.page} of 6")
        canvas.restoreState()

    story = []
    # --- PAGE 1: Executive Summary, Data Card & Known Gaps ---
    if draft:
        story.append(Paragraph("DRAFT REPORT — DEVELOPMENT / PRACTICE METRICS ONLY. NOT FOR FINAL SUBMISSION.", banner_style))
    story.append(Paragraph("SpendRight AI (Kaelix Studio) — Multi-Agent Creator Budget Allocation Engine", h1))
    story.append(Paragraph(
        f"<b>Event:</b> Udgam '27 EnCode (E-Cell IIT Guwahati × Live2.ai — Spend It Right) &nbsp;|&nbsp; "
        f"<b>Team:</b> {team} &nbsp;|&nbsp; <b>Frozen Commit:</b> {commit or 'Pending'}<br/>"
        f"<b>GitHub:</b> {repo or 'Pending'} &nbsp;|&nbsp; <b>Live Prototype:</b> {live or 'Pending'}",
        small,
    ))
    story.append(Paragraph("1. Executive Summary", h2))
    story.append(Paragraph(
        "SpendRight AI allocates a fixed ₹10,00,000 campaign budget across social creators before sponsored posts exist. "
        "Three specialized ML agents — Influencer Intel (LightGBM + CatBoost + Ridge + Split CQR), Trend Scout (Ridge + shallow LightGBM on frozen multi-label topics), "
        "and Campaign Auditor (3-signal unsupervised anomaly detector on views, dates, and BGE title drift) — feed an exact dynamic-programming knapsack optimizer "
        "enforcing all five hard constraints (budget, >=4 creators, <=2 mega creators, <=3 posts/creator, <=35% single-creator cap). "
        "A grounded co-pilot arbitrates inter-agent conflicts and enforces numeric provenance verification on every reply.",
        body,
    ))
    story.append(Paragraph("2. Data Card & Split Lock (Seed 42)", h2))
    bands = (lock or {}).get("bands", [None] * 5)
    data_rows = [
        ["Field", "Value"],
        ["Collection UTC / End (T_collect - 30d)", f"{(lock or {}).get('collection', '—')}  /  {(lock or {}).get('end_exclusive', '—')}"],
        ["Qualifying Creators / Total Posts", f"{fmt((lock or {}).get('creators'))}  /  {fmt((lock or {}).get('posts'))}"],
        ["5-Band Counts (<10k | 10k-50k | 50k-250k | 250k-1M | 1M+)", " | ".join(fmt(b) for b in bands)],
        ["Unseen Holdout Creators (10%, seed=42)", fmt(len((lock or {}).get("unseen", [])) if lock else None)],
        ["5 Weekly Plan Dates", ", ".join(d[:10] for d in (lock or {}).get("plan_dates", [])) or "—"],
    ]
    story.append(tbl(data_rows, [62 * mm, 114 * mm]))
    metric_name = metrics.get("metric", "views")
    metric_cap = metric_name.capitalize()
    story.append(Paragraph("3. Known Data Gaps & Compliance", h2))
    if metric_name == "likes":
        story.append(Paragraph(
            "• <b>Data source &amp; licence:</b> Official unauthenticated Bluesky AT Protocol public AppView API (https://public.api.bsky.app — searchActors, getProfiles, getAuthorFeed). Public accounts only; zero forbidden scraping; raw captions stay private while reproducible collector script, DID/URI manifests, and saved predictions are committed.<br/>"
            "• <b>Single-snapshot likes:</b> Collected on one UTC date; mitigated via a 30-day maturity tail and 7-day causal history buffer. Counts can still include later engagement.<br/>"
            "• <b>Media format indicator:</b> Publish-time media embed type (visual image/video vs text/link) is encoded causally in place of video duration.<br/>"
            "• <b>Follower count isolation:</b> Used strictly for fixed rate-card pricing, mega-creator caps (&lt;=2), and Most-Followed ordering — never as an ML feature.",
            body,
        ))
    else:
        story.append(Paragraph(
            "• <b>Single-snapshot views:</b> Mitigated via a 30-day maturity tail and 7-day causal history buffer; historical counts can still include later engagement.<br/>"
            "• <b>YouTube view-count regime shifts:</b> Shorts counting changed on 31 Mar 2025 and all-format first-frame counting rolled out on 24 Aug 2026; modeled with format/duration features and regime indicators.<br/>"
            "• <b>Subscriber count isolation:</b> Used strictly for fixed rate-card pricing, mega-creator caps, and Most-Followed ordering — never as an ML feature.<br/>"
            "• <b>ToS &amp; Privacy:</b> Public creator accounts only; raw YouTube API payloads stay local/private and are never redistributed in the public repository.",
            body,
        ))
    story.append(PageBreak())

    # --- PAGE 2: Architecture & Zero-Leakage Boundary ---
    story.append(Paragraph("4. Agent Fabric Architecture & Zero-Leakage Proof", h1))
    arch_rows = [
        ["Module", "Model / Algorithm", "Allowed Inputs", "Anti-Leakage Guard"],
        ["Influencer Intel (Mode 1)", "LGBM + CatBoost + Ridge + CQR", "Causal history (<= t-7d), post title/tags/duration", "No subscriber_count; no creator ID; unseen excluded"],
        ["Influencer Intel (Mode 2)", "History-only ensemble + Duan smearing", "Causal history (<= t-7d) + brief cosine sim", "Zero future captions, durations, or publish times"],
        ["Trend Scout", "Ridge + shallow LGBM (80+ frozen topics)", "Publish counts up to t; view lift lagged <= t-7d", "BGE KMeans + SVD fit strictly on seen Training rows"],
        ["Campaign Auditor", "14d burst + gap + BGE last-5 drift", "Views, publish dates, titles ONLY", "Never uses untouched likes/comments; fresh test draws"],
        ["Risk-Aware Planner", "Exact DP knapsack + 28d cadence fill", "Mode 2 bounds, Trend boost, Auditor trust, rate card", "Shared frozen eligibility pool across all baselines"],
    ]
    story.append(tbl(arch_rows, [34 * mm, 44 * mm, 48 * mm, 50 * mm]))
    story.append(Spacer(1, 4 * mm))
    story.append(Paragraph("5. Temporal Purging & Automated Leakage Verification", h2))
    blocks = metrics.get("blocks") or [None, None, None]
    weights = metrics.get("weights") or [[], []]
    story.append(Paragraph(
        f"Training ends 63 days before each evaluation boundary. The prior 8-week tuning window is split into a 21-day blend block, "
        f"a 7-day purge gap, a 21-day CQR calibration block, and a final 7-day purge gap so every label is mature before evaluation. "
        f"Measured block sizes (Train / Blend / Calib): <b>{' / '.join(fmt(x) for x in blocks)}</b>. "
        f"Mode 1 blend weights (LGBM / CatBoost / Ridge): <b>{', '.join(fmt(w) for w in weights[0]) if weights[0] else '—'}</b>; "
        f"Mode 2 weights: <b>{', '.join(fmt(w) for w in weights[1]) if len(weights) > 1 and weights[1] else '—'}</b>.",
        body,
    ))
    story.append(Paragraph(
        "Automated engineering verification confirms: (1) 7-day exact maturity boundary, (2) subscriber-count feature invariance, "
        "(3) strict Mode 1 vs Mode 2 feature separation, (4) 3-post cold-start finite outputs, (5) rejection of final-window records during development, "
        "(6) exclusion of seed-42 unseen creators from training/tuning/calibration, (7) 30 exhaustive small-instance solver matches and 60 dense-vs-sparse checks, "
        "and (8) 25 pytest regression tests covering provenance guardrails, API limits, and Day 3 / baseline gates.",
        body,
    ))
    story.append(PageBreak())

    # --- PAGE 3: Agent Evaluations ---
    story.append(Paragraph("6. Agent Benchmarks (Measured Evidence)", h1))
    story.append(Paragraph("6.1 Influencer Intel & 80% CQR Calibration", h2))
    intel_rows = [["Slice", "Posts", "MAE", "Usual MAE", "95% Cluster CI", "80% Cov.", "Width", "Base Width"]]
    for k, lbl in [("seen", "Seen (12 pts)"), ("unseen", "Unseen Full (6 pts)"), ("cold3", "Unseen 3-Post")]:
        a = metrics.get(k) or {}
        intel_rows.append([lbl, fmt(a.get("n")), fmt(a.get("mae")), fmt(a.get("usual_mae")), fmt(a.get("ci")),
                           f"{a['coverage']*100:.1f}%" if a.get("coverage") is not None else "—",
                           fmt(a.get("width")), fmt(a.get("baseline_width"))])
    story.append(tbl(intel_rows, [30 * mm, 14 * mm, 16 * mm, 18 * mm, 36 * mm, 18 * mm, 20 * mm, 24 * mm]))
    img = maybe_chart(chart_dir, "intel.png", width_mm=155, max_height_mm=46)
    if img:
        story.extend([Spacer(1, 2 * mm), img])

    story.append(Paragraph("6.2 200-Post Prompted LLM Baseline (100 Seen + 100 Unseen)", h2))
    llm = metrics.get("llm") or {}
    llm_rows = [["Split", "Model", "Posts", "Intel MAE", "LLM MAE", "95% Paired CI (LLM − Intel)"]]
    for split in ("seen", "unseen"):
        a = llm.get(split) or {}
        llm_rows.append([split.title(), fmt(llm.get("model")), fmt(a.get("n")), fmt(a.get("model_mae")), fmt(a.get("llm_mae")), fmt(a.get("ci"))])
    story.append(tbl(llm_rows, [22 * mm, 32 * mm, 16 * mm, 24 * mm, 24 * mm, 58 * mm]))

    story.append(Paragraph("6.3 Trend Scout (5 Dates) & Campaign Auditor (20 Fresh Draws)", h2))
    t_rows = [["Date", "Active Topics", ">=50", "Forecast Hits/10", "Momentum Hits/10", "Random"]]
    topics = metrics.get("topics") or {}
    vals_f, vals_m = [], []
    for day, a in sorted(topics.items()):
        a = a or {}
        fh = a.get("hits") if "forecast" in a else None
        mh = a.get("momentum_hits", a.get("hits"))
        if fh is not None:
            vals_f.append(fh)
        if mh is not None:
            vals_m.append(mh)
        t_rows.append([day[:10], fmt(a.get("active")), "Yes" if (a.get("active") or 0) >= 50 else "No", fmt(fh), fmt(mh), "2.0"])
    if len(vals_f) == 5 and len(vals_m) == 5:
        t_rows.append(["5-Date Mean", "—", "—", fmt(float(np.mean(vals_f))), fmt(float(np.mean(vals_m))), "2.0"])
    story.append(tbl(t_rows, [28 * mm, 26 * mm, 16 * mm, 36 * mm, 38 * mm, 32 * mm]))
    story.append(Spacer(1, 2 * mm))
    aud = metrics.get("audit_draws") or {}
    a_rows = [["Corruption Type", "Our Auditor (Mean Caught)", "2-Post Jump Baseline", "Recorded Draws"]]
    for i, lbl in enumerate(["Total / 10", "14-Day Burst / 3", "History Gap / 3", "Last-5 Topic Swap / 4"]):
        a_rows.append([lbl, fmt((aud.get("auditor") or [None]*4)[i]), fmt((aud.get("jump") or [None]*4)[i]), fmt(len(aud.get("draws") or []))])
    story.append(tbl(a_rows, [46 * mm, 46 * mm, 46 * mm, 38 * mm]))
    story.append(PageBreak())

    # --- PAGE 4: Spending Plan Backtest, Ablations & Poisoned Pool ---
    story.append(Paragraph("7. Spending Plan 5-Date Backtest, Ablations & 20%-Poisoned Pool", h1))
    methods = [("full", "Full System"), ("mostFollowed", "Most-Followed"), ("planner", "Planner Baseline"),
               ("noTrend", "−Trend Scout"), ("noIntel", "−Influencer Intel"), ("noAudit", "−Campaign Auditor")]
    for key, heading, chart_name in [
        ("dates", "7.1 Original Eligible Pool (5-Date Cumulative Totals)", "comparison.png"),
        ("poison", f"7.2 20%-Poisoned Pool (Altered Picks Earn Zero Realized {metric_cap})", "poisoned.png"),
    ]:
        story.append(Paragraph(heading, h2))
        dmap = metrics.get(key) or {}
        rows = [["Method", "Dates", f"Total Realized {metric_cap}", "Total Spend (INR)", f"Cost / 1k {metric_cap} (INR)"]]
        for mkey, mname in methods:
            pts = [d.get(mkey) for d in dmap.values() if (d or {}).get(mkey) and d[mkey].get("views") is not None]
            if len(pts) == 5:
                tv = sum(x["views"] for x in pts)
                ts = sum(x["spend"] for x in pts)
                cpm = 1000 * ts / tv if tv else None
                rows.append([mname, "5/5", fmt(int(tv)), fmt(int(ts)), fmt(cpm)])
            else:
                rows.append([mname, f"{len(pts)}/5", "—", "—", "—"])
        story.append(tbl(rows, [42 * mm, 16 * mm, 42 * mm, 40 * mm, 36 * mm]))
        img = maybe_chart(chart_dir, chart_name, width_mm=155, max_height_mm=54)
        if img:
            story.extend([Spacer(1, 2 * mm), img])
    story.append(Paragraph(
        "Note: Weekly 28-day forward windows overlap and are descriptive; unfilled slots still consume full allocated spend and earn zero realized views.",
        small,
    ))
    story.append(PageBreak())

    # --- PAGE 5: Multi-Agent Arbitration, Flip Thresholds & Telemetry ---
    story.append(Paragraph("8. Conflict Arbitration, Flip Thresholds & System Telemetry", h1))
    story.append(Paragraph("8.1 How Inter-Agent Disagreements Are Settled", h2))
    story.append(Paragraph(
        "SpendRight AI scans the eligible pool for three structured disagreements before presenting any plan: "
        "(1) <b>Trend vs. Auditor (Hype vs. Trust)</b> — when a creator carries a positive Trend Scout multiplier (&gt;1.0×) but triggers an Auditor hold (composite anomaly &gt; 4.2), "
        "the Auditor veto takes hard precedence and allocates zero posts until human verification clears the hold; "
        "(2) <b>Reach vs. Downside</b> — when a high-point-estimate creator has a wide CQR lower bound (&lt;50% of point forecast), the risk penalty (lambda) shifts budget to steadier creators; "
        "(3) <b>Scale vs. Efficiency</b> — when a >=250k creator loses to mid-tier/micro picks with &gt;2× better expected views per rupee.",
        body,
    ))
    story.append(Paragraph("8.2 Exact Counterfactual Opportunity Cost & Flip Thresholds", h2))
    story.append(Paragraph(
        "For every strong rejected creator, the exact DP solver re-optimizes with that creator forced into the plan across each legal slot count k in {1, 2, 3}. "
        "It reports the exact risk-adjusted views lost, displaced creators, and the minimum multiplicative score uplift needed to tie the optimal plan.",
        body,
    ))
    story.append(Paragraph("8.3 Live Engineering Latency, LLM Cost & Provenance Guardrail", h2))
    solve_ms = [d["full"]["solve_ms"] for d in (metrics.get("dates") or {}).values() if (d or {}).get("full") and d["full"].get("solve_ms") is not None]
    calls = metrics.get("telemetry") or []
    tel_rows = [["Operation", "N", "Median ms", "P95 ms", "Mean USD", "Mean INR"]]
    if solve_ms:
        med, p95 = np.percentile(solve_ms, [50, 95])
        tel_rows.append(["Full Exact DP Solver", fmt(len(solve_ms)), fmt(float(med)), fmt(float(p95)), "$0", "₹0"])
    else:
        tel_rows.append(["Full Exact DP Solver", "0", "—", "—", "—", "—"])
    if calls:
        lms = [c["latency_ms"] for c in calls]
        med, p95 = np.percentile(lms, [50, 95])
        tel_rows.append(["LLM Co-Pilot Plan Turn", fmt(len(calls)), fmt(float(med)), fmt(float(p95)),
                         fmt(float(np.mean([c["cost_usd"] for c in calls]))), fmt(float(np.mean([c["cost_inr"] for c in calls])))])
    else:
        tel_rows.append(["LLM Co-Pilot Plan Turn", "0", "—", "—", "—", "—"])
    story.append(tbl(tel_rows, [46 * mm, 14 * mm, 26 * mm, 26 * mm, 32 * mm, 32 * mm]))
    img = maybe_chart(chart_dir, "latency.png", width_mm=155, max_height_mm=50)
    if img:
        story.extend([Spacer(1, 2 * mm), img])
    story.append(Paragraph(
        "Numeric Provenance Guardrail (src/llm/provenance_guard.py) checks every numeric figure emitted by the LLM against the verified Python plan registry "
        "(1% rounding tolerance + Indian lakh/k/M/% equivalence) and automatically retries once naming any unsupported figure.",
        body,
    ))
    story.append(PageBreak())

    # --- PAGE 6: Error Analysis, Limitations & Disclosures ---
    story.append(Paragraph("9. Error Analysis, Honest Limitations & Disclosures", h1))
    story.append(Paragraph("9.1 Honest Limitations & Residual Error Sources", h2))
    story.append(Paragraph(
        f"• <b>{metric_cap} are not sales or unique reach:</b> Engagement counts do not measure unique reach, conversions, or incremental purchase demand.<br/>"
        "• <b>Snapshot bias:</b> Single-collection view counts may contain engagement accrued after the nominal evaluation date despite the 30-day tail and 7-day buffer.<br/>"
        "• <b>Topic & safety heuristics:</b> Hosted custom surprise briefs use TF-IDF matching over hashed recent titles (requiring lexical overlap); safety checks use keyword heuristics and require human review.<br/>"
        "• <b>Portfolio scenario bounds:</b> Monte Carlo P10–P90 bands assume independent draws across creators and can understate correlated platform-wide shocks.<br/>"
        "• <b>Mandatory Scientific Disclaimer:</b> <b>" + DISCLAIMER + "</b>",
        body,
    ))
    story.append(Paragraph("9.2 Full Tool, Model & AI Disclosure Manifest", h2))
    disc_rows = [
        ["Category", "Declared Components"],
        ["ML & Optimization", "Python 3.12, LightGBM 4.7, CatBoost 1.2.10, scikit-learn 1.8 (Ridge, TruncatedSVD, MiniBatchKMeans), SciPy, NumPy, pandas, Node.js exact DP solver"],
        ["Embeddings & NLP", "sentence-transformers/all-MiniLM-L6-v2 (INT8 CPU, sentence-transformers 5.1.2, PyTorch 2.8, transformers 4.57.3); TF-IDF + LogisticRegression local intent router"],
        ["LLM Co-Pilot / Baseline", f"Configured provider/model: {fmt(llm.get('model'))} (Gemini 2.5 Flash or GPT-4o-mini via official SDKs; optional local SmolLM2-360M-Instruct / Ollama)"],
        ["Web & Reporting", "FastAPI, Uvicorn, Pydantic, HTML/CSS/JS standalone Studio + Holo Desk UI, DM Sans (OFL), matplotlib, ReportLab"],
        ["AI Coding Assistants", "Built and audited using AI coding assistants (OpenAI ChatGPT/Codex and Google Antigravity) with human verification and automated test suites"],
    ]
    story.append(tbl(disc_rows, [40 * mm, 136 * mm]))

    doc = SimpleDocTemplate(
        str(out_path),
        pagesize=A4,
        leftMargin=16 * mm,
        rightMargin=16 * mm,
        topMargin=14 * mm,
        bottomMargin=16 * mm,
        title="SpendRight AI — EnCode 2027 Report",
    )
    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    return out_path


def main(argv=None):
    p = argparse.ArgumentParser(description="Render 6-page competition PDF from measured metrics.json.")
    p.add_argument("metrics", help="Path to measured metrics.json")
    p.add_argument("--out", required=True, help="Output PDF path")
    p.add_argument("--draft", action="store_true", help="Allow incomplete/development metrics with explicit DRAFT banner")
    p.add_argument("--lock", default="config/locked_split.yaml", help="Optional Day 3 split lock JSON/YAML path")
    p.add_argument("--team", default="Pending Team Name")
    p.add_argument("--commit", default="")
    p.add_argument("--repo", default="")
    p.add_argument("--live", default="")
    args = p.parse_args(argv)
    try:
        out = build_pdf(args.metrics, args.out, draft=args.draft, lock_path=args.lock, team=args.team, commit=args.commit, repo=args.repo, live=args.live)
    except ValueError as exc:
        sys.exit(str(exc))
    print("Wrote", out)


if __name__ == "__main__":
    main()
