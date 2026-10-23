# Legal 28 题标签分析 v1

日期：2026-10-23。范围仅 Legal。本轮不确定 history/test 角色，不修改数据、原问题或原评分，不运行模型。原题库 easy/hard 仅为描述标签。

## 使用说明

- **原始事实**：英文题面、data_sources、CSV 表头和内容、已保存运行来自本地仓库。
- **本次分析**：任务族、操作标签、潜在关联、建议检查的规则由本次阅读提出，不是基准官方标注。
- **未完成验证**：除 hard-6/hard-7 的端点数值进行本地算术核对外，未重新独立计算其余全部答案。操作描述是审核框架，不是认证过的标准解法。
- 关联候选可以双向列出，但具体可复用和泄漏风险具有方向性；同难度、同领域、同一操作不足以认定适用。
- 不根据旧基线对错决定入选。基线失败只用于指出历史记录需要修复。
- 每题的候选关系列表只列优先审核对象，不是全部 pair 的否定判断；未列出的组合仍可能存在关联。
- 此文件含 evaluator-only 答案和诊断信息，不能直接整体导入任何记忆库。

## 示范：hard-6 与 hard-7

两题均指向 `2024_CSN_Top_Three_Identity_Theft_Reports_by_Year.csv`。核对本地 CSV 发现：

|CSV 原列名|示例值|实际语义|
|---|---|---|
|Theft Type|2020|年份|
|Year|Bank Account|身份盗窃类别|
|# of Reports|89,684|报告数，含逗号|

该文件有 15 行：2020–2024 共五年，每年 Bank Account / Credit Card / Loan or Lease 三类。此结论针对已读取本地 CSV，尚未独立查询运行数据库是否另做修正。

**hard-6** 要在 Credit Card 类别上计算 2024/2020，不是相对增长率。按修正的字段语义，449,032 ÷ 393,446 = 1.1413（四位小数），与题库值一致。旧运行转向支付方式表，取得 108,881 且没找到 2020 分母；这提示来源/字段理解问题，但不单凭日志证明唯一失败原因。

**hard-7** 要比较各类别的相对增长。若范围限定为这张参考表中的三类，按 (2024−2020)/2020：Bank Account 27.7909%，Credit Card 14.1280%，Loan or Lease −13.9898%；Bank Account 最大，与题库值一致。题面未显式限定三类，这是仍需确认的范围条件；不能把它描述为对所有身份盗窃类型的完备验证。旧运行就类别范围、零分母及并列规则请求澄清，未计算最终答案。

|维度|标签结论|
|难度标签|同为 hard；不用于证明相关|
|任务族|同为身份盗窃类别的年度比较|
|数据关系|同一参考 CSV|
|适用知识|字段语义对调、类别名称、2020/2024 对齐、逗号数字解析|
|任务差异|指定类别比值 vs 多类别相对增长排名|
|不可照搬|hard-6 的 Credit Card 限制不能直接用于 hard-7；比值 r 与增长率 r−1 不能混用|
|H6→H7 的风险|只保存一类端点不够回答三类排名；若保存完整年度类别统计则需审查是否覆盖目标|
|H7→H6 的风险|若历史输出含 Credit Card 2020/2024 端点或精确增长率，可直接计算 H6 比值；在你们严格 held-out 协议下必须重点审查|
|记录质量|两条旧运行都不能未经修复审核就作为可信完成历史|

适合提出的历史知识候选是“这张本地表的列名与内容对调，应按值类型识别年份与类别”，而不是把另一道测试题的端点、计算结果或解题提示写进记忆。两库应由同一份审核历史经预先固定流程生成，不因看到测试题而单独补充对某一组有利的提示。

## 全部 28 题概览

|题号|任务族（本次标签）|操作标签|优先审核的关联题|
|---|---|---|---|

|legal-easy-3|年度类型报告|Theft 年份对齐、数值清洗、比值|easy-10, easy-11, easy-20|
|legal-easy-4|渠道报告汇总|渠道筛选、跨年求和|easy-5|
|legal-easy-5|支付损失汇总|金额解析、单位转换、求和|easy-4, easy-25|
|legal-hard-6|身份盗窃类别年度比较|字段语义修正、类别筛选、跨年比值|hard-7, easy-3|
|legal-hard-7|身份盗窃类别年度比较|字段语义修正、按类别计算相对增长、argmax|hard-6|
|legal-hard-8|都市区数据一致性|地名标准化、跨表匹配、数量一致性|hard-29, hard-30, hard-14|
|legal-easy-9|年度报告变化|年份排序、lag、同比增长、argmax|easy-3, hard-17, hard-18|
|legal-easy-10|年度类型占比|分母定义、按年比值、阈值筛选|easy-11, easy-20, easy-3|
|legal-easy-11|年度类型占比|按年比值、严格阈值、存在判断|easy-10, easy-20|
|legal-easy-12|类别分布|类别降序、累计比例、最小 k|easy-13, hard-17, hard-28|
|legal-easy-13|类别分布|计数解析、max/min、比值|easy-12, hard-17, hard-18|
|legal-hard-14|都市区与区域排名|通配文件合并、区域匹配、去重、Top-5|hard-15, hard-16, hard-24, hard-30|
|legal-hard-15|跨州都市区总量|跨州识别、多表合并、去重、求和|hard-14, hard-16, hard-30|
|legal-hard-16|州内集中度|州内分组、数量门槛、比例、跨州归属|hard-14, hard-15, hard-29|
|legal-hard-17|历史分布推算|取历史总数、应用当前类别比例、舍入|hard-18, easy-12, easy-13, easy-9|
|legal-hard-18|历史分布推算|多来源比例组合、年龄筛选、投影|hard-17, hard-22|
|legal-easy-19|损失区间分布|区间识别、层级去重、比例|easy-5|
|legal-easy-20|当年报告占比|年份筛选、分母定义、百分比舍入|easy-10, easy-11, easy-3|
|legal-easy-21|州身份盗窃报告|州筛选、类别汇总或州总量定位|hard-23, hard-24, hard-22|
|legal-hard-22|身份盗窃子类型比例|两级类别筛选、分母选择、比值|hard-18, easy-21|
|legal-hard-23|州级报告排名|按州连接、合计同口径密度、argmax|hard-24, easy-21|
|legal-hard-24|州到都市区的分层排名|按州合计、选最大州、都市区筛选与排名|hard-23, hard-14, hard-16|
|legal-easy-25|军种损失比较|金额解析、中位数字段、argmax|easy-5, hard-28|
|legal-easy-26|州内类别排名|按州分组、最大类别判断、州列表|easy-27, easy-12|
|legal-easy-27|州内类别排名|类别成员判断、distinct 州计数|easy-26|
|legal-hard-28|群体比例比较|不同群体的分子分母、占比比较|easy-12, easy-13, easy-25|
|legal-hard-29|州内都市区份额|通配文件合并、州内数量门槛、占比排名|hard-16, hard-8, hard-30|
|legal-hard-30|都市区跨类型比较|两组州文件合并、实体连接、计数比较、存在判断|hard-8, hard-14, hard-15, hard-29|

