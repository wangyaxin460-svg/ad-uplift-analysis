"""Fixed-policy evaluation. Run: python scripts/04_evaluate.py"""
from pathlib import Path
import json, sqlite3, hashlib, platform
import numpy as np
import pandas as pd
import joblib, sklearn
from scipy.stats import norm
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

R=Path(__file__).resolve().parents[1]; D=R/'data'/'processed'; O=R/'outputs'
F=[f'f{i}' for i in range(12)]; Q=[.1,.2,.3,.5,1.]
protocol={'coverage':Q,'primary':'uplift minus propensity at 20% coverage',
 'selection':'fixed before validation/test evaluation; no model retuning',
 'ci':'pointwise normal 95%; feature-group clustered paired influence functions',
 'random':'expected random allocation, not one realized draw',
 'interpretation':'processed public-data benchmark; no actual ROI claim'}
(O/'evaluation_protocol.json').write_text(json.dumps(protocol,indent=2),encoding='utf-8')
m0=joblib.load(R/'models'/'logistic_control.joblib');m1=joblib.load(R/'models'/'logistic_treated.joblib')
sql='''WITH joined AS (
 SELECT o.*, s.p1, s.uplift_score FROM outcomes o
 JOIN scores s ON o.sample_row_id=s.sample_row_id
), ranked AS (
 SELECT *, ROW_NUMBER() OVER(ORDER BY p1 DESC,sample_row_id) AS propensity_rank,
 ROW_NUMBER() OVER(ORDER BY uplift_score DESC,sample_row_id) AS uplift_rank
 FROM joined
) SELECT * FROM ranked ORDER BY sample_row_id;'''
(R/'sql'/'07_strategy_ranking.sql').write_text(sql,encoding='utf-8')
sql_counts='''SELECT strategy,coverage,treatment,COUNT(*) AS records,
 SUM(conversion) AS conversions,AVG(1.0*conversion) AS conversion_rate
 FROM selected GROUP BY strategy,coverage,treatment ORDER BY strategy,coverage,treatment;'''
(R/'sql'/'08_strategy_counts.sql').write_text(sql_counts,encoding='utf-8')
conn=sqlite3.connect(D/'strategy_evaluation.sqlite')

