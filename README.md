# 广告投放增量评估与 A/B 实验分析

基于 Criteo 公开广告实验数据，用 **SQL + Python** 比较随机投放、购买倾向排序和增量排序，并通过独立测试集评估策略。使用原始广告分组完成 **真实历史 A/B 实验回溯分析**，建立从广告增量评估到人群策略选择的完整证据链。

> **项目性质：公开数据独立分析项目。**离线策略结果不是线上经营成果；A/B模块使用真实公开实验记录，属于回溯分析；没有自行执行线上实验，也没有将离线策略比较冒充策略间的随机实验。

## 业务问题

在相同投放覆盖人数下，应该优先选择“更可能转化的人”，还是“预测更容易被广告影响的人”？策略效果是否足以覆盖成本，又该如何设计线上验证？

## 核心结果

独立测试集为 **559,613 条记录**。在预先固定的 **20% 覆盖率**下：

| 策略 | 每万候选记录的估计增量转化 |
|---|---:|
| 随机投放的期望基线 | 2.02 |
| 购买倾向排序 | 8.94 |
| 增量排序 | 8.06 |

增量排序相对购买倾向排序的差异为 **−0.88 次/万名候选记录**，配对 95% 区间为 **[−1.58, −0.17]**。本轮没有证据支持用该增量模型替换购买倾向基线，反而在预定主比较下观察到较弱表现。未根据测试结果重新调参。

![独立测试策略曲线](outputs/test_strategy_curve.png)

区间是条件于已训练模型与当前选人规则的逐点区间，不包含模型重训不确定性。曲线区间重叠不等于配对差异不显著；配对分析保留了两种策略选中人群的重叠相关性。

## 电商经营决策扩展

新增模块把项目连接到“预算是否扩量、为什么不换模型、如何在线验证”的实际决策。使用真实历史记录，不生成新的实验标签。

| 分析 | 回答的问题 | 证据边界 |
|---|---|---|
| 互斥评分分位人群 | 新增10%覆盖值得投吗？ | 测试集已看过，属探索性；稀少事件单独标记 |
| 20%选人交集与分歧 | 两种模型到底在哪些记录上有差异？ | 不把匿名特征编造成用户画像 |
| 边际利润与盈亏平衡 | 成本上升后哪些人群不值得覆盖？ | 成本/贡献毛利为情景假设 |
| 真实线上扩量协议 | 如何检验20%覆盖扩大到30%？ | 方案待执行，不宣称已上线 |
| 用户级订单/成本SQL | 如何防止一对多JOIN放大利润？ | 企业数据接入模板，非Criteo已有表 |

新发现：购买倾向20%—30%人群在测试样本只有处理组21次、对照组5次转化，差异区间跨0；累计曲线好看不代表边际扩量有效。两种模型各自独选15,754条记录，其对照转化各仅3次，不能据此做强因果归因。

分层区间按每个数据集10项进行Bonferroni校正；分歧分析另按4项校正。校正不能消除事后分析偏差，也不能让稀疏事件的正态近似变可靠。累计估计与互斥分层估计使用不同权重，累计曲线之差不直接等于边际区间效果。

- [电商决策报告](outputs/ecommerce_decision_report.html)（下载后浏览器打开）
- [完整线上实验与运营执行方案](notes/ecommerce_experiment_plan.md)
- [真实人群分层结果](outputs/marginal_audience_effects.csv)
- [选人分歧结果](outputs/policy_disagreement_effects.csv)
- [边际利润决策表](outputs/marginal_profit_decisions.csv)
- [企业实验指标SQL模板](sql/11_online_experiment_metrics_template.sql)

复现扩展（先完成原模型和策略评估）：

```bash
python scripts/07_business_decisions.py
python scripts/check_online_sql.py
python scripts/08_business_report.py
```

SQL检查使用极小技术夹具验证多订单、多退款、多成本、零订单用户及观察窗口，不作为任何业务实验结果。**闭环是历史分析→离线策略→经营门槛→线上执行方案；真实部署与线上经营反馈仍待执行。**

## 转化路径与统计漏斗

新增真实记录漏斗：**全部入组记录 → 有访问 → 有转化**，输出各阶段人数、阶段发生率和未进入下一阶段的记录数。三份数据均满足“转化记录属于访问记录”的集合关系。存在未曝光也转化的记录，因此曝光不作为必经阶段。

没有时间戳，属于非时序的统计漏斗，不是浏览—加购—支付漏斗。访问后转化率涉及干预后筛选，仅作描述，不能据此判断独立因果效果。总转化差异的二因子拆解只是算术诊断，不是因果归因。

```bash
python scripts/09_funnel_analysis.py
```

- [统计漏斗报告](outputs/funnel_report.html)
- [各阶段指标](outputs/funnel_metrics.csv)
- [差异拆解](outputs/funnel_difference_decomposition.csv)
- [漏斗SQL](sql/12_reach_funnel.sql)

![漏斗发生率](outputs/funnel_rates.png)

## 数据来源与划分

- 来源：[Criteo 官方数据集](https://huggingface.co/datasets/criteo/criteo-uplift)，文件 `criteo-research-uplift-v2.1.csv.gz`。
- 全量 13,979,592 行，按固定种子在全文件逐行做 20% 伯努利抽样，保留 2,798,345 行。
- 12 个匿名特征 `f0`–`f11`；处理标记 `treatment`，结果 `conversion` / `visit`，实际曝光 `exposure`。
- 按相同特征组合分组拆分：训练 1,678,950 行、验证 559,782 行、测试 559,613 行，防止同一特征组跨集合。
- 原数据、用户级派生数据、SQLite 数据库和序列化模型不上传 GitHub；请自行下载原数据并遵守数据许可。

原数据由多次实验汇集并经过非均匀隐私抽样，不能还原真实广告主增量水平。无真实用户标识、成本及毛利，转化不能擅自解释为支付订单。

## 分析方法

1. **质量检查**：缺失、非法标签、无穷值、重复特征及分组数量；SQL/Python 对账。
2. **整体效果**：处理组和对照组发生率差、置信区间、特征 SMD、按特征组聚类的敏感性检查。
3. **模型**：StandardScaler + 正则化逻辑回归；分别拟合处理组和对照组，得到 `p1`、`p0`，以 `p1-p0` 作为 T-Learner 增量分数。模型输入不含实际曝光、访问、转化或ID。
4. **策略比较**：SQL JOIN 关联评分与结果，ROW_NUMBER 排序；固定 10%/20%/30%/50%/100% 覆盖档位，以20%为主比较。
5. **推断**：选中人群的组间差异乘覆盖率；配对聚类影响函数估计策略差异区间，随机基线使用其期望表现。
6. **经济分析**：成本与单次转化贡献毛利的假设情景、盈亏平衡成本；不宣称真实 ROI。

## 真实历史 A/B 实验回溯分析

### 必要性：先回答是否有增量，再回答投给谁

高购买概率可能来自自然转化。若仅预测购买而不使用广告对照组，就无法区分“本来会买”与“投放后额外转化”。因此先用原广告分组评估总体差异，再评估固定人群策略：

1. **历史A/B分析**：A=`treatment=0`（阻止定向投放），B=`treatment=1`（允许投放），保留原分组，包括B组未实际曝光者。
2. **指标**：主指标conversion，次指标visit；分母是各组全部记录，遵循按分配分析的ITT原则。发布样本经过处理，不能恢复原始业务ITT效应。
3. **统计**：SQL汇总真实记录；报告绝对差、相对业务解释、按特征组聚类的95%区间和描述性p值。
4. **策略衔接**：用同一处理/对照结构比较随机、购买倾向、增量排序的离线表现。现有数据没有随机分配这三种策略，不能称为三组线上A/B实验。

运行 `python scripts/06_historical_ab.py`。使用训练集整理已有整体结论，并与此前冻结测试结果对账；测试集已经打开过，本模块不是新的独立验证。相关输出：

- [历史A/B效果表](outputs/historical_ab_effects.csv)
- [历史A/B报告](outputs/historical_ab_report.html)（下载后打开）
- [真实实验SQL](sql/09_historical_ab.sql)
- [实验定义与不可验证项](outputs/historical_ab_specification.json)

**不做伪造的SRM检查**：缺少原实验预设分流比例和实验标识，不能用观察到的85:15反推设计比例，也不能按50:50检验。按exposure分组仅作描述性诊断，不作为因果效果。隐私抽样和实验汇集限制原始因果解释；显著不等于真实业务收益已得到证实。

新增模型若要替换现有策略，仍需未来真正在线随机比较两种策略；本仓库不会为获得显著性而模拟结果或重新分配真实标签。

## 项目结构

```text
notebooks/                  原始分步分析与学习记录
scripts/
  03_train_baselines.py      训练两个逻辑回归模型
  04_evaluate.py             冻结策略、SQL比较、独立测试与收益情景
  05_report.py               平衡检查补导出及HTML报告生成
  06_historical_ab.py        真实历史广告A/B回溯与冻结结果对账
sql/                        质量检查、指标、JOIN、窗口排序、A/B汇总
outputs/                    汇总CSV、图表、报告、协议和核验记录
requirements.txt            Python依赖
data/                       本地数据，Git忽略
models/                     本地模型，Git忽略
```

## 快速开始

推荐 Python 3.9，在项目根目录运行：

```bash
python -m venv .venv
# Windows PowerShell
.venv\Scripts\Activate.ps1
pip install -r requirements.txt

```

复现完整公开数据分析：

1. 在 `data/raw/` 放入上述官方CSV压缩文件。
2. 启动 Jupyter，从 `notebooks/` 目录依次执行 `01_data_understanding.ipynb`、`02_sql_analysis.ipynb`。Notebook路径假设当前工作目录是 `notebooks/`。
3. 执行以下命令：

```bash
python scripts/03_train_baselines.py
python scripts/04_evaluate.py
python scripts/05_report.py
python scripts/06_historical_ab.py
```

回溯分析脚本和评估脚本会刷新各自同名结果及派生数据库；原始数据不修改。完整分析需要原数据及足够内存/磁盘，仓库内汇总结果可直接阅读。环境与模型哈希见 [运行记录](outputs/run_manifest.json)。若更换模型，当前测试集不再算完全未见数据，应另留评估数据。

## 结果入口

- [独立测试结果](outputs/test_strategy_results.csv)
- [策略配对差异](outputs/test_paired_comparisons.csv)
- [收益情景](outputs/profit_scenarios.csv)
- [真实历史A/B结果](outputs/historical_ab_effects.csv)
- [完整HTML报告](outputs/project_report.html)：下载后用浏览器打开，GitHub文件页不直接渲染HTML。
- [SQL排序与关联](sql/07_strategy_ranking.sql)
- [真实历史A/B SQL](sql/09_historical_ab.sql)

`effect/low/high` 的单位是每名候选记录的增量转化概率，乘10000得到每万候选记录的转化差；`coverage`是计划比例，`actual_coverage`是取整后的实际比例。随机期望行的事件数是全体基线估计使用的事件数，不能视为已抽选子集事件数。

## 验证与局限

已核对模型重现验证评分、SQL与Python指标一致、三个集合的特征组互斥、100%覆盖三策略一致。训练对照组仅491次转化，限制了增量模型稳定性。特征相同不代表同一用户；按特征组拆分是一种保守设计。均值平衡不证明无混杂或无抽样偏差。结果不等于真实线上因果收益，所有成本均为情景假设。

## 数据引用与许可

Diemert, E., Betlei, A., Renaudin, C., & Amini, M.-R. (2018). *A Large Scale Benchmark for Uplift Modeling*. AdKDD.

数据源标注许可为 **CC BY-NC-SA 4.0**。本仓库不重新分发原数据；数据衍生材料使用需遵守原许可。公开仓库不表示所有内容可不受限制地商业复用。
