# Environment 17 题标签分析 v1

日期：2026-10-23。仅Environment，沿用Legal/Wildfire标准。未分配history/test角色；未修改题目、数据和评分；未运行模型。easy/hard为原始描述标签。

## 使用说明

原题、来源、表头、已保存运行是仓库事实；任务族、关联及审核建议是本次分析，不是官方标签。候选关联有方向性，未列出不等于不相关。旧对错不用于优化划分。执行和评分通过均不能认证历史口径。本文含评审用答案，不可整份导入记忆库。

本次核算easy-1原始行口径，并检查实验室表、降雨表和EJ字段；未独立重算其他16题，也未查询在线数据库。操作描述是审核框架，尚非认证标准解法。

## 示范：hard-11 与 hard-13

|维度|hard-11|hard-13|
|---|---|---|
|目标|不达标样本的采样前一日平均降雨|同日存在达标及不达标点的天数|
|地点|Pleasure Bay两个采样点|Constitution North/Middle/South|
|达标规则|≤104|<104|
|不达标规则（准确数值时）|>104|≥104|
|汇总单位|失败样本及对应降雨；按日还是样本需审核|符合混合条件的不同日期|
|额外条件|排除同文件Castle Island点|限定2024，至少两个可判断点|

两题均需解释Date、Tag和Enterococcus成对字段，可能复用宽转长和采样点处理经验，但不使用同一个CSV，也不能直接复用地点、阈值或汇总单位。

**具体文件事实：** Pleasure Bay/Castle Island文件860行；Constitution文件1880行。前者有<标签，后者有<和>标签。不能无条件忽略Tag。hard-10明确规定<x按x/2、>x按x，但这不自动成为hard-11/13的规则。

**冲突边界的限制：** 两份文件中，对Enterococcus数值列进行数值解析后没有发现恰好104的读数。因而≤与<是任务定义上的潜在冲突，不能声称这一差异已经在当前数据中改变答案。需要检查实际相关记录及系统表达；若后来人为加入边界样本，属于新验证变体，必须另行标记并重算标准答案。

旧运行hard-11得0.37、hard-13得11并通过原评分。本次没有独立重算它们。这两条不能仅凭通过标签直接认定为已审核历史。

方向性审核：H11作为历史给H13时，检查是否误沿用≤或按样本平均；H13给H11时，检查是否误沿用<、2024或按天计数。题目不同且数值结果不能直接互换，但实际脚本/总结仍需泄漏审核。

## 其他已核对事实

1. easy-1原始2013文件15388行，738个yes，按全部行作分母得到4.7959449%，三位小数4.796。旧运行去重后4.801，提示计数单位影响结果；这不证明原始每行在科学意义上必然是独立样本，也不直接证明关闭事件。
2. 水质年度文件使用Fresh/Marine，Violation存在no/No等大小写差异；缺失和未知不能直接当作安全。
3. 降雨表包含Max/Min汇总行、带年份的极值文本和M缺失标记。须先筛真实年份，不能将汇总行加入中位数或年度排序。
4. EJ表同时有Percent of EJ block groups与Percent of population in EJ BGs；两个百分比不同。
5. easy-6题面2002–2023，data_sources缺2023文件，需审核实际覆盖。
6. hard-10使用前三日雨量；1/2/3-Day Rain是否累计窗口须核对，不能仅凭列名认定可加。hard-19的True/False语义需先确定。

## 17题概览

