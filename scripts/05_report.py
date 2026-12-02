# -*- coding: utf-8 -*-
"""Build self-contained Chinese HTML report from saved results."""
from pathlib import Path
import base64, html, json, sqlite3
import pandas as pd
import numpy as np
R=Path(__file__).resolve().parents[1];O=R/'outputs'

# Recover missing balance artifacts from the original training table.
sql='\nUNION ALL\n'.join(f"SELECT '{f}' AS feature,treatment,COUNT(*) AS n,AVG({f}) AS mean_value,AVG({f}*{f}) AS mean_square FROM train_users GROUP BY treatment" for f in [f'f{i}' for i in range(12)])
(R/'sql'/'04_feature_balance.sql').write_text(sql,encoding='utf-8')
with sqlite3.connect(R/'data'/'processed'/'ad_uplift.sqlite') as c:b=pd.read_sql_query(sql,c)
b['variance']=(b.mean_square-b.mean_value**2).clip(lower=0)*b.n/(b.n-1)
c=b[b.treatment==0].set_index('feature');t=b[b.treatment==1].set_index('feature')
bal=pd.DataFrame({'control_mean':c.mean_value,'treated_mean':t.mean_value})
bal['smd']=(t.mean_value-c.mean_value)/np.sqrt((t.variance+c.variance)/2)
bal.to_csv(O/'train_feature_balance.csv',encoding='utf-8-sig')

test=pd.read_csv(O/'test_strategy_results.csv');val=pd.read_csv(O/'validation_strategy_results.csv')
diff=pd.read_csv(O/'test_paired_comparisons.csv')
p=diff[(diff.coverage==.2)&(diff.comparison=='uplift_minus_propensity')].iloc[0]
verdict='增量排序优于购买倾向排序' if p.low>0 else ('增量排序弱于购买倾向排序' if p.high<0 else '证据不足以确认增量排序优于购买倾向排序')
profit=pd.read_csv(O/'profit_scenarios.csv');sizes=pd.read_csv(O/'experiment_sample_sizes.csv')
def table(d):return d.to_html(index=False,float_format=lambda x:f'{x:.4f}',border=0)
def curve(split):return '<img alt="策略比较图" src="data:image/png;base64,'+base64.b64encode((O/f'{split}_strategy_curve.png').read_bytes()).decode()+'">'
def readable(d):
 x=d[['strategy','coverage','effect','low','high','control_events','treated_events']].copy()
 x[['effect','low','high']]*=10000
 return x.rename(columns={'strategy':'策略','coverage':'覆盖比例','effect':'每万候选记录增量转化','low':'区间下界','high':'区间上界','control_events':'对照转化数','treated_events':'处理转化数'})
