"""Collect public creator posts via the official unauthenticated Bluesky AT Protocol AppView API.

Source : https://public.api.bsky.app (official public read-only AT Protocol AppView)
Method : Official XRPC endpoints only (searchActors, getProfiles, getAuthorFeed). No scraping.
Metric : likes (likeCount) — stored in the pipeline's single result column (`views` in CSV schema).
Format : duration_sec encodes publish-time media format (30 = visual image/video embed, 300 = text/link).
Split  : Strictly isolates development (< T_end - 56d) from sealed final test ([T_end - 56d, T_end))
         at collection time, excluding the 30-day maturity tail (>= T_end).
Privacy: Public accounts only. Raw captions/counts stay in private/ (gitignored).
"""
import argparse, csv, datetime as dt, json, random, re, sys, time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
import httpx

ROOT = Path(__file__).resolve().parents[1]
API = "https://public.api.bsky.app/xrpc/"
HEADERS = {"User-Agent": "SpendRightAI-EnCode2027-Research/1.0"}

QUERIES = {
    "gaming": [
        "gaming", "gamer", "pc gaming", "indie game", "esports", "valorant", "minecraft",
        "nintendo", "playstation", "xbox", "steam deck", "retro gaming", "twitch streamer",
        "game dev", "gamedev", "rpg", "fps gaming", "board games", "speedrun", "game review",
        "gaming headset", "console gaming", "zelda", "pokemon", "indiedev", "fighting games",
        "video games", "steam", "pcgamer", "gaming setup",
    ],
    "tech": [
        "tech review", "hardware", "pc build", "linux", "mechanical keyboard", "headphones",
        "audio gear", "smartphone", "laptop", "gadgets", "cybersecurity", "machine learning",
        "software engineer", "programming", "python dev", "web dev", "open source", "electronics",
        "robotics", "3d printing", "computer science", "gpu", "cpu", "tech news", "developer",
        "coding", "startup tech", "homelab", "wearables", "earbuds",
    ],
    "adjacent": [
        "science", "astronomy", "photography", "cooking", "fitness", "books", "comics",
        "illustration", "music producer", "film review", "history", "college student", "design",
        "digital art", "podcast", "writing", "architecture", "travel", "nature", "education",
    ],
}

# Public high-follower accounts checked via official getProfiles to help populate 250k+ and 1M+ bands
HIGH_BAND_HANDLES = [
    "bsky.app", "hankgreen.bsky.social", "xkcd.com", "steampowered.com",
    "stephenking.bsky.social", "markhamill.bsky.social", "mcuban.bsky.social",
    "barackobama.bsky.social", "aoc.bsky.social", "georgetakei.bsky.social",
    "theonion.com", "playstation.com", "wario64.bsky.social", "jasonschreier.bsky.social",
    "techconnectify.bsky.social", "wired.com", "theverge.com", "ign.com",
    "kotaku.com", "pcgamer.com", "eurogamer.net", "polygon.com", "arstechnica.com",
    "404media.co", "aftermath.site", "digitalfoundry.net", "jeffgerstmann.bsky.social",
    "nintendoamericax.bsky.social", "mkbhd.com", "linustechtips.com", "nasa.gov",
    "neiltyson.bsky.social", "billnye.bsky.social", "npr.org", "nytimes.com",
]


def safe_id(did: str) -> str:
    return re.sub(r"[^A-Za-z0-9_-]", "_", did)[:64]


def get_json(client: httpx.Client, endpoint: str, params, retries: int = 4):
    for attempt in range(retries):
        try:
            r = client.get(API + endpoint, params=params)
            if r.status_code == 429:
                wait = min(30, 2 ** (attempt + 1))
                time.sleep(wait)
                continue
            if r.status_code in (400, 404):
                return None
            r.raise_for_status()
            return r.json()
        except Exception:
            if attempt + 1 == retries:
                return None
            time.sleep(1.5 * (attempt + 1))
    return None