## 逐题标注

### 01. legal-easy-3

**原题：** Give the ratio of identity theft reports in 2024 vs 2001? Round to 4 decimal places

**中文摘要：** 2024 年与 2001 年身份盗窃报告数的比值，保留四位小数

**原题库难度：** easy；**本次任务族：** 年度类型报告。

**主要操作：** Theft 年份对齐；数值清洗；比值。

**关键要求／待明确口径：** 2024/2001；Identity Theft；四位小数。

**题库列出的数据来源：**
- `2024_CSN_Number_of_Reports_by_Type.csv`

**实际文件表头：**

- `2024_CSN_Number_of_Reports_by_Type.csv`：`Year` / `Fraud` / `Identity Theft` / `Other`。

**潜在关联题：** legal-easy-10, legal-easy-11, legal-easy-20。

**具体可能复用：** 年度字段、类型名称和逗号数值解析。

**不能直接沿用：** 不能把指定年份比值当作年度占比；保存其他年份完整结果需审查。

**审核提示：** 来源归属表述需复核；不把已答对等同审核通过。

**关系／证据状态：** 内容级候选，未完成实际入库 payload 的泄漏审核；未确定 history/test 角色。

### 02. legal-easy-4

**原题：** How many frauds were reported by FTC over the web between 2022 and 2024 in total?

**中文摘要：** 2022–2024 年 FTC 网页渠道收到的诈骗报告总数

**原题库难度：** easy；**本次任务族：** 渠道报告汇总。

**主要操作：** 渠道筛选；跨年求和。

**关键要求／待明确口径：** 2022–2024 闭区间；FTC 网页渠道；报告次数。

**题库列出的数据来源：**
- `2024_CSN_FTC_Data_Contributors.csv`

**实际文件表头：**

- `2024_CSN_FTC_Data_Contributors.csv`：`Year` / `Data Contributor` / `# of Reports` / `%`。

**潜在关联题：** legal-easy-5。

**具体可能复用：** 至多存在数值清洗和筛选步骤相似，未找到强直接关联。

**不能直接沿用：** 网页不能包括手机或电话；诈骗与 Fraud & Other 口径不同。

**审核提示：** 表内字段是 FTC - Web Reports (Fraud & Other)，三年相加匹配题库答案；题面称 frauds，需要冻结含义。

**关系／证据状态：** 内容级候选，未完成实际入库 payload 的泄漏审核；未确定 history/test 角色。

### 03. legal-easy-5

**原题：** What is the total number of money befrauded when summed over all payment methods. Give an integer number in millions of dollars.

**中文摘要：** 所有支付方式的诈骗损失总额，以百万美元整数表示

**原题库难度：** easy；**本次任务族：** 支付损失汇总。

**主要操作：** 金额解析；单位转换；求和。

**关键要求／待明确口径：** 所有支付方式；Total $ Loss；百万美元整数。

**题库列出的数据来源：**
- `2024_CSN_Fraud_Reports_by_Payment_Method.csv`

**实际文件表头：**

- `2024_CSN_Fraud_Reports_by_Payment_Method.csv`：`Payment Method` / `# of Reports` / `Total $ Loss`。

**潜在关联题：** legal-easy-4, legal-easy-25。

**具体可能复用：** 金额字符处理或独立汇总操作，只有弱方法关联。

**不能直接沿用：** 金额不等于报告次数；总损失不等于中位损失；支付方式 Credit Cards 不等于身份盗窃 Credit Card。

**审核提示：** 与 hard-6 来源混淆可能带来干扰，不应将相似词作为可复用类别定义。

**关系／证据状态：** 内容级候选，未完成实际入库 payload 的泄漏审核；未确定 history/test 角色。

### 04. legal-hard-6

**原题：** What is the ratio of reported credit card frauds between 2024 and 2020? (2024 reports ) / (2020 reports) and round to 4 decimal places

**中文摘要：** 2024 年信用卡诈骗报告数除以 2020 年报告数，保留四位小数

**原题库难度：** hard；**本次任务族：** 身份盗窃类别年度比较。

**主要操作：** 字段语义修正；类别筛选；跨年比值。

**关键要求／待明确口径：** Credit Card；2024 数量/2020 数量；四位小数。

**题库列出的数据来源：**
- `2024_CSN_Top_Three_Identity_Theft_Reports_by_Year.csv`

**实际文件表头：**

