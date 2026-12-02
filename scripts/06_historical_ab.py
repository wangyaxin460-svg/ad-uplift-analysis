# -*- coding: utf-8 -*-
"""Retrospective analysis of REAL Criteo treatment assignments. No simulation."""
from pathlib import Path
import json, sqlite3
import numpy as np
import pandas as pd
from scipy.stats import norm
R=Path(__file__).resolve().parents[1]; D=R/'data'/'processed'; O=R/'outputs'
spec={'source':'Criteo uplift v2.1 actual processed records','analysis_type':'retrospective historical randomized-advertising benchmark',
 'A':'treatment=0: prevented from targeting','B':'treatment=1: eligible for targeting, regardless of actual exposure',
 'primary':'conversion','secondary':'visit','principle':'retain original assignment; ITT-style comparison in released sample',
 'not_new_experiment':True,'prior_test_access':True,'srm':'not calculated: original planned allocation and experiment IDs unavailable',
 'limitations':'nonuniform privacy subsampling; pooled experiments; cannot recover original causal effect or original randomization audit'}
(O/'historical_ab_specification.json').write_text(json.dumps(spec,ensure_ascii=False,indent=2),encoding='utf-8')
sql='''-- REAL historical records, retain original treatment assignment.
SELECT treatment,COUNT(*) AS records,SUM(conversion) AS conversions,
AVG(1.0*conversion) AS conversion_rate,SUM(visit) AS visits,
AVG(1.0*visit) AS visit_rate,SUM(exposure) AS exposures
FROM historical_users GROUP BY treatment ORDER BY treatment;'''
(R/'sql'/'09_historical_ab.sql').write_text(sql,encoding='utf-8')
rows=[]
for split in ['train','test']:
 d=pd.read_csv(D/f'{split}.csv.gz',usecols=['feature_group','treatment','conversion','visit','exposure'],dtype={'feature_group':str})
 with sqlite3.connect(':memory:') as conn:
  d.to_sql('historical_users',conn,index=False)
  counts=pd.read_sql_query(sql,conn)
 counts.to_csv(O/f'{split}_historical_ab_counts.csv',index=False)
 n=counts.set_index('treatment').records
 assert n.sum()==len(d)
 for outcome in ['conversion','visit']:
  rates=d.groupby('treatment')[outcome].mean();effect=rates[1]-rates[0]
  contribution=np.where(d.treatment.eq(1),(d[outcome]-rates[1])/n[1],-(d[outcome]-rates[0])/n[0])
  group=pd.Series(contribution).groupby(d.feature_group).sum();G=len(group)
  se=np.sqrt(G/(G-1)*np.square(group).sum())
  rows.append(dict(split=split,outcome=outcome,control_rate=rates[0],treated_rate=rates[1],difference=effect,se=se,ci_low=effect-1.96*se,ci_high=effect+1.96*se,pvalue=2*norm.sf(abs(effect/se))))
 # Exposure comparison is a diagnostic, not a causal estimate.
 d.groupby('exposure').agg(records=('conversion','size'),conversions=('conversion','sum'),conversion_rate=('conversion','mean')).to_csv(O/f'{split}_exposure_descriptive_only.csv')
res=pd.DataFrame(rows);res.to_csv(O/'historical_ab_effects.csv',index=False)
# Reconcile retrospective test analysis with the existing all-user policy benchmark.
policy=pd.read_csv(O/'test_strategy_results.csv')
all_policy=policy[(policy.strategy=='uplift')&(policy.coverage==1)].iloc[0]
actual=res[(res.split=='test')&(res.outcome=='conversion')].iloc[0]
np.testing.assert_allclose(actual.difference,all_policy.effect,atol=1e-12)
np.testing.assert_allclose(actual.se,all_policy.se,atol=1e-12)
view=res.copy()
for c in ['control_rate','treated_rate','difference','se','ci_low','ci_high']:view[c]*=100
body='''<h1>真实历史广告 A/B 实验回溯分析</h1><p>本模块使用真实Criteo公开记录，没有生成随机转化或重新分组。它是已有项目整体效果分析的规范化整理，不是新增的线上实验。</p>
<h2>为什么项目需要A/B分析</h2><p>投放人群转化率高，并不能说明广告带来增量：用户可能本来就会转化。按原处理分组比较，先回答“广告分组与转化有多少差异”；随后的人群策略分析回答“有限预算优先覆盖谁”。没有对照组，购买概率预测无法区分自然转化和广告增量。</p>
<h2>实验定义</h2><p>A为原始treatment=0，B为treatment=1。B包括实际未曝光记录，不按exposure重新分组。主指标为conversion，次指标visit，分母为各原分组全部记录。测试集此前已评估，本分析是同一冻结结果的回溯整理，不是第二份独立验证。95%区间为按特征组合聚类的逐点正态区间；p值只作公开样本描述性推断。</p>
<h2>真实数据结果</h2><p>下表发生率以百分数表示，差异和区间以百分点表示；p值未乘100。</p>'''+view.to_html(index=False,float_format=lambda x:f'{x:.6g}')+'''
<h2>如何衔接投放策略</h2><p>独立测试20%覆盖：随机期望2.02、购买倾向8.94、增量排序8.06次增量转化/万候选记录。这里不是三组真实策略实验，而是在保留原广告分组的数据上离线比较固定选人规则。当前增量模型不优于购买倾向，不支持直接替换。线上B/C策略实验仍应另行随机执行。</p>
<h2>为何不做伪SRM检验</h2><p>不知道各原始实验预设分流比例，也缺少实验标识。不能将观察到的约85:15当成预设比例，更不能强行按50:50做SRM。缺失信息登记为不可验证，特征SMD只是可比性诊断。</p>
<h2>解释边界</h2><p>原数据经过非均匀隐私抽样并汇集多个实验；区间不包含这种系统性偏差。因此不能将结果还原为原广告主真实ITT效应、真实ROI或已上线提升。exposure_descriptive_only文件仅展示按曝光状态分组的描述统计，用于解释为何实际曝光比较存在选择偏差，不把它作为处理效果。</p>'''
doc='<html lang="zh-CN"><meta charset="utf-8"><style>body{font:16px/1.7 sans-serif;max-width:1100px;margin:40px auto}table{border-collapse:collapse;font-size:13px}td,th{padding:8px;border:1px solid #ddd}h1,h2{color:#144b63}</style>'+body+'</html>'
(O/'historical_ab_report.html').write_text(doc,encoding='utf-8')
print(res.to_string(index=False));print('CHECK PASSED: historical A/B matches frozen test benchmark')
