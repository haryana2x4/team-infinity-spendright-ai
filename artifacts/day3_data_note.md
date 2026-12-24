# SpendRight AI — Day 3 Data Lock Note (Budget Gaming Headset)
- **Primary Brief:** Budget gaming headset (Goal: Launch awareness; Audience/topics: Students, gaming, technology reviews; Avoid: Violent or adult content; Budget: ₹10,00,000)
- **Single Result Measure:** Public post `likes` (`likeCount`) — used consistently across Influencer Intel, Trend Scout, Campaign Auditor, and Spending Plan.
- **Data Source & Licence:** Bluesky AT Protocol Public AppView API (https://public.api.bsky.app). Collected strictly via official unauthenticated AT Protocol XRPC read endpoints (`searchActors`, `getProfiles`, `getAuthorFeed`); zero forbidden scraping, public creator accounts only. Raw post text and snapshots stay local in `private/` (gitignored); reproducible public script (`scripts/collect_bluesky_data.py`), DID/URI manifests (`data/bluesky_dids.csv`, `data/bluesky_post_uris.csv`), and saved predictions are shared in the repository.
- **Cohort & Coverage:** Qualified on pre-final development rows only (`>= 40` original non-reply posts spanning `>= 365` calendar days before Final Test start). Populated bands: `[317, 73, 31, 5, 4]` (`<10k`, `10k-49.9k`, `50k-249.9k`, `250k-999.9k`, `1M+`).
- **Known Gaps & Mitigations:**
  1. *Single-snapshot like counts:* Collected on `2026-12-23` UTC. Mitigated per Appendix rules via a 30-day maturity tail (`T_end = T_collect - 30d`) and a 7-day causal history buffer (`t_post <= t_pred - 7d`). Snapshot counts can still include engagement accrued later.
  2. *Single-snapshot follower counts:* Used strictly for the fixed rate card, mega-creator cap (`<=2`), and Most-Followed baseline — never as an ML feature.
  3. *Format indicator:* `duration_sec` encodes publish-time media format (`30` = visual image/video embed, `300` = text/link post).
  4. *Survivorship bias:* Deleted or suspended posts/accounts are unobserved via public APIs.
- **Locked Split (`RANDOM_SEED = 42`):** 10% unseen creators held out strictly from training, tuning, CQR calibration, and topic fitting. Cannot be modified after Day 3 lock without mentor approval.

```json
{
  "seed": 42,
  "collection": "2026-12-23 00:00:00+00:00",
  "end_exclusive": "2026-11-23 00:00:00+00:00",
  "train_before": "2026-08-03 00:00:00+00:00",
  "tune_start": "2026-08-03 00:00:00+00:00",
  "final_start": "2026-09-28 00:00:00+00:00",
  "plan_dates": [
    "2026-09-28 00:00:00+00:00",
    "2026-10-05 00:00:00+00:00",
    "2026-10-12 00:00:00+00:00",
    "2026-10-19 00:00:00+00:00",
    "2026-10-26 00:00:00+00:00"
  ],
  "bands": [
    317,
    73,
    31,
    5,
    4
  ],
  "creators": 430,
  "posts": 102351,
  "unseen": [
    "did_plc_2hbvego2pw4lh473luaewqxd",
    "did_plc_2vel7okpk4ffnyjyvvhzmvaz",
    "did_plc_2wlotqdjlje47thrtoi37mrp",
    "did_plc_35c6qworuvguvwnpjwfq3b5p",
    "did_plc_3esdpxsvyzvvs4o4ta5dmwe4",
    "did_plc_5o4t2bjmvdesk2wnrsmmqiso",
    "did_plc_5zwrx7rfkygclg2b45ikopqa",
    "did_plc_6ilqn5yr3qbnsmlrkfr26gwl",
    "did_plc_6sgnsd7oo2zmv6hqz2bmchrg",
    "did_plc_7z6ecty3w4vsovvvhlv7nnee",
    "did_plc_aq5pfuknjoub4vv2ne3xnn7a",
    "did_plc_aspxylpyz5ndritqaailgosn",
    "did_plc_crs3eyioknfqwrq5vcm2aeot",
    "did_plc_dewugs54ja6gwtpvxtgpvphz",
    "did_plc_dgdgwduymvvqq4m3ixrdsmvr",
    "did_plc_dhow23r7araohqic3xoykz3r",
    "did_plc_dlxlaezxh3dfdbfbc6jswsyo",
    "did_plc_dvngc7ltgy2q6uelib2kexko",
    "did_plc_ek3zt3l4rwqenfe5is3a3zji",
    "did_plc_fvt3urhooe7em5u5o4bntbgd",
    "did_plc_fxrcoelgg4x2viylsnteyeub",
    "did_plc_i7ian3u3a3zpovjfb3nne5mw",
    "did_plc_kyjo4uenpbed6f7bb4mxuapj",
    "did_plc_l2epnykasepiphjdyx4ya5jb",
    "did_plc_lulpwgmz5p5zpq6sdxfxxybh",
    "did_plc_ob6y4ma7uund5565mqkl26me",
    "did_plc_phqk7zb4oqlehdgjyu34poya",
    "did_plc_q2i2ljuaheqg44ai2e4rds5k",
    "did_plc_qyp4ovoctdres2kbpv3cpcb7",
    "did_plc_qzrvlsmhivvgxg3z776ydpos",
    "did_plc_rkm7n72jqzb3a2lx7tpixgul",
    "did_plc_swfems3xiun54quxa55kt2ma",
    "did_plc_t3ac3adjujwrcckxyyepurjg",
    "did_plc_ukf2nlxhisagixwwb5hovypi",
    "did_plc_vd5qifwi7yqprcpxp4dfwkb5",
    "did_plc_vfik5kmdg7wc5gysqqknwpqv",
    "did_plc_vrik2vplf34qwt44iynqgwfm",
    "did_plc_wggq2vgt3hwixwziialrbpb5",
    "did_plc_wi7bstljuyjgn26su62xdg2j",
    "did_plc_xd7t7njlbm5glmmzz2cd6ecm",
    "did_plc_xg2szoxrojjdxkldbeoaader",
    "did_plc_yqwjmsbwzo7rezbf7kmtb5ju",
    "did_plc_ys5aypbbeqmwn42edy5t3sho"
  ],
  "sha256": "74f0579ee2fb157caea7cf702bccb2d023b5570671dedd63dd2ae3a0041d6dfd"
}
```