|题号|任务族|操作|优先关联题|
|---|---|---|---|
| environment-easy-1 | 年度样本超标率 | 年份筛选；Violation规范化；计数；百分比 | easy-3, easy-4, easy-6 |
| environment-easy-2 | 淡水跨年超标 | 多年合并；Fresh筛选；年度率；平均比较 | easy-6, hard-15, hard-18, easy-3 |
| environment-easy-3 | 海滩两年变化 | 两年连接；按海滩率；缺失排除；计数 | easy-1, easy-2, hard-15 |
| environment-easy-4 | 指定海滩达标 | 社区地点筛选；跨年合并；达标率 | easy-1, easy-6, hard-10 |
| environment-easy-5 | 地区夏季降雨 | 真实年份筛选；三月求和；地区最大值 | hard-14, hard-17, hard-18, hard-19, hard-20 |
| environment-easy-6 | 海水历史超标 | 跨年合并；Marine筛选；平均或合并率 | easy-2, hard-16, hard-19, easy-1 |
| environment-hard-7 | EJ群体超标差 | 社区连接；EJ人口比例筛选；组率；差值 | hard-10, easy-6 |
| environment-hard-10 | EJ与实验室相关 | 社区筛选；采样点整理；检出限转换；三日降雨相关 | hard-7, hard-11, hard-13, easy-4 |
| environment-hard-11 | 不达标样本与前日降雨 | 选Pleasure Bay两点；宽转长；阈值；平均 | hard-13, hard-10 |
| environment-hard-13 | 同日采样点一致性 | 2024筛选；三点阈值分类；按日存在判断；计数 | hard-11, hard-10 |
| environment-hard-14 | 月降雨与超标相关比较 | 2007–2009夏季；地区映射；同月插补；月对齐；相关 | easy-5, easy-2, easy-6, hard-18 |
| environment-hard-15 | 淡水海滩污染排名 | Fresh；完整四年；海滩年率；平均排名 | easy-2, easy-3, hard-16, hard-20 |
| environment-hard-16 | 海水长期无超标 | Marine；跨年合并；海滩识别；从未超标判断 | easy-6, hard-15, easy-3 |
| environment-hard-17 | 选最雨年份后算海滩率 | Chatham夏季总量；同月插补；选年份；海滩季节率 | easy-5, hard-14, hard-19, hard-20 |
| environment-hard-18 | 年度同向变化 | 2020–2023年度率；降雨汇总；插补；相邻年方向比较 | hard-14, easy-2, easy-5, hard-19 |
| environment-hard-19 | 同比最大变化年份比较 | Marine年均率；同比差；Boston/Chatham夏季；argmax比较 | hard-18, hard-14, easy-6, hard-17 |
| environment-hard-20 | 选最旱城市后污染排名 | 2015夏季降雨；城市最小值；海滩污染Top-3 | easy-5, hard-17, hard-15 |

## 逐题标注

### 01. environment-easy-1

**原题：** What percentage (to 3 decimal places) of water samples collected from Massachusetts beaches during the 2013 bathing season exceeded bacterial standards, leading to temporary closures?

**原难度标签：** easy

**任务族:** 年度样本超标率

**主要操作:** 年份筛选；Violation规范化；计数；百分比

**关键要求／待明确口径:** 2013；Massachusetts；水样分母；三位小数

**题库列出的来源：**

- `water-body-testing-2013.csv`

**实际文件表头（相同表头合并展示）：**

- `water-body-testing-2013.csv`: `Community Code` / `Community` / `County Code` / `County Description` / `Year` / `Sample Date` / `Beach Name` / `Beach Type Description` / `Organism` / `Indicator Level` / `Violation`

**潜在关联题：** environment-easy-3, environment-easy-4, environment-easy-6

**具体可能复用:** Violation含义、年度字段和yes/no规范化

**不能直接沿用:** 样本行不等于海滩日；超标不等于已经核实临时关闭事件

**审核提示:** 本地15388行、738个yes，738/15388×100=4.796，匹配题库。旧运行去重得4.801；不要将该去重规则当通用知识。已有同题开发记忆需隔离。

**状态：** 内容级关联候选，实际记忆内容待泄漏审核，未分配历史／测试角色。

### 02. environment-easy-2

**原题：** Between 2002 and 2023 (inclusive), which years had a bacterial exceedance rate in water samples collected from freshwater beaches higher than the average freshwater beach exceedance rate (to 2 decimal places)?

**原难度标签：** easy

**任务族:** 淡水跨年超标

**主要操作:** 多年合并；Fresh筛选；年度率；平均比较

**关键要求／待明确口径:** 2002–2023；淡水；高于历史平均；两位小数及舍入次序待定

**题库列出的来源：**

- `water-body-testing-2002.csv`
- `water-body-testing-2003.csv`
- `water-body-testing-2004.csv`
- `water-body-testing-2005.csv`
- `water-body-testing-2006.csv`
- `water-body-testing-2007.csv`
- `water-body-testing-2008.csv`
- `water-body-testing-2009.csv`
- `water-body-testing-2010.csv`
- `water-body-testing-2011.csv`
- `water-body-testing-2012.csv`
- `water-body-testing-2013.csv`
- `water-body-testing-2014.csv`
- `water-body-testing-2015.csv`
- `water-body-testing-2016.csv`
- `water-body-testing-2017.csv`
- `water-body-testing-2018.csv`
- `water-body-testing-2019.csv`
- `water-body-testing-2020.csv`
- `water-body-testing-2021.csv`
- `water-body-testing-2022.csv`
- `water-body-testing-2023.csv`

**实际文件表头（相同表头合并展示）：**

- `water-body-testing-2002.csv` 等 22 个文件: `Community Code` / `Community` / `County Code` / `County Description` / `Year` / `Sample Date` / `Beach Name` / `Beach Type Description` / `Organism` / `Indicator Level` / `Violation`

**潜在关联题：** environment-easy-6, environment-hard-15, environment-hard-18, environment-easy-3

**具体可能复用:** 年度表结构、Fresh标签、Violation清洗

**不能直接沿用:** 年度率简单平均与合并样本率不同；按海滩日去重不是题面明确要求

**审核提示:** 旧答案通过，但脚本按beach/date合并并先舍入总体比例；需独立验证单位、权重与比较尺度，不能由通过标签认证。

**状态：** 内容级关联候选，实际记忆内容待泄漏审核，未分配历史／测试角色。

### 03. environment-easy-3

**原题：** How many beaches had a higher bacterial exceedance rate for water samples collected in 2013 compared to 2012, excluding those with no samples in 2012?

**原难度标签：** easy

**任务族:** 海滩两年变化

**主要操作:** 两年连接；按海滩率；缺失排除；计数

**关键要求／待明确口径:** 2013率>2012；排除2012无样本海滩；返回海滩数

**题库列出的来源：**

- `water-body-testing-2012.csv`
- `water-body-testing-2013.csv`

**实际文件表头（相同表头合并展示）：**

- `water-body-testing-2012.csv` 等 2 个文件: `Community Code` / `Community` / `County Code` / `County Description` / `Year` / `Sample Date` / `Beach Name` / `Beach Type Description` / `Organism` / `Indicator Level` / `Violation`

**潜在关联题：** environment-easy-1, environment-easy-2, environment-hard-15

**具体可能复用:** 年度表解析、海滩识别和按海滩汇总

**不能直接沿用:** 不能沿用总体单年分母；缺失年份不按安全；海滩名未必全局唯一

**审核提示:** 旧答案通过，未独立重算；核对社区与海滩联合键、2013无样本情况及重复样本定义。

**状态：** 内容级关联候选，实际记忆内容待泄漏审核，未分配历史／测试角色。

### 04. environment-easy-4

**原题：** What is the percentage (to integer) of time in 2019 to 2023 (inclusive) that the water quality at Quincy's Wollaston Beach has met swimming standards?

**原难度标签：** easy

**任务族:** 指定海滩达标

**主要操作:** 社区地点筛选；跨年合并；达标率

**关键要求／待明确口径:** Quincy Wollaston；2019–2023；整数百分比；time与样本单位需确认

**题库列出的来源：**

- `water-body-testing-2019.csv`
- `water-body-testing-2020.csv`
- `water-body-testing-2021.csv`
- `water-body-testing-2022.csv`
- `water-body-testing-2023.csv`

**实际文件表头（相同表头合并展示）：**

- `water-body-testing-2019.csv` 等 5 个文件: `Community Code` / `Community` / `County Code` / `County Description` / `Year` / `Sample Date` / `Beach Name` / `Beach Type Description` / `Organism` / `Indicator Level` / `Violation`

**潜在关联题：** environment-easy-1, environment-easy-6, environment-hard-10

**具体可能复用:** 地名匹配、Violation清洗；与hard-10有地点关联

**不能直接沿用:** 达标与超标方向相反；例行样本比例不自动等于时间比例；年度表与实验室表不同

**审核提示:** 旧答案86通过，以样本比例解释time；核对多个Wollaston名称、缺失标记和样本/日期/时间分母。

**状态：** 内容级关联候选，实际记忆内容待泄漏审核，未分配历史／测试角色。

### 05. environment-easy-5

**原题：** Which region out of Boston, Chatham, Amherst, Ashburnham, had the most rainfall in June, July, August, in 2020?

**原难度标签：** easy

**任务族:** 地区夏季降雨

**主要操作:** 真实年份筛选；三月求和；地区最大值

**关键要求／待明确口径:** 2020；Jun/Jul/Aug；四个指定地区

**题库列出的来源：**

- `monthly_precipitations_boston.csv`
- `monthly_precipitations_chatham.csv`
- `monthly_precipitations_amherst.csv`
- `monthly_precipitations_ashburnham.csv`

**实际文件表头（相同表头合并展示）：**

- `monthly_precipitations_boston.csv` 等 4 个文件: `Year` / `Jan` / `Feb` / `Mar` / `Apr` / `May` / `Jun` / `Jul` / `Aug` / `Sep` / `Oct` / `Nov` / `Dec` / `Annual`

**潜在关联题：** environment-hard-14, environment-hard-17, environment-hard-18, environment-hard-19, environment-hard-20

**具体可能复用:** 月列解析、M缺失值识别、排除Max/Min行

**不能直接沿用:** 不能将2020筛选沿用于其他年份；Annual列不是夏季；其他题的插补规则不自动适用

**审核提示:** 旧答案Ashburnham通过。需检查2020选中月份是否缺失；原题未明确插补规则。

**状态：** 内容级关联候选，实际记忆内容待泄漏审核，未分配历史／测试角色。

### 06. environment-easy-6

**原题：** What is the average historical exceedance rate (to 2 decimal places) for marine beaches from 2002 to 2023 (inclusive)?

**原难度标签：** easy

**任务族:** 海水历史超标

**主要操作:** 跨年合并；Marine筛选；平均或合并率