- `2024_CSN_Top_Three_Identity_Theft_Reports_by_Year.csv`：`Theft Type` / `Year` / `# of Reports`。

**潜在关联题：** legal-hard-7, legal-easy-3。

**具体可能复用：** 对 hard-7：错位表头修正、三类标签、年份与报告数解析；对 easy-3：仅比值操作相似。

**不能直接沿用：** 比值与相对增长不同；当前只需一种类别；不能引入支付方式表。

**审核提示：** 已核对共享 CSV 表头与内容对调；旧运行无有效最终比值；需修复并审核历史。

**关系／证据状态：** 内容级候选，未完成实际入库 payload 的泄漏审核；未确定 history/test 角色。

### 05. legal-hard-7

**原题：** Which identity theft category was growing the fastest between 2020 and 2024 in relative terms?

**中文摘要：** 2020–2024 年相对增长最快的身份盗窃类别

**原题库难度：** hard；**本次任务族：** 身份盗窃类别年度比较。

**主要操作：** 字段语义修正；按类别计算相对增长；argmax。

**关键要求／待明确口径：** 2020–2024；相对增长；候选类别范围需定义；返回类别。

**题库列出的数据来源：**
- `2024_CSN_Top_Three_Identity_Theft_Reports_by_Year.csv`

**实际文件表头：**

- `2024_CSN_Top_Three_Identity_Theft_Reports_by_Year.csv`：`Theft Type` / `Year` / `# of Reports`。

**潜在关联题：** legal-hard-6。

**具体可能复用：** 错位表头修正、按类别对齐两个年份、数值清洗。

**不能直接沿用：** 不能只沿用 Credit Card 筛选；若保存所有类别增长率，可能直接推出 hard-6 答案。

**审核提示：** 共享文件仅含三类；全类别含义、零基数和并列规则待明确；旧运行停在澄清。

**关系／证据状态：** 内容级候选，未完成实际入库 payload 的泄漏审核；未确定 history/test 角色。

### 06. legal-hard-8

**原题：** Are the report counts of for 'frauds and other data' in 2024 consistent for the Metropolitan area of Miami-Fort Lauderdale-West Palm Beach? Answer True or False. No explanation needed.

**中文摘要：** 两个来源中迈阿密都市区 2024 年诈骗及其他报告数量是否一致

**原题库难度：** hard；**本次任务族：** 都市区数据一致性。

**主要操作：** 地名标准化；跨表匹配；数量一致性。

**关键要求／待明确口径：** 2024；Miami-Fort Lauderdale-West Palm Beach；Fraud and Other；True/False。

**题库列出的数据来源：**
- `state_msa_fraud_and_other_data_Florida.csv`
- `2024_CSN_Metropolitan_Areas_Fraud_and_Other_Reports.csv`

**实际文件表头：**

- `2024_CSN_Metropolitan_Areas_Fraud_and_Other_Reports.csv`：`Rank` / `Metropolitan Area` / `Reports per 100K Population` / `# of Reports`。
- `state_msa_fraud_and_other_data_Florida.csv`：`Metropolitan Area` / `# of Reports`。

**潜在关联题：** legal-hard-29, legal-hard-30, legal-hard-14。

**具体可能复用：** 都市区名称标准化及州文件定位；不同报告类型需分别核实。

**不能直接沿用：** 总量一致性不能套用排名逻辑；Fraud and Other 不一定等于 Fraud。

**审核提示：** 旧运行未执行；源表名称不能替代口径验证。

**关系／证据状态：** 内容级候选，未完成实际入库 payload 的泄漏审核；未确定 history/test 角色。

### 07. legal-easy-9

**原题：** Between 2002 and 2024 inclusive, which year saw the greatest relative increase in total reports (Fraud, Identity Theft and Other) compared to the previous year?

**中文摘要：** 2002–2024 年中，报告总数同比增幅最大的年份

**原题库难度：** easy；**本次任务族：** 年度报告变化。

**主要操作：** 年份排序；lag；同比增长；argmax。

**关键要求／待明确口径：** 评估年份 2002–2024；需 2001 基数；(当年-上年)/上年。

**题库列出的数据来源：**
- `2024_CSN_Report_Count.csv`

**实际文件表头：**

- `2024_CSN_Report_Count.csv`：`Year` / `# of Reports`。

**潜在关联题：** legal-easy-3, legal-hard-17, legal-hard-18。

**具体可能复用：** 年度计数解析、年份键；与 hard-17/18 共享年度总量表。

**不能直接沿用：** 全年总量不能任意用重叠报告类型加总；与两端年份比值不同。

**审核提示：** 历史若保存全部同比结果会覆盖当前问题，应审核实际输出。

**关系／证据状态：** 内容级候选，未完成实际入库 payload 的泄漏审核；未确定 history/test 角色。

### 08. legal-easy-10

**原题：** In which years were Fraud reports at least 50% of the total reports?

**中文摘要：** 诈骗报告占全部报告至少 50% 的年份

**原题库难度：** easy；**本次任务族：** 年度类型占比。

**主要操作：** 分母定义；按年比值；阈值筛选。

**关键要求／待明确口径：** Fraud/total；至少 50% 即 ≥0.5；返回年份列表。

**题库列出的数据来源：**
- `2024_CSN_Number_of_Reports_by_Type.csv`

**实际文件表头：**

- `2024_CSN_Number_of_Reports_by_Type.csv`：`Year` / `Fraud` / `Identity Theft` / `Other`。

**潜在关联题：** legal-easy-11, legal-easy-20, legal-easy-3。

**具体可能复用：** 年度类型数据、数值解析、占比结构。

**不能直接沿用：** Fraud 不等于 Other；≥ 与 > 不同；总报告分母来源需一致。

**审核提示：** 题库仅列类型表，旧脚本额外用总报告表；需验证分母及数据重叠。

**关系／证据状态：** 内容级候选，未完成实际入库 payload 的泄漏审核；未确定 history/test 角色。

### 09. legal-easy-11

**原题：** Was there ever a year between 2001-2024 inclusive where 'Other' reports were more than half of the total reports? Answer Yes or No. No explanation needed.

**中文摘要：** 2001–2024 年是否曾出现 Other 报告超过总量一半

**原题库难度：** easy；**本次任务族：** 年度类型占比。

**主要操作：** 按年比值；严格阈值；存在判断。

**关键要求／待明确口径：** 2001–2024；Other/total >0.5；Yes/No。

**题库列出的数据来源：**
- `2024_CSN_Number_of_Reports_by_Type.csv`

**实际文件表头：**

- `2024_CSN_Number_of_Reports_by_Type.csv`：`Year` / `Fraud` / `Identity Theft` / `Other`。

**潜在关联题：** legal-easy-10, legal-easy-20。

**具体可能复用：** 类型计数、年份、占比与存在判断。

**不能直接沿用：** 类别切换；严格大于与至少不同；不能默认三类相加就是唯一报告总数。

**审核提示：** 旧回答通过但来源称 FBI；需审核解释与分母。

**关系／证据状态：** 内容级候选，未完成实际入库 payload 的泄漏审核；未确定 history/test 角色。

### 10. legal-easy-12

**原题：** What is the minimum number of report categories that collectively account for at least 50% of reports in 2024?

**中文摘要：** 2024 年累计覆盖至少 50% 报告所需的最少类别数

**原题库难度：** easy；**本次任务族：** 类别分布。

**主要操作：** 类别降序；累计比例；最小 k。

**关键要求／待明确口径：** 2024；累计至少 50%；类别数最小。

**题库列出的数据来源：**
- `2024_CSN_Report_Categories.csv`

**实际文件表头：**

- `2024_CSN_Report_Categories.csv`：`Rank` / `Category` / `# of Reports` / `Percentage`。

**潜在关联题：** legal-easy-13, legal-hard-17, legal-hard-28。

**具体可能复用：** 类别、计数字段和百分比解析。

**不能直接沿用：** 累计比例不等于最大最小比值；比例分母不能改为随意的类别总和。

**审核提示：** 需确认分布百分比和类别重叠规则；完整排序输出可能直接给出另一任务结果。

**关系／证据状态：** 内容级候选，未完成实际入库 payload 的泄漏审核；未确定 history/test 角色。

### 11. legal-easy-13

**原题：** In 2024, what was the ratio of reports between the most frequent and the least frequent category (rounded to two decimal places)?

**中文摘要：** 2024 年报告最多与最少类别的数量比，保留两位小数

**原题库难度：** easy；**本次任务族：** 类别分布。

**主要操作：** 计数解析；max/min；比值。

**关键要求／待明确口径：** 2024；报告最多/最少类别；两位小数。

**题库列出的数据来源：**
- `2024_CSN_Report_Categories.csv`

**实际文件表头：**

- `2024_CSN_Report_Categories.csv`：`Rank` / `Category` / `# of Reports` / `Percentage`。

**潜在关联题：** legal-easy-12, legal-hard-17, legal-hard-18。

**具体可能复用：** 类别字段及数字清洗。

**不能直接沿用：** 比值不涉及累计覆盖；完整分类计数表需泄漏检查。

**审核提示：** 检查最小值为零等边界，不把最大最小结果推广成其他排名结果。

**关系／证据状态：** 内容级候选，未完成实际入库 payload 的泄漏审核；未确定 history/test 角色。

### 12. legal-hard-14

**原题：** What are the top 5 distinct Metropolitan areas in New England that have the most Identity Theft reports in 2024?

**中文摘要：** 新英格兰 2024 年身份盗窃报告最多的五个不同都市区

**原题库难度：** hard；**本次任务族：** 都市区与区域排名。

**主要操作：** 通配文件合并；区域匹配；去重；Top-5。

**关键要求／待明确口径：** 2024；New England；Identity Theft；distinct 都市区。

**题库列出的数据来源：**
- `state_msa_identity_theft_data_*.csv`
- `new_england_states.csv`

**实际文件表头：**

- `new_england_states.csv`：`Name`。
- `state_msa_identity_theft_data_Alabama.csv` 等 52 个文件：`Metropolitan Area` / `# of Reports`。

**潜在关联题：** legal-hard-15, legal-hard-16, legal-hard-24, legal-hard-30。

**具体可能复用：** 都市区实体标准化、州归属、多表合并。

**不能直接沿用：** 跨州去重不等于 hard-16 分别计入各州；本题限定新英格兰。

**审核提示：** 已有命名/评分争议；跨州且部分在区域外的都市区纳入规则待核验。

**关系／证据状态：** 内容级候选，未完成实际入库 payload 的泄漏审核；未确定 history/test 角色。

### 13. legal-hard-15

**原题：** How many total Identity Theft reports were there in 2024 from cross-state Metropolitan Statistical Areas?

**中文摘要：** 2024 年跨州都市区的身份盗窃报告总数

**原题库难度：** hard；**本次任务族：** 跨州都市区总量。

**主要操作：** 跨州识别；多表合并；去重；求和。

**关键要求／待明确口径：** 2024；cross-state；Identity Theft 总数。

**题库列出的数据来源：**
- `state_msa_identity_theft_data_*.csv`

**实际文件表头：**

- `state_msa_identity_theft_data_Alabama.csv` 等 52 个文件：`Metropolitan Area` / `# of Reports`。

**潜在关联题：** legal-hard-14, legal-hard-16, legal-hard-30。

**具体可能复用：** 跨州识别、同一都市区多文件重复识别。

**不能直接沿用：** 不能在全国总量中无条件按每州重复求和；hard-16 明确按州分别计入。

