# Frozen evaluation

Past posts suggest what may work; they do not prove what will.

An em dash indicates missing evidence. Error differences use baseline minus model MAE with 95% creator-cluster bootstrap intervals.

## 1. Influencer Intel

|Slice|Posts|MAE|Usual MAE|95% CI|80% CQR coverage|Width|Training width|
|---|---|---|---|---|---|---|---|
|Seen (12 pts)|8542|0.5139883|0.5478023|0.02522007 to 0.04415684|0.813978|1.684937|1.769287|
|Unseen full (6 pts)|772|0.4614821|0.5015319|0.01744979 to 0.06987013|0.8756477|1.686052|1.769287|
|Unseen 3-post cold-start|772|0.5468938|0.5542053|-0.0128441 to 0.02679256|0.7733161|1.48761|1.769287|

![Log-ratio prediction error • lower is better](intel.png)

## 2. 200-Post Prompted LLM Baseline

|Split|Model|Posts / 100|Intel|LLM|95% CI|
|---|---|---|---|---|---|
|seen|Qwen/Qwen2.5-0.5B-Instruct|100|0.5136448|1.007016|0.3269234 to 0.6700959|
|unseen|Qwen/Qwen2.5-0.5B-Instruct|100|0.3866158|0.8821112|0.3430559 to 0.7098049|

![Paired post MAE](llm.png)

[Private baseline receipts](../llm_baseline_200.json) · Keep restricted captions out of public attachments.

## 3. Trend Scout • five dates

|Date|Active|At least 50|Forecast|Momentum|Random|
|---|---|---|---|---|---|
|2026-09-28|61|Yes|5|1|2|
|2026-10-05|63|Yes|3|1|2|
|2026-10-12|62|Yes|6|1|2|
|2026-10-19|62|Yes|6|2|2|
|2026-10-26|62|Yes|5|2|2|
|Mean|62|Yes|5|1.4|2|

![Top-ten hits • random reference assumes 20%](topics.png)

## 4. Campaign Auditor • 20 draws

Recorded draws • 20

|Type|Auditor|Jump|
|---|---|---|
|Total /10|6.1|2.65|
|Burst /3|1.15|1.65|
|Gap /3|1.65|0.35|
|Topic swap /4|3.3|0.65|

![Mean altered creators caught](audit.png)

## 5. Spending Plan and ablations

Windows overlap. In the 20%-poisoned pool, altered picks earn zero likes.

### Original

|Pool|Date|Method|Likes|Spend INR|INR per 1k|
|---|---|---|---|---|---|
|Original|2026-09-28|Full|14926|1000000|66,997.19|
|Original|2026-09-28|Most-Followed|5829|997000|171,041.3|
|Original|2026-09-28|Planner baseline|13227|1000000|75,602.93|
|Original|2026-09-28|−Trend|13299|1000000|75,193.62|
|Original|2026-09-28|−Intel|13257|1000000|75,431.85|
|Original|2026-09-28|−Auditor|13229|1000000|75,591.5|
|Original|2026-10-05|Full|11861|1000000|84,309.92|
|Original|2026-10-05|Most-Followed|4490|997000|222,049|
|Original|2026-10-05|Planner baseline|12012|999000|83,166.83|
|Original|2026-10-05|−Trend|11861|1000000|84,309.92|
|Original|2026-10-05|−Intel|11867|1000000|84,267.3|
|Original|2026-10-05|−Auditor|11891|1000000|84,097.22|
|Original|2026-10-12|Full|21975|1000000|45,506.26|
|Original|2026-10-12|Most-Followed|5219|996000|190,841.2|
|Original|2026-10-12|Planner baseline|21875|1000000|45,714.29|
|Original|2026-10-12|−Trend|21961|1000000|45,535.27|
|Original|2026-10-12|−Intel|21838|1000000|45,791.74|
|Original|2026-10-12|−Auditor|21947|1000000|45,564.31|
|Original|2026-10-19|Full|33726|1000000|29,650.71|
|Original|2026-10-19|Most-Followed|6548|997000|152,260.2|
|Original|2026-10-19|Planner baseline|33636|1000000|29,730.05|
|Original|2026-10-19|−Trend|33726|1000000|29,650.71|
|Original|2026-10-19|−Intel|33675|1000000|29,695.62|
|Original|2026-10-19|−Auditor|33705|1000000|29,669.19|
|Original|2026-10-26|Full|21799|1000000|45,873.66|
|Original|2026-10-26|Most-Followed|14169|999000|70,506.03|
|Original|2026-10-26|Planner baseline|21685|1000000|46,114.83|
|Original|2026-10-26|−Trend|21799|1000000|45,873.66|
|Original|2026-10-26|−Intel|21592|1000000|46,313.45|
|Original|2026-10-26|−Auditor|21834|1000000|45,800.13|
|Original|5-date total|Full|104287|5000000|47,944.61|
|Original|5-date total|Most-Followed|36255|4986000|137,525.9|
|Original|5-date total|Planner baseline|102435|4999000|48,801.68|
|Original|5-date total|−Trend|102646|5000000|48,711.1|
|Original|5-date total|−Intel|102229|5000000|48,909.8|
|Original|5-date total|−Auditor|102606|5000000|48,730.09|

