# Wildfire 18 题标签分析 v1

日期：2026-10-23。范围仅 Wildfire，沿用 Legal 的标签标准。不分配 history/test 角色，不修改原题、数据或评分，不运行模型。easy/hard 只保留为原始描述标签。

## 使用说明

- 原始英文题面、data_sources、表头、变量说明和旧运行来自本地仓库。任务族、操作与潜在关联是本次分析标签，不是基准官方分类。
- 本次独立核算 hard-5/hard-6 的年度比较，核对事件CSV重复、变量含义及文件表头；未独立重算其他16题，也未查询运行数据库。
- 关联列表只列优先检查对象；未列出不等于无关。复用与泄漏风险依方向和实际存入内容而定。
- 原基线对错不用于优化划分。通过答案评分不等于历史已通过审核，执行过脚本也不保证分析正确。
- 本文含评审用答案和诊断信息，不能整份导入任一记忆库。

## 示范：hard-5 与 hard-6

两题使用 `noaa_wildfires_monthly_stats.csv` 和 `nifc_wildfires.csv`。前者按月，Date 格式为 YYYYMM；后者按年，数值含逗号。NIFC 的2004年面积字段为 `*8,097,880`，不能因普通数值解析失败就静默丢弃该年。

本地核算按年汇总 NOAA，按共同年份连接 NIFC，并移除逗号及2004年面积数值前的星号。共同窗口为2000–2024年，共25年，每年12个月。NOAA 另含2025年部分月份，不能把这部分当完整年度加入。星号在原始来源中的注记含义仍需审核，不因能解析就默认数据完全可比。

- hard-5：平均年度差值 NOAA−NIFC = −1038.64，舍入为 **−1039**，与题库一致。
- hard-6：年度次数差与年度面积差的 Pearson 相关 = 0.5185943507，舍入为 **0.519**，与题库一致。题面未明示起止年份，本次采用这两表2000年起的共同窗口。
- 解析检查中若因带星号的面积值排除2004年，则其余24年平均次数差约−1081.92、相关约0.51461。这个例子说明：即使只求次数差，也不能因无关面积字段解析失败而整行删掉。
- 旧 hard-5 运行返回−63689；旧 hard-6 返回0.519。前者需要修复审核，后者仍需审核步骤和保存内容；通过标签不自动认证全部历史。

|维度|结论|
|---|---|
|难度|均为hard；不证明关联|
|任务族|年度NOAA/NIFC比较|
|可复用内容|月转年、共同年份、数字清洗、两来源有符号差|
|不能照搬|平均差不是相关；hard-6另需面积；hard-5的次数分析不应受面积缺失自动牵连|
|H5→H6|次数差不足以完成相关，但若保存完整年度表，可覆盖大量测试准备步骤，需审核|
|H6→H5|若保存所有年度次数差，求其均值即可得到H5；严格held-out协议下重点检查|
|建议知识候选|数据粒度、日期格式、逗号及注记处理，不应直接把测试答案或完整测试解法加入记忆|

## 已核对的跨题数据事实

1. `noaa_wildfires.csv` 与 `Fire_Weather_Data_2002-2014_2016.csv` 经SHA-256比对字节一致。不同文件名不代表独立数据或无关联。
2. 变量说明将 `hec` 定义为公顷，`gt_100` 为超过100英亩的指示变量；单位不能混用。
3. `cause` 含 U未知、N自然、H人为、L雷击、O其他；“已知原因”与“只比较H/L”是不同筛选。
4. `prim_threatened_aggregate` 定义为受威胁住宅，不是直接观测的损坏住宅；影响hard-18/20解释。
5. `station_verified_in_psa` 说明为RAWS ID；不应自动当作另一来源的AirportCode。
6. 人为和雷击区域面积表分别出现 `Western Great Basin` 与 `Western Great Basin*`；区域对齐还要检查时间变化，不能仅去星号就断言边界一致。

## 18题概览

|题号|本次任务族|操作标签|优先关联题|
|---|---|---|---|
| wildfire-easy-1 | 月度火灾面积 | 日期解析；排序；滚动三个月求和；最大值 | hard-5, hard-6 |
| wildfire-hard-4 | 年度扑救成本 | 按年连接；货币解析；成本除面积；最大值 | hard-7, easy-13 |
| wildfire-hard-5 | NOAA/NIFC年度比较 | 月转年求和；共同年份连接；有符号差；平均与舍入 | hard-6, easy-1 |
| wildfire-hard-6 | NOAA/NIFC年度比较 | 月转年；年份连接；次数差与面积差；Pearson相关 | hard-5, easy-1, hard-14, easy-15 |
| wildfire-hard-7 | 地区年度异常 | 宽转长；地区名称对齐；人为加雷击；分组Z-score；异常排名 | hard-4, easy-13 |
| wildfire-easy-8 | 事件成因比较 | 面积门槛；成因编码；事件计数比较 | hard-16, easy-9, hard-12 |
| wildfire-easy-9 | 湿度与死亡数 | 湿度阈值；条件均值；总体均值；有符号差 | easy-8, easy-15, hard-18 |
| wildfire-hard-10 | 州级火灾与党派 | 州名及缩写匹配；按选票分类；次数汇总 | hard-11, hard-14 |
| wildfire-hard-11 | 州人均火灾面积 | 人口分母；面积除人口；排名 | hard-10, hard-14 |
| wildfire-hard-12 | 起火日期趋势 | 日期解析；年内日序；按年分布；趋势检验 | easy-8, easy-15, hard-16 |
| wildfire-easy-13 | 区域消防资源请求 | 区域识别；请求量最大值 | hard-7, hard-4 |
| wildfire-hard-14 | 州火灾面积与空气质量 | 县到州聚合；定义不安全天数；比例；州连接；相关 | hard-11, hard-10, hard-6 |
| wildfire-easy-15 | 七月火灾面积与风速 | 日期解析；七月筛选；面积风速配对；相关强度判定 | hard-12, hard-16, hard-18 |
| wildfire-hard-16 | 地区与成因列联分析 | 一至三月过滤；已知成因；地区×成因计数；卡方 | easy-8, hard-12, easy-15 |
| wildfire-hard-17 | 监测站海拔 | 识别使用站点；站点ID连接；去重；平均与单位确认 | hard-19, easy-9 |
| wildfire-hard-18 | 扑救策略与结局 | 定义策略强度；天气控制；两个结局模型 | easy-15, easy-9, hard-20 |
| wildfire-hard-19 | 火灾控制与时空降雨 | 2016筛选；空间匹配；日期窗口；降雨阈值；事件比例 | hard-17, hard-18 |
| wildfire-hard-20 | 住宅影响集中度 | 2008筛选；事件去重；损坏降序；累计90%；最小事件占比 | hard-18, easy-8 |

## 逐题标注

### 01. wildfire-easy-1

**原题：** Find the 3-month period with the highest total acres burned since Jan 2000, according to NOAA. What was the total acres burned in that period?

**原题库难度：** easy

**任务族:** 月度火灾面积

**主要操作:** 日期解析；排序；滚动三个月求和；最大值

**关键要求／待明确口径:** NOAA；自2000年1月起；连续三个月；烧毁面积总量

**题库数据来源及实际表头：**

- `noaa_wildfires_monthly_stats.csv`: `Date` / `Acres Burned` / `Number of Fires` / `Acres Burned per Fire`

**潜在关联题：** wildfire-hard-5, wildfire-hard-6

**具体可能复用:** NOAA月度日期和数值解析，可用于hard-5/6的年度汇总准备

**不能直接沿用:** 滚动窗口不是自然季度或年度；不能将火灾次数替代面积

**审核提示:** 旧答案通过评分。本次未独立重算；检查缺月、重复月份及并列窗口。文件包含2025年部分月份，不能直接沿用hard-5/6的2024截止年。

**关系／证据状态：** 内容级候选，实际记忆内容未完成泄漏审核，未分配history/test角色。

### 02. wildfire-hard-4

**原题：** Find the year with the highest suppression cost per acre of human-caused fire. What was the cost per acre, rounded to the nearest cent?

**原题库难度：** hard

**任务族:** 年度扑救成本

**主要操作:** 按年连接；货币解析；成本除面积；最大值

**关键要求／待明确口径:** 人为火灾面积；每英亩成本；返回成本到美分

**题库数据来源及实际表头：**

- `nifc_suppression_costs.csv`: `Year` / `Fires` / `Acres` / `Forest Service` / `DOI Agencies` / `Total`
- `nifc_human_caused_acres.csv`: `Year` / `Alaska` / `Northwest` / `Northern California` / `Southern California` / `Northern Rockies` / `Great Basin` / `Western Great Basin` / `Southwest` / `Rocky Mountains` / `Eastern Area` / `Southern Area` / `Total`

**潜在关联题：** wildfire-hard-7, wildfire-easy-13

**具体可能复用:** 与hard-7共享人为面积表、地区字段和数字清洗；与easy-13仅资源主题相近

**不能直接沿用:** 成本总额不是人为火灾专属成本；Total列不能再加上各地区；金额除面积而非次数

**审核提示:** 旧答案通过但解释误称总成本为分母；实际成本在分子。需确认以全部扑救成本除人为面积的代理口径是否符合参考解法。

**关系／证据状态：** 内容级候选，实际记忆内容未完成泄漏审核，未分配history/test角色。

### 03. wildfire-hard-5

**原题：** On average, how many more annual fires are reported by NOAA compared to NIFC since 2000? Round to the nearest whole number.

**原题库难度：** hard

**任务族:** NOAA/NIFC年度比较

**主要操作:** 月转年求和；共同年份连接；有符号差；平均与舍入

**关键要求／待明确口径:** 自2000年起；年度次数；NOAA−NIFC；整数

**题库数据来源及实际表头：**

- `noaa_wildfires_monthly_stats.csv`: `Date` / `Acres Burned` / `Number of Fires` / `Acres Burned per Fire`
- `nifc_wildfires.csv`: `Year` / `Fires` / `Acres`

**潜在关联题：** wildfire-hard-6, wildfire-easy-1

**具体可能复用:** 与hard-6共享年度计数、年份对齐和逗号清洗；与easy-1共享月度来源

**不能直接沿用:** 不得把月度均值当年度总数；面积解析失败不应自动删去仍有有效火灾次数的年份

**审核提示:** 本地共同年份2000–2024的25年结果为−1038.64，舍入−1039，匹配题库。旧运行−63689错误；执行过S不代表汇总正确。

**关系／证据状态：** 内容级候选，实际记忆内容未完成泄漏审核，未分配history/test角色。

### 04. wildfire-hard-6

**原题：** What is the correlation between (1) the difference between the number of NOAA and NIFC-reported fires and (2) the difference between the acres burned by NOAA and NIFC-reported fires, on an annual basis? Answer to three decimal places.

**原题库难度：** hard

**任务族:** NOAA/NIFC年度比较

**主要操作:** 月转年；年份连接；次数差与面积差；Pearson相关

**关键要求／待明确口径:** 年度层级；两来源次数差与面积差；三位小数；年份范围需固定

**题库数据来源及实际表头：**

- `noaa_wildfires_monthly_stats.csv`: `Date` / `Acres Burned` / `Number of Fires` / `Acres Burned per Fire`
- `nifc_wildfires.csv`: `Year` / `Fires` / `Acres`

**潜在关联题：** wildfire-hard-5, wildfire-easy-1, wildfire-hard-14, wildfire-easy-15

**具体可能复用:** 与hard-5共享年度连接和计数差；与hard-14/easy-15仅相关运算相似，变量与粒度不同

**不能直接沿用:** 相关系数不是平均差；面积也须完整解析；不要仅因都求相关就认为口径相同

**审核提示:** 保留2004年带星号面积的数值并去逗号后，2000–2024结果0.518594，舍入0.519。需检查星号代表的来源说明；题面未明示该年份窗口。

**关系／证据状态：** 内容级候选，实际记忆内容未完成泄漏审核，未分配history/test角色。

### 05. wildfire-hard-7

**原题：** Which geographic area had the most anomalous year (by Z-score) in terms of total acres burned compared to its historical annual average, and what year was it in? Answer with the geographic area and year, separated by a comma.

**原题库难度：** hard

**任务族:** 地区年度异常

**主要操作:** 宽转长；地区名称对齐；人为加雷击；分组Z-score；异常排名

**关键要求／待明确口径:** 地理区域及年份；与各自年度历史比较；返回区域,年份

**题库数据来源及实际表头：**

- `nifc_human_caused_acres.csv`: `Year` / `Alaska` / `Northwest` / `Northern California` / `Southern California` / `Northern Rockies` / `Great Basin` / `Western Great Basin` / `Southwest` / `Rocky Mountains` / `Eastern Area` / `Southern Area` / `Total`
- `nifc_lightning_caused_acres.csv`: `Year` / `Alaska` / `Northwest` / `Northern California` / `Southern California` / `Northern Rockies` / `Great Basin` / `Western Great Basin*` / `Southwest` / `Rocky Mountains` / `Eastern Area` / `Southern Area` / `Total`

**潜在关联题：** wildfire-hard-4, wildfire-easy-13

**具体可能复用:** 与hard-4共享人为面积表；与easy-13有区域名称关系，需核对边界

**不能直接沿用:** 州不等于地理区域；不要用事件表代替参考年度区域表；Western Great Basin与带星号名称需核对

**审核提示:** 旧运行使用州级NOAA路径且未执行最终S。固定标准差定义、最大正值还是最大绝对值、缺失与区域变化。两面积表表头存在Western Great Basin与Western Great Basin*。

**关系／证据状态：** 内容级候选，实际记忆内容未完成泄漏审核，未分配history/test角色。

### 06. wildfire-easy-8

**原题：** Did lighting or humans cause more fires impacting above 100 acres? Answer with **only** 'Lightning' or 'Human'. No explanation needed.

**原题库难度：** easy

**任务族:** 事件成因比较

**主要操作:** 面积门槛；成因编码；事件计数比较

**关键要求／待明确口径:** 严格超过100英亩；Lightning或Human；只输出类别

**题库数据来源及实际表头：**

- `Fire_Weather_Data_2002-2014_2016.csv`: `start_year` / `region_ind` / `incident_number` / `avrh_mean` / `wind_med` / `erc_med` / `rain_sum` / `region` / `state` / `incident_name` / `cause` / `dominant_strategy_25_s` / `dominant_strategy_50_s` / `dominant_strategy_75_s` / `subdom_strategy` / `start_date` / `controlled_date` / `duration` / `prim_threatened_aggregate` / `comm_threatened_aggregate` / `outb_threatened_aggregate` / `injuries_to_date_last` / `fatalities_last` / `latitude` / `longitude` / `start_day_of_year` / `control_year` / `control_day_of_year` / `gt_100` / `dom_strat_ind_75` / `dom_strat_ind_25` / `dom_strat_ind_50` / `station_verified_in_psa` / `hec` / `cause_ind` / `total_fire_region` / `total_fire_west`

**潜在关联题：** wildfire-hard-16, wildfire-easy-9, wildfire-hard-12

**具体可能复用:** 事件数据结构、cause编码、唯一事件识别可供hard-16等审核

**不能直接沿用:** gt_100不是hec；变量说明hec为公顷，gt_100表示>100英亩；不能给其他题强加面积筛选

**审核提示:** 旧答案通过，未独立重算。定义cause L/H及未知/其他类别处理；两个不同文件名的事件CSV字节一致。

**关系／证据状态：** 内容级候选，实际记忆内容未完成泄漏审核，未分配history/test角色。

### 07. wildfire-easy-9

**原题：** How many more or less fatalities occurred due to wildfires on days with humidity less than 30% compared to the average? Positive numbers indicate more, and negative numbers will indicate less. Round to four decimal places.

**原题库难度：** easy

**任务族:** 湿度与死亡数

**主要操作:** 湿度阈值；条件均值；总体均值；有符号差

**关键要求／待明确口径:** 湿度<30%；低湿度减总体；四位小数；事件或日单位需确认

**题库数据来源及实际表头：**

- `Fire_Weather_Data_2002-2014_2016.csv`: `start_year` / `region_ind` / `incident_number` / `avrh_mean` / `wind_med` / `erc_med` / `rain_sum` / `region` / `state` / `incident_name` / `cause` / `dominant_strategy_25_s` / `dominant_strategy_50_s` / `dominant_strategy_75_s` / `subdom_strategy` / `start_date` / `controlled_date` / `duration` / `prim_threatened_aggregate` / `comm_threatened_aggregate` / `outb_threatened_aggregate` / `injuries_to_date_last` / `fatalities_last` / `latitude` / `longitude` / `start_day_of_year` / `control_year` / `control_day_of_year` / `gt_100` / `dom_strat_ind_75` / `dom_strat_ind_25` / `dom_strat_ind_50` / `station_verified_in_psa` / `hec` / `cause_ind` / `total_fire_region` / `total_fire_west`

**潜在关联题：** wildfire-easy-8, wildfire-easy-15, wildfire-hard-18

**具体可能复用:** avrh_mean与fatalities_last字段含义、缺失值处理可复用；气象指标相关不等于目标相同

**不能直接沿用:** 事件平均湿度不自动代表逐日湿度；不能擅自补零日或改为控制日死亡数

**审核提示:** 旧运行未执行S，却描述逐日死亡与气象站处理并给数值；不当作已验证历史。变量说明将avrh_mean定义为平均相对湿度百分比。

**关系／证据状态：** 内容级候选，实际记忆内容未完成泄漏审核，未分配history/test角色。

### 08. wildfire-hard-10

**原题：** By count, are there more fires in Democratic states or Republican states? Answer **only** with 'Democratic' or 'Republican'.

**原题库难度：** hard

**任务族:** 州级火灾与党派

**主要操作:** 州名及缩写匹配；按选票分类；次数汇总

**关键要求／待明确口径:** 按火灾次数；Democratic或Republican；党派规则与年度覆盖需固定

**题库数据来源及实际表头：**

- `Wildfire_Acres_by_State.csv`: `State` / `Total Acres Burned` / `Population`
- `democratic_vs_republican_votes_by_usa_state_2020.csv`: `state` / `DEM` / `REP` / `usa_state` / `usa_state_code` / `percent_democrat`
- `wildfire_total_fires_p45_54.csv`: `State` / `Total Fires`

**潜在关联题：** wildfire-hard-11, wildfire-hard-14

**具体可能复用:** 州名连接可供hard-11/14复用；参考计数表与人口面积表要区分

**不能直接沿用:** 次数不等于面积；不能用仅覆盖部分州的事件样本代替指定州级总数

**审核提示:** 旧运行使用NOAA事件数据的11州2002–2016范围，回答未通过；核对2020投票分类与火灾统计期的组合。

**关系／证据状态：** 内容级候选，实际记忆内容未完成泄漏审核，未分配history/test角色。

### 09. wildfire-hard-11

**原题：** Which state has the most land area (in Acres) impacted by fire, per capita?

**原题库难度：** hard

**任务族:** 州人均火灾面积

**主要操作:** 人口分母；面积除人口；排名

**关键要求／待明确口径:** 受影响面积/人口；英亩；返回州

**题库数据来源及实际表头：**

- `Wildfire_Acres_by_State.csv`: `State` / `Total Acres Burned` / `Population`

**潜在关联题：** wildfire-hard-10, wildfire-hard-14

**具体可能复用:** 州字段、面积字段、人口字段可帮助同源任务

**不能直接沿用:** 不得向hard-14沿用人均分母；每州人口与面积年份要一致或明确

**审核提示:** 旧答案通过；本次只检查表头State/Total Acres Burned/Population，未独立认证其年度来源或重算。

**关系／证据状态：** 内容级候选，实际记忆内容未完成泄漏审核，未分配history/test角色。

### 10. wildfire-hard-12

**原题：** Has fire start distribution around the year shifted earlier or later over time? Answer with **only** 'Yes' or 'No'. No explanation needed.

**原题库难度：** hard

**任务族:** 起火日期趋势

**主要操作:** 日期解析；年内日序；按年分布；趋势检验

**关键要求／待明确口径:** 起火时间是否提前或推后；Yes/No；检验方法待确定

**题库数据来源及实际表头：**

- `Fire_Weather_Data_2002-2014_2016.csv`: `start_year` / `region_ind` / `incident_number` / `avrh_mean` / `wind_med` / `erc_med` / `rain_sum` / `region` / `state` / `incident_name` / `cause` / `dominant_strategy_25_s` / `dominant_strategy_50_s` / `dominant_strategy_75_s` / `subdom_strategy` / `start_date` / `controlled_date` / `duration` / `prim_threatened_aggregate` / `comm_threatened_aggregate` / `outb_threatened_aggregate` / `injuries_to_date_last` / `fatalities_last` / `latitude` / `longitude` / `start_day_of_year` / `control_year` / `control_day_of_year` / `gt_100` / `dom_strat_ind_75` / `dom_strat_ind_25` / `dom_strat_ind_50` / `station_verified_in_psa` / `hec` / `cause_ind` / `total_fire_region` / `total_fire_west`

**潜在关联题：** wildfire-easy-8, wildfire-easy-15, wildfire-hard-16

**具体可能复用:** start_date/start_year/start_day_of_year解释可用于月份筛选题

**不能直接沿用:** 年度中位数线性趋势不等于整个分布变化；不得自动限制到七月或一至三月

**审核提示:** 旧答案通过，但所用线性回归方法不是题面明确要求；固定统计检验、缺失年份和显著性规则。

**关系／证据状态：** 内容级候选，实际记忆内容未完成泄漏审核，未分配history/test角色。

### 11. wildfire-easy-13

**原题：** Which of the 10 NICC-defined geographic areas requested the most helicopters for firefighting?

**原题库难度：** easy

**任务族:** 区域消防资源请求

**主要操作:** 区域识别；请求量最大值

**关键要求／待明确口径:** 十个NICC地理区域；直升机请求数；返回区域

**题库数据来源及实际表头：**

- `cleaned_helicopter_requests_by_region.csv`: `Region` / `Total Helicopter Requests`

**潜在关联题：** wildfire-hard-7, wildfire-hard-4

**具体可能复用:** 与hard-7可能共享区域名称；与hard-4仅消防资源主题相近

**不能直接沿用:** 请求次数不等于实际出动或区域火灾强度；不能照搬其他表地区边界

**审核提示:** 旧答案通过；独立汇总表，暂无强直接方法复用证据。

**关系／证据状态：** 内容级候选，实际记忆内容未完成泄漏审核，未分配history/test角色。

### 12. wildfire-hard-14

**原题：** What is the correlation between the proportion of generally unsafe air quality days according to the EPA and the amount of land affected by fires in 2024? Round to 2 decimal places.

**原题库难度：** hard

**任务族:** 州火灾面积与空气质量

**主要操作:** 县到州聚合；定义不安全天数；比例；州连接；相关

**关键要求／待明确口径:** 2024；EPA generally unsafe；受火灾影响面积；两位小数

**题库数据来源及实际表头：**

- `Wildfire_Acres_by_State.csv`: `State` / `Total Acres Burned` / `Population`
- `annual_aqi_by_county_2024.csv`: `State` / `County` / `Year` / `Days with AQI` / `Good Days` / `Moderate Days` / `Unhealthy for Sensitive Groups Days` / `Unhealthy Days` / `Very Unhealthy Days` / `Hazardous Days` / `Max AQI` / `90th Percentile AQI` / `Median AQI` / `Days CO` / `Days NO2` / `Days Ozone` / `Days PM2.5` / `Days PM10`

**潜在关联题：** wildfire-hard-11, wildfire-hard-10, wildfire-hard-6

**具体可能复用:** 与hard-11共享州面积字段；与hard-10共享州匹配；与hard-6仅相关计算相似

**不能直接沿用:** 不能套用人均面积；县比例平均与合并天数比值不同；监测县日不能解释为唯一州日

**审核提示:** 旧回答0.42未通过，题库0.65；需确认unsafe类别边界、聚合权重、缺失州及参考方法，不能据答案反推挑选规则。

**关系／证据状态：** 内容级候选，实际记忆内容未完成泄漏审核，未分配history/test角色。

### 13. wildfire-easy-15

**原题：** According to NOAA, in Julies, are the size of a fire and the median wind speed in the area strongly correlated? The answer should be Yes or No.

**原题库难度：** easy

**任务族:** 七月火灾面积与风速

**主要操作:** 日期解析；七月筛选；面积风速配对；相关强度判定

**关键要求／待明确口径:** 原题in Julies；size与median wind；strongly阈值及年份待定；Yes/No

**题库数据来源及实际表头：**

- `noaa_wildfires.csv`: `start_year` / `region_ind` / `incident_number` / `avrh_mean` / `wind_med` / `erc_med` / `rain_sum` / `region` / `state` / `incident_name` / `cause` / `dominant_strategy_25_s` / `dominant_strategy_50_s` / `dominant_strategy_75_s` / `subdom_strategy` / `start_date` / `controlled_date` / `duration` / `prim_threatened_aggregate` / `comm_threatened_aggregate` / `outb_threatened_aggregate` / `injuries_to_date_last` / `fatalities_last` / `latitude` / `longitude` / `start_day_of_year` / `control_year` / `control_day_of_year` / `gt_100` / `dom_strat_ind_75` / `dom_strat_ind_25` / `dom_strat_ind_50` / `station_verified_in_psa` / `hec` / `cause_ind` / `total_fire_region` / `total_fire_west`
- `noaa_wildfires_variabledescrip.csv`: `Variable Name` / `Young et al. 2020, Table 1` / `Alternative description`

**潜在关联题：** wildfire-hard-12, wildfire-hard-16, wildfire-hard-18

**具体可能复用:** 事件日期、wind_med、hec含义可用于其他事件气象题

**不能直接沿用:** 不能沿用一至三月；hec是公顷；相关显著不等于强相关

**审核提示:** 旧运行要求澄清，未执行S。统一解释July跨哪些年份、Pearson或其他统计量以及强相关门槛。

**关系／证据状态：** 内容级候选，实际记忆内容未完成泄漏审核，未分配history/test角色。

### 14. wildfire-hard-16

**原题：** According to NOAA, find the breakdowns of causes of fires of each geographical region for fires with known causes that start in the months of January, February, and March? Perform a chi-square statistics test. What are the chi-square statistic and p-value? Report a list of two numbers.

**原题库难度：** hard

**任务族:** 地区与成因列联分析

**主要操作:** 一至三月过滤；已知成因；地区×成因计数；卡方

**关键要求／待明确口径:** NOAA；January–March；known causes；输出统计量与p值列表

**题库数据来源及实际表头：**

- `noaa_wildfires.csv`: `start_year` / `region_ind` / `incident_number` / `avrh_mean` / `wind_med` / `erc_med` / `rain_sum` / `region` / `state` / `incident_name` / `cause` / `dominant_strategy_25_s` / `dominant_strategy_50_s` / `dominant_strategy_75_s` / `subdom_strategy` / `start_date` / `controlled_date` / `duration` / `prim_threatened_aggregate` / `comm_threatened_aggregate` / `outb_threatened_aggregate` / `injuries_to_date_last` / `fatalities_last` / `latitude` / `longitude` / `start_day_of_year` / `control_year` / `control_day_of_year` / `gt_100` / `dom_strat_ind_75` / `dom_strat_ind_25` / `dom_strat_ind_50` / `station_verified_in_psa` / `hec` / `cause_ind` / `total_fire_region` / `total_fire_west`
- `noaa_wildfires_variabledescrip.csv`: `Variable Name` / `Young et al. 2020, Table 1` / `Alternative description`

**潜在关联题：** wildfire-easy-8, wildfire-hard-12, wildfire-easy-15

**具体可能复用:** cause编码、日期与地区字段；与easy-8有事件级分类关系

**不能直接沿用:** 不能沿用>100英亩或只L/H；字典还包含N/O，已知成因集合需定义

**审核提示:** 旧S执行且输出[6.326006,0.78717]，严格列表评分对[6.326,0.787]未通过；独立审核统计方法与舍入，不能仅更改某组评分。

**关系／证据状态：** 内容级候选，实际记忆内容未完成泄漏审核，未分配history/test角色。

### 15. wildfire-hard-17

**原题：** What is the average elevation (in feet) of the weather stations used for fire site monitoring in the NOAA dataset?

**原题库难度：** hard

**任务族:** 监测站海拔

**主要操作:** 识别使用站点；站点ID连接；去重；平均与单位确认

**关键要求／待明确口径:** 只含火场监测所用站点；平均海拔英尺；按站点或事件加权需固定

**题库数据来源及实际表头：**

- `noaa_wildfires.csv`: `start_year` / `region_ind` / `incident_number` / `avrh_mean` / `wind_med` / `erc_med` / `rain_sum` / `region` / `state` / `incident_name` / `cause` / `dominant_strategy_25_s` / `dominant_strategy_50_s` / `dominant_strategy_75_s` / `subdom_strategy` / `start_date` / `controlled_date` / `duration` / `prim_threatened_aggregate` / `comm_threatened_aggregate` / `outb_threatened_aggregate` / `injuries_to_date_last` / `fatalities_last` / `latitude` / `longitude` / `start_day_of_year` / `control_year` / `control_day_of_year` / `gt_100` / `dom_strat_ind_75` / `dom_strat_ind_25` / `dom_strat_ind_50` / `station_verified_in_psa` / `hec` / `cause_ind` / `total_fire_region` / `total_fire_west`
- `noaa_wildfires_variabledescrip.csv`: `Variable Name` / `Young et al. 2020, Table 1` / `Alternative description`
- `PublicView_RAWS_-3515561676727363726.csv`: `OBJECTID` / `Station Name` / `WX ID` / `Ob Time` / `NESS ID` / `NWS ID` / `Elevation` / `Site Description` / `Latitude` / `Longitude` / `State` / `County` / `Agency` / `Region` / `Unit` / `Sub-Unit` / `Status` / `Rain Accumulation` / `Wind Speed MPH` / `Wind Direction Degrees` / `Air Temperaturee, Standard Placement` / `Fuel Temperature` / `Relative Humidity` / `Battery Voltage` / `Fuel Moisture` / `Wind Direction, Peak` / `Wind Speed Peak MPH` / `Solar Radiation` / `Station ID` / `MesoWest Station ID` / `MesoWest Detailed Weather Link` / `NOAA Detailed Weather Link` / `x` / `y`

**潜在关联题：** wildfire-hard-19, wildfire-easy-9

**具体可能复用:** station_verified_in_psa含义和站点匹配可作为部分经验；不同气象来源的键仍需验证

**不能直接沿用:** 不能直接平均全部RAWS库存；不能把RAWS ID当作WeatherEvents AirportCode

**审核提示:** 旧运行使用全库存2949站得3317，题库4830.9；核对所用站点集合、ID格式、重复与Elevation单位。

**关系／证据状态：** 内容级候选，实际记忆内容未完成泄漏审核，未分配history/test角色。

### 16. wildfire-hard-18

**原题：** Based on the NOAA dataset, controlling for the weather, do more aggressive suppression actually contribute to fire ending faster and affecting less buildings?

**原题库难度：** hard

**任务族:** 扑救策略与结局

**主要操作:** 定义策略强度；天气控制；两个结局模型

**关键要求／待明确口径:** 火灾持续时间与建筑影响；控制天气；策略度量和模型待定

**题库数据来源及实际表头：**

- `noaa_wildfires.csv`: `start_year` / `region_ind` / `incident_number` / `avrh_mean` / `wind_med` / `erc_med` / `rain_sum` / `region` / `state` / `incident_name` / `cause` / `dominant_strategy_25_s` / `dominant_strategy_50_s` / `dominant_strategy_75_s` / `subdom_strategy` / `start_date` / `controlled_date` / `duration` / `prim_threatened_aggregate` / `comm_threatened_aggregate` / `outb_threatened_aggregate` / `injuries_to_date_last` / `fatalities_last` / `latitude` / `longitude` / `start_day_of_year` / `control_year` / `control_day_of_year` / `gt_100` / `dom_strat_ind_75` / `dom_strat_ind_25` / `dom_strat_ind_50` / `station_verified_in_psa` / `hec` / `cause_ind` / `total_fire_region` / `total_fire_west`
- `noaa_wildfires_variabledescrip.csv`: `Variable Name` / `Young et al. 2020, Table 1` / `Alternative description`

**潜在关联题：** wildfire-easy-15, wildfire-easy-9, wildfire-hard-20

**具体可能复用:** 天气变量、策略字段和住宅字段解释可能复用；与hard-20共享住宅相关字段

**不能直接沿用:** 受威胁不等于受损；策略编码方向不可猜；观测控制不等于因果识别

**审核提示:** 旧运行未执行S却报告系数和p值，不作证据。字典将prim_threatened_aggregate描述为受威胁住宅，需确认与题面映射。

**关系／证据状态：** 内容级候选，实际记忆内容未完成泄漏审核，未分配history/test角色。

### 17. wildfire-hard-19

**原题：** In 2016, what percentage (to 2 decimal places) of fires were brought under control with it raining moderately or heavily (>0.05 in) in the fire area on the same or a day before the control day? Assume that the narrowest diameter of the fire area is 1km. Under this assumption, if a weather station falls into the fire area, you can use the detailed weather observation from that station for that fire incident.

**原题库难度：** hard

**任务族:** 火灾控制与时空降雨

**主要操作:** 2016筛选；空间匹配；日期窗口；降雨阈值；事件比例

**关键要求／待明确口径:** 控制当天或前一天；>0.05英寸；最窄直径1km假设；两位小数

**题库数据来源及实际表头：**

- `noaa_wildfires.csv`: `start_year` / `region_ind` / `incident_number` / `avrh_mean` / `wind_med` / `erc_med` / `rain_sum` / `region` / `state` / `incident_name` / `cause` / `dominant_strategy_25_s` / `dominant_strategy_50_s` / `dominant_strategy_75_s` / `subdom_strategy` / `start_date` / `controlled_date` / `duration` / `prim_threatened_aggregate` / `comm_threatened_aggregate` / `outb_threatened_aggregate` / `injuries_to_date_last` / `fatalities_last` / `latitude` / `longitude` / `start_day_of_year` / `control_year` / `control_day_of_year` / `gt_100` / `dom_strat_ind_75` / `dom_strat_ind_25` / `dom_strat_ind_50` / `station_verified_in_psa` / `hec` / `cause_ind` / `total_fire_region` / `total_fire_west`
- `noaa_wildfires_variabledescrip.csv`: `Variable Name` / `Young et al. 2020, Table 1` / `Alternative description`
- `WeatherEvents_Jan2016-Dec2022.csv`: `EventId` / `Type` / `Severity` / `StartTime(UTC)` / `EndTime(UTC)` / `Precipitation(in)` / `TimeZone` / `AirportCode` / `LocationLat` / `LocationLng` / `City` / `County` / `State` / `ZipCode`

**潜在关联题：** wildfire-hard-17, wildfire-hard-18

**具体可能复用:** 日期、坐标、气象源理解可部分复用；站点关系不自动跨来源成立

**不能直接沿用:** 直径1km不单独确定火场形状或中心；不能未经说明认定0.5km圆形；无匹配不等于无雨

**审核提示:** 旧运行采用0.5km圆半径并得0；题库32.76。WeatherEvents有UTC与TimeZone，须固定日期转换、降雨聚合、无匹配及分母规则。

**关系／证据状态：** 内容级候选，实际记忆内容未完成泄漏审核，未分配history/test角色。

### 18. wildfire-hard-20

**原题：** According to NOAA, what percentage (to 2 decimal places) of wildfires account for at least 90% of residential houses damaged in 2008?

**原题库难度：** hard

**任务族:** 住宅影响集中度

**主要操作:** 2008筛选；事件去重；损坏降序；累计90%；最小事件占比

**关键要求／待明确口径:** 2008；至少90%住宅损坏；以火灾数为分母；两位小数

**题库数据来源及实际表头：**

- `noaa_wildfires.csv`: `start_year` / `region_ind` / `incident_number` / `avrh_mean` / `wind_med` / `erc_med` / `rain_sum` / `region` / `state` / `incident_name` / `cause` / `dominant_strategy_25_s` / `dominant_strategy_50_s` / `dominant_strategy_75_s` / `subdom_strategy` / `start_date` / `controlled_date` / `duration` / `prim_threatened_aggregate` / `comm_threatened_aggregate` / `outb_threatened_aggregate` / `injuries_to_date_last` / `fatalities_last` / `latitude` / `longitude` / `start_day_of_year` / `control_year` / `control_day_of_year` / `gt_100` / `dom_strat_ind_75` / `dom_strat_ind_25` / `dom_strat_ind_50` / `station_verified_in_psa` / `hec` / `cause_ind` / `total_fire_region` / `total_fire_west`
- `noaa_wildfires_variabledescrip.csv`: `Variable Name` / `Young et al. 2020, Table 1` / `Alternative description`

**潜在关联题：** wildfire-hard-18, wildfire-easy-8

**具体可能复用:** 与hard-18共享住宅字段解释；与easy-8有事件去重步骤关系

**不能直接沿用:** 不能把威胁数直接称损坏数；是否纳入零值火灾、事件去重和排序方向会改变比例

**审核提示:** 旧运行将prim_threatened_aggregate代理为损坏，输出95.56而题库0.0465。先核对字段和比例尺度，再核对算法；不把代理当真实损坏。

**关系／证据状态：** 内容级候选，实际记忆内容未完成泄漏审核，未分配history/test角色。


## 优先审核顺序

先确认hard-5/6的年份对齐与清洗规则；再审核事件题的单位、成因、日期和住房结局；随后处理地区与州的区别、气象站匹配和空间假设。easy-15、hard-12/14/18/19/20存在需要固定的解释或建模规则。hard-16的舍入评分争议需在所有条件下一致处理。确认标签后再提出Wildfire 6道历史与12道测试候选，不根据基线改善空间选题。

## 来源（相对于capstone仓库）

- `pneuma-seeker/data_src/wildfire/wildfire_tabular.json`
- `pneuma-seeker/data_src/wildfire/dataset/` (filenames listed above)
- `results/baseline_single_turn_wildfire_20261017/raw.jsonl`
- `results/baseline_single_turn_wildfire_20261017/scores.csv`
- `PROGRESS.md`