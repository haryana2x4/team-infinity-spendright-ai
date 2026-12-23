import argparse,subprocess,sys,os,json,hashlib,random
os.environ.setdefault("LOKY_MAX_CPU_COUNT","1")
from pathlib import Path
os.chdir(Path(__file__).resolve().parent)
parser=argparse.ArgumentParser()
parser.add_argument('--mode',choices=['test','develop','final-test','reproduce'],default='test')
parser.add_argument('--collected')
args=parser.parse_args()
subprocess.run([sys.executable,'build.py'],check=True)
subprocess.run(['node','test.js'],check=True)
subprocess.run([sys.executable,'test_pipeline.py'],check=True)
subprocess.run([sys.executable,"test_agent.py"],check=True)
if args.mode=="test":
    subprocess.run([sys.executable,"-m","pytest","-q"],check=True)
    sys.exit()
from pipeline import *
from scripts.generate_day3_note import digest,lock
from scripts.export_report_tables import export
from dotenv import load_dotenv
load_dotenv()
path=Path('private/development.csv')
if not path.exists():sys.exit('No private/development.csv. Supply licensed records per README.')
locked=Path('config/locked_split.yaml')
is_final=args.mode in ('final-test','reproduce')
if is_final and not locked.exists():sys.exit('Missing Day 3 lock')
meta=json.loads(locked.read_text()) if locked.exists() else None
if meta:day=pd.Timestamp(meta['collection'])
elif args.collected:day=pd.Timestamp(args.collected,tz='UTC')
else:sys.exit('Supply --collected YYYY-MM-DD')
end=day-30*D;cut=end-56*D
def read(file):return pd.read_csv(file,dtype={'channel_id':str,'video_id':str})
frame=read(path);groups=prepare(frame,end)
if len(groups)<10:sys.exit('Need at least 10 qualifying creators')
check=lock(groups,day);check['sha256']=digest(path)
if meta and meta!=check:sys.exit('Locked cohort, dates or development data changed')
snap=path.with_name('split.json')
if snap.exists() and json.loads(snap.read_text())!=check:sys.exit('Development split changed')
if not snap.exists():snap.write_text(json.dumps(check,indent=2))
unseen=set(check['unseen'])
if not is_final:
    report=develop(groups,unseen,cut,rich=True)
    out=Path('artifacts/development')
else:
    from src.evaluation.llm_baseline import evaluate
    from src.llm.provider import settings as llm_settings
    receipt=Path('private/final_started.json')
    sealed=Path('private/sealed.csv')
    replay=args.mode=='reproduce'
    if replay and not Path('artifacts/llm_baseline_200.json').is_file():sys.exit('No frozen LLM receipts. No API calls made.')
    if not sealed.is_file():sys.exit('Missing isolated evaluation records')
    def git(*cmd):return subprocess.check_output(['git',*cmd],text=True).strip()
    commit=git('rev-parse','HEAD')
    if git('status','--porcelain'):sys.exit('Freeze a clean Git checkout first')
    identity=dict(commit=commit,lock=digest(locked))
    if replay:
        receipt_data=json.loads(receipt.read_text())
        if receipt_data!={**identity,'sealed':digest(sealed)}:sys.exit('Frozen inputs changed')
    else:
        if receipt.exists():sys.exit('Final evaluation already started. No second run.')
        if os.getenv('SUBMITTED_COMMIT')!=commit or os.getenv('APPROVED_LLM_BASELINE')!='yes' or not llm_settings()[2]:sys.exit('First submit the exact frozen commit, confirm authorized API use and supply credentials.')
        if Path('artifacts/llm_baseline_200.json').exists():sys.exit('Prior receipts detected')
        with receipt.open('x') as f:json.dump({**identity,'sealed':digest(sealed)},f)
    src_meta_p=Path('private/source_meta.json')
    if src_meta_p.is_file():
        mname=json.loads(src_meta_p.read_text(encoding='utf8')).get('metric','views')
        os.environ['METRIC_NAME']=mname
    test=read(sealed);times=pd.to_datetime(test.published_at_utc,utc=True,format='mixed')
    if not ((times>=cut)&(times<end)).all():sys.exit('Invalid final window')
    combined=prepare(pd.concat([frame,test],ignore_index=True),end+56*D)
    combined={k:combined[k] for k in groups}
    report=develop(combined,unseen,end,rich=True,is_final=True,baseline=lambda model:evaluate(combined,unseen,cut,end,model,replay))
    out=Path('artifacts/reproduction' if replay else 'artifacts/final_results')
    report['coverage']=', '.join(k+' '+format(report['metrics'][k]['coverage'],'.1%') for k in ['seen','unseen'] if report['metrics'].get(k))
src_meta_p=Path('private/source_meta.json')
metric_name=json.loads(src_meta_p.read_text(encoding='utf8')).get('metric','views') if src_meta_p.is_file() else 'views'
report['metric']=metric_name
report['metrics']['metric']=metric_name
if metric_name!='views':
    report['backtest']=report['backtest'].replace(' views',f' {metric_name}')
usage=Path("private/plan_usage.jsonl")
if usage.exists():report["metrics"]["telemetry"]=[json.loads(line) for line in usage.read_text().splitlines() if line.strip()]
export(report['metrics'],out)
path.with_name('studio.json').write_text(json.dumps(report,allow_nan=False),encoding='utf8')
print('Report:',out/'report.md','Import private/studio.json locally.')