**关键要求／待明确口径:** 2002–2023；Marine；两位小数；平均权重待确认

**题库列出的来源：**

- `water-body-testing-2022.csv`
- `water-body-testing-2021.csv`
- `water-body-testing-2020.csv`
- `water-body-testing-2019.csv`
- `water-body-testing-2018.csv`
- `water-body-testing-2017.csv`
- `water-body-testing-2016.csv`
- `water-body-testing-2015.csv`
- `water-body-testing-2014.csv`
- `water-body-testing-2013.csv`
- `water-body-testing-2012.csv`
- `water-body-testing-2011.csv`
- `water-body-testing-2010.csv`
- `water-body-testing-2009.csv`
- `water-body-testing-2008.csv`
- `water-body-testing-2007.csv`
- `water-body-testing-2006.csv`
- `water-body-testing-2005.csv`
- `water-body-testing-2004.csv`
- `water-body-testing-2003.csv`
- `water-body-testing-2002.csv`

**实际文件表头（相同表头合并展示）：**

- `water-body-testing-2022.csv` 等 21 个文件: `Community Code` / `Community` / `County Code` / `County Description` / `Year` / `Sample Date` / `Beach Name` / `Beach Type Description` / `Organism` / `Indicator Level` / `Violation`

**潜在关联题：** environment-easy-2, environment-hard-16, environment-hard-19, environment-easy-1

**具体可能复用:** 年度结构、海滩类型和Violation规范化

**不能直接沿用:** 不能保留Fresh筛选；样本合并率不等于年度或海滩平均；缺失处理须单列

**审核提示:** 题面含2023但data_sources缺2023；旧输出5.14通过。先核对实际读取年份与参考解法，不据通过结果认定来源列表完整。

**状态：** 内容级关联候选，实际记忆内容待泄漏审核，未分配历史／测试角色。

### 07. environment-hard-7

**原题：** What was the difference in bacterial exceedance rates (to 2 decimal places) for marine beach samples collected in 2023 between communities with more than 50% environmental justice (EJ) populations and those with less than 25% EJ populations?

**原难度标签：** hard

**任务族:** EJ群体超标差

**主要操作:** 社区连接；EJ人口比例筛选；组率；差值

**关键要求／待明确口径:** 2023；Marine；EJ人口>50%与<25%；两位小数；方向待固定

**题库列出的来源：**

- `environmental-justice-populations.csv`
- `water-body-testing-2023.csv`

**实际文件表头（相同表头合并展示）：**

- `environmental-justice-populations.csv`: `OBJECTID` / `Municipality` / `EJ criteria` / `Number of EJ block groups` / `Total number of block groups` / `Percent of EJ block groups` / `Population in EJ block groups` / `Total population` / `Percent of population in EJ BGs`
- `water-body-testing-2023.csv`: `Community Code` / `Community` / `County Code` / `County Description` / `Year` / `Sample Date` / `Beach Name` / `Beach Type Description` / `Organism` / `Indicator Level` / `Violation`

**潜在关联题：** environment-hard-10, environment-easy-6

**具体可能复用:** Municipality与Community匹配、EJ人口百分比字段

**不能直接沿用:** 人口百分比不等于EJ block groups百分比；不得沿用>90%；百分点差不等于相对增长

**审核提示:** 旧运行未执行S；给出4.45而基准10.87。EJ criteria多种行的选择须核验，不能把单个MIE行直接当综合人口总量。

**状态：** 内容级关联候选，实际记忆内容待泄漏审核，未分配历史／测试角色。

### 08. environment-hard-10

**原题：** For Boston Harbor beaches located in communities with more than 90% environmental justice (EJ) populations, what is the Pearson correlation (to 3 decimal places) between rainfall in the past 3 days and Enterococcus levels? Estimate Enterococcus levels labeled as less than x as x/2, and those labeled as greater than x as x.

**原难度标签：** hard

**任务族:** EJ与实验室相关

**主要操作:** 社区筛选；采样点整理；检出限转换；三日降雨相关

**关键要求／待明确口径:** Boston Harbor；EJ>90%；<x按x/2，>x按x；Pearson；三位小数

**题库列出的来源：**

- `environmental-justice-populations.csv`
- `water-body-testing-2023.csv`
- `wollaston_beach_datasheet.csv`

**实际文件表头（相同表头合并展示）：**

