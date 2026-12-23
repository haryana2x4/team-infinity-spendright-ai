import argparse,json,hashlib,random,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from pipeline import prepare,D,pd
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def lock(groups,day):
    end=day-30*D;f=end-56*D
    bands=[0]*5
    for g in groups.values():bands[sum(int(g[0].subscriber_count)>=n for n in [10000,50000,250000,1000000])]+=1
    return dict(seed=42,collection=str(day),end_exclusive=str(end),train_before=str(f-56*D),tune_start=str(f-56*D),final_start=str(f),plan_dates=[str(f+7*i*D) for i in range(5)],bands=bands,creators=len(groups),posts=sum(map(len,groups.values())),unseen=sorted(random.Random(42).sample(sorted(groups),round(.1*len(groups)))))
def main(argv=None):
    parser=argparse.ArgumentParser(description='Validate development cohort and generate Day 3 split lock.')
    parser.add_argument('--min-creators',type=int,default=400,help='Official minimum qualifying creators (>=300).')
    parser.add_argument('--min-bands',type=int,default=5,help='Minimum populated subscriber bands (3-5).')
    args=parser.parse_args(argv)
    if args.min_creators<300 or not 3<=args.min_bands<=5:
        parser.error('Require --min-creators >= 300 and 3 <= --min-bands <= 5')
    path=ROOT/'private/development.csv'
    day=pd.Timestamp(path.with_name('collection.txt').read_text().strip(),tz='UTC')
    g=prepare(pd.read_csv(path,dtype={'channel_id':str,'video_id':str}),day-30*D)
    meta=lock(g,day);meta['sha256']=digest(path)
    populated=sum(b>=1 for b in meta['bands'])
    print('Qualified',len(g),'bands',meta['bands'],f'(gate: >={args.min_creators} creators, >={args.min_bands} bands)')
    if len(g)<args.min_creators or populated<args.min_bands:raise SystemExit('Coverage gate failed. No lock generated.')
    target=ROOT/'config/locked_split.yaml';target.parent.mkdir(exist_ok=True)
    with target.open('x') as f:json.dump(meta,f,indent=2)
    report=ROOT/'artifacts/day3_data_note.md';report.parent.mkdir(exist_ok=True)
    src_meta_path=ROOT/'private/source_meta.json'
    src_meta=json.loads(src_meta_path.read_text(encoding='utf8')) if src_meta_path.is_file() else None
    if src_meta and src_meta.get('metric')=='likes':
        note_body=f"""# SpendRight AI — Day 3 Data Lock Note (Budget Gaming Headset)
- **Primary Brief:** Budget gaming headset (Goal: Launch awareness; Audience/topics: Students, gaming, technology reviews; Avoid: Violent or adult content; Budget: ₹10,00,000)
- **Single Result Measure:** Public post `likes` (`likeCount`) — used consistently across Influencer Intel, Trend Scout, Campaign Auditor, and Spending Plan.
- **Data Source & Licence:** {src_meta['source']}. Collected strictly via official unauthenticated AT Protocol XRPC read endpoints (`searchActors`, `getProfiles`, `getAuthorFeed`); zero forbidden scraping, public creator accounts only. Raw post text and snapshots stay local in `private/` (gitignored); reproducible public script (`scripts/collect_bluesky_data.py`), DID/URI manifests (`data/bluesky_dids.csv`, `data/bluesky_post_uris.csv`), and saved predictions are shared in the repository.
- **Cohort & Coverage:** Qualified on pre-final development rows only (`>= 40` original non-reply posts spanning `>= 365` calendar days before Final Test start). Populated bands: `{meta['bands']}` (`<10k`, `10k-49.9k`, `50k-249.9k`, `250k-999.9k`, `1M+`).
- **Known Gaps & Mitigations:**
  1. *Single-snapshot like counts:* Collected on `{meta['collection'][:10]}` UTC. Mitigated per Appendix rules via a 30-day maturity tail (`T_end = T_collect - 30d`) and a 7-day causal history buffer (`t_post <= t_pred - 7d`). Snapshot counts can still include engagement accrued later.
  2. *Single-snapshot follower counts:* Used strictly for the fixed rate card, mega-creator cap (`<=2`), and Most-Followed baseline — never as an ML feature.
  3. *Format indicator:* `duration_sec` encodes publish-time media format (`30` = visual image/video embed, `300` = text/link post).
  4. *Survivorship bias:* Deleted or suspended posts/accounts are unobserved via public APIs.
- **Locked Split (`RANDOM_SEED = 42`):** 10% unseen creators held out strictly from training, tuning, CQR calibration, and topic fitting. Cannot be modified after Day 3 lock without mentor approval.
\n```json\n"""+json.dumps(meta,indent=2)+'\n```\n'
    else:
        note_body="""# Gaming headset • data lock
Metric is views. The cohort is selected on development rows only, requiring 40 posts over 365 days. Bands ascend from under 10k to 1M+. Intervals are UTC and half open. The last 30 days are excluded. The seven-day history buffer cannot recover historical counts from a later snapshot. Deleted uploads are unobserved. A duration threshold is only a Shorts proxy. View counting changed for Shorts on 31 March 2025 and across formats on 24 August 2026. Audit errors around these dates separately.
https://support.google.com/youtube/answer/2991785
https://developers.google.com/youtube/v3/revision_history
Review license and retention before sharing IDs or statistics. Full split below is private.
\n```json\n"""+json.dumps(meta,indent=2)+'\n```\n'
    report.write_text(note_body,encoding='utf8')
if __name__=='__main__':main()
