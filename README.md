# SpendRight AI · Kaelix Studio (Team Infinity)

**Event:** Udgam '27 EnCode (E-Cell IIT Guwahati × Live2.ai — *Spend It Right*)  
**Team Infinity:** Tejaswa Daharwal, Aryan Ramdinesh Kurmi, Khushbu Thakre, Pratham Yadav  
**Live Prototype:** https://haryana2x4.github.io/team-infinity-spendright-ai/  
**ML Freeze Commit:** `8b7bf3c9c69838679bb601dd8f7f0383cd100fd5` *(zero ML/pipeline/split code changes after freeze; post-freeze commits cover README, UI `"weighted likes"` label cleanup, Bluesky `--hydrate` helper, and committed saved evaluation evidence)*

> **Past posts suggest what may work; they do not prove what will.**

---

## 1. Quick Start (Run Tests & Studio Locally)

Python 3.12 and Node.js 20+ are recommended.

```bash
python -m pip install -r requirements.txt
python run_all.py --mode test
node benchmark.js
```

- **Offline / Browser Studio:** Open `dist/index.html` directly (or double-click `Start_Studio.cmd` on Windows to launch the FastAPI backend at `http://127.0.0.1:8765`).
- The built-in `C01–C14` fixture pool in standalone `dist/index.html` is a solver exercise; import a derived `studio.json` snapshot or open the live GitHub Pages prototype to explore the frozen 430-creator Bluesky snapshot.

---

## 2. Dataset & Rules Compliance (Bluesky AT Protocol · Single Metric: `likes`)

Per the official *Spend It Right* problem statement (Page 6 & Page 12):
- Teams may use **any publicly available data** following the platform's rules (minimum **300 creators**, **40+ posts each**, **12+ months**, **3+ follower bands**).
- Teams choose **one result measure** (such as views **or likes**) and use it throughout.