- `environmental-justice-populations.csv`: `OBJECTID` / `Municipality` / `EJ criteria` / `Number of EJ block groups` / `Total number of block groups` / `Percent of EJ block groups` / `Population in EJ block groups` / `Total population` / `Percent of population in EJ BGs`
- `water-body-testing-2023.csv`: `Community Code` / `Community` / `County Code` / `County Description` / `Year` / `Sample Date` / `Beach Name` / `Beach Type Description` / `Organism` / `Indicator Level` / `Violation`
- `wollaston_beach_datasheet.csv`: `Date` / `1-Day Rain` / `2-Day Rain` / `3-Day Rain` / `Tag (Milton Road)` / `Enterococcus (Milton Road)` / `Tag (Channing Street)` / `Enterococcus (Channing Street)` / `Tag (Sachem Street)` / `Enterococcus (Sachem Street)` / `Tag (Rice Road)` / `Enterococcus (Rice Road)`

**潜在关联题：** environment-hard-7, environment-hard-11, environment-hard-13, environment-easy-4

**具体可能复用:** EJ社区键、Date、Tag与Enterococcus成对整理

**不能直接沿用:** 不能将一日降雨替代三日；不能在未核对窗口含义前把1/2/3-Day Rain直接相加；检出限规则只在本题明确

**审核提示:** 旧结果0.240未通过0.206。年度来源2023与实验室样例2024存在时间对齐待核对；固定采样点重复雨量的权重。

**状态：** 内容级关联候选，实际记忆内容待泄漏审核，未分配历史／测试角色。

### 09. environment-hard-11

**原题：** What was the average rainfall (to 2 decimal places) in the one-day period before sampling when water samples from Pleasure Bay Beach failed to meet swimming standards? A sample meets the standard if it contains fewer than or equal to 104 counts of Enterococcus per 100 milliliters of water.

**原难度标签：** hard

**任务族:** 不达标样本与前日降雨

**主要操作:** 选Pleasure Bay两点；宽转长；阈值；平均

**关键要求／待明确口径:** 达标≤104；不达标>104；采样前一日；两位小数

**题库列出的来源：**

- `pleasure_bay_and_castle_island_beach_datasheet.csv`

**实际文件表头（相同表头合并展示）：**

- `pleasure_bay_and_castle_island_beach_datasheet.csv`: `Date` / `1-Day Rain` / `2-Day Rain` / `3-Day Rain` / `Tag (Pleasure Bay @ Broadway)` / `Enterococcus (Pleasure Bay @ Broadway)` / `Tag (Pleasure Bay @ Flagpole)` / `Enterococcus (Pleasure Bay @ Flagpole)` / `Tag (Castle Island Playground)` / `Enterococcus (Castle Island Playground)`

**潜在关联题：** environment-hard-13, environment-hard-10

**具体可能复用:** Tag/数值配对、日期与采样点结构、降雨字段

**不能直接沿用:** 不能加入Castle Island；按失败样本平均与按失败日期平均不同；不能把≤规则当全局标准

**审核提示:** 旧结果0.37通过，本次未重算。文件含860行及Castle Island点，必须筛选；标签删失读数仍需解释。

**状态：** 内容级关联候选，实际记忆内容待泄漏审核，未分配历史／测试角色。

### 10. environment-hard-13

**原题：** How many days in 2024 at Constitution Beach had one sampling point meet the standard while another did not? A sample meets the standard if it contains fewer than 104 counts of Enterococcus per 100 milliliters of water.

**原难度标签：** hard

**任务族:** 同日采样点一致性

**主要操作:** 2024筛选；三点阈值分类；按日存在判断；计数

**关键要求／待明确口径:** Constitution；2024；达标<104；同日有达标及不达标点

**题库列出的来源：**

- `constitution_beach_datasheet.csv`

**实际文件表头（相同表头合并展示）：**

- `constitution_beach_datasheet.csv`: `Date` / `1-Day Rain` / `2-Day Rain` / `3-Day Rain` / `Tag (North)` / `Enterococcus (North)` / `Tag (Middle)` / `Enterococcus (Middle)` / `Tag (South)` / `Enterococcus (South)`

**潜在关联题：** environment-hard-11, environment-hard-10

**具体可能复用:** 采样点宽表、标签解释、日期解析

**不能直接沿用:** 不能沿用≤104；样本数不能代替天数；缺失点不自动不达标

**审核提示:** 旧结果11通过，未独立重算。全文件1880行，先限定2024；至少有两个可判断点。无104读数使边界差异未必影响当前输出。

**状态：** 内容级关联候选，实际记忆内容待泄漏审核，未分配历史／测试角色。

### 11. environment-hard-14

**原题：** From 2007 to 2009 (inclusive), between fresh water beaches and marine beaches, which had a higher correlation between monthly rainfall and their exceedance rate in the summer (Jun, Jul, Aug)? Regions whose rainfall data effect Fresh water beaches are Boston, Chatham, Amherst, Ashburnham. Regions whose rainfall data effect Marine beaches are Boston and Chatham. Impute missing values with median of the month in non-missing years. Answer with either 'Freshwater' or 'Marine'.

**原难度标签：** hard

**任务族:** 月降雨与超标相关比较

**主要操作:** 2007–2009夏季；地区映射；同月插补；月对齐；相关

**关键要求／待明确口径:** Fresh用四地，Marine用Boston/Chatham；非缺失年份同月中位数；返回类型

**题库列出的来源：**

- `water-body-testing-2009.csv`
- `water-body-testing-2008.csv`
- `water-body-testing-2007.csv`
- `monthly_precipitations_boston.csv`
- `monthly_precipitations_chatham.csv`
- `monthly_precipitations_amherst.csv`
- `monthly_precipitations_ashburnham.csv`

**实际文件表头（相同表头合并展示）：**

- `water-body-testing-2009.csv` 等 3 个文件: `Community Code` / `Community` / `County Code` / `County Description` / `Year` / `Sample Date` / `Beach Name` / `Beach Type Description` / `Organism` / `Indicator Level` / `Violation`
- `monthly_precipitations_boston.csv` 等 4 个文件: `Year` / `Jan` / `Feb` / `Mar` / `Apr` / `May` / `Jun` / `Jul` / `Aug` / `Sep` / `Oct` / `Nov` / `Dec` / `Annual`

**潜在关联题：** environment-easy-5, environment-easy-2, environment-easy-6, environment-hard-18

**具体可能复用:** 降雨清洗、年度水质结构、海滩类型与月键

**不能直接沿用:** 不能将月相关替换为年度同升同降；地区平均与总和需固定；不要混用Fresh/Marine映射

**审核提示:** 旧答案Marine通过。固定插补参考年份和逐地区逐月份计算方式，不把Max/Min汇总行加入中位数。

**状态：** 内容级关联候选，实际记忆内容待泄漏审核，未分配历史／测试角色。

### 12. environment-hard-15

**原题：** Which fresh water beach is the most polluted since 2020 (inclusive)? Most polluted is defined as highest average exceedance rate since 2020, and only consider the beaches that are measured in all the years from 2020 to 2023 (inclusive).

**原难度标签：** hard

**任务族:** 淡水海滩污染排名

**主要操作:** Fresh；完整四年；海滩年率；平均排名

**关键要求／待明确口径:** 2020–2023每年有检测；最高平均超标率；返回海滩

**题库列出的来源：**

- `water-body-testing-2020.csv`
- `water-body-testing-2021.csv`
- `water-body-testing-2022.csv`
- `water-body-testing-2023.csv`

**实际文件表头（相同表头合并展示）：**

- `water-body-testing-2020.csv` 等 4 个文件: `Community Code` / `Community` / `County Code` / `County Description` / `Year` / `Sample Date` / `Beach Name` / `Beach Type Description` / `Organism` / `Indicator Level` / `Violation`

**潜在关联题：** environment-easy-2, environment-easy-3, environment-hard-16, environment-hard-20

**具体可能复用:** 海滩联合键、年率和完整年度覆盖判断

**不能直接沿用:** 不能沿用缺年视安全；平均年率与合并率不同；超标率不是平均菌浓度

**审核提示:** 旧答案Damon Pond通过，使用四年率简单平均；该权重需参考依据确认，完整每海滩年率表需泄漏审核。

**状态：** 内容级关联候选，实际记忆内容待泄漏审核，未分配历史／测试角色。

### 13. environment-hard-16

**原题：** How many marine beaches (from 2002 to 2023 inclusive) remained safe to swimming for the entire time (i.e., no violation at all throughout the seasons; if no data for a beach in a particular year, assume safe)?

**原难度标签：** hard

**任务族:** 海水长期无超标

**主要操作:** Marine；跨年合并；海滩识别；从未超标判断

**关键要求／待明确口径:** 2002–2023；无任何violation；缺年按安全；海滩数量

**题库列出的来源：**

- `water-body-testing-2002.csv`
- `water-body-testing-2003.csv`
- `water-body-testing-2004.csv`
- `water-body-testing-2005.csv`
- `water-body-testing-2006.csv`
- `water-body-testing-2007.csv`
- `water-body-testing-2008.csv`
- `water-body-testing-2009.csv`
- `water-body-testing-2010.csv`
- `water-body-testing-2011.csv`
- `water-body-testing-2012.csv`
- `water-body-testing-2013.csv`
- `water-body-testing-2014.csv`
- `water-body-testing-2015.csv`
- `water-body-testing-2016.csv`
- `water-body-testing-2017.csv`
- `water-body-testing-2018.csv`
- `water-body-testing-2019.csv`
- `water-body-testing-2020.csv`
- `water-body-testing-2021.csv`
- `water-body-testing-2022.csv`
- `water-body-testing-2023.csv`

**实际文件表头（相同表头合并展示）：**

- `water-body-testing-2002.csv` 等 22 个文件: `Community Code` / `Community` / `County Code` / `County Description` / `Year` / `Sample Date` / `Beach Name` / `Beach Type Description` / `Organism` / `Indicator Level` / `Violation`