def discover_candidates(client: httpx.Client, target_candidates: int = 850):
    seen = {}
    for niche, qs in QUERIES.items():
        for q in qs:
            data = get_json(client, "app.bsky.actor.searchActors", {"q": q, "limit": 50})
            if not data:
                continue
            for actor in data.get("actors", []):
                did = actor.get("did", "")
                if did.startswith("did:"):
                    seen.setdefault(did, (niche, actor.get("handle", "")))

    # Resolve public high-band handles
    for i in range(0, len(HIGH_BAND_HANDLES), 25):
        batch = HIGH_BAND_HANDLES[i:i + 25]
        data = get_json(client, "app.bsky.actor.getProfiles", [("actors", h) for h in batch])
        if not data:
            continue
        for p in data.get("profiles", []):
            did = p.get("did", "")
            handle = p.get("handle", "")
            if did.startswith("did:"):
                niche = "gaming" if any(k in handle for k in ("game", "steam", "play", "nintendo", "ign", "kotaku", "polygon", "wario", "schreier", "foundry", "gerstmann", "aftermath")) else (
                    "tech" if any(k in handle for k in ("tech", "verge", "wired", "ars", "404", "xkcd", "mkbhd", "linus", "bsky")) else "adjacent"
                )
                seen.setdefault(did, (niche, handle))

    dids = list(seen.keys())
    buckets = defaultdict(list)
    for i in range(0, len(dids), 25):
        batch = dids[i:i + 25]
        data = get_json(client, "app.bsky.actor.getProfiles", [("actors", d) for d in batch])
        if not data:
            continue
        for p in data.get("profiles", []):
            did = p.get("did", "")
            if did not in seen:
                continue
            fc = int(p.get("followersCount") or 0)
            pc = int(p.get("postsCount") or 0)
            # Sweet spot for complete contiguous >=12m timeline without hyper-bot newsfeeds
            max_pc = 5000 if fc >= 250000 else 2800
            if fc < 100 or pc < 55 or pc > max_pc:
                continue
            band = sum(fc >= n for n in (10000, 50000, 250000, 1000000))
            niche, _ = seen[did]
            info = dict(
                did=did,
                channel_id=safe_id(did),
                handle=p.get("handle", ""),
                display_name=(p.get("displayName") or p.get("handle") or "")[:80],
                followers=fc,
                posts_count=pc,
                band=band,
                niche=niche,
            )
            buckets[(niche == "adjacent", band)].append(info)

    rng = random.Random(42)
    for lst in buckets.values():
        rng.shuffle(lst)

    # Prioritize ALL Band 4, Band 3, Band 2, Band 1 first, then fill with Band 0 maintaining ~72% gaming/tech & ~28% adjacent
    selected = []
    seen_dids = set()

    def add_pool(items, limit=None):
        added = 0
        for item in items:
            if item["did"] in seen_dids:
                continue
            selected.append(item)
            seen_dids.add(item["did"])
            added += 1
            if limit is not None and added >= limit:
                break

    # Take all available higher bands (250k+, 1M+, 50k-250k, 10k-50k)
    for band in (4, 3, 2, 1):
        add_pool(buckets[(False, band)])
        add_pool(buckets[(True, band)], limit=max(40, len(buckets[(False, band)]) // 2 + 15))

    # Fill remainder with Band 0 (<10k) keeping ~72% primary (gaming/tech) and ~28% adjacent
    rem = max(0, target_candidates - len(selected))
    prim_cur = sum(1 for x in selected if x["niche"] != "adjacent")
    adj_cur = sum(1 for x in selected if x["niche"] == "adjacent")
    prim_need = max(0, int(target_candidates * 0.72) - prim_cur)
    adj_need = max(0, target_candidates - prim_cur - adj_cur - prim_need)
    add_pool(buckets[(False, 0)], limit=prim_need)
    add_pool(buckets[(True, 0)], limit=adj_need)

    return selected


def parse_ts(s: str):
    if not s:
        return None
    try:
        s = s.replace("Z", "+00:00")
        t = dt.datetime.fromisoformat(s)
        if t.tzinfo is None:
            t = t.replace(tzinfo=dt.timezone.utc)
        return t.astimezone(dt.timezone.utc)
    except ValueError:
        return None


def fetch_creator_posts(info: dict, end_dt: dt.datetime, final_start: dt.datetime, min_history_dt: dt.datetime):
    did = info["did"]
    max_pages = 40 if info["band"] >= 3 else 22
    cursor = None
    posts = []
    seen_uris = set()
    reached_old_enough = False
    exhausted = False

    with httpx.Client(timeout=20, headers=HEADERS) as client:
        for _ in range(max_pages):
            params = {"actor": did, "filter": "posts_no_replies", "limit": 100}
            if cursor:
                params["cursor"] = cursor
            data = get_json(client, "app.bsky.feed.getAuthorFeed", params)
            if not data:
                return None
            feed = data.get("feed") or []
            if not feed:
                exhausted = True
                break
            oldest_on_page = None
            for item in feed:
                # Skip reposts (reason present) and posts by other authors
                if item.get("reason"):
                    continue
                post = item.get("post") or {}
                if (post.get("author") or {}).get("did") != did:
                    continue
                rec = post.get("record") or {}
                if rec.get("reply"):
                    continue
                ts = parse_ts(rec.get("createdAt") or post.get("indexedAt"))
                if ts is None:
                    continue
                if oldest_on_page is None or ts < oldest_on_page:
                    oldest_on_page = ts
                if ts >= end_dt:
                    continue
                uri = post.get("uri") or ""
                if not uri or uri in seen_uris:
                    continue
                text = re.sub(r"\s+", " ", str(rec.get("text") or "")).strip()
                if len(text) < 3:
                    continue
                seen_uris.add(uri)
                # Extract hashtags and media embed format (causal at publish time)
                tags = []
                for facet in rec.get("facets") or []:
                    for feat in facet.get("features") or []:
                        if feat.get("$type", "").endswith("#tag") and feat.get("tag"):
                            tags.append(str(feat["tag"]).lower())
                embed = rec.get("embed") or post.get("embed") or {}
                etype = str(embed.get("$type") or "")
                is_visual = any(k in etype for k in ("images", "video"))
                if "video" in etype:
                    tags.append("embed_video")
                elif "images" in etype:
                    tags.append("embed_image")
                elif "external" in etype:
                    tags.append("embed_link")
                elif "record" in etype:
                    tags.append("embed_quote")
                else:
                    tags.append("embed_text")
                rkey = uri.rsplit("/", 1)[-1]
                vid = f"{info['channel_id']}_{rkey}"
                posts.append(dict(
                    video_id=vid,
                    uri=uri,
                    channel_id=info["channel_id"],
                    published_at_utc=ts.isoformat().replace("+00:00", "Z"),
                    ts=ts,
                    title=text[:450],
                    duration_sec=30 if is_visual else 300,
                    views=int(post.get("likeCount") or 0),
                    subscriber_count=info["followers"],
                    tags=" ".join(dict.fromkeys(tags))[:240],
                    channel_title=info["display_name"],
                ))
            if oldest_on_page is not None and oldest_on_page <= min_history_dt:
                reached_old_enough = True
                break
            cursor = data.get("cursor")
            if not cursor:
                exhausted = True
                break

    if not posts:
        return None
    # Strictly evaluate cohort qualification ONLY on pre-final development rows (zero final-window peek!)
    dev_posts = [p for p in posts if p["ts"] < final_start]
    if len(dev_posts) < 40:
        return None
    dev_likes = sorted(p["views"] for p in dev_posts)
    if dev_likes[len(dev_likes) // 2] < 1:
        return None
    span_days = (max(p["ts"] for p in dev_posts) - min(p["ts"] for p in dev_posts)).total_seconds() / 86400.0
    if span_days < 365.0:
        return None
    # Reject truncated histories if we hit max_pages without covering at least 12 months before final_start
    if not (reached_old_enough or exhausted):
        return None
    return info, posts


def hydrate_locked(collection_date: str, workers: int = 8):
    """Re-hydrate the exact locked creator cohort & post URIs from data/bluesky_dids.csv and data/bluesky_post_uris.csv
    via official unauthenticated Bluesky XRPC endpoints (getProfiles + getPosts).
    Note: Live re-hydration fetches current public likeCount values; bit-identical reproduction of the
    2026-12-23 UTC snapshot requires the original private/development.csv and private/sealed.csv files,
    while all frozen evaluation tables and 200-post LLM receipts are committed under artifacts/.
    """
    dids_path = ROOT / "data/bluesky_dids.csv"
    uris_path = ROOT / "data/bluesky_post_uris.csv"
    if not dids_path.is_file() or not uris_path.is_file():
        sys.exit("Missing data/bluesky_dids.csv or data/bluesky_post_uris.csv.")

    day = dt.date.fromisoformat(collection_date)
    end_dt = dt.datetime.combine(day - dt.timedelta(days=30), dt.time.min, tzinfo=dt.timezone.utc)
    final_start = end_dt - dt.timedelta(days=56)

    with dids_path.open("r", encoding="utf8", newline="") as f:
        did_rows = list(csv.DictReader(f))
    with uris_path.open("r", encoding="utf8", newline="") as f:
        uri_rows = list(csv.DictReader(f))

    by_cid = {}
    for row in did_rows:
        by_cid[row["channel_id"]] = {
            "channel_id": row["channel_id"],
            "did": row["did"],
            "handle": row["handle"],
            "niche": row["niche"],
            "band": int(row["band"]),
            "followers": 0,
            "display_name": row["handle"],
        }

    print(f"Hydrating {len(did_rows)} locked profiles and {len(uri_rows):,} locked post URIs from Bluesky public AppView...")
    with httpx.Client(timeout=20, headers=HEADERS) as client:
        dids = [r["did"] for r in did_rows]
        did_to_cid = {r["did"]: r["channel_id"] for r in did_rows}
        for i in range(0, len(dids), 25):
            batch = dids[i:i + 25]
            data = get_json(client, "app.bsky.actor.getProfiles", [("actors", d) for d in batch])
            if not data:
                continue
            for p in data.get("profiles", []):
                cid = did_to_cid.get(p.get("did", ""))
                if cid and cid in by_cid:
                    by_cid[cid]["followers"] = int(p.get("followersCount") or 0)
                    by_cid[cid]["display_name"] = p.get("displayName") or p.get("handle") or by_cid[cid]["handle"]

    uri_to_meta = {r["uri"]: (r["video_id"], r["channel_id"]) for r in uri_rows}
    all_uris = [r["uri"] for r in uri_rows]
    batches = [all_uris[i:i + 25] for i in range(0, len(all_uris), 25)]

    def fetch_batch(batch_uris):
        out = []
        with httpx.Client(timeout=20, headers=HEADERS) as client:
            data = get_json(client, "app.bsky.feed.getPosts", [("uris", u) for u in batch_uris])
            if not data:
                return out
            for post in data.get("posts", []):
                uri = post.get("uri") or ""
                if uri not in uri_to_meta:
                    continue
                vid, cid = uri_to_meta[uri]
                info = by_cid.get(cid)
                if not info:
                    continue
                rec = post.get("record") or {}
                ts_raw = rec.get("createdAt") or post.get("indexedAt") or ""
                try:
                    ts = dt.datetime.fromisoformat(ts_raw.replace("Z", "+00:00"))
                    if ts.tzinfo is None:
                        ts = ts.replace(tzinfo=dt.timezone.utc)
                except Exception:
                    continue
                if ts >= end_dt:
                    continue
                text = re.sub(r"\s+", " ", str(rec.get("text") or "")).strip()
                if len(text) < 3:
                    continue
                tags = []
                for facet in rec.get("facets") or []:
                    for feat in facet.get("features") or []:
                        if feat.get("$type", "").endswith("#tag") and feat.get("tag"):
                            tags.append(str(feat["tag"]).lower())
                embed = rec.get("embed") or post.get("embed") or {}
                etype = str(embed.get("$type") or "")
                is_visual = any(k in etype for k in ("images", "video"))
                if "video" in etype:
                    tags.append("embed_video")
                elif "images" in etype:
                    tags.append("embed_image")
                elif "external" in etype:
                    tags.append("embed_link")
                elif "record" in etype:
                    tags.append("embed_quote")
                else:
                    tags.append("embed_text")
                out.append((ts, dict(
                    video_id=vid,
                    channel_id=cid,
                    published_at_utc=ts.isoformat().replace("+00:00", "Z"),
                    title=text[:450],
                    duration_sec=30 if is_visual else 300,
                    views=int(post.get("likeCount") or 0),
                    subscriber_count=info["followers"],
                    tags=" ".join(dict.fromkeys(tags))[:240],
                    channel_title=info["display_name"],
                )))
        return out

    posts = []
    t0 = time.time()
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futs = [pool.submit(fetch_batch, b) for b in batches]
        for idx, fut in enumerate(as_completed(futs), 1):
            posts.extend(fut.result())
            if idx % 200 == 0 or idx == len(batches):
                print(f"  hydrated batches {idx}/{len(batches)} | posts={len(posts):,} | {time.time()-t0:.0f}s", flush=True)

    posts.sort(key=lambda pair: (pair[1]["channel_id"], pair[0], pair[1]["video_id"]))
    priv = ROOT / "private"
    priv.mkdir(exist_ok=True)
    cols = "video_id channel_id published_at_utc title duration_sec views subscriber_count tags channel_title".split()
    dev_rows = sealed_rows = 0
    with (priv / "development.csv").open("w", newline="", encoding="utf8") as fdev, \
         (priv / "sealed.csv").open("w", newline="", encoding="utf8") as fsea:
        wdev = csv.writer(fdev); wdev.writerow(cols)
        wsea = csv.writer(fsea); wsea.writerow(cols)
        for ts, row_dict in posts:
            row = [row_dict[c] for c in cols]
            if ts < final_start:
                wdev.writerow(row); dev_rows += 1
            else:
                wsea.writerow(row); sealed_rows += 1

    (priv / "collection.txt").write_text(str(day), encoding="utf8")
    (priv / "source_meta.json").write_text(json.dumps(dict(
        source="Bluesky AT Protocol Public AppView API (https://public.api.bsky.app)",
        metric="likes",
        collection_utc=str(day),
        end_exclusive=str(end_dt.date()),
        final_start=str(final_start.date()),
        hydrated_from="data/bluesky_dids.csv + data/bluesky_post_uris.csv",
        dev_posts=dev_rows,
        sealed_posts=sealed_rows,
    ), indent=2), encoding="utf8")
    print(f"HYDRATE COMPLETE: dev_posts={dev_rows:,} | sealed_posts={sealed_rows:,} -> private/")


def main():
    ap = argparse.ArgumentParser(description="Collect or re-hydrate real public Bluesky creator dataset via official AT Protocol API.")
    ap.add_argument("--hydrate", action="store_true", help="Re-hydrate exact locked cohort & post URIs from data/bluesky_dids.csv and data/bluesky_post_uris.csv")
    ap.add_argument("--target-candidates", type=int, default=950)
    ap.add_argument("--target-qualified", type=int, default=430)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--collection-date", default="2026-12-23", help="UTC collection date YYYY-MM-DD")
    args = ap.parse_args()

    if args.hydrate:
        hydrate_locked(args.collection_date, workers=args.workers)
        return

    day = dt.date.fromisoformat(args.collection_date)
    end_dt = dt.datetime.combine(day - dt.timedelta(days=30), dt.time.min, tzinfo=dt.timezone.utc)
    final_start = end_dt - dt.timedelta(days=56)
    min_history_dt = final_start - dt.timedelta(days=460)

    print(f"Collection UTC: {day} | T_end: {end_dt.date()} | Final window: [{final_start.date()}, {end_dt.date()})")
    with httpx.Client(timeout=20, headers=HEADERS) as client:
        candidates = discover_candidates(client, target_candidates=args.target_candidates)
    print(f"Discovered {len(candidates)} candidate creators. Bands:", Counter(c["band"] for c in candidates))

    qualified = []
    band_counts = Counter()
    t0 = time.time()
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futs = [pool.submit(fetch_creator_posts, c, end_dt, final_start, min_history_dt) for c in candidates]
        done = 0
        for fut in as_completed(futs):
            done += 1
            res = fut.result()
            if res is not None:
                info, posts = res
                qualified.append((info, posts))
                band_counts[info["band"]] += 1
            if done % 50 == 0 or done == len(futs):
                print(f"  checked {done}/{len(futs)} | qualified={len(qualified)} | bands={[band_counts[b] for b in range(5)]} | {time.time()-t0:.0f}s", flush=True)
            if len(qualified) >= args.target_qualified and min(band_counts[b] for b in range(4)) >= 1:
                # Let already-queued high-band futures finish? Actually cancel pending remaining low-band futures
                for f in futs:
                    f.cancel()
                break

    if len(qualified) < 300:
        sys.exit(f"Only {len(qualified)} qualified creators (<300 minimum). Expand queries and retry.")

    priv = ROOT / "private"
    priv.mkdir(exist_ok=True)
    data_dir = ROOT / "data"
    data_dir.mkdir(exist_ok=True)

    cols = "video_id channel_id published_at_utc title duration_sec views subscriber_count tags channel_title".split()
    dev_rows = 0
    sealed_rows = 0
    qualified.sort(key=lambda pair: pair[0]["channel_id"])

    with (priv / "development.csv").open("w", newline="", encoding="utf8") as fdev, \
         (priv / "sealed.csv").open("w", newline="", encoding="utf8") as fsea, \
         (data_dir / "bluesky_dids.csv").open("w", newline="", encoding="utf8") as fdids, \
         (data_dir / "bluesky_post_uris.csv").open("w", newline="", encoding="utf8") as furis:
        wdev = csv.writer(fdev); wdev.writerow(cols)
        wsea = csv.writer(fsea); wsea.writerow(cols)
        wdid = csv.writer(fdids); wdid.writerow(["channel_id", "did", "handle", "niche", "band"])
        wuri = csv.writer(furis); wuri.writerow(["video_id", "channel_id", "uri"])
        for info, posts in qualified:
            wdid.writerow([info["channel_id"], info["did"], info["handle"], info["niche"], info["band"]])
            posts.sort(key=lambda p: (p["ts"], p["video_id"]))
            for p in posts:
                row = [p[c] for c in cols]
                wuri.writerow([p["video_id"], p["channel_id"], p["uri"]])
                if p["ts"] < final_start:
                    wdev.writerow(row); dev_rows += 1
                else:
                    wsea.writerow(row); sealed_rows += 1

    (priv / "collection.txt").write_text(str(day), encoding="utf8")
    (priv / "source_meta.json").write_text(json.dumps(dict(
        source="Bluesky AT Protocol Public AppView API (https://public.api.bsky.app)",
        metric="likes",
        collection_utc=str(day),
        end_exclusive=str(end_dt.date()),
        final_start=str(final_start.date()),
        qualified_creators=len(qualified),
        bands=[band_counts[b] for b in range(5)],
        dev_posts=dev_rows,
        sealed_posts=sealed_rows,
        niches=dict(Counter(info["niche"] for info, _ in qualified)),
    ), indent=2), encoding="utf8")
    print(f"DONE! Qualified={len(qualified)} | Bands={[band_counts[b] for b in range(5)]} | Dev posts={dev_rows} | Sealed posts={sealed_rows}")


if __name__ == "__main__":
    main()