We collected public creator data via the official unauthenticated **Bluesky AT Protocol Public AppView API** (`https://public.api.bsky.app`: `searchActors`, `getProfiles`, `getAuthorFeed`, `getPosts`) with zero scraping:
- **Collection Date (UTC):** `2026-12-23` (`T_end = 2026-11-23 UTC`, excluding a 30-day maturity tail)
- **Qualifying Cohort (pre-final only):** **430 public creators**, **102,351 development posts** + **9,335 sealed final-test posts** (`111,686` total)
- **All 5 Rate-Card Follower Bands Populated:** `[317, 73, 31, 5, 4]` (`<10k`, `10k–50k`, `50k–250k`, `250k–1M`, `1M+`)
- **Unseen Creator Holdout (10%, `RANDOM_SEED=42`):** **43 unseen creators** strictly excluded from training, tuning, CQR calibration, and topic fitting
- **Single Result Measure:** Public post **`likes`** (`likeCount`, stored in the pipeline's single numeric result column) used identically across every model, baseline, and backtest
- **Data Privacy & Re-hydration:** Raw post captions and per-post private CSVs remain local in `private/` (gitignored). Public creator DIDs (`data/bluesky_dids.csv`), locked post AT-URIs (`data/bluesky_post_uris.csv`), the collector/re-hydration script (`scripts/collect_bluesky_data.py`), the Day-3 split lock (`config/locked_split.yaml`), the 200-post LLM baseline file (`artifacts/llm_baseline_200.json`), and all saved final evaluation tables and charts (`artifacts/final_results/`) are included in this repository.

---

## 3. Reproducing Our Bluesky Results

Install ML dependencies first:

```bash
python -m pip install -r requirements.txt -r requirements-ml.txt
```

### A. Inspect Committed Saved Evaluation Evidence (Immediate, No Download Needed)
All outputs from our frozen final evaluation are committed under:
- `config/locked_split.yaml` — locked Day-3 split dates, `RANDOM_SEED=42`, 5-band counts, 43 unseen creator IDs, and SHA-256 hash of `private/development.csv`
- `artifacts/day3_data_note.md` — Day-3 Data Note
- `artifacts/llm_baseline_200.json` — exact model name (`Qwen/Qwen2.5-0.5B-Instruct`), prompt, and all 200 redacted prompt/answer records (100 seen + 100 unseen)
- `artifacts/final_results/metrics.json`, `report.md`, `intel.csv`, `llm.csv`, `topics.csv`, `audit.csv`, `dates.csv`, `plans.csv`, `poison.csv`, `totals.csv`, `latency.csv`, and PNG charts

Verify zero ML code changes since the ML freeze commit (`8b7bf3c9`):
```bash
git diff 8b7bf3c9c69838679bb601dd8f7f0383cd100fd5..HEAD -- pipeline.py trend.py stress.py semantic.py src/
```

### B. Exact One-Command Bit-Identical Reproduction (With Original `2026-12-23 UTC` Snapshot)
When `private/development.csv`, `private/sealed.csv`, `private/collection.txt`, `private/source_meta.json`, and `private/final_started.json` from the original `2026-12-23 UTC` snapshot are present locally:

```bash
# macOS / Linux
LLM_PROVIDER=local python run_all.py --mode reproduce

# Windows PowerShell
$env:LLM_PROVIDER="local"; python run_all.py --mode reproduce
```

This runs the full test suite, verifies the locked split & sealed file SHA-256 digests, recomputes all three agents + 5-date spending plans + ablations from scratch using the saved 200-post LLM answers (`artifacts/llm_baseline_200.json`, zero fresh LLM calls), and writes identical outputs to `artifacts/reproduction/`.

### C. Re-Hydrating the Locked Bluesky Cohort from Public IDs (No API Key Needed)
Judges without the original `private/*.csv` snapshot can re-hydrate the exact 430 creator profiles and 111,686 locked post AT-URIs directly from Bluesky's public API:

```bash
python scripts/collect_bluesky_data.py --hydrate --collection-date 2026-12-23
```

Because Bluesky's public AppView returns current live `likeCount` values rather than historical `2026-12-23 UTC` snapshots, freshly hydrated CSVs will differ slightly in SHA-256 from the `2026-12-23 UTC` lock; you can still run `python run_all.py --mode develop --collected 2026-12-23` (or regenerate a fresh local split) to test the full end-to-end training & planning pipeline on live Bluesky posts.

---

## 4. Frozen Final Evaluation Summary (Budget Gaming Headset · Single Metric: `likes`)

| Component | Metric | SpendRight AI | Baselines |
| :--- | :--- | :---: | :---: |
| **Influencer Intel (Seen, N=8,542)** | Log-ratio MAE (95% CI vs. Usual) | **0.5140** | Usual `0.5478` (`+0.0252` to `+0.0442`) |
| **Influencer Intel (Unseen, N=772)** | Log-ratio MAE (95% CI vs. Usual) | **0.4615** | Usual `0.5015` (`+0.0174` to `+0.0699`) |
| **Influencer Intel (Unseen 3-Post)** | Diagnostic MAE / 80% CQR Cov. | `0.5469` / `77.3%` | Usual `0.5542` (CI `−0.0128` to `+0.0268`) |
| **200-Post Prompted LLM Baseline** | Seen / Unseen MAE (`Qwen2.5-0.5B`) | **0.5136 / 0.3866** | LLM `1.0070` / `0.8821` (both CIs `> 0`) |
| **80% Split CQR Intervals** | Seen / Combined Coverage & Width | **81.4% / 81.9%**, width **1.685** | Train baseline width `1.769` |
| **Trend Scout (5 Frozen Dates)** | Top-10 Hits in Top-20% (62 topics) | **5.00 / 10** | Momentum `1.40`, Random `2.00` |
| **Campaign Auditor (20 Draws)** | Mean Altered Caught / 10 | **6.10 / 10** (`1.15` Burst, `1.65` Gap, `3.30` Swap) | 2-Post Jump `2.65 / 10` |
| **Spending Plan (5-Date Original)** | Realized `likes` (₹50L total) | **104,287** | Most-Followed `36,255` (`2.88×`), Planner `102,435` |
| **Spending Plan (20%-Poisoned)** | Realized `likes` (altered = 0) | **76,843** | Most-Followed `23,074`, Planner `70,320`, `−Auditor` `72,299` |

---

## 5. Architecture, Assistant Options & Limitations

- **Influencer Intel:** LightGBM (L1) + CatBoost (MAE) + Ridge blend + Split CQR (10/90), with strict 7-day causal history maturity, 7-day temporal purge gaps, `all-MiniLM-L6-v2` (INT8 CPU) SVD(24) + hit/flop cosine similarity, and zero `subscriber_count` or creator-ID features. Separate Mode 1 (post-level) and Mode 2 (history-only planning) models prevent caption leakage on plan dates.
- **Trend Scout:** 85 frozen topics (50 curated + 35 training-only `MiniBatchKMeans` clusters; 62 active with ≥10 posts in the prior 8 weeks) forecasted via Ridge + shallow LightGBM on exact `(t−28d, t] + 5` counts.
- **Campaign Auditor:** Unsupervised anomaly detector combining O(N) 14-day boxcar burst t-stat, continuous span gap ratio, and self-calibrated `all-MiniLM-L6-v2` last-5 semantic drift (uses only `likes`, timestamps, and captions).
- **Risk-Aware Exact Planner:** Dynamic programming knapsack (`₹1,000` step) enforcing all 5 hard constraints (`<= ₹10L`, `>= 4` creators, `<= 2` mega creators `>= 1M`, `<= 3` posts/creator, `<= 35%` individual cap), with 28-day cadence fill `E[min(k, N)]`, counterfactual flip thresholds, Conflict Arbitration Ledger, and 2,000-draw Monte Carlo scenario intervals.
- **Manager Assistant (`Start_Studio.cmd` / `Start_Local_AI.cmd` / `Start_Kaelix.cmd`):** Local deterministic intent router + exact solver ($0/turn, ~29.5 ms median solver), with optional local `Qwen/Qwen2.5-0.5B-Instruct`, Ollama, Gemini 2.5 Flash, or GPT-4o-mini adapters guarded by `src/llm/provenance_guard.py` (1% numeric grounding check).
- **Honest Limitations:** Public `likes` do not measure unique audience reach or sales; single-snapshot counts may include engagement accrued after the window; weekly 28-day backtest windows overlap and are descriptive rather than causal; 3-post cold-start CI spans zero (`−0.0128` to `+0.0268`); unseen CQR coverage (`87.6%`) is slightly conservative; and hosted surprise-brief matching uses lexical TF-IDF plus keyword safety heuristics that require human review.

---

## 6. Credits & Disclosures

Built with Python 3.12, LightGBM, CatBoost, scikit-learn, SciPy, NumPy, pandas, PyTorch, `sentence-transformers/all-MiniLM-L6-v2`, `Qwen/Qwen2.5-0.5B-Instruct`, FastAPI, Uvicorn, Node.js, Three.js, matplotlib, ReportLab, Playwright, FFmpeg, and DM Sans (`assets/OFL.txt`). Developed and audited with AI coding tools (OpenAI ChatGPT/Codex and Google Antigravity) alongside automated leakage, solver, and reproduction test suites.

*Legacy YouTube scripts (`scripts/discover_channels.py`, `scripts/hydrate_youtube_data.py`) remain in the repository from the starter template only and were NOT used for our Bluesky dataset or evaluation.*

**Past posts suggest what may work; they do not prove what will.**