parts=[f'<h1>广告投放增量评估与人群定向策略分析</h1><p>公开数据独立项目 · 2026-12-02 · 离线基准评估</p><h2>决策结论</h2><p><strong>{verdict}。</strong>预先固定的20%覆盖主比较中，增量排序相对于购买倾向排序每万候选记录的转化差为 {p.difference*10000:.3f}，配对95%区间为 [{p.low*10000:.3f}, {p.high*10000:.3f}]。结论来自独立测试集，不代表线上已实现收益。</p>',
 '<h2>业务问题与数据边界</h2><p>比较相同投放人数下，随机选择、购买倾向排序和增量排序的效果。数据来自 Criteo uplift v2.1，原文件13,979,592行；固定种子全文件20%伯努利抽样，得到2,798,345行。按12个匿名特征的组合分组划分训练1,678,950行、验证559,782行、测试559,613行。</p><p>原数据汇集多次实验且经过非均匀隐私抽样，不能还原真实广告效果。缺少实验标识、真实用户ID、价格和成本；匿名特征不能解释为人口画像。按特征组拆分更偏向新特征组合泛化评估。转化不等于支付订单。</p><p>来源：<a href="https://huggingface.co/datasets/criteo/criteo-uplift">Criteo官方数据</a>；Diemert等，A Large Scale Benchmark for Uplift Modeling，AdKDD 2018。数据许可CC BY-NC-SA 4.0；原数据不随报告重新分发。</p>',
 '<h2>方法与防止结果挑选</h2><p>StandardScaler + LogisticRegression，分别在处理组与对照组训练；购买倾向分数=p1，增量分数=p1-p0。仅使用f0–f11，排除结果、实际曝光和记录标识。保存模型重现既有验证评分；本轮不调参。覆盖档位和主比较写入evaluation_protocol.json后才开展评估。</p><p>SQL通过sample_row_id连接结果表与评分表，ROW_NUMBER按分数降序排序，以记录标识稳定处理并列。每档选择相同人数。覆盖率乘选中人群的处理/对照发生率差，报告每万候选记录的增量转化。随机基线为覆盖率乘全体差异的期望值，而非一次随机抽样；其事件数列为全体基线估计所用事件数。</p><p>不确定性使用按特征组聚类的影响函数标准误；策略差异使用配对计算，保留重叠人群协方差。区间条件于已训练模型和当前评分/选人规则，不包含重训波动和排序阈值的不确定性。各档区间为逐点区间，不是同时置信带；除预定20%主比较外，其余比较为描述性。上述比较依赖组间可比假设，不能用低SMD消除隐私抽样偏差。</p>',
 '<h2>验证集策略表现</h2>'+curve('validation')+table(readable(val)),
 '<h2>独立测试结果</h2>'+curve('test')+table(readable(test)),
 '<h2>配对差异（每万候选记录）</h2>'+table(diff.assign(difference=diff.difference*10000,se=diff.se*10000,low=diff.low*10000,high=diff.high*10000)),
 '<h2>经济情景：收益而非真实ROI</h2><p>增量利润=N×[总体增量转化率×单次转化贡献毛利−覆盖比例×每名入选用户平均成本]。贡献毛利20/50/100、成本0.01/0.05/0.10/0.20均是假设货币单位，不能与真实人民币收入混用。成本按入选用户计，不是每次曝光价格。profit_scenarios.csv保留全部情景。下界利润仅传播转化估计误差，不覆盖成本和毛利假设风险；不根据测试结果挑选最优覆盖比例后再声称得到无偏验证。</p>'+table(profit[(profit.margin_assumption==50)&(profit.cost_assumption==.1)]),
 '<h2>建议的线上验证</h2><p>主实验：在全体合格用户中随机分为B（购买倾向）和C（增量排序），各自覆盖20%，保持可比预算、创意、竞价和频控。按所有随机入组用户计算主指标转化率，次指标为单用户贡献净收益。以用户为随机单位，固定分组，监控跨组污染、分流比例、实际成本和频次。新增不投放A组可评估绝对增量，但须另分配样本，不能直接套用两组总样本量。</p><p>下表为规划示例：假设主指标基准率0.3%、双侧α=0.05、功效80%，并非从本项目推出真实线上基准。正式上线需用策略级真实基准和最小有业务价值的差异重算。周期=所需总样本/每日合格独立用户数，并覆盖业务周期、等待固定转化窗口成熟。预先约定分析日；不因每日查看显著性提前结束。只保留一个主比较，其他比较明确探索性。</p>'+table(sizes),
 '<h2>局限与后续改进</h2><p>训练对照组仅491次转化，验证对照组148次，增量估计可能不稳定。较高AUC只证明预测排序能力，不能证明增量策略有效。建议未来增加对照事件、比较更灵活的模型并在新的独立数据评估；本轮不根据测试表现继续修改模型。特征相同不证明同一用户，聚类仅为敏感性处理。并列分数按记录标识打破的实现已固定，线上宜用预先固定、与结果无关的用户哈希。</p>',
 '<h2>复现与成果位置</h2><p>保留原notebooks、models及数据。scripts/03_train_baselines.py为原建模Notebook导出的脚本；scripts/04_evaluate.py运行冻结策略评估；scripts/05_report.py生成本报告和补齐平衡表。sql/07与08展示真实JOIN、窗口排序与分组统计。outputs/run_manifest.json记录环境版本、模型哈希及核验结果。重跑04会刷新评估数据库和同名评估结果；无需重新训练模型。</p>']
doc='<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>广告增量分析报告</title><style>body{font:16px/1.7 "Microsoft YaHei",sans-serif;max-width:1100px;margin:40px auto;padding:0 24px;color:#183047}h1,h2{color:#144b63}table{border-collapse:collapse;width:100%;font-size:13px;margin:20px 0}th,td{padding:8px;border-bottom:1px solid #ddd;text-align:right}th{background:#e7f0f5}img{max-width:100%}p{margin:16px 0}@media print{body{margin:0}h2{break-after:avoid}table{font-size:10px}}</style>'+''.join(parts)+'</html>'
(O/'project_report.html').write_text(doc,encoding='utf-8')
guide='''广告增量项目运行说明
1. 原始数据准备：notebooks/01_data_understanding.ipynb。
2. SQL与基础效果：notebooks/02_sql_analysis.ipynb。
3. 已有模型无需重训。需要重训时：python scripts/03_train_baselines.py。
4. 冻结模型评估：python scripts/04_evaluate.py。
5. 报告生成：python scripts/05_report.py。
先在Anaconda环境安装/确认numpy pandas scipy scikit-learn matplotlib joblib IPython；确切版本见outputs/run_manifest.json。
从项目根目录运行。不要在重训后将本次测试集再称为完全未见数据；若更换方案，应另留新评估数据。
主要入口：outputs/project_report.html。所有CSV是可审查分析结果，非真实经营收入。
SQL 07依赖评估脚本创建的outcomes/scores表；SQL 08依赖selected表。评估数据库最终保留测试集表，验证集汇总单独保存CSV。
各结果effect/low/high为每名候选记录的增量转化概率；乘10000为每万候选记录的转化差。coverage为预定比例，actual_coverage为取整后实际比例。
特征平衡SQL/CSV已补导出。保留已有Notebook，不覆盖原始数据和模型。
'''
(R/'README.txt').write_text(guide,encoding='utf-8')
print(verdict, p.to_dict(),flush=True)
