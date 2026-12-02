# -*- coding: utf-8 -*-
from pathlib import Path
import base64
import pandas as pd
R=Path(__file__).resolve().parents[1];O=R/'outputs'
rings=pd.read_csv(O/'marginal_audience_effects.csv');overlap=pd.read_csv(O/'policy_disagreement_effects.csv');sc=pd.read_csv(O/'marginal_profit_decisions.csv')
def tab(d):return d.to_html(index=False,float_format=lambda x:f'{x:.5f}',border=0)
def effect_table(d):
 x=d[['strategy','segment','records','treated_events','control_events','difference','low','high','sparse_events']].copy()
 x[['difference','low','high']]*=100
 return tab(x)
img=base64.b64encode((O/'marginal_audience_effects.png').read_bytes()).decode()
sections=['''<h1>电商广告预算：从效果分析到经营决策</h1><p>真实公开数据探索性诊断 + 待执行线上实验方案。无模拟实验结果、无虚构订单或实际经营收益。</p>
<h2>执行摘要</h2><p>现有真实广告分组支持发布样本中的正向总体转化差异；20%覆盖下购买倾向基线优于当前增量模型。新增分层分析发现，后续覆盖人群转化事件稀疏，不能仅凭累计曲线认为扩量值得。建议保留简单基线作为后续实验参照，补齐真实成本、毛利和分流信息，再决定是否启动扩量实验。</p>
<h2>三个具体业务问题</h2><ol><li>新增预算是否买到了额外转化？拆解互斥的边际覆盖区间。</li><li>增量模型为何没有胜过基线？定位两种策略选人交集与分歧。</li><li>什么条件下扩量或停止？以边际贡献利润及数据质量门槛形成规则。</li></ol>
<h2>证据等级</h2><p>本轮已知测试表现，全部新增分析均为探索性，不是新预注册实验。模型和原始treatment没有改变；没有另造标签。区间按特征组聚类，并对每数据集10个区间做Bonferroni校正；4个选人分歧组另成一族。任一组转化事件少于10时标记稀疏，正态区间只作诊断，不能用来宣称稳健显著。</p>''',
 '<h2>边际覆盖：测试样本诊断</h2><p>difference/low/high单位为百分点。每行是互斥人群自己的转化率差，不是累计策略效果。</p>'+effect_table(rings[rings.split=='test'])+'<img style="max-width:100%" src="data:image/png;base64,'+img+'">',
 '''<p>购买倾向的20%—30%人群只有处理组21次、对照组5次转化；点估计为负且区间跨0，不支持认定扩量有效，也不证明该人群真实受害。10%—20%人群虽有正点估计，对照仅6次转化，同样需要更充分数据。</p><p>累计估计是选中人群两组各自发生率差；各分层两组比例不完全相同。因此累计结果之差不等于互斥边际人群效果，不能从累计曲线直接减出新增用户收益。本项目保留两种口径，分别回答不同问题，不强行拼成可加总的因果利润。</p>''',
 '<h2>20%选人分歧诊断</h2>'+effect_table(overlap[overlap.split=='test'])+'''<p>两策略各自独选15,754条记录；只被购买倾向选择的人群处理组51次转化，只被增量选择的人群处理组11次转化，各自对照仅3次。该差异定位了值得复核的人群，但数据稀疏，不能据此编造具体用户画像或认定单一原因。</p>''',
 '<h2>经营门槛：明确哪些是假设</h2><p>每新增入选记录的情景利润=分层转化率差×每转化贡献毛利−每入选记录成本。以下仅展示毛利50、成本0.10的假设货币单位，绝非真实订单收入。区间下界仍正且事件充分，仅表示可进入线上验证；其余标记证据不足或不适用。全部情景见marginal_profit_decisions.csv。</p>'+tab(sc[(sc.split=='test')&(sc.margin_assumption==50)&(sc.cost_assumption==.1)]),
 '''<h2>真实线上实验的必要性</h2><p>历史数据不能直接回答预算扩大后的竞争、竞价、频次和真实利润变化。可考虑用购买倾向20%覆盖对比30%覆盖，但须先通过真实经济门槛。该设计允许扩大预算，主指标是全体随机入组用户的净贡献利润，不是等预算算法赛跑。若企业要求等预算，另设计同覆盖的策略实验。</p><p>固定用户随机分组、模型版本、转化与退款成熟窗口；先将订单/退款/成本各自聚合到用户，再关联实验分配。按ITT分析，既包括没曝光也包括没购买的用户。SQL模板仅面向尚未接入的真实企业表，已用技术测试验证一对多不会重复计数，不能当作已完成的生产实验。</p>
<h2>从实验到行动</h2><ul><li>分流或日志异常：停止解读、修复数据。</li><li>成本或用户体验突破预设安全阈值：暂停投放，不据此伪造统计结论。</li><li>成熟利润区间下界超过预设业务门槛且护栏通过：经审批分阶段扩量。</li><li>利润区间上界为负：不扩量或回滚。</li><li>证据不足：保留基线，计算继续实验的价值，另立协议而非延长到显著。</li></ul>
<h2>闭环边界</h2><p>已完成离线分析和可执行决策方案；生产部署、真实订单成本接入、在线随机实验和上线后经营复盘尚未发生。完整执行协议见notes/ecommerce_experiment_plan.md，SQL模板见sql/11_online_experiment_metrics_template.sql。</p>''']
doc='<html lang="zh-CN"><meta charset="utf-8"><style>body{font:16px/1.7 sans-serif;max-width:1200px;margin:40px auto;padding:20px;color:#183047}table{border-collapse:collapse;font-size:12px;display:block;overflow:auto}th,td{padding:7px;border-bottom:1px solid #ddd}h1,h2{color:#144b63}</style>'+''.join(sections)+'</html>'
(O/'ecommerce_decision_report.html').write_text(doc,encoding='utf-8')
print('Business report generated')