![Original • five-window realized likes](comparison.png)

### 20%-poisoned

|Pool|Date|Method|Likes|Spend INR|INR per 1k|
|---|---|---|---|---|---|
|20%-poisoned|2026-09-28|Full|14767|999000|67,650.84|
|20%-poisoned|2026-09-28|Most-Followed|5537|997000|180,061.4|
|20%-poisoned|2026-09-28|Planner baseline|12912|1000000|77,447.34|
|20%-poisoned|2026-09-28|−Trend|13170|1000000|75,930.14|
|20%-poisoned|2026-09-28|−Intel|13073|1000000|76,493.54|
|20%-poisoned|2026-09-28|−Auditor|14640|1000000|68,306.01|
|20%-poisoned|2026-10-05|Full|9695|998000|102,939.7|
|20%-poisoned|2026-10-05|Most-Followed|2902|997000|343,556.2|
|20%-poisoned|2026-10-05|Planner baseline|9247|998000|107,926.9|
|20%-poisoned|2026-10-05|−Trend|9713|998000|102,748.9|
|20%-poisoned|2026-10-05|−Intel|9696|998000|102,929|
|20%-poisoned|2026-10-05|−Auditor|9387|999000|106,423.8|
|20%-poisoned|2026-10-12|Full|21251|999000|47,009.55|
|20%-poisoned|2026-10-12|Most-Followed|4633|996000|214,979.5|
|20%-poisoned|2026-10-12|Planner baseline|20731|1000000|48,236.94|
|20%-poisoned|2026-10-12|−Trend|21251|999000|47,009.55|
|20%-poisoned|2026-10-12|−Intel|21257|999000|46,996.28|
|20%-poisoned|2026-10-12|−Auditor|20792|1000000|48,095.42|
|20%-poisoned|2026-10-19|Full|18647|1000000|53,627.93|
|20%-poisoned|2026-10-19|Most-Followed|4165|997000|239,375.8|
|20%-poisoned|2026-10-19|Planner baseline|16025|1000000|62,402.5|
|20%-poisoned|2026-10-19|−Trend|18623|1000000|53,697.04|
|20%-poisoned|2026-10-19|−Intel|18604|1000000|53,751.88|
|20%-poisoned|2026-10-19|−Auditor|15926|1000000|62,790.41|
|20%-poisoned|2026-10-26|Full|12483|1000000|80,108.95|
|20%-poisoned|2026-10-26|Most-Followed|5837|999000|171,149.6|
|20%-poisoned|2026-10-26|Planner baseline|11405|1000000|87,680.84|
|20%-poisoned|2026-10-26|−Trend|12483|1000000|80,108.95|
|20%-poisoned|2026-10-26|−Intel|12441|1000000|80,379.39|
|20%-poisoned|2026-10-26|−Auditor|11554|1000000|86,550.11|
|20%-poisoned|5-date total|Full|76843|4996000|65,015.68|
|20%-poisoned|5-date total|Most-Followed|23074|4986000|216,087.4|
|20%-poisoned|5-date total|Planner baseline|70320|4998000|71,075.09|
|20%-poisoned|5-date total|−Trend|75240|4997000|66,414.14|
|20%-poisoned|5-date total|−Intel|75071|4997000|66,563.65|
|20%-poisoned|5-date total|−Auditor|72299|4999000|69,143.42|

![20%-poisoned • five-window realized likes](poisoned.png)

## 6. Latency & LLM Cost

|Operation|N|Median ms|P95 ms|Mean USD|Mean INR|
|---|---|---|---|---|---|
|Full solver|5|29.476|30.82402|0|0|
|LLM plan turn|5|5,581.58|12,436.6|0|0|

![Run time in milliseconds](latency.png)

Solver timings exclude rendering. AI timings cover server-side plan proposals including retries. Costs use configured token rates. Each proposal is one AI-assisted plan turn.

Subscriber snapshots price slots and rank Most-Followed. View totals may include later views. Proxy safety labels need validation.

Tools include Python, scikit-learn, SciPy, LightGBM, CatBoost, Ridge, all-MiniLM-L6-v2, PyTorch, sentence-transformers, MiniBatchKMeans, pandas, NumPy, matplotlib, ReportLab, Node.js, OpenAI ChatGPT/Codex and Google Antigravity. The baseline model appears above when measured.
