# -*- coding: utf-8 -*-
"""Real-record, non-temporal reach funnel; conditional rates are descriptive."""
from pathlib import Path
import sqlite3,base64
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
R=Path(__file__).resolve().parents[1];D=R/'data'/'processed';O=R/'outputs'
sql='''-- Non-temporal reach funnel, NOT page-view/cart/payment events.
WITH counts AS (
 SELECT treatment, COUNT(*) AS entrants,
 SUM(CASE WHEN visit=1 THEN 1 ELSE 0 END) AS visitors,
 SUM(CASE WHEN visit=1 AND conversion=1 THEN 1 ELSE 0 END) AS converters,
 SUM(CASE WHEN visit=0 AND conversion=1 THEN 1 ELSE 0 END) AS conversion_without_visit,
 SUM(CASE WHEN exposure=0 AND conversion=1 THEN 1 ELSE 0 END) AS conversion_without_exposure
 FROM funnel_users GROUP BY treatment
)
SELECT *, entrants-visitors AS no_visit_records,
 visitors-converters AS visit_without_conversion,
 1.0*visitors/NULLIF(entrants,0) AS visit_rate,
 1.0*converters/NULLIF(visitors,0) AS conversion_given_visit,
 1.0*converters/NULLIF(entrants,0) AS overall_conversion_rate
FROM counts ORDER BY treatment;'''
(R/'sql'/'12_reach_funnel.sql').write_text(sql,encoding='utf-8')
all_metrics=[];decompositions=[]
for split in ['train','validation','test']:
 d=pd.read_csv(D/f'{split}.csv.gz',usecols=['treatment','exposure','visit','conversion'])
 with sqlite3.connect(':memory:') as conn:
  d.to_sql('funnel_users',conn,index=False)
  g=pd.read_sql_query(sql,conn)
 assert g.conversion_without_visit.sum()==0,'Conversion not nested in visit: redefine funnel before reporting'
 np.testing.assert_allclose(g.visit_rate*g.conversion_given_visit,g.overall_conversion_rate,atol=1e-14)
 assert (g.no_visit_records+g.visit_without_conversion+g.converters==g.entrants).all()
 for _,r in g.iterrows():
  x=d[d.treatment==r.treatment]
  assert r.entrants==len(x) and r.visitors==x.visit.sum() and r.converters==x.conversion.sum()
 g.insert(0,'split',split);all_metrics.append(g)
 a,b=g.set_index('treatment').loc[0],g.set_index('treatment').loc[1]
 # Exact symmetric two-factor accounting identity, not causal mediation.
 visit_component=(b.visit_rate-a.visit_rate)*(a.conversion_given_visit+b.conversion_given_visit)/2
 conditional_component=(b.conversion_given_visit-a.conversion_given_visit)*(a.visit_rate+b.visit_rate)/2
 total=b.overall_conversion_rate-a.overall_conversion_rate
 np.testing.assert_allclose(visit_component+conditional_component,total,atol=1e-14)
 decompositions.append(dict(split=split,overall_difference=total,visit_rate_component=visit_component,conditional_rate_component=conditional_component,interpretation='descriptive accounting; NOT causal attribution'))
metrics=pd.concat(all_metrics,ignore_index=True);decomp=pd.DataFrame(decompositions)
metrics.to_csv(O/'funnel_metrics.csv',index=False);decomp.to_csv(O/'funnel_difference_decomposition.csv',index=False)
t=metrics[metrics.split=='test'];fig,axes=plt.subplots(1,3,figsize=(11,4))
for ax,col,title in zip(axes,['visit_rate','conversion_given_visit','overall_conversion_rate'],['Entry to visit','Visit to conversion (conditional)','Entry to conversion']):
 vals=t[col].to_numpy()*100;ax.bar(['Control','Treatment'],vals,color=['#6f889f','#168aa3']);ax.set_title(title,fontsize=10);ax.set_ylabel('Rate (%)');ax.set_ylim(0,max(vals)*1.2)
 for i,v in enumerate(vals):ax.text(i,v,f'{v:.3f}%',ha='center',va='bottom')
fig.suptitle('Real-record reach funnel: test sample (no event timing)');fig.tight_layout();fig.savefig(O/'funnel_rates.png',dpi=160);plt.close(fig)
show=t[['treatment','entrants','visitors','converters','no_visit_records','visit_without_conversion','visit_rate','conversion_given_visit','overall_conversion_rate']].copy()
show[['visit_rate','conversion_given_visit','overall_conversion_rate']]*=100
parts=decomp.copy();parts[['overall_difference','visit_rate_component','conditional_rate_component']]*=100
img=base64.b64encode((O/'funnel_rates.png').read_bytes()).decode()
body='''<h1>广告转化路径：真实记录统计漏斗</h1><p>全部入组记录 → 有访问记录 → 有转化记录。所有阶段来自真实字段；数据没有时间戳，不验证事件先后，也没有浏览、加购、支付等事件。conversion不能解释为支付订单。</p><h2>数据检查</h2><p>训练、验证、测试中conversion=1且visit=0的记录均为0，满足集合嵌套。存在未曝光而转化的记录（测试集722条），故曝光不是必经阶段，不放入主漏斗；这不表示广告没有作用。</p><h2>测试样本漏斗</h2><p>人数单位为记录数，发生率以百分数表示。流失仅表示观察字段中未发生下一阶段，不能解释为永久流失或明确放弃购买。</p>'''+show.to_html(index=False,float_format=lambda x:f'{x:.4f}')+'<img style="max-width:100%" src="data:image/png;base64,'+img+'">'+'''<h2>总体差异的算术拆解</h2><p>总转化率=访问率×访问后的转化率。使用对称二因子分解：访问项=(v1−v0)×(c1+c0)/2，条件转化项=(c1−c0)×(v1+v0)/2，两项之和等于总差。下表单位为百分点，不是因果贡献或机制证据。</p>'''+parts.to_html(index=False,float_format=lambda x:f'{x:.6f}')+'''<h2>如何支持业务决策</h2><p>访问率对应触达后的到访表现，访问后转化率帮助提出落地页、商品匹配或交易环节的待验证假设。数据没有这些页面和订单字段，不能据此诊断具体故障。下一步需接入详情页、加购、结算、支付事件及时间戳，按用户/会话去重并固定窗口；用新的随机实验验证落地页或投放策略。</p><p>访问是干预后的变量，筛选访问者会改变比较人群。访问后转化率的组间差异只是描述性指标，不能称为广告对购买意愿的独立因果效果。正式A/B主指标仍使用所有随机入组用户，不能改为只比较访问用户。本模块使用已查看数据，属于探索性诊断，不是新的独立验证。</p>'''
(O/'funnel_report.html').write_text('<html lang="zh-CN"><meta charset="utf-8"><style>body{font:16px/1.7 sans-serif;max-width:1200px;margin:40px auto;padding:20px}table{border-collapse:collapse;font-size:12px}td,th{padding:8px;border-bottom:1px solid #ddd}h1,h2{color:#144b63}</style>'+body+'</html>',encoding='utf-8')
print(show.to_string(index=False));print(parts.to_string(index=False));print('PASS: nesting, SQL/Python reconciliation, partition, product identity, decomposition identity')