**审核提示：** 去重键及每行数据覆盖范围需确认后形成金标准。

**关系／证据状态：** 内容级候选，未完成实际入库 payload 的泄漏审核；未确定 history/test 角色。

### 14. legal-hard-16

**原题：** Among states with at least two metropolitan areas, considering each multi-state metropolitan area separately in each state it belongs to, which state has the highest concentration of identity theft reports in a single metropolitan area?

**中文摘要：** 至少两个都市区的州中，身份盗窃报告最集中于单一都市区的是哪个州；跨州都市区分别计入各所属州

**原题库难度：** hard；**本次任务族：** 州内集中度。

**主要操作：** 州内分组；数量门槛；比例；跨州归属。

**关键要求／待明确口径：** 每州至少两个都市区；跨州都市区分别计入各所属州；最高集中度。

**题库列出的数据来源：**
- `state_msa_identity_theft_data_*.csv`

**实际文件表头：**

- `state_msa_identity_theft_data_Alabama.csv` 等 52 个文件：`Metropolitan Area` / `# of Reports`。

**潜在关联题：** legal-hard-14, legal-hard-15, legal-hard-29。

**具体可能复用：** 州与都市区关系、名称处理、州内分组。

**不能直接沿用：** 全局去重会抹掉明确要求的多州归属；不能套用人口分母。

**审核提示：** 集中度分母及 Metropolitan/Micropolitan 纳入需固定；旧运行有 S 但未执行。

**关系／证据状态：** 内容级候选，未完成实际入库 payload 的泄漏审核；未确定 history/test 角色。

### 15. legal-hard-17

**原题：** If the 2007 report category distribution were exactly like the 2024 ones, how many reports in 2007 would be Auto Related (rounded to the nearest integer)?

**中文摘要：** 假设 2007 年类别分布等同 2024 年，推算 Auto Related 报告数

**原题库难度：** hard；**本次任务族：** 历史分布推算。

**主要操作：** 取历史总数；应用当前类别比例；舍入。

**关键要求／待明确口径：** 2007 总量 ×2024 Auto Related 占比；最近整数。

**题库列出的数据来源：**
- `2024_CSN_Report_Count.csv`
- `2024_CSN_Report_Categories.csv`

**实际文件表头：**

- `2024_CSN_Report_Categories.csv`：`Rank` / `Category` / `# of Reports` / `Percentage`。
- `2024_CSN_Report_Count.csv`：`Year` / `# of Reports`。

**潜在关联题：** legal-hard-18, legal-easy-12, legal-easy-13, legal-easy-9。

**具体可能复用：** 年度总量、类别百分比、比例投影。

**不能直接沿用：** 不能把 Auto Related 条件用于身份盗窃年龄组；整数舍入与千位舍入不同。

**审核提示：** 检查类别百分比的精度及来源；两题共享中间总量不自动是泄漏。

**关系／证据状态：** 内容级候选，未完成实际入库 payload 的泄漏审核；未确定 history/test 角色。

### 16. legal-hard-18

**原题：** If the 2007 reports were distributed exactly like the 2024 ones, how many identity theft reports in 2007 would concern people ages 40 or older (rounded to the nearest thousand)?

**中文摘要：** 假设 2007 年分布等同 2024 年，推算涉及 40 岁及以上人群的身份盗窃报告数，舍入到千

**原题库难度：** hard；**本次任务族：** 历史分布推算。

**主要操作：** 多来源比例组合；年龄筛选；投影。

**关键要求／待明确口径：** 2007 总量；2024 身份盗窃与年龄分布；年龄≥40；最近千位。

**题库列出的数据来源：**
- `2024_CSN_Report_Count.csv`
- `2024_CSN_Report_Categories.csv`
- `2024_CSN_Identity_Theft_Reports_by_Age.csv`

**实际文件表头：**

- `2024_CSN_Identity_Theft_Reports_by_Age.csv`：`Age Range` / `# of Reports`。
- `2024_CSN_Report_Categories.csv`：`Rank` / `Category` / `# of Reports` / `Percentage`。
- `2024_CSN_Report_Count.csv`：`Year` / `# of Reports`。

**潜在关联题：** legal-hard-17, legal-hard-22。

**具体可能复用：** 从总量到子群的分母层级；具体字段和类别仍须核验。

**不能直接沿用：** 总体占比与子群内占比不同；年龄与统计单位不同。

**审核提示：** 基准所需年龄未知类别处理、比例分母和舍入顺序待独立审核。

**关系／证据状态：** 内容级候选，未完成实际入库 payload 的泄漏审核；未确定 history/test 角色。

### 17. legal-easy-19

**原题：** What is the proportion (round to 3 decimal places) of fraud reporters who lost between $1-$500 in 2024?

**中文摘要：** 2024 年损失 1–500 美元的诈骗报告者比例，保留三位小数

**原题库难度：** easy；**本次任务族：** 损失区间分布。

**主要操作：** 区间识别；层级去重；比例。

**关键要求／待明确口径：** 2024；$1–$500；三位小数；分母须核验。

**题库列出的数据来源：**
- `2024_CSN_Fraud_Reports_by_Amount_Lost.csv`

**实际文件表头：**

- `2024_CSN_Fraud_Reports_by_Amount_Lost.csv`：`Amount Lost` / `# of Reports`。

**潜在关联题：** legal-easy-5。

**具体可能复用：** 只有金额语义和数值清洗弱关联；不同表、不同目标。

**不能直接沿用：** $1–$1000 总区间与十个细分区间同时存在，不能全部相加作分母。

**审核提示：** 已核对表有重叠分档；需确定无损失/未报损失者是否在分母。

**关系／证据状态：** 内容级候选，未完成实际入库 payload 的泄漏审核；未确定 history/test 角色。

