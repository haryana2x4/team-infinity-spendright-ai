"""Run from project root with python -m scripts.export_studio --approved"""
import json,sys,re,datetime,subprocess
from pathlib import Path
from api.snapshot import index
def derive(data):
    pool=[];docs={}
    eligible=set(json.loads(subprocess.check_output(["node",str(Path(__file__).resolve().parents[1]/"eligible.js")],input=json.dumps(data["pool"]).encode())))
    for i,c in enumerate(data['pool'],1):
        if re.fullmatch('C[0-9]+',c['id']) or not c['titles']:raise ValueError('Practice or incomplete data')
        k=f'K{i:03}'
        docs[k]=c['titles']
        row={name:float(c[name]) for name in 'v lo hi trend trust unsafe semantic'.split()}
        row.update(id=k,defaultFit=c['id'] in eligible,subs=max(b for b in [0,10000,50000,250000,1000000] if b<=c['subs']),
                   active=min(3,int(c['active'])),fill=list(map(float,c['fill'])),veto=bool(c['veto']),
                   flag='Review required' if c['veto'] else 'Review candidate')
        pool.append(row)
    if not pool:raise ValueError('Empty dataset')
    metric=data.get('metric','views')
    m=data['metrics'];dates=m['dates']
    back='Five complete dates pending'
    if len(dates)==5 and all(d.get(k) for d in dates.values() for k in ('full','mostFollowed')):
        back='Five overlapping dates · '+ ' vs '.join(f"{sum(int(d[k]['views']) for d in dates.values()):,} {metric}" for k in ('full','mostFollowed'))
    display=dict(pool=pool,metric=metric,date=str(datetime.date.fromisoformat(data['date'][:10])),backtest=back,
        coverage=', '.join(k+' '+format(float(m[k]['coverage']),'.1%') for k in ('seen','unseen') if m.get(k)) or None,
        checks='Frozen evaluation' if data['backtest'].startswith('Frozen') else 'Development only')
    return dict(schema='kaelix-derived-1',display=display,index=index(docs))
if __name__=='__main__':
    if sys.argv[1:]!=['--approved']:sys.exit('Requires approval for derived publication and server-side matching index.')
    dest=Path('public/studio.json')
    result=derive(json.loads(Path('private/studio.json').read_text(encoding='utf8')))
    dest.write_text(json.dumps(result,allow_nan=False),encoding='utf8')
    print('Prepared',len(result['display']['pool']),'pseudonyms. Review before deployment.')