def evaluate(split):
 d=pd.read_csv(D/f'{split}.csv.gz',dtype={'feature_group':str})
 s=d[['sample_row_id']].copy();s['p0']=m0.predict_proba(d[F])[:,1];s['p1']=m1.predict_proba(d[F])[:,1];s['uplift_score']=s.p1-s.p0
 if split=='validation':
  old=pd.read_csv(D/'validation_scores.csv.gz');c=old.merge(s,on='sample_row_id',validate='one_to_one',suffixes=('_old','_new'))
  for col in ['p0','p1','uplift_score']:np.testing.assert_allclose(c[col+'_old'],c[col+'_new'],atol=1e-12)
 else:s.to_csv(D/'test_scores.csv.gz',index=False,compression='gzip')
 d[['sample_row_id','feature_group','treatment','conversion']].to_sql('outcomes',conn,if_exists='replace',index=False)
 s.to_sql('scores',conn,if_exists='replace',index=False)
 z=pd.read_sql_query(sql,conn);assert len(z)==len(d) and z.sample_row_id.is_unique
 codes,groups=pd.factorize(z.feature_group);G=len(groups);N=len(z);t=z.treatment.to_numpy();y=z.conversion.to_numpy()
 def estimate(mask,scale):
  a=mask&(t==1);b=mask&(t==0);n1=a.sum();n0=b.sum();e1=y[a].sum();e0=y[b].sum();p1=e1/n1;p0=e0/n0
  v=np.zeros(N);v[a]=scale*(y[a]-p1)/n1;v[b]=-scale*(y[b]-p0)/n0
  psi=np.bincount(codes,weights=v,minlength=G);se=np.sqrt(G/(G-1)*np.dot(psi,psi));effect=scale*(p1-p0)
  return dict(effect=effect,se=se,low=effect-1.96*se,high=effect+1.96*se,treated_n=int(n1),control_n=int(n0),treated_events=int(e1),control_events=int(e0)),psi
 base,bpsi=estimate(np.ones(N,dtype=bool),1);rows=[];diffs=[];selected=[]
 for q in Q:
  k=int(N*q);coverage=k/N;cache={}
  for strategy in ['propensity','uplift']:
   mask=z[strategy+'_rank'].to_numpy()<=k;est,psi=estimate(mask,coverage);cache[strategy]=(est,psi)
   rows.append(dict(split=split,strategy=strategy,coverage=q,actual_coverage=coverage,**est))
   sel=z.loc[mask,['treatment','conversion']].copy();sel['strategy']=strategy;sel['coverage']=q;selected.append(sel)
  rows.append(dict(split=split,strategy='random_expected',coverage=q,actual_coverage=coverage,**{a:b*coverage if a in ['effect','se','low','high'] else b for a,b in base.items()}))
  for other in ['propensity','random_expected']:
   a,pa=cache['uplift'];b,pb=cache['propensity'] if other=='propensity' else ({'effect':base['effect']*coverage},bpsi*coverage)
   delta=a['effect']-b['effect'];se=np.sqrt(G/(G-1)*np.sum((pa-pb)**2))
   diffs.append(dict(split=split,comparison='uplift_minus_'+other,coverage=q,difference=delta,se=se,low=delta-1.96*se,high=delta+1.96*se))
 pd.concat(selected).to_sql('selected',conn,if_exists='replace',index=False)
 pd.read_sql_query(sql_counts,conn).to_csv(O/f'{split}_sql_counts.csv',index=False)
 result=pd.DataFrame(rows);diff=pd.DataFrame(diffs)
 result.to_csv(O/f'{split}_strategy_results.csv',index=False);diff.to_csv(O/f'{split}_paired_comparisons.csv',index=False)
 assert np.ptp(result.loc[result.coverage==1,'effect'])<1e-12
 fig,ax=plt.subplots(figsize=(8,5))
 for strategy,g in result.groupby('strategy'):ax.errorbar(g.coverage*100,g.effect*10000,yerr=1.96*g.se*10000,marker='o',capsize=3,label=strategy)
 ax.set(xlabel='Coverage (%)',ylabel='Incremental conversions / 10,000 candidates',title=f'{split}: pointwise 95% intervals');ax.legend();fig.tight_layout();fig.savefig(O/f'{split}_strategy_curve.png',dpi=160);plt.close(fig)
 print(split,diff.to_string(index=False),flush=True)
 return result,diff,set(groups)

val,vd,vg=evaluate('validation')
test,td,tg=evaluate('test')
trg=set(pd.read_csv(D/'train.csv.gz',usecols=['feature_group'],dtype=str).feature_group)
assert not vg.intersection(tg) and not trg.intersection(vg|tg)
scenarios=[]
for _,r in test.iterrows():
 for margin in [20,50,100]:
  for cost in [.01,.05,.10,.20]:
   scenarios.append(dict(strategy=r.strategy,coverage=r.coverage,margin_assumption=margin,cost_assumption=cost,profit_per_10000=10000*(r.effect*margin-r.actual_coverage*cost),lower_profit_per_10000=10000*(r.low*margin-r.actual_coverage*cost),break_even_cost=r.effect*margin/r.actual_coverage))
pd.DataFrame(scenarios).to_csv(O/'profit_scenarios.csv',index=False)
sizes=[]
for rel in [.1,.2,.3]:
 p0=.003;p1=p0*(1+rel);p=(p0+p1)/2;n=int(np.ceil((norm.ppf(.975)*np.sqrt(2*p*(1-p))+norm.ppf(.8)*np.sqrt(p0*(1-p0)+p1*(1-p1)))**2/(p1-p0)**2))
 sizes.append(dict(baseline_assumption=p0,relative_mde=rel,n_per_arm=n,total_two_arms=2*n))
pd.DataFrame(sizes).to_csv(O/'experiment_sample_sizes.csv',index=False)
manifest=dict(python=platform.python_version(),pandas=pd.__version__,numpy=np.__version__,sklearn=sklearn.__version__,checks=['validation scores reproduced','SQL join cardinality verified','100% policies coincide','all split feature groups disjoint'],model_sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (R/'models').glob('*.joblib')})
(O/'run_manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8');conn.close();print('COMPLETE',flush=True)