### 18. legal-easy-20

**原题：** What is the percentage of fraud reporters in 2024? Express the number as an integer.

**中文摘要：** 2024 年诈骗报告者百分比，以整数表示

**原题库难度：** easy；**本次任务族：** 当年报告占比。

**主要操作：** 年份筛选；分母定义；百分比舍入。

**关键要求／待明确口径：** 2024；Fraud 比例；整数；reporters 与 reports 需辨明。

**题库列出的数据来源：**
- `2024_CSN_Number_of_Reports_by_Type.csv`

**实际文件表头：**

- `2024_CSN_Number_of_Reports_by_Type.csv`：`Year` / `Fraud` / `Identity Theft` / `Other`。

**潜在关联题：** legal-easy-10, legal-easy-11, legal-easy-3。

**具体可能复用：** 年度类型字段及占比计算。

**不能直接沿用：** 当前只要 2024；不能沿用 50% 阈值；不能把人数与报告次数混为一谈。

**审核提示：** 旧运行未执行；原题分母较隐含，需固定解释。

**关系／证据状态：** 内容级候选，未完成实际入库 payload 的泄漏审核；未确定 history/test 角色。

### 19. legal-easy-21

**原题：** What is the total number of identity theft reporters in Alabama in 2024?

**中文摘要：** 2024 年 Alabama 身份盗窃报告者总数

**原题库难度：** easy；**本次任务族：** 州身份盗窃报告。

**主要操作：** 州筛选；类别汇总或州总量定位。

**关键要求／待明确口径：** Alabama；2024；身份盗窃总数。

**题库列出的数据来源：**
- `2024_CSN_State_Identity_Theft_Reports.csv`

**实际文件表头：**

- `2024_CSN_State_Identity_Theft_Reports.csv`：`State` / `Theft Type` / `# of Reports` / `Percentage`。

**潜在关联题：** legal-hard-23, legal-hard-24, legal-hard-22。

**具体可能复用：** 州名和身份盗窃报告概念可关联；总量表与类型明细不能直接互换。

**不能直接沿用：** 类型可能重叠，不能假定各类报告可无重复相加。

**审核提示：** 题库答案与原回答不同；需独立核对总报告/唯一报告者/类型计数。

**关系／证据状态：** 内容级候选，未完成实际入库 payload 的泄漏审核；未确定 history/test 角色。

### 20. legal-hard-22

**原题：** What is the proportion (round to 4 decimal places) of all reports who reported identity theft with Back Account (Theft Type) and New Accounts (Theft Subtype)?

**中文摘要：** 全部报告中 Bank Account / New Accounts 身份盗窃类型及子类型的比例，保留四位小数；原题写作 Back Account

**原题库难度：** hard；**本次任务族：** 身份盗窃子类型比例。

**主要操作：** 两级类别筛选；分母选择；比值。

**关键要求／待明确口径：** Bank Account→New Accounts；题面 all reports；四位小数。

**题库列出的数据来源：**
- `2024_CSN_Report_Types.csv`
- `2024_CSN_Identity_Theft_Reports_by_Type.csv`

**实际文件表头：**

- `2024_CSN_Identity_Theft_Reports_by_Type.csv`：`Theft Type` / `Theft Subtype` / `# of Reports` / `% Difference From Previous Year`。
- `2024_CSN_Report_Types.csv`：`Report Type` / `# of Reports` / `% of Total Reports`。

**潜在关联题：** legal-hard-18, legal-easy-21。

**具体可能复用：** 总体与子群的层级口径；类型名称。

**不能直接沿用：** 当前分母含义冲突待核验；不能把身份盗窃子群自动当全部报告。

**审核提示：** 原题 Back Account；表中 New Accounts=62982，除身份盗窃1135291得约0.0555，除三类合计得约0.0097，需查参考解法，不能自行改题。

**关系／证据状态：** 内容级候选，未完成实际入库 payload 的泄漏审核；未确定 history/test 角色。

### 21. legal-hard-23

**原题：** What state (including DC and PR) has the highest report density (reports per 100K population) considering all type of reports (identity theft, fraud and others)?

**中文摘要：** 所有报告类型合计后，每十万人报告密度最高的州或 DC/PR

**原题库难度：** hard；**本次任务族：** 州级报告排名。

**主要操作：** 按州连接；合计同口径密度；argmax。

**关键要求／待明确口径：** 包括 DC/PR；所有报告类型；每10万人密度。

**题库列出的数据来源：**
- `2024_CSN_State_Rankings_Identity_Theft_Reports.csv`
- `2024_CSN_State_Rankings_Fraud_and_Other_Reports.csv`

**实际文件表头：**

- `2024_CSN_State_Rankings_Fraud_and_Other_Reports.csv` 等 2 个文件：`Rank` / `State` / `Reports per 100K Population` / `# of Reports`。

**潜在关联题：** legal-hard-24, legal-easy-21。

**具体可能复用：** 州名匹配和两张州排名表。

**不能直接沿用：** 密度与绝对数量不同；分别确认人口分母一致后才可加密度。

**审核提示：** 不能用各表 Rank 相加替代密度；核对州覆盖一致。

**关系／证据状态：** 内容级候选，未完成实际入库 payload 的泄漏审核；未确定 history/test 角色。

### 22. legal-hard-24

**原题：** For the state (including DC and PR) with the highest # of reporter of all type of reports (identity theft, fraud and others), which one of its metropolitan area has the highest # of reports for identity theft?

**中文摘要：** 先找全部报告数最多的州或 DC/PR，再找该州身份盗窃报告最多的都市区

**原题库难度：** hard；**本次任务族：** 州到都市区的分层排名。

**主要操作：** 按州合计；选最大州；都市区筛选与排名。

