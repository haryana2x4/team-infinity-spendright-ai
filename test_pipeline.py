from pipeline import *
import json
from dataclasses import replace
# Mechanical vectors for boundary testing. Never save as campaign observations.
end=pd.Timestamp('2026-01-01',tz='UTC')
final=end-56*D
df=pd.DataFrame([dict(channel_id=f'T{i}',video_id=f'{i}_{j}',published_at_utc=final-(1+5*j)*D,views=(j%7+1)*(i+1),title='gaming test',duration_sec=80,subscriber_count=50000) for i in range(10) for j in range(118)])
groups=prepare(df,end)
g=groups['T0']
t=g[-1].t+7*D
assert history(g,t)[-1]==g[-1] and history(g,t-pd.Timedelta(seconds=1))[-1]!=g[-1]
assert features(g,t)==features([x._replace(subscriber_count=1) for x in g],t)
assert len(features(g,t)[0])<len(features(g[:-2],g[-1].t,g[-1])[0])
assert np.isfinite(features(g[-3:],t)[0]).all()
assert history(g+[g[-1]._replace(t=t,title='future')],t)==g
try:prepare(df.assign(published_at_utc=final),end)
except ValueError:pass
else:raise AssertionError('Final data accepted')
report=develop(groups,{'T9'},final)
assert len(report['pool'])==9 and not any(x['id']=='T9' for x in report['pool'])
assert len(report['metrics']['dates'])==5 and all(all(d.values()) for d in report['metrics']['dates'].values())
json.dumps(report,allow_nan=False)
print('PASS maturity boundary, subscriber invariance, separate feature sets, cold features, future exclusion, final refusal, unseen exclusion, five practice dates and JSON')
from stress import audit_trials,topic_test
replicas={str(i):g[-24:] for i in range(50)}
draws=audit_trials(replicas,final)
assert len(draws)==20 and all(0<=x<=10 for row in draws for x in row)
print('PASS 20 stress draws on repeated test vectors. No accuracy inference.')
