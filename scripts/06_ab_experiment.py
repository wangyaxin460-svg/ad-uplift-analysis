# -*- coding: utf-8 -*-
"""Synthetic two-arm experiment; NOT an executed advertising experiment."""
from pathlib import Path
import json, sqlite3
import numpy as np
import pandas as pd
from scipy.stats import norm, chisquare
R=Path(__file__).resolve().parents[1]; O=R/'outputs'; D=R/'data'/'processed'
O.mkdir(parents=True,exist_ok=True); D.mkdir(parents=True,exist_ok=True)
seed=20261202; rng=np.random.default_rng(seed)
p_a=.003; p_b=.0033; alpha=.05; power=.8
avg=(p_a+p_b)/2
n=int(np.ceil((norm.ppf(1-alpha/2)*np.sqrt(2*avg*(1-avg))+norm.ppf(power)*np.sqrt(p_a*(1-p_a)+p_b*(1-p_b)))**2/(p_b-p_a)**2))
protocol={'data_type':'SYNTHETIC / 模拟数据','seed':seed,'arms':{'A':'existing policy (conceptual)','B':'candidate policy (conceptual)'},'allocation':[.5,.5],'assumed_rates':[p_a,p_b],'alpha':alpha,'power':power,'n_per_arm_target':n,'primary':'ITT conversion rate difference B-A','analysis':'fixed horizon; two-sided; no optional stopping','note':'Rates are invented assumptions, NOT fitted policy outcomes. This does not prove uplift beats propensity.'}
(O/'ab_simulation_protocol.json').write_text(json.dumps(protocol,ensure_ascii=False,indent=2),encoding='utf-8')
arm=rng.integers(0,2,size=2*n)
y=rng.binomial(1,np.where(arm==1,p_b,p_a))
d=pd.DataFrame({'user_id':np.arange(2*n),'arm':np.where(arm==1,'B','A'),'conversion':y})
assert d.user_id.is_unique and d.conversion.isin([0,1]).all()
sql='''-- SYNTHETIC records; primary analysis includes every randomized user (ITT).
SELECT arm,COUNT(*) AS users,COUNT(DISTINCT user_id) AS unique_users,
 SUM(conversion) AS conversions,AVG(1.0*conversion) AS conversion_rate
FROM ab_users GROUP BY arm ORDER BY arm;'''
(R/'sql'/'09_ab_experiment.sql').write_text(sql,encoding='utf-8')
with sqlite3.connect(D/'ab_simulation.sqlite') as conn:
 d.to_sql('ab_users',conn,if_exists='replace',index=False)
 g=pd.read_sql_query(sql,conn).set_index('arm')
assert g.users.sum()==2*n
na,nb=g.loc['A','users'],g.loc['B','users'];pa,pb=g.loc['A','conversion_rate'],g.loc['B','conversion_rate']
delta=pb-pa;se=np.sqrt(pa*(1-pa)/na+pb*(1-pb)/nb)
pooled=g.conversions.sum()/g.users.sum();z=delta/np.sqrt(pooled*(1-pooled)*(1/na+1/nb))
srm=chisquare(g.users.to_numpy(),f_exp=np.array([n,n]))
result={'data_type':'SYNTHETIC','users':int(2*n),'srm_pvalue':float(srm.pvalue),'difference':delta,'ci_low':delta-1.96*se,'ci_high':delta+1.96*se,'two_sided_pvalue':2*norm.sf(abs(z)),'relative_lift':delta/pa}
g.to_csv(O/'ab_simulation_group_metrics.csv');pd.DataFrame([result]).to_csv(O/'ab_simulation_result.csv',index=False)
assert abs((d[d.arm=='B'].conversion.mean()-d[d.arm=='A'].conversion.mean())-delta)<1e-12
print(json.dumps(result,indent=2))
