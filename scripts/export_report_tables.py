"""Generate only measured comparisons. Partial runs keep explicit gaps."""
import json,sys
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

def export(metrics,out):
    out=Path(out);out.mkdir(exist_ok=True,parents=True)
    (out/'metrics.json').write_text(json.dumps(metrics,indent=2,allow_nan=False),encoding='utf8')
    body=['# '+('Development rehearsal' if out.name=='development' else 'Frozen evaluation'),
          'Past posts suggest what may work; they do not prove what will.',
          'An em dash indicates missing evidence. Error differences use baseline minus model MAE with 95% creator-cluster bootstrap intervals.']
    def fmt(v):
        if isinstance(v,(list,tuple)):return ' to '.join(map(fmt,v))
        if pd.isna(v):return '—'
        if isinstance(v,float):return f'{v:,.7g}'
        return str(v).replace('|','&#124;')
    def table(name,rows):
        frame=pd.DataFrame(rows)
        frame.to_csv(out/(name+'.csv'),index=False)
        if frame.empty:body.append('No measurements available.');return frame
        body.append('\n'.join('|'+'|'.join(map(fmt,r))+'|' for r in [frame.columns,['---']*len(frame.columns),*frame.itertuples(index=False,name=None)]))
        return frame
    def chart(file,df,label,cols,title):
        dest=out/(file+'.png')
        if dest.exists():dest.unlink()
        if df.empty:return
        data=df.set_index(label)[cols].apply(pd.to_numeric,errors='coerce').dropna(how='all')
        if data.empty:return
        fig,ax=plt.subplots(figsize=(9,4.3))
        data.plot.barh(ax=ax,color=['#5743ca','#0c887d','#de7744'])
        ax.set_title(title,loc='left',weight='bold',pad=15)
        ax.set_ylabel('');ax.spines[['top','right','left']].set_visible(False)
        ax.legend(frameon=False,loc='upper left',bbox_to_anchor=(1,1))
        fig.tight_layout();fig.savefig(dest,dpi=170);plt.close(fig)
        body.append(f'![{title}]({dest.name})')
    body.append('## 1. Influencer Intel')
    rows=[]
    for key,label in [('seen','Seen (12 pts)'),('unseen','Unseen full (6 pts)'),('cold3','Unseen 3-post cold-start')]:
        a=metrics.get(key) or {}
        rows.append({'Slice':label,'Posts':a.get('n'),'MAE':a.get('mae'),'Usual MAE':a.get('usual_mae'),'95% CI':a.get('ci'),'80% CQR coverage':a.get('coverage'),'Width':a.get('width'),'Training width':a.get('baseline_width')})
    chart('intel',table('intel',rows),'Slice',['MAE','Usual MAE'],'Log-ratio prediction error • lower is better')
    body.append('## 2. 200-Post Prompted LLM Baseline')
    llm=metrics.get('llm') or {}
    rows=[]
    for k in ('seen','unseen'):
        a=llm.get(k) or {}
        rows.append({'Split':k,'Model':llm.get('model'),'Posts / 100':a.get('n'),'Intel':a.get('model_mae'),'LLM':a.get('llm_mae'),'95% CI':a.get('ci')})
    chart('llm',table('llm',rows),'Split',['Intel','LLM'],'Paired post MAE')
    if llm:body.append('[Private baseline receipts](../llm_baseline_200.json) · Keep restricted captions out of public attachments.')
    body.append('## 3. Trend Scout • five dates')
    rows=[]
    for day,a in sorted(metrics.get('topics',{}).items()):
        a=a or {};n=a.get('active',0)
        rows.append({'Date':day[:10],'Active':a.get('active'),'At least 50':'Yes' if n>=50 else 'No','Forecast':a.get('hits') if 'forecast' in a else None,'Momentum':a.get('momentum_hits',a.get('hits')),'Random':2.0})
    if len(rows)==5 and all(r['Active'] and r['Active']>=50 and r['Forecast'] is not None and r['Momentum'] is not None for r in rows):
        rows.append({'Date':'Mean','At least 50':'Yes',**{k:np.mean([r[k] for r in rows]) for k in ['Active','Forecast','Momentum','Random']}})
    chart('topics',table('topics',rows),'Date',['Forecast','Momentum','Random'],'Top-ten hits • random reference assumes 20%')
    body.append('## 4. Campaign Auditor • 20 draws')
    a=metrics.get('audit_draws') or {}
    rows=[{'Type':k,'Auditor':a.get('auditor',[None]*4)[i],'Jump':a.get('jump',[None]*4)[i]} for i,k in enumerate(['Total /10','Burst /3','Gap /3','Topic swap /4'])]
    body.append('Recorded draws • '+str(len(a.get('draws',[]))))
    chart('audit',table('audit',rows),'Type',['Auditor','Jump'],'Mean altered creators caught')
    metric_name=metrics.get('metric','views')
    metric_cap=metric_name.capitalize()
    body.extend(['## 5. Spending Plan and ablations',f'Windows overlap. In the 20%-poisoned pool, altered picks earn zero {metric_name}.'])
    methods=dict(full='Full',mostFollowed='Most-Followed',planner='Planner baseline',noTrend='−Trend',noIntel='−Intel',noAudit='−Auditor')
    times=[];allrows=[];totals=[]
    for key,label in [('dates','Original'),('poison','20%-poisoned')]:
        dates=metrics.get(key,{})
        rows=[]
        def plan(day,name,v,s):
            return {'Pool':label,'Date':day,'Method':name,metric_cap:v,'Spend INR':s,'INR per 1k':1000*s/v if v else None}
        for day,d in sorted(dates.items()):
            for k,name in methods.items():
                a=(d or {}).get(k) or {}
                rows.append(plan(day[:10],name,a.get('views'),a.get('spend')))
                if key=='dates' and k=='full' and a.get('solve_ms') is not None:times.append(a['solve_ms'])
        summary=[]
        for name in methods.values():
            group=[r for r in rows if r['Method']==name and r[metric_cap] is not None]
            summary.append(plan('5-date total',name,*[sum(r[c] for r in group) if len(group)==5 else None for c in (metric_cap,'Spend INR')]))
        body.append('### '+label)
        table(key,rows+summary);allrows.extend(rows);totals.extend(summary)
        chart('comparison' if key=='dates' else 'poisoned',pd.DataFrame(summary),'Method',[metric_cap],label+f' • five-window realized {metric_name}')
    pd.DataFrame(allrows).to_csv(out/'plans.csv',index=False)
    pd.DataFrame(totals).to_csv(out/'totals.csv',index=False)
    body.append('## 6. Latency & LLM Cost')
    rows=[]
    def latency(label,values,calls):
        med,p95=np.percentile(values,[50,95]) if values else (None,None)
        rows.append({'Operation':label,'N':len(values),'Median ms':med,'P95 ms':p95,'Mean USD':np.mean([c['cost_usd'] for c in calls]) if calls else None,'Mean INR':np.mean([c['cost_inr'] for c in calls]) if calls else None})
    latency('Full solver',times,[dict(cost_usd=0,cost_inr=0)] if times else [])
    calls=metrics.get('telemetry',[])
    latency('LLM plan turn',[c['latency_ms'] for c in calls],calls)
    chart('latency',table('latency',rows),'Operation',['Median ms','P95 ms'],'Run time in milliseconds')
    body.extend(['Solver timings exclude rendering. AI timings cover server-side plan proposals including retries. Costs use configured token rates. Each proposal is one AI-assisted plan turn.',
       'Subscriber snapshots price slots and rank Most-Followed. View totals may include later views. Proxy safety labels need validation.',
       'Tools include Python, scikit-learn, SciPy, LightGBM, CatBoost, Ridge, all-MiniLM-L6-v2, PyTorch, sentence-transformers, MiniBatchKMeans, pandas, NumPy, matplotlib, ReportLab, Node.js, OpenAI ChatGPT/Codex and Google Antigravity. The baseline model appears above when measured.'])
    (out/'report.md').write_text('\n\n'.join(body)+'\n',encoding='utf8')
if __name__=='__main__':
    source=Path(sys.argv[1])
    export(json.loads(source.read_text(encoding='utf8')),source.parent)