**关键要求／待明确口径：** 州级第一步按绝对报告数；第二步按身份盗窃数；包括 DC/PR。

**题库列出的数据来源：**
- `2024_CSN_State_Rankings_Identity_Theft_Reports.csv`
- `2024_CSN_State_Rankings_Fraud_and_Other_Reports.csv`
- `state_msa_identity_theft_data_*.csv`

**实际文件表头：**

- `2024_CSN_State_Rankings_Fraud_and_Other_Reports.csv` 等 2 个文件：`Rank` / `State` / `Reports per 100K Population` / `# of Reports`。
- `state_msa_identity_theft_data_Alabama.csv` 等 52 个文件：`Metropolitan Area` / `# of Reports`。

**潜在关联题：** legal-hard-23, legal-hard-14, legal-hard-16。

**具体可能复用：** 两张州表连接及都市区实体处理。

**不能直接沿用：** 不能沿用 hard-23 的人口密度排序；不能沿用新英格兰筛选。

**审核提示：** 已有地名格式评分争议；统计步骤与输出规范分别审核。

**关系／证据状态：** 内容级候选，未完成实际入库 payload 的泄漏审核；未确定 history/test 角色。

### 23. legal-easy-25

**原题：** Which branch of the U.S. Military had the largest "Median Fraud Loss" reported by its service members in 2024?

**中文摘要：** 2024 年服役人员报告的诈骗损失中位数最高的军种

**原题库难度：** easy；**本次任务族：** 军种损失比较。

**主要操作：** 金额解析；中位数字段；argmax。

**关键要求／待明确口径：** 2024；军种；Median Fraud Loss。

**题库列出的数据来源：**
- `2024_CSN_Fraud, Identity Theft, and Other Reports by Military Branch.csv`

**实际文件表头：**

- `2024_CSN_Fraud, Identity Theft, and Other Reports by Military Branch.csv`：`Military Branch` / `# of Reports` / `# of Fraud Reports` / `% Reporting Fraud Loss` / `Total Fraud Loss` / `Median Fraud Loss`。

**潜在关联题：** legal-easy-5, legal-hard-28。

**具体可能复用：** 与 easy-5 有金额解析弱关联；与 hard-28 仅人群主题相近。

**不能直接沿用：** Median 不等于 Total；军种之间与军人/一般人口之间比较不同。

**审核提示：** 单独表，暂无强直接复用关系；不据此宣称严格无关。

**关系／证据状态：** 内容级候选，未完成实际入库 payload 的泄漏审核；未确定 history/test 角色。

### 24. legal-easy-26

**原题：** Which states had "Identity Theft" as their top report category?

**中文摘要：** Identity Theft 位列报告类别第一的州

**原题库难度：** easy；**本次任务族：** 州内类别排名。

**主要操作：** 按州分组；最大类别判断；州列表。

**关键要求／待明确口径：** Identity Theft 排名第一；州级列表。

**题库列出的数据来源：**
- `2024_CSN_State_Top_Ten_Report_Categories.csv`

**实际文件表头：**

- `2024_CSN_State_Top_Ten_Report_Categories.csv`：`State` / `Category` / `# of Reports` / `Percentage`。

**潜在关联题：** legal-easy-27, legal-easy-12。

**具体可能复用：** 同一州类别表、计数字段和州粒度。

**不能直接沿用：** Top-1 与 Top-10 不同；原表没有显式 Rank，要核验用计数或原顺序。

**审核提示：** 并列及州范围处理需固定；完整所有州榜单可能覆盖 easy-27。

**关系／证据状态：** 内容级候选，未完成实际入库 payload 的泄漏审核；未确定 history/test 角色。

### 25. legal-easy-27

**原题：** How many states had "Prizes, Sweepstakes and Lotteries" in their top-10 report categories in 2024?

**中文摘要：** 2024 年前十报告类别包含 Prizes, Sweepstakes and Lotteries 的州数

**原题库难度：** easy；**本次任务族：** 州内类别排名。

**主要操作：** 类别成员判断；distinct 州计数。

**关键要求／待明确口径：** 2024；Prizes, Sweepstakes and Lotteries 属于 Top-10。

**题库列出的数据来源：**
- `2024_CSN_State_Top_Ten_Report_Categories.csv`

**实际文件表头：**

- `2024_CSN_State_Top_Ten_Report_Categories.csv`：`State` / `Category` / `# of Reports` / `Percentage`。

**潜在关联题：** legal-easy-26。

**具体可能复用：** 同一表和每州类别结构。

**不能直接沿用：** 不能只看第一名；州去重；表本身为 Top-10 需核验范围。

**审核提示：** 不是数匹配行而是数州，重复行处理要明确。

**关系／证据状态：** 内容级候选，未完成实际入库 payload 的泄漏审核；未确定 history/test 角色。

### 26. legal-hard-28

**原题：** In 2024, as a percentage of all reports for the same demographic, did military consumers report a higher percentage of Imposter Scams than the general population? Answer Yes or No. No explanation needed.

**中文摘要：** 2024 年军人群体的冒名诈骗报告占比是否高于一般人群；分别以各群体全部报告为分母

**原题库难度：** hard；**本次任务族：** 群体比例比较。

**主要操作：** 不同群体的分子分母；占比比较。

**关键要求／待明确口径：** 2024；Imposter Scams；各人群全部报告为各自分母。

**题库列出的数据来源：**
- `2024_CSN_Top_10_Fraud_Categories_by_Military_Consumers.csv`
- `2024_CSN_Report_Categories.csv`

**实际文件表头：**

- `2024_CSN_Report_Categories.csv`：`Rank` / `Category` / `# of Reports` / `Percentage`。
- `2024_CSN_Top_10_Fraud_Categories_by_Military_Consumers.csv`：`Rank` / `Category` / `Num of Reports` / `% Reporting $ Loss` / `Total $ Loss` / `Median $ Loss`。

**潜在关联题：** legal-easy-12, legal-easy-13, legal-easy-25。

**具体可能复用：** 诈骗类别识别和总体比例；军种题仅主题关联。

**不能直接沿用：** % Reporting $ Loss 不是 Imposter 占全部报告比例；不能用军种中位损失。

**审核提示：** 题库列出的军人诈骗 Top-10 表不直接含人群全部报告分母；原运行无 T/S；必须核对所需补充来源。

**关系／证据状态：** 内容级候选，未完成实际入库 payload 的泄漏审核；未确定 history/test 角色。

### 27. legal-hard-29

**原题：** Among states with 5 or more metro areas, which metropolitan area had the largest percentage of fraud reports in its own state?

**中文摘要：** 至少五个都市区的州中，诈骗报告占本州比例最大的都市区

**原题库难度：** hard；**本次任务族：** 州内都市区份额。

**主要操作：** 通配文件合并；州内数量门槛；占比排名。

**关键要求／待明确口径：** 每州至少五个都市区；本州分母；Fraud 比例。

**题库列出的数据来源：**
- `state_msa_fraud_and_other_data_*.csv`

**实际文件表头：**

- `state_msa_fraud_and_other_data_Alabama.csv` 等 52 个文件：`Metropolitan Area` / `# of Reports`。

**潜在关联题：** legal-hard-16, legal-hard-8, legal-hard-30。

**具体可能复用：** 都市区州归属、州内分组和份额计算。

**不能直接沿用：** 至少五个与至少两个不同；Fraud vs Fraud and Other；分母不可照搬。

**审核提示：** 文件合并 Fraud and Other，原题只写 fraud，需固定口径及都市区范围。

**关系／证据状态：** 内容级候选，未完成实际入库 payload 的泄漏审核；未确定 history/test 角色。

### 28. legal-hard-30

**原题：** Does there exist a metropolitan area in which the number of reports of identity theft exceeded the number of reports of fraud in 2024? Answer with Yes or No. No explanation needed.

**中文摘要：** 2024 年是否存在身份盗窃报告多于诈骗报告的都市区

**原题库难度：** hard；**本次任务族：** 都市区跨类型比较。

**主要操作：** 两组州文件合并；实体连接；计数比较；存在判断。

**关键要求／待明确口径：** 2024；同一都市区 Identity Theft > Fraud；Yes/No。

**题库列出的数据来源：**
- `state_msa_fraud_and_other_data_*.csv`
- `state_msa_identity_theft_data_*.csv`

**实际文件表头：**

- `state_msa_fraud_and_other_data_Alabama.csv` 等 104 个文件：`Metropolitan Area` / `# of Reports`。

**潜在关联题：** legal-hard-8, legal-hard-14, legal-hard-15, legal-hard-29。

**具体可能复用：** 都市区匹配、跨文件重复识别。

**不能直接沿用：** 不能默认 Fraud and Other 等于 Fraud；与汇总/排名目标不同。

**审核提示：** 旧运行提出数据缺口；先核验是否有可分离的 Fraud 数值及参考答案依据。

**关系／证据状态：** 内容级候选，未完成实际入库 payload 的泄漏审核；未确定 history/test 角色。

## 需要优先澄清的口径

1. **H6/H7 错位表头与类别范围**：前者已确认 CSV 事实，后者需确认任务范围和参考解法。字段语义修正与补充用户目标是不同机制。
2. **E4 frauds 与 Fraud & Other**：本地网页渠道实际上标为 Fraud & Other。按该字段三年求和为 2,111,635，与题库匹配，但不应据此说所有数值都是纯 fraud。
3. **E19 分档重叠**：文件同时提供 $1–$1,000 总档及十个 $100 细档，不能把所有21行直接当互斥区间合计。分母仍需结合参考依据确认。
4. **H22 分母疑点**：New Accounts 62,982 除以 Identity Theft 1,135,291 约为 0.0555，匹配题库；原题却写 all reports。三类合计分母会得到约0.0097。这里只指出不一致线索，不擅自更正题面或标准答案。
5. **都市区口径**：H14 要 distinct，H16 明确按各所属州分别计入；有些文件还含 Micropolitan 行。去重、区域纳入和统计单位不能统一套用。
6. **H28 军人分母**：题目列出的军人诈骗前十表有 `% Reporting $ Loss`，它不是“某类别占全部报告比例”；需要另核对全体军人报告分母。原运行虽通过答案评分，没有 T/S。
7. **H29/H30 类型边界**：文件标 Fraud and Other，题面使用 Fraud；需确认有无纯 Fraud 数量及参考答案采用的口径。

## 本轮之后的审核顺序（尚未选题）

先确认这份标签方式，特别是 H6/H7 的数据适用性与方向性风险。再重点审核年度类型占比 E10/E11/E20、都市区 H14/H15/H16、分母 H22/H28/H30。确认后才形成 Legal 9 个历史候选与 19 个测试候选。全部过程以内容与审核证据为依据，不依据哪种分组会让记忆结果更好。

## 来源

- [Legal 原始题库](</Users/estella/Uchicago_Job/学习在芝大/第四学期/Capstone II/Github/capstone/pneuma-seeker/data_src/legal/legal_tabular.json>)
- [原始运行](</Users/estella/Uchicago_Job/学习在芝大/第四学期/Capstone II/Github/capstone/results/baseline_single_turn_legal_20261018/raw.jsonl>)
- [共享类别年度 CSV](</Users/estella/Uchicago_Job/学习在芝大/第四学期/Capstone II/Github/capstone/pneuma-seeker/data_src/legal/dataset/2024_CSN_Top_Three_Identity_Theft_Reports_by_Year.csv>)