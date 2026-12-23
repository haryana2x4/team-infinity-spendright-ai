"""Official API discovery. Labels are inferred from query, not audited channel attributes."""
import argparse,csv,os,random,re,sys,math
from pathlib import Path
from collections import defaultdict
from dotenv import load_dotenv
import httpx
ROOT=Path(__file__).resolve().parents[1]
QUERIES={
'gaming':['gaming headset review India','budget gaming mouse hindi','valorant gameplay hindi','BGMI tips hindi','Minecraft survival India','GTA 5 gameplay hindi','gaming peripherals review india','FPS keyboard gaming India','console game reviews India','mobile gamer headset hindi'],
'tech':['PC build India budget','budget laptop review hindi','gaming headphones comparison India','smartphone camera test hindi','mechanical keyboard India review','GPU benchmark hindi','tech review student laptop','earbuds under 2000 hindi','PC component review India','best monitor hindi'],
'adjacent':['coding college India','engineering student vlog hindi','desk setup India','student gadget hindi','study setup budget','web development hindi','programming student life India','college productivity hindi','creator desk accessories','campus gadgets hindi']}
def discover(get,target=600,minimum=550):
    hints={}
    for niche,queries in QUERIES.items():
        for query in queries:
            lang='Hinglish' if 'hindi' in query.lower() else 'English'
            page=get('search',part='snippet',q=query,type='video',maxResults=50,regionCode='IN',relevanceLanguage='hi' if lang=='Hinglish' else 'en',safeSearch='strict')
            for item in page.get('items',[]):
                cid=item['snippet']['channelId']
                if re.fullmatch(r'UC[\w-]{22}',cid,re.ASCII):hints.setdefault(cid,(niche,lang))
    buckets=defaultdict(list)
    for i in range(0,len(hints),50):
        for ch in get('channels',part='statistics,snippet,contentDetails',id=','.join(list(hints)[i:i+50]),maxResults=50).get('items',[]):
            s=ch.get('statistics',{});cid=ch['id']
            if cid not in hints or s.get('hiddenSubscriberCount') or 'subscriberCount' not in s or int(s.get('videoCount',0))<55:continue
            if not ch.get('contentDetails',{}).get('relatedPlaylists',{}).get('uploads'):continue
            band=sum(int(s['subscriberCount'])>=n for n in [10000,50000,250000,1000000])
            niche,lang=hints[cid]
            buckets[niche=='adjacent',band].append((cid,niche,lang))
    rng=random.Random(42)
    for rows in buckets.values():rng.shuffle(rows)
    def balanced(adj):
        return [row for i in range(1500) for b in range(5) if i<len(buckets[adj,b]) for row in [buckets[adj,b][i]]]
    main,adj=balanced(False),balanced(True)
    if any(not (buckets[0,b] or buckets[1,b]) for b in range(5)):raise ValueError('A rate band is empty. No seed file changed.')
    for n in range(target,minimum-1,-1):
        k=max(n-len(main),min(round(n*.25),len(adj)))
        if .20<=k/n<=.30 and k<=len(adj):return main[:n-k]+adj[:k]
    raise ValueError(f'Insufficient verified candidates ({len(main)} primary, {len(adj)} adjacent). No seed file changed.')
def main():
    load_dotenv(ROOT/'.env')
    p=argparse.ArgumentParser();p.add_argument('--min-channels',type=int,default=550);p.add_argument('--target',type=int,default=600)
    p.add_argument('--collect-authorized',action='store_true');p.add_argument('--replace',action='store_true')
    p.add_argument('--retries',type=int,default=2)
    args=p.parse_args()
    if not 350<=args.min_channels<=args.target<=650:p.error('Require 350 <= minimum <= target <= 650')
    path=ROOT/'data/channel_ids.csv'
    if path.exists() and len(path.read_text().splitlines())>1 and not args.replace:sys.exit('Existing seeds preserved. Use --replace explicitly.')
    print('30 search requests and at most 30 channel-list calls. Niche and language are query hints.')
    if not args.collect_authorized:return
    key=os.getenv('YOUTUBE_API_KEY')
    if not key or os.getenv('DERIVED_ANALYTICS_AUTHORIZED')!='yes':sys.exit('Key and authorization required')
    import time
    def get(endpoint,**params):
        for attempt in range(args.retries+1):
            try:
                resp=httpx.get('https://www.googleapis.com/youtube/v3/'+endpoint,params=params,headers={'X-Goog-Api-Key':key},timeout=25)
                resp.raise_for_status();return resp.json()
            except httpx.HTTPError as exc:
                status=getattr(getattr(exc,'response',None),'status_code',None)
                if attempt<args.retries and (status is None or status in (429,500,502,503,504)):
                    time.sleep(attempt+1);continue
                raise
    try:rows=discover(get,args.target,args.min_channels)
    except (ValueError,httpx.HTTPError) as e:sys.exit(str(e) if isinstance(e,ValueError) else 'YouTube request failed. No seeds changed.')
    tmp=path.with_suffix('.tmp')
    with tmp.open('w',newline='',encoding='utf8') as f:
        w=csv.writer(f);w.writerow(['channel_id','niche','language']);w.writerows(rows)
    tmp.replace(path);print('Verified eligible IDs:',len(rows))
if __name__=='__main__':main()
