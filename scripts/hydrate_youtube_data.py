"""Authorized research only. No requests without explicit opt-in. No scraping."""
import json,hashlib,csv,os,math,re,argparse,datetime as dt,sys,time
from pathlib import Path
from dotenv import load_dotenv
import httpx
ROOT=Path(__file__).resolve().parents[1]
def seeds(path,minimum=550):
    rows=list(csv.DictReader(path.open(encoding='utf-8-sig')))
    ids=[r['channel_id'].strip() for r in rows]
    if not 350<=minimum<=650 or not minimum<=len(ids)<=650 or len(set(ids))!=len(ids) or any(not re.fullmatch('UC[A-Za-z0-9_-]{22}',c) for c in ids):raise ValueError(f'Need {minimum}–650 unique public channel IDs')
    if any(r.get('niche') not in ('gaming','tech','adjacent') or r.get('language') not in ('English','Hinglish') for r in rows):raise ValueError('Check niche and language columns')
    if not .70<=sum(r['niche']!='adjacent' for r in rows)/len(ids)<=.80:raise ValueError('Aim for 75% gaming and tech')
    return ids
def batches(a):
    for i in range(0,len(a),50):yield a[i:i+50]
def duration(s):
    m=re.fullmatch(r'P(?:(\d+)D)?(?:T(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?)?',s)
    return sum(int(n or 0)*k for n,k in zip(m.groups(),[86400,3600,60,1])) if m else 0
def main():
    load_dotenv(ROOT/'.env')
    p=argparse.ArgumentParser()
    p.add_argument('--collect-authorized',action='store_true')
    p.add_argument('--videos',type=int,default=150,choices=[100,150,200])
    p.add_argument('--remaining',type=int,default=4500)
    p.add_argument('--min-channels',type=int,default=550)
    p.add_argument('--resume',action='store_true')
    p.add_argument('--retries',type=int,default=0)
    args=p.parse_args()
    ids=seeds(ROOT/'data/channel_ids.csv',args.min_channels)
    limit=math.ceil(len(ids)/50)+2*(args.videos//50)*len(ids)
    print('Valid seed structure. Maximum list requests',limit)
    if not args.collect_authorized:return
    if (limit>args.remaining and not args.resume) or limit>10000:sys.exit('Insufficient supplied quota')
    key=os.environ.get('YOUTUBE_API_KEY')
    if not key or os.getenv('DERIVED_ANALYTICS_AUTHORIZED')!='yes':sys.exit('Missing key or explicit authorization for this use')
    dst=ROOT/'private';dst.mkdir(exist_ok=True)
    day=dt.datetime.now(dt.timezone.utc).date()
    final=day-dt.timedelta(days=86)
    end=day-dt.timedelta(days=30)
    files=[dst/'development.csv',dst/'sealed.csv',ROOT/'data/video_ids.csv',dst/'collection.txt']
    folder=dst/'requests'
    meta=folder/'checkpoint.json'
    identity=dict(day=str(day),ids=ids,videos=args.videos)
    if files[-1].exists():sys.exit('Completed collection already exists')
    if args.resume:
        if not meta.exists() or json.loads(meta.read_text())!=identity:sys.exit('Resume requires same UTC day, IDs and depth')
    else:
        if folder.exists() or any(x.exists() for x in files):sys.exit('Use --resume for an interrupted collection')
        folder.mkdir()
        meta.write_text(json.dumps(identity))
    temp=[x.with_suffix('.partial') for x in files[:3]]
    used=0
    def get(endpoint,**params):
        nonlocal used
        fingerprint=hashlib.sha256(json.dumps([endpoint,params],sort_keys=True).encode()).hexdigest()
        saved=folder/(fingerprint+'.json')
        if saved.exists():return json.loads(saved.read_text(encoding='utf8'))
        used+=1
        if used>min(limit,args.remaining,10000) or dt.datetime.now(dt.timezone.utc).date()!=day:sys.exit('Request cap or UTC date boundary reached')
        for attempt in range(args.retries+1):
            try:
                res=httpx.get('https://www.googleapis.com/youtube/v3/'+endpoint,params=params,headers={'X-Goog-Api-Key':key},timeout=25)
                if endpoint=='playlistItems' and getattr(res,'status_code',None)==404:
                    result={'items':[]}
                else:
                    res.raise_for_status()
                    result=res.json()
                tmp=saved.with_suffix('.pending')
                tmp.write_text(json.dumps(result),encoding='utf8');tmp.replace(saved)
                return result
            except httpx.HTTPError as exc:
                status=getattr(getattr(exc,'response',None),'status_code',None)
                retryable=status is None or status in (429,500,502,503,504)
                if attempt<args.retries and retryable:
                    time.sleep(attempt+1)
                    continue
                sys.exit('YouTube list request failed. Incomplete files remain private.')
    with temp[0].open('w',newline='',encoding='utf8') as dev,temp[1].open('w',newline='',encoding='utf8') as test,temp[2].open('w',newline='') as refs:
        writers=[csv.writer(f) for f in (dev,test)]
        for w in writers:w.writerow('video_id channel_id published_at_utc title duration_sec views subscriber_count tags channel_title'.split())
        ref=csv.writer(refs);ref.writerow(['video_id'])
        for group in batches(ids):
            channels=get('channels',id=','.join(group),part='statistics,contentDetails,snippet',maxResults=50)
            for ch in channels.get('items',[]):
                sub=ch['statistics'].get('subscriberCount')
                if sub is None or ch['statistics'].get('hiddenSubscriberCount'):continue
                playlist=ch['contentDetails']['relatedPlaylists']['uploads']
                videos=[];params={}
                for _ in range(args.videos//50):
                    page=get('playlistItems',part='contentDetails',playlistId=playlist,maxResults=50,**params)
                    videos.extend(x['contentDetails']['videoId'] for x in page['items'])
                    if not page.get('nextPageToken'):break
                    params['pageToken']=page['nextPageToken']
                for batch in batches(videos):
                    for x in get('videos',part='snippet,contentDetails,statistics',id=','.join(batch),maxResults=50)['items']:
                        s=x['snippet'];date=dt.date.fromisoformat(s['publishedAt'][:10])
                        if date>=end or s['channelId']!=ch['id']:continue
                        ref.writerow([x['id']])
                        writers[int(date>=final)].writerow([x['id'],ch['id'],s['publishedAt'],s['title'],duration(x['contentDetails']['duration']),x['statistics'].get('viewCount',0),sub,' '.join(s.get('tags',[])),ch['snippet']['title']])
    for source,target in zip(temp,files):source.replace(target)
    files[-1].write_text(str(day))
    import shutil
    shutil.rmtree(folder)
    print('Requests used',used,'UTC date',day,'Final window isolated. Run the lock generator.')
if __name__=='__main__':main()