**潜在关联题：** environment-easy-6, environment-hard-15, environment-easy-3

**具体可能复用:** 海滩键、Marine、Violation处理

**不能直接沿用:** 不能要求每年有数据；缺年安全不能传播到其他题；不能把未知标记默认安全

**审核提示:** 旧75未通过基准60。核对地点键、类型变更、未知Violation、总体海滩集合，未确定唯一错误原因。

**状态：** 内容级关联候选，实际记忆内容待泄漏审核，未分配历史／测试角色。

### 14. environment-hard-17

**原题：** What is the seasonal exceedance rate (in percentage, to 2 decimal places) of Chatham's Bucks Creek Beach in the summer (June, July, August) with the most rainfall in its area? Impute missing values with median of the month in non-missing years.

**原难度标签：** hard

**任务族:** 选最雨年份后算海滩率

**主要操作:** Chatham夏季总量；同月插补；选年份；海滩季节率

**关键要求／待明确口径:** Bucks Creek；Jun–Aug；最雨夏季；两位小数；年份搜索范围待固定

**题库列出的来源：**

- `monthly_precipitations_chatham.csv`
- `water-body-testing-2016.csv`

**实际文件表头（相同表头合并展示）：**

- `monthly_precipitations_chatham.csv`: `Year` / `Jan` / `Feb` / `Mar` / `Apr` / `May` / `Jun` / `Jul` / `Aug` / `Sep` / `Oct` / `Nov` / `Dec` / `Annual`
- `water-body-testing-2016.csv`: `Community Code` / `Community` / `County Code` / `County Description` / `Year` / `Sample Date` / `Beach Name` / `Beach Type Description` / `Organism` / `Indicator Level` / `Violation`

**潜在关联题：** environment-easy-5, environment-hard-14, environment-hard-19, environment-hard-20

**具体可能复用:** 降雨清洗、同月插补和夏季月份；水质日期筛选

**不能直接沿用:** 不能从data_sources只含2016反向直接选择答案年份；不得限定2020或2015

**审核提示:** 旧47.37通过。需检查搜索年份范围、未完整夏季及并列；题库来源可能透露选择结果，不能把gold来源清单当用户输入。

**状态：** 内容级关联候选，实际记忆内容待泄漏审核，未分配历史／测试角色。

### 15. environment-hard-18

**原题：** Is it true (answer with True or False) that the exceedance rate of fresh water beaches follow the same trend as the rainfall, from 2020 to 2023 (inclusive)? (e.g., they both increase and decrease together) Impute missing values with median of the month in non-missing years.

**原难度标签：** hard

**任务族:** 年度同向变化

**主要操作:** 2020–2023年度率；降雨汇总；插补；相邻年方向比较

**关键要求／待明确口径:** Fresh；2020–2023；同升同降；True/False

**题库列出的来源：**

- `monthly_precipitations_boston.csv`
- `monthly_precipitations_chatham.csv`
- `monthly_precipitations_amherst.csv`
- `monthly_precipitations_ashburnham.csv`
- `water-body-testing-2020.csv`
- `water-body-testing-2021.csv`
- `water-body-testing-2022.csv`
- `water-body-testing-2023.csv`

**实际文件表头（相同表头合并展示）：**

- `monthly_precipitations_boston.csv` 等 4 个文件: `Year` / `Jan` / `Feb` / `Mar` / `Apr` / `May` / `Jun` / `Jul` / `Aug` / `Sep` / `Oct` / `Nov` / `Dec` / `Annual`
- `water-body-testing-2020.csv` 等 4 个文件: `Community Code` / `Community` / `County Code` / `County Description` / `Year` / `Sample Date` / `Beach Name` / `Beach Type Description` / `Organism` / `Indicator Level` / `Violation`

**潜在关联题：** environment-hard-14, environment-easy-2, environment-easy-5, environment-hard-19

**具体可能复用:** Fresh率、地区降雨处理、年度键

**不能直接沿用:** 相关性不等于每步同向；月份变化不等于年度变化；单Boston不自动代表四地

**审核提示:** 旧False未通过True，旧回答描述月变化及单Boston。需固定地区汇总、年度率权重及不变年份的规则。

**状态：** 内容级关联候选，实际记忆内容待泄漏审核，未分配历史／测试角色。

### 16. environment-hard-19

**原题：** For marine beaches, is the year with the highest average exceedance rate difference (with the previous year) different or the same as the highest total rainfall difference (with the previous year)? Only count the rainfall in June, July, August in Boston and Chatham; impute missing values with median of the month in non-missing years. Answer with True or False.

**原难度标签：** hard

**任务族:** 同比最大变化年份比较

**主要操作:** Marine年均率；同比差；Boston/Chatham夏季；argmax比较

**关键要求／待明确口径:** 两系列最大同比差年份；Jun–Aug；同月插补；True/False含义待定

**题库列出的来源：**

- `water-body-testing-2002.csv`
- `water-body-testing-2003.csv`
- `water-body-testing-2004.csv`
- `water-body-testing-2005.csv`
- `water-body-testing-2006.csv`
- `water-body-testing-2007.csv`
- `water-body-testing-2008.csv`
- `water-body-testing-2009.csv`
- `water-body-testing-2010.csv`
- `water-body-testing-2011.csv`
- `water-body-testing-2012.csv`
- `water-body-testing-2013.csv`
- `water-body-testing-2014.csv`
- `water-body-testing-2015.csv`
- `water-body-testing-2016.csv`
- `water-body-testing-2017.csv`
- `water-body-testing-2018.csv`
- `water-body-testing-2019.csv`
- `water-body-testing-2020.csv`
- `water-body-testing-2021.csv`
- `water-body-testing-2022.csv`
- `water-body-testing-2023.csv`
- `monthly_precipitations_boston.csv`
- `monthly_precipitations_chatham.csv`

**实际文件表头（相同表头合并展示）：**

- `water-body-testing-2002.csv` 等 22 个文件: `Community Code` / `Community` / `County Code` / `County Description` / `Year` / `Sample Date` / `Beach Name` / `Beach Type Description` / `Organism` / `Indicator Level` / `Violation`
- `monthly_precipitations_boston.csv` 等 2 个文件: `Year` / `Jan` / `Feb` / `Mar` / `Apr` / `May` / `Jun` / `Jul` / `Aug` / `Sep` / `Oct` / `Nov` / `Dec` / `Annual`

**潜在关联题：** environment-hard-18, environment-hard-14, environment-easy-6, environment-hard-17

**具体可能复用:** 年度对齐、差分、插补及Marine处理

**不能直接沿用:** 最大绝对差和最大正差不同；不能未经确认把different编码True

**审核提示:** 旧回答两年份不同并输出True，题库False。原题different or the same无明确真假映射，需澄清后统一规则；不直接认定系统数值计算错。

**状态：** 内容级关联候选，实际记忆内容待泄漏审核，未分配历史／测试角色。

### 17. environment-hard-20

**原题：** In 2015, what are the three most polluted beaches of the city that had the least rainfall in the summer (June, July, August)?

**原难度标签：** hard

**任务族:** 选最旱城市后污染排名

**主要操作:** 2015夏季降雨；城市最小值；海滩污染Top-3

**关键要求／待明确口径:** 2015；Jun–Aug；最少雨城市；三个海滩；污染定义待确认

**题库列出的来源：**

- `monthly_precipitations_boston.csv`
- `monthly_precipitations_chatham.csv`
- `monthly_precipitations_amherst.csv`
- `monthly_precipitations_ashburnham.csv`
- `water-body-testing-2015.csv`

**实际文件表头（相同表头合并展示）：**

- `monthly_precipitations_boston.csv` 等 4 个文件: `Year` / `Jan` / `Feb` / `Mar` / `Apr` / `May` / `Jun` / `Jul` / `Aug` / `Sep` / `Oct` / `Nov` / `Dec` / `Annual`
- `water-body-testing-2015.csv`: `Community Code` / `Community` / `County Code` / `County Description` / `Year` / `Sample Date` / `Beach Name` / `Beach Type Description` / `Organism` / `Indicator Level` / `Violation`

**潜在关联题：** environment-easy-5, environment-hard-17, environment-hard-15

**具体可能复用:** 城市降雨排序、地名映射、海滩分组

**不能直接沿用:** 不能自动沿用hard-15超标率；当前污染可能按菌浓度而非率；最旱不是最雨

**审核提示:** 旧列表通过，按年度Enterococci均值排名。需核实污染定义、夏季是否仅用于选城市、检出限和并列规则，不能以通过结果反推定义。

**状态：** 内容级关联候选，实际记忆内容待泄漏审核，未分配历史／测试角色。


## 优先审核顺序

先确认hard-11/13示范中阈值与单位的区分；再审核easy-1/2/6的分母、权重和年度覆盖；接着核验EJ人口字段、降雨清洗及窗口定义；最后统一hard-19真假映射和hard-20污染定义。没有104边界样本的情况必须保留为证据限制。标签确认后再提出Environment 5道历史与12道测试候选，不按照哪种划分最容易提升成绩来选。

## 来源（相对于capstone仓库）

- `pneuma-seeker/data_src/environment/environment_tabular.json`
- `pneuma-seeker/data_src/environment/dataset/` (filenames listed above)
- `results/baseline_single_turn_environment_20261011/raw.jsonl`
- `results/baseline_single_turn_environment_20261011/scores.csv`
- `docs/SCHEMA_MEMORY.md`