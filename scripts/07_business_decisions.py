# -*- coding: utf-8 -*-
"""Exploratory real-record business diagnostics; no newly randomized experiment."""
from pathlib import Path
import json, sqlite3
import numpy as np
import pandas as pd
from scipy.stats import norm
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
R=Path(__file__).resolve().parents[1];D=R/'data'/'processed';O=R/'outputs'
protocol={'status':'EXPLORATORY: original test already accessed','new_online_experiment':False,
 'rings':[[0,.1],[.1,.2],[.2,.3],[.3,.5],[.5,1]],
 'uncertainty':'feature-group clustered; Bonferroni familywise 95% within each split for ten ring estimates; four disagreement estimates in separate family',
 'economic_assumptions':{'contribution_per_conversion':[20,50,100],'cost_per_selected_record':[.01,.05,.1,.2]},
 'interpretation':'historical benchmark, pooled privacy-transformed experiments; no actual ecommerce order value or causal profit'}
(O/'business_diagnostics_protocol.json').write_text(json.dumps(protocol,indent=2),encoding='utf-8')
rank_sql='''WITH j AS (
 SELECT o.*,s.p1,s.uplift_score FROM outcomes o
 JOIN scores s ON o.sample_row_id=s.sample_row_id
)
SELECT *,ROW_NUMBER() OVER(ORDER BY p1 DESC,sample_row_id) AS p_rank,
 ROW_NUMBER() OVER(ORDER BY uplift_score DESC,sample_row_id) AS u_rank
FROM j ORDER BY sample_row_id;'''
sql='''SELECT analysis,strategy,segment,treatment,COUNT(*) AS records,
 SUM(conversion) AS conversions,AVG(1.0*conversion) AS conversion_rate
 FROM segment_members GROUP BY analysis,strategy,segment,treatment
 ORDER BY analysis,strategy,segment,treatment;'''
(R/'sql'/'10_business_segments.sql').write_text('-- Execute ranking first, then aggregate Python-materialized membership.\n'+rank_sql+'\n'+sql,encoding='utf-8')
ring_rows=[];dis_rows=[]
for split in ['validation','test']:
 d=pd.read_csv(D/f'{split}.csv.gz',usecols=['sample_row_id','feature_group','treatment','conversion'],dtype={'feature_group':str})
 s=pd.read_csv(D/f'{split}_scores.csv.gz',usecols=['sample_row_id','p1','uplift_score'])
 with sqlite3.connect(D/'business_diagnostics.sqlite') as conn:
  d.to_sql('outcomes',conn,if_exists='replace',index=False);s.to_sql('scores',conn,if_exists='replace',index=False)
  z=pd.read_sql_query(rank_sql,conn)
  assert len(z)==len(d) and z.sample_row_id.is_unique
  n=len(z);t=z.treatment.to_numpy();y=z.conversion.to_numpy();codes,groups=pd.factorize(z.feature_group);G=len(groups)
  members=[]
  def estimate(mask,family):
   a=mask&(t==1);b=mask&(t==0);n1=a.sum();n0=b.sum();e1=y[a].sum();e0=y[b].sum()
   assert min(n1,n0)>0
   p1=e1/n1;p0=e0/n0;effect=p1-p0
   v=np.zeros(n);v[a]=(y[a]-p1)/n1;v[b]=-(y[b]-p0)/n0
   psi=np.bincount(codes,weights=v,minlength=G);se=np.sqrt(G/(G-1)*np.dot(psi,psi));critical=norm.ppf(1-.05/(2*family))
   return dict(records=int(mask.sum()),coverage=mask.mean(),treated_n=int(n1),control_n=int(n0),treated_events=int(e1),control_events=int(e0),treated_rate=p1,control_rate=p0,difference=effect,se=se,low=effect-critical*se,high=effect+critical*se,sparse_events=bool(min(e1,e0)<10))
  for strategy,col in [('propensity','p_rank'),('uplift','u_rank')]:
   prior_total=0
   for lo,hi in protocol['rings']:
    mask=(z[col].to_numpy()>int(lo*n))&(z[col].to_numpy()<=int(hi*n))
    label=f'{int(lo*100)}-{int(hi*100)}%';est=estimate(mask,10)
    ring_rows.append(dict(split=split,strategy=strategy,segment=label,**est));prior_total+=est['records']
    m=z.loc[mask,['treatment','conversion']].copy();m['analysis']='ring';m['strategy']=strategy;m['segment']=label;members.append(m)
   assert prior_total==n
  a=z.p_rank.to_numpy()<=int(.2*n);b=z.u_rank.to_numpy()<=int(.2*n)
  masks={'both':a&b,'propensity_only':a&~b,'uplift_only':b&~a,'neither':~a&~b}
  assert sum(m.sum() for m in masks.values())==n
  assert masks['propensity_only'].sum()==masks['uplift_only'].sum()
  for label,mask in masks.items():
   dis_rows.append(dict(split=split,strategy='20pct_overlap',segment=label,**estimate(mask,4)))
   m=z.loc[mask,['treatment','conversion']].copy();m['analysis']='overlap';m['strategy']='20pct_overlap';m['segment']=label;members.append(m)
  pd.concat(members).to_sql('segment_members',conn,if_exists='replace',index=False)
  counts=pd.read_sql_query(sql,conn);counts.to_csv(O/f'{split}_business_segment_counts.csv',index=False)
  for rr in [r for r in ring_rows+dis_rows if r['split']==split]:
   sub=counts[(counts.strategy==rr['strategy'])&(counts.segment==rr['segment'])].set_index('treatment')
   assert sub.loc[0,'conversions']==rr['control_events'] and sub.loc[1,'conversions']==rr['treated_events']
 print('completed real-record diagnostics:',split,flush=True)
rings=pd.DataFrame(ring_rows);dis=pd.DataFrame(dis_rows)
rings.to_csv(O/'marginal_audience_effects.csv',index=False);dis.to_csv(O/'policy_disagreement_effects.csv',index=False)
scenarios=[]
for _,r in rings.iterrows():
 for margin in [20,50,100]:
  for cost in [.01,.05,.1,.2]:
   lower=r.low*margin-cost;upper=r.high*margin-cost
   status='insufficient_events' if r.sparse_events else ('candidate_for_online_validation' if lower>0 else ('avoid_under_assumptions' if upper<0 else 'inconclusive'))
   scenarios.append(dict(split=r.split,strategy=r.strategy,segment=r.segment,margin_assumption=margin,cost_assumption=cost,profit_per_selected=r.difference*margin-cost,lower_profit_per_selected=lower,upper_profit_per_selected=upper,break_even_cost=r.difference*margin,status=status))
pd.DataFrame(scenarios).to_csv(O/'marginal_profit_decisions.csv',index=False)
fig,ax=plt.subplots(figsize=(9,5))
for offset,strategy in [(-.12,'propensity'),(.12,'uplift')]:
 g=rings[(rings.split=='test')&(rings.strategy==strategy)]
 ax.errorbar(np.arange(5)+offset,g.difference*100,yerr=(g.high-g.difference)*100,fmt='o',capsize=3,label=strategy)
ax.set_xticks(np.arange(5));ax.set_xticklabels(g.segment);ax.axhline(0,color='grey',lw=1)
ax.set(xlabel='Disjoint score percentile ring',ylabel='Treatment minus control (percentage points)',title='Exploratory marginal audience effects; adjusted intervals')
ax.legend();fig.tight_layout();fig.savefig(O/'marginal_audience_effects.png',dpi=150);plt.close(fig)
print(rings[(rings.split=='test')&(rings.strategy=='propensity')].to_string(index=False))
print(dis[dis.split=='test'].to_string(index=False))
