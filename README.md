# 广告投放增量评估与 A/B 实验分析

基于 Criteo 公开广告实验数据，用 **SQL + Python** 比较随机投放、购买倾向排序和增量排序，并通过独立测试集评估策略。另附可运行的 **A/B 实验模拟**，演示样本量规划、随机分流、SRM 检查与 ITT 效果分析。

> **项目性质：公开数据独立分析项目。**离线策略结果不是线上经营成果；A/B 模块使用明确标注的合成数据，不是实际执行的广告实验，也不证明增量策略优于购买倾向策略。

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

## 数据与处理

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

## A/B 实验模块（模拟）

运行 `scripts/06_ab_experiment.py` 可独立完成全流程，无需 Criteo 原始数据：

- A/B 以用户为单位按1:1伯努利随机分流；固定随机种子。
- 假设 A 转化率0.3%、B为0.33%，MDE为相对10%；双侧α=0.05、功效80%，计算固定样本量。
- 构造合成转化结果，SQL 汇总所有随机入组用户（ITT），检查唯一用户和分流比例异常（SRM）。
- 计算绝对/相对提升、双侧比例检验及95%区间；不因中途显著而提前停止。
- 生成 `ab_simulation_protocol.json`、`ab_simulation_group_metrics.csv`、`ab_simulation_result.csv`。

**模拟中的正向效果是输入假设，不是模型发现。**该模块用于演示实验操作与统计分析。真实线上实验应对购买倾向和增量策略随机分流、控制覆盖率/预算/创意/频控，使用真实策略级基准重新算样本量，并等待完整转化窗口。SRM未显著不等于排除所有数据质量问题。

本次固定种子运行共1,095,380名模拟用户，SRM p值为0.1386；观测差异为0.00783个百分点，95%区间为[−0.01320, 0.02887]个百分点，双侧p值为0.4654，未达到显著性。功效80%并不保证每次模拟显著；保留该结果，不更换随机种子追求显著。

## 项目结构

```text
notebooks/                  原始分步分析与学习记录
scripts/
  03_train_baselines.py      训练两个逻辑回归模型
  04_evaluate.py             冻结策略、SQL比较、独立测试与收益情景
  05_report.py               平衡检查补导出及HTML报告生成
  06_ab_experiment.py        独立可运行的A/B实验模拟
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

# 无需真实数据：先运行A/B模拟
python scripts/06_ab_experiment.py
```

复现完整公开数据分析：

1. 在 `data/raw/` 放入上述官方CSV压缩文件。
2. 启动 Jupyter，从 `notebooks/` 目录依次执行 `01_data_understanding.ipynb`、`02_sql_analysis.ipynb`。Notebook路径假设当前工作目录是 `notebooks/`。
3. 执行以下命令：

```bash
python scripts/03_train_baselines.py
python scripts/04_evaluate.py
python scripts/05_report.py
python scripts/06_ab_experiment.py
```

模拟脚本和评估脚本会刷新各自同名结果及派生数据库；原始数据不修改。完整分析需要原数据及足够内存/磁盘，仓库内汇总结果可直接阅读。环境与模型哈希见 [运行记录](outputs/run_manifest.json)。若更换模型，当前测试集不再算完全未见数据，应另留评估数据。

## 结果入口

- [独立测试结果](outputs/test_strategy_results.csv)
- [策略配对差异](outputs/test_paired_comparisons.csv)
- [收益情景](outputs/profit_scenarios.csv)
- [A/B模拟结果](outputs/ab_simulation_result.csv)
- [完整HTML报告](outputs/project_report.html)：下载后用浏览器打开，GitHub文件页不直接渲染HTML。
- [SQL排序与关联](sql/07_strategy_ranking.sql)
- [A/B实验SQL](sql/09_ab_experiment.sql)

`effect/low/high` 的单位是每名候选记录的增量转化概率，乘10000得到每万候选记录的转化差；`coverage`是计划比例，`actual_coverage`是取整后的实际比例。随机期望行的事件数是全体基线估计使用的事件数，不能视为已抽选子集事件数。

## 验证与局限

已核对模型重现验证评分、SQL与Python指标一致、三个集合的特征组互斥、100%覆盖三策略一致。训练对照组仅491次转化，限制了增量模型稳定性。特征相同不代表同一用户；按特征组拆分是一种保守设计。均值平衡不证明无混杂或无抽样偏差。结果不等于真实线上因果收益，所有成本均为情景假设。

## 数据引用与许可

Diemert, E., Betlei, A., Renaudin, C., & Amini, M.-R. (2018). *A Large Scale Benchmark for Uplift Modeling*. AdKDD.

数据源标注许可为 **CC BY-NC-SA 4.0**。本仓库不重新分发原数据；数据衍生材料使用需遵守原许可。公开仓库不表示所有内容可不受限制地商业复用。
