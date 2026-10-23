# Wildfire: Task Labels for 18 Questions — English Review Version

Date: October 23, 2026. Scope: Wildfire only, using the Legal annotation standard. No history/test assignments have been made. No original questions, data, or scores were changed, and no new model experiments were run. Easy/hard remains an original descriptive label.

## How to read this document

- Original questions, data_sources, file headers, variable descriptions, and saved runs come from the local repository. Task families, operations, and candidate relationships are proposed annotations, not official benchmark classifications.
- This review independently checked the annual calculations for hard-5/hard-6, duplicate incident CSVs, variable meanings, and headers. The other 16 answers were not independently recomputed, and the running database was not queried.
- Relationship lists identify priority pairs, not all possible relationships. Applicability and leakage depend on direction and the actual content stored.
- Baseline correctness does not determine selection. Passing answer scoring does not certify reviewed history, and executing a script does not certify a correct analysis.
- This document contains evaluator-only answers and diagnostics. Do not ingest the entire document into either memory store.

## Worked example: hard-5 and hard-6

Both use `noaa_wildfires_monthly_stats.csv` and `nifc_wildfires.csv`. NOAA is monthly, with Date in YYYYMM format; NIFC is annual, with comma-formatted numbers. The NIFC 2004 acreage value is `*8,097,880`. A numeric parsing failure should not silently remove that year.

The local calculation aggregates NOAA by year, joins common years to NIFC, and removes commas and the leading asterisk from the 2004 acreage value. The common window is 2000–2024: 25 years, each with 12 NOAA months. NOAA also contains part of 2025, which must not be treated as a complete annual observation. The source meaning of the asterisk still needs review; successful parsing does not establish full comparability.

- **hard-5:** the mean annual count difference, NOAA minus NIFC, is −1038.64, rounding to **−1039**, matching the benchmark.
- **hard-6:** Pearson correlation between annual count differences and acreage differences is 0.5185943507, rounding to **0.519**, matching the benchmark. The question does not state a year window; this check uses the common years from 2000 onward.
- If parsing the asterisk-marked acreage leads to dropping 2004, the remaining 24 years give a mean count difference of about −1081.92 and correlation of about 0.51461. This illustrates why a count-only task should not lose a year merely because an unrelated acreage field failed to parse.
- The previous hard-5 run returned −63689; hard-6 returned 0.519. The former needs repair and review. The latter still needs process and stored-content review; passing does not certify the entire historical record.

| Dimension | Annotation |
|---|---|
| Difficulty | Both are hard; this does not establish relevance. |
| Task family | Annual NOAA/NIFC comparisons. |
| Reusable content | Monthly-to-annual aggregation, common years, numeric cleaning, and signed differences between sources. |
| Conditions that cannot simply carry over | A mean difference is not a correlation. Hard-6 additionally requires acreage. A count-only task should not automatically inherit acreage-related exclusions. |
| hard-5 as history for hard-6 | Count differences alone cannot answer the correlation question, but a complete annual table may cover much of its preparation. Review the stored content. |
| hard-6 as history for hard-5 | If all annual count differences are stored, averaging them directly yields hard-5. Review carefully under the strict held-out protocol. |
| Candidate reusable knowledge | Data granularity, date formats, and handling of commas and annotations, rather than test answers or complete test solutions. |

## Cross-question data facts checked locally

1. `noaa_wildfires.csv` and `Fire_Weather_Data_2002-2014_2016.csv` are byte-identical by SHA-256. Different filenames do not establish independent data or unrelated tasks.
2. The dictionary defines `hec` in hectares and `gt_100` as an indicator for more than 100 acres. Do not interchange the units.
3. `cause` includes U unknown, N natural, H human, L lightning, and O other. Known causes and an H/L-only comparison are different filters.
4. `prim_threatened_aggregate` represents houses at risk, not directly observed housing damage. This affects hard-18 and hard-20.
5. `station_verified_in_psa` is described as a RAWS ID. It is not automatically an AirportCode in another source.
6. The human and lightning acreage tables use `Western Great Basin` and `Western Great Basin*`. Check temporal changes as well as labels; removing an asterisk does not prove identical regional boundaries.

## Overview of all 18 questions

Related IDs omit the common `wildfire-` prefix. They are review candidates, not approved history–test pairs.

| Question ID | Proposed task family | Operations | Related questions to review first |
|---|---|---|---|
| wildfire-easy-1 | Monthly burned area | Parse and sort dates; calculate rolling three-month sums; select the maximum | hard-5, hard-6 |
| wildfire-hard-4 | Annual suppression costs | Join by year; parse currency; divide cost by acreage; select the maximum | hard-7, easy-13 |
| wildfire-hard-5 | Annual NOAA/NIFC comparison | Sum months into years; join common years; calculate signed differences; average and round | hard-6, easy-1 |
| wildfire-hard-6 | Annual NOAA/NIFC comparison | Aggregate months; join years; calculate count and area differences; compute Pearson correlation | hard-5, easy-1, hard-14, easy-15 |
| wildfire-hard-7 | Regional annual anomalies | Reshape wide tables; align region names; combine human and lightning acreage; calculate within-region Z-scores; rank anomalies | hard-4, easy-13 |
| wildfire-easy-8 | Incident causes | Apply an area threshold; interpret cause codes; compare incident counts | hard-16, easy-9, hard-12 |
| wildfire-easy-9 | Humidity and fatalities | Apply a humidity threshold; compare conditional and overall means; calculate a signed difference | easy-8, easy-15, hard-18 |
| wildfire-hard-10 | State fire counts and party classification | Match state names and abbreviations; classify using votes; aggregate counts | hard-11, hard-14 |
| wildfire-hard-11 | Burned area per resident | Use population as denominator; divide acreage by population; rank states | hard-10, hard-14 |
| wildfire-hard-12 | Trends in ignition timing | Parse dates; use day of year; summarize annual distributions; test a trend | easy-8, easy-15, hard-16 |
| wildfire-easy-13 | Regional helicopter requests | Identify regions; select the largest request count | hard-7, hard-4 |
| wildfire-hard-14 | State acreage and air quality | Aggregate counties to states; define unsafe days; calculate shares; join states; correlate | hard-11, hard-10, hard-6 |
| wildfire-easy-15 | July fire size and wind | Parse dates; filter July; pair size and wind; assess correlation strength | hard-12, hard-16, hard-18 |
| wildfire-hard-16 | Region-by-cause contingency analysis | Filter January–March; select known causes; count region–cause combinations; run chi-square | easy-8, hard-12, easy-15 |
| wildfire-hard-17 | Elevation of monitoring stations | Identify used stations; join station IDs; deduplicate; average and verify units | hard-19, easy-9 |
| wildfire-hard-18 | Suppression strategy and outcomes | Define aggressiveness; control weather; model two outcomes | easy-15, easy-9, hard-20 |
| wildfire-hard-19 | Rainfall around fire control | Filter 2016; match locations; apply a date window and rainfall threshold; calculate an incident share | hard-17, hard-18 |
| wildfire-hard-20 | Concentration of housing impact | Filter 2008; deduplicate incidents; sort damage descending; accumulate 90%; find the minimum incident share | hard-18, easy-8 |

## Question-by-question annotations

### 01. wildfire-easy-1

**Original question:** Find the 3-month period with the highest total acres burned since Jan 2000, according to NOAA. What was the total acres burned in that period?

**Original difficulty label:** easy

**Proposed task family:** Monthly burned area

**Main operations:** Parse and sort dates; calculate rolling three-month sums; select the maximum

**Key requirements / definitions to confirm:** NOAA; since January 2000; three consecutive months; total burned acres

**Benchmark sources and actual headers:**

- `noaa_wildfires_monthly_stats.csv`: `Date` / `Acres Burned` / `Number of Fires` / `Acres Burned per Fire`

**Potentially related questions:** wildfire-hard-5, wildfire-hard-6

**What may be reusable:** NOAA monthly date and numeric parsing can support preparation for hard-5 and hard-6.

**What cannot simply carry over:** A rolling window is not a calendar quarter or year. Fire counts are not burned area.

**Review notes:** The previous answer passed scoring; it was not independently recomputed here. Check missing or duplicate months and ties. The file contains part of 2025, so do not automatically inherit the 2024 end year used for hard-5 and hard-6.

**Relationship / evidence status:** Candidate relationships based on task content. Actual stored memory has not passed a leakage review. No history/test roles have been assigned.

### 02. wildfire-hard-4

**Original question:** Find the year with the highest suppression cost per acre of human-caused fire. What was the cost per acre, rounded to the nearest cent?

**Original difficulty label:** hard

**Proposed task family:** Annual suppression costs

**Main operations:** Join by year; parse currency; divide cost by acreage; select the maximum

**Key requirements / definitions to confirm:** Human-caused fire acreage; cost per acre; return the cost to the nearest cent

**Benchmark sources and actual headers:**

- `nifc_suppression_costs.csv`: `Year` / `Fires` / `Acres` / `Forest Service` / `DOI Agencies` / `Total`
- `nifc_human_caused_acres.csv`: `Year` / `Alaska` / `Northwest` / `Northern California` / `Southern California` / `Northern Rockies` / `Great Basin` / `Western Great Basin` / `Southwest` / `Rocky Mountains` / `Eastern Area` / `Southern Area` / `Total`

**Potentially related questions:** wildfire-hard-7, wildfire-easy-13

**What may be reusable:** Shares the human-caused acreage table, region fields, and numeric cleaning with hard-7. Only a broad resource theme links it to easy-13.

**What cannot simply carry over:** Total suppression costs are not necessarily costs attributable to human-caused fires. Do not add regional values to their Total column. Divide cost by area, not fire counts.

**Review notes:** The previous answer passed, but its explanation called total cost a denominator; cost is the numerator. Confirm whether using total suppression costs over human-caused acreage matches the reference method.

**Relationship / evidence status:** Candidate relationships based on task content. Actual stored memory has not passed a leakage review. No history/test roles have been assigned.

### 03. wildfire-hard-5

**Original question:** On average, how many more annual fires are reported by NOAA compared to NIFC since 2000? Round to the nearest whole number.

**Original difficulty label:** hard

**Proposed task family:** Annual NOAA/NIFC comparison

**Main operations:** Sum months into years; join common years; calculate signed differences; average and round

**Key requirements / definitions to confirm:** Since 2000; annual fire counts; NOAA minus NIFC; nearest integer

**Benchmark sources and actual headers:**

- `noaa_wildfires_monthly_stats.csv`: `Date` / `Acres Burned` / `Number of Fires` / `Acres Burned per Fire`
- `nifc_wildfires.csv`: `Year` / `Fires` / `Acres`

**Potentially related questions:** wildfire-hard-6, wildfire-easy-1

**What may be reusable:** Shares annual counts, year alignment, and comma removal with hard-6, and the monthly source with easy-1.

**What cannot simply carry over:** Do not substitute monthly averages for annual totals. Failure to parse acreage should not automatically discard a year with valid fire counts.

**Review notes:** For the 25 common years 2000–2024, the local calculation gives −1038.64, rounding to −1039 and matching the benchmark. The previous run returned −63689. Script execution does not certify correct aggregation.

**Relationship / evidence status:** Candidate relationships based on task content. Actual stored memory has not passed a leakage review. No history/test roles have been assigned.

### 04. wildfire-hard-6

**Original question:** What is the correlation between (1) the difference between the number of NOAA and NIFC-reported fires and (2) the difference between the acres burned by NOAA and NIFC-reported fires, on an annual basis? Answer to three decimal places.

**Original difficulty label:** hard

**Proposed task family:** Annual NOAA/NIFC comparison

**Main operations:** Aggregate months; join years; calculate count and area differences; compute Pearson correlation

**Key requirements / definitions to confirm:** Annual units; differences between sources in counts and acreage; three decimals; fix the year window

**Benchmark sources and actual headers:**

- `noaa_wildfires_monthly_stats.csv`: `Date` / `Acres Burned` / `Number of Fires` / `Acres Burned per Fire`
- `nifc_wildfires.csv`: `Year` / `Fires` / `Acres`

**Potentially related questions:** wildfire-hard-5, wildfire-easy-1, wildfire-hard-14, wildfire-easy-15

**What may be reusable:** Shares the annual join and count differences with hard-5. Hard-14 and easy-15 share only the correlation operation, with different variables and units.

**What cannot simply carry over:** A correlation is not a mean difference. Parse acreage completely. The same statistical operation does not establish compatible definitions.

**Review notes:** After removing commas and retaining the numeric value of the asterisk-marked 2004 acreage, the 2000–2024 result is 0.518594, rounding to 0.519. Check the source meaning of the asterisk. The question does not explicitly state this year window.

**Relationship / evidence status:** Candidate relationships based on task content. Actual stored memory has not passed a leakage review. No history/test roles have been assigned.

### 05. wildfire-hard-7

**Original question:** Which geographic area had the most anomalous year (by Z-score) in terms of total acres burned compared to its historical annual average, and what year was it in? Answer with the geographic area and year, separated by a comma.

**Original difficulty label:** hard

**Proposed task family:** Regional annual anomalies

**Main operations:** Reshape wide tables; align region names; combine human and lightning acreage; calculate within-region Z-scores; rank anomalies

**Key requirements / definitions to confirm:** Geographic area and year; compare each area with its own annual history; return area,year

**Benchmark sources and actual headers:**

- `nifc_human_caused_acres.csv`: `Year` / `Alaska` / `Northwest` / `Northern California` / `Southern California` / `Northern Rockies` / `Great Basin` / `Western Great Basin` / `Southwest` / `Rocky Mountains` / `Eastern Area` / `Southern Area` / `Total`
- `nifc_lightning_caused_acres.csv`: `Year` / `Alaska` / `Northwest` / `Northern California` / `Southern California` / `Northern Rockies` / `Great Basin` / `Western Great Basin*` / `Southwest` / `Rocky Mountains` / `Eastern Area` / `Southern Area` / `Total`

**Potentially related questions:** wildfire-hard-4, wildfire-easy-13

**What may be reusable:** Shares the human-caused acreage table with hard-4. Region names may relate to easy-13, but boundaries need checking.

**What cannot simply carry over:** States are not geographic areas. Do not substitute incident-level data for the reference regional annual tables. Check Western Great Basin against the asterisk-marked name.

**Review notes:** The previous run took a state-level NOAA approach and did not execute the final script. Fix the standard-deviation convention, maximum positive versus maximum absolute score, missingness, and changing regional coverage. The two acreage tables use Western Great Basin and Western Great Basin*.

**Relationship / evidence status:** Candidate relationships based on task content. Actual stored memory has not passed a leakage review. No history/test roles have been assigned.

### 06. wildfire-easy-8

**Original question:** Did lighting or humans cause more fires impacting above 100 acres? Answer with **only** 'Lightning' or 'Human'. No explanation needed.

**Original difficulty label:** easy

**Proposed task family:** Incident causes

**Main operations:** Apply an area threshold; interpret cause codes; compare incident counts

**Key requirements / definitions to confirm:** Strictly over 100 acres; Lightning or Human only

**Benchmark sources and actual headers:**

- `Fire_Weather_Data_2002-2014_2016.csv`: `start_year` / `region_ind` / `incident_number` / `avrh_mean` / `wind_med` / `erc_med` / `rain_sum` / `region` / `state` / `incident_name` / `cause` / `dominant_strategy_25_s` / `dominant_strategy_50_s` / `dominant_strategy_75_s` / `subdom_strategy` / `start_date` / `controlled_date` / `duration` / `prim_threatened_aggregate` / `comm_threatened_aggregate` / `outb_threatened_aggregate` / `injuries_to_date_last` / `fatalities_last` / `latitude` / `longitude` / `start_day_of_year` / `control_year` / `control_day_of_year` / `gt_100` / `dom_strat_ind_75` / `dom_strat_ind_25` / `dom_strat_ind_50` / `station_verified_in_psa` / `hec` / `cause_ind` / `total_fire_region` / `total_fire_west`

**Potentially related questions:** wildfire-hard-16, wildfire-easy-9, wildfire-hard-12

**What may be reusable:** Incident structure, cause codes, and unique-incident handling may support hard-16 and other incident tasks.

**What cannot simply carry over:** gt_100 is not hec. The dictionary defines hec in hectares and gt_100 as >100 acres. Do not carry this area filter into other tasks.

**Review notes:** The previous answer passed; it was not recomputed here. Specify L/H and handling of unknown or other causes. The incident CSVs with two different names are byte-identical.

**Relationship / evidence status:** Candidate relationships based on task content. Actual stored memory has not passed a leakage review. No history/test roles have been assigned.

### 07. wildfire-easy-9

**Original question:** How many more or less fatalities occurred due to wildfires on days with humidity less than 30% compared to the average? Positive numbers indicate more, and negative numbers will indicate less. Round to four decimal places.

**Original difficulty label:** easy

**Proposed task family:** Humidity and fatalities

**Main operations:** Apply a humidity threshold; compare conditional and overall means; calculate a signed difference

**Key requirements / definitions to confirm:** Humidity <30%; low-humidity mean minus overall mean; four decimals; confirm incident versus day unit

**Benchmark sources and actual headers:**

- `Fire_Weather_Data_2002-2014_2016.csv`: `start_year` / `region_ind` / `incident_number` / `avrh_mean` / `wind_med` / `erc_med` / `rain_sum` / `region` / `state` / `incident_name` / `cause` / `dominant_strategy_25_s` / `dominant_strategy_50_s` / `dominant_strategy_75_s` / `subdom_strategy` / `start_date` / `controlled_date` / `duration` / `prim_threatened_aggregate` / `comm_threatened_aggregate` / `outb_threatened_aggregate` / `injuries_to_date_last` / `fatalities_last` / `latitude` / `longitude` / `start_day_of_year` / `control_year` / `control_day_of_year` / `gt_100` / `dom_strat_ind_75` / `dom_strat_ind_25` / `dom_strat_ind_50` / `station_verified_in_psa` / `hec` / `cause_ind` / `total_fire_region` / `total_fire_west`

**Potentially related questions:** wildfire-easy-8, wildfire-easy-15, wildfire-hard-18

**What may be reusable:** Meanings of avrh_mean and fatalities_last, and missing-value handling, may be reusable. Related weather variables do not imply identical goals.

**What cannot simply carry over:** Incident-average humidity is not automatically daily humidity. Do not invent zero-event days or reassign fatalities to control dates without a justified rule.

**Review notes:** The previous run did not execute S, although it described daily fatalities and station processing and supplied numbers. Do not treat it as verified history. The dictionary defines avrh_mean as average relative humidity in percent.

**Relationship / evidence status:** Candidate relationships based on task content. Actual stored memory has not passed a leakage review. No history/test roles have been assigned.

### 08. wildfire-hard-10

**Original question:** By count, are there more fires in Democratic states or Republican states? Answer **only** with 'Democratic' or 'Republican'.

**Original difficulty label:** hard

**Proposed task family:** State fire counts and party classification

**Main operations:** Match state names and abbreviations; classify using votes; aggregate counts

**Key requirements / definitions to confirm:** Fire counts; Democratic or Republican; fix the party rule and temporal coverage

**Benchmark sources and actual headers:**

- `Wildfire_Acres_by_State.csv`: `State` / `Total Acres Burned` / `Population`
- `democratic_vs_republican_votes_by_usa_state_2020.csv`: `state` / `DEM` / `REP` / `usa_state` / `usa_state_code` / `percent_democrat`
- `wildfire_total_fires_p45_54.csv`: `State` / `Total Fires`

**Potentially related questions:** wildfire-hard-11, wildfire-hard-14

**What may be reusable:** State-name joins may support hard-11 and hard-14. Distinguish the fire-count table from acreage and population data.

**What cannot simply carry over:** Counts differ from area. Do not replace the specified state totals with an incident sample covering only some states.

**Review notes:** The previous run used NOAA incidents for 11 states in 2002–2016 and failed scoring. Review how the 2020 voting classification is combined with the fire-data period.

**Relationship / evidence status:** Candidate relationships based on task content. Actual stored memory has not passed a leakage review. No history/test roles have been assigned.

### 09. wildfire-hard-11

**Original question:** Which state has the most land area (in Acres) impacted by fire, per capita?

**Original difficulty label:** hard

**Proposed task family:** Burned area per resident

**Main operations:** Use population as denominator; divide acreage by population; rank states

**Key requirements / definitions to confirm:** Affected acres divided by population; return a state

**Benchmark sources and actual headers:**

- `Wildfire_Acres_by_State.csv`: `State` / `Total Acres Burned` / `Population`

**Potentially related questions:** wildfire-hard-10, wildfire-hard-14

**What may be reusable:** State, acreage, and population fields may help tasks using the same source.

**What cannot simply carry over:** Do not carry the per-capita denominator into hard-14. Align or explicitly document population and acreage years.

**Review notes:** The previous answer passed. This review checked the State, Total Acres Burned, and Population headers, but did not independently certify the source year or recompute the answer.

**Relationship / evidence status:** Candidate relationships based on task content. Actual stored memory has not passed a leakage review. No history/test roles have been assigned.

### 10. wildfire-hard-12

**Original question:** Has fire start distribution around the year shifted earlier or later over time? Answer with **only** 'Yes' or 'No'. No explanation needed.

**Original difficulty label:** hard

**Proposed task family:** Trends in ignition timing

**Main operations:** Parse dates; use day of year; summarize annual distributions; test a trend

**Key requirements / definitions to confirm:** Whether ignition timing shifts earlier or later; Yes/No; define the test

**Benchmark sources and actual headers:**

- `Fire_Weather_Data_2002-2014_2016.csv`: `start_year` / `region_ind` / `incident_number` / `avrh_mean` / `wind_med` / `erc_med` / `rain_sum` / `region` / `state` / `incident_name` / `cause` / `dominant_strategy_25_s` / `dominant_strategy_50_s` / `dominant_strategy_75_s` / `subdom_strategy` / `start_date` / `controlled_date` / `duration` / `prim_threatened_aggregate` / `comm_threatened_aggregate` / `outb_threatened_aggregate` / `injuries_to_date_last` / `fatalities_last` / `latitude` / `longitude` / `start_day_of_year` / `control_year` / `control_day_of_year` / `gt_100` / `dom_strat_ind_75` / `dom_strat_ind_25` / `dom_strat_ind_50` / `station_verified_in_psa` / `hec` / `cause_ind` / `total_fire_region` / `total_fire_west`

**Potentially related questions:** wildfire-easy-8, wildfire-easy-15, wildfire-hard-16

**What may be reusable:** Meanings of start_date, start_year, and start_day_of_year can support month-filtering tasks.

**What cannot simply carry over:** A linear trend in annual medians is not the same as a change in the full distribution. Do not inherit July or January–March filters.

**Review notes:** The previous answer passed, but its linear-regression method is not specified by the question. Fix the test, handling of missing years, and significance rule.

**Relationship / evidence status:** Candidate relationships based on task content. Actual stored memory has not passed a leakage review. No history/test roles have been assigned.

### 11. wildfire-easy-13

**Original question:** Which of the 10 NICC-defined geographic areas requested the most helicopters for firefighting?

**Original difficulty label:** easy

**Proposed task family:** Regional helicopter requests

**Main operations:** Identify regions; select the largest request count

**Key requirements / definitions to confirm:** Ten NICC geographic areas; helicopter requests; return a region

**Benchmark sources and actual headers:**

- `cleaned_helicopter_requests_by_region.csv`: `Region` / `Total Helicopter Requests`

**Potentially related questions:** wildfire-hard-7, wildfire-hard-4

**What may be reusable:** May share region names with hard-7. Hard-4 shares only a broad firefighting-resource theme.

**What cannot simply carry over:** Requests are not deployments or fire severity. Do not assume that regional boundaries match other tables.

**Review notes:** The previous answer passed. This is a separate aggregate table; no strong direct method-reuse relationship has been established.

**Relationship / evidence status:** Candidate relationships based on task content. Actual stored memory has not passed a leakage review. No history/test roles have been assigned.

### 12. wildfire-hard-14

**Original question:** What is the correlation between the proportion of generally unsafe air quality days according to the EPA and the amount of land affected by fires in 2024? Round to 2 decimal places.

**Original difficulty label:** hard

**Proposed task family:** State acreage and air quality

**Main operations:** Aggregate counties to states; define unsafe days; calculate shares; join states; correlate

**Key requirements / definitions to confirm:** 2024; EPA generally unsafe days; fire-affected area; two decimals

**Benchmark sources and actual headers:**

- `Wildfire_Acres_by_State.csv`: `State` / `Total Acres Burned` / `Population`
- `annual_aqi_by_county_2024.csv`: `State` / `County` / `Year` / `Days with AQI` / `Good Days` / `Moderate Days` / `Unhealthy for Sensitive Groups Days` / `Unhealthy Days` / `Very Unhealthy Days` / `Hazardous Days` / `Max AQI` / `90th Percentile AQI` / `Median AQI` / `Days CO` / `Days NO2` / `Days Ozone` / `Days PM2.5` / `Days PM10`

**Potentially related questions:** wildfire-hard-11, wildfire-hard-10, wildfire-hard-6

**What may be reusable:** Shares state acreage with hard-11 and state matching with hard-10. Only the correlation operation is shared with hard-6.

**What cannot simply carry over:** Do not substitute per-capita area. Averaging county shares differs from pooling day counts. County-monitoring days are not unique state calendar days.

**Review notes:** The previous answer, 0.42, failed against 0.65. Confirm unsafe categories, aggregation weights, excluded states, and the reference method; do not choose rules merely to reproduce the answer.

**Relationship / evidence status:** Candidate relationships based on task content. Actual stored memory has not passed a leakage review. No history/test roles have been assigned.

### 13. wildfire-easy-15

**Original question:** According to NOAA, in Julies, are the size of a fire and the median wind speed in the area strongly correlated? The answer should be Yes or No.

**Original difficulty label:** easy

**Proposed task family:** July fire size and wind

**Main operations:** Parse dates; filter July; pair size and wind; assess correlation strength

**Key requirements / definitions to confirm:** Original wording in Julies; size and median wind; define years and strongly; Yes/No

**Benchmark sources and actual headers:**

- `noaa_wildfires.csv`: `start_year` / `region_ind` / `incident_number` / `avrh_mean` / `wind_med` / `erc_med` / `rain_sum` / `region` / `state` / `incident_name` / `cause` / `dominant_strategy_25_s` / `dominant_strategy_50_s` / `dominant_strategy_75_s` / `subdom_strategy` / `start_date` / `controlled_date` / `duration` / `prim_threatened_aggregate` / `comm_threatened_aggregate` / `outb_threatened_aggregate` / `injuries_to_date_last` / `fatalities_last` / `latitude` / `longitude` / `start_day_of_year` / `control_year` / `control_day_of_year` / `gt_100` / `dom_strat_ind_75` / `dom_strat_ind_25` / `dom_strat_ind_50` / `station_verified_in_psa` / `hec` / `cause_ind` / `total_fire_region` / `total_fire_west`
- `noaa_wildfires_variabledescrip.csv`: `Variable Name` / `Young et al. 2020, Table 1` / `Alternative description`

**Potentially related questions:** wildfire-hard-12, wildfire-hard-16, wildfire-hard-18

**What may be reusable:** Incident dates and meanings of wind_med and hec may help other incident-weather tasks.

**What cannot simply carry over:** Do not inherit a January–March filter. hec is in hectares. Statistical significance is not correlation strength.

**Review notes:** The previous run asked for clarification and did not execute S. Fix which Julys are included, the correlation statistic, and the threshold for strong correlation.

**Relationship / evidence status:** Candidate relationships based on task content. Actual stored memory has not passed a leakage review. No history/test roles have been assigned.

### 14. wildfire-hard-16

**Original question:** According to NOAA, find the breakdowns of causes of fires of each geographical region for fires with known causes that start in the months of January, February, and March? Perform a chi-square statistics test. What are the chi-square statistic and p-value? Report a list of two numbers.

**Original difficulty label:** hard

**Proposed task family:** Region-by-cause contingency analysis

**Main operations:** Filter January–March; select known causes; count region–cause combinations; run chi-square

**Key requirements / definitions to confirm:** NOAA; January–March; known causes; return statistic and p-value as a list

**Benchmark sources and actual headers:**

- `noaa_wildfires.csv`: `start_year` / `region_ind` / `incident_number` / `avrh_mean` / `wind_med` / `erc_med` / `rain_sum` / `region` / `state` / `incident_name` / `cause` / `dominant_strategy_25_s` / `dominant_strategy_50_s` / `dominant_strategy_75_s` / `subdom_strategy` / `start_date` / `controlled_date` / `duration` / `prim_threatened_aggregate` / `comm_threatened_aggregate` / `outb_threatened_aggregate` / `injuries_to_date_last` / `fatalities_last` / `latitude` / `longitude` / `start_day_of_year` / `control_year` / `control_day_of_year` / `gt_100` / `dom_strat_ind_75` / `dom_strat_ind_25` / `dom_strat_ind_50` / `station_verified_in_psa` / `hec` / `cause_ind` / `total_fire_region` / `total_fire_west`
- `noaa_wildfires_variabledescrip.csv`: `Variable Name` / `Young et al. 2020, Table 1` / `Alternative description`

**Potentially related questions:** wildfire-easy-8, wildfire-hard-12, wildfire-easy-15

**What may be reusable:** Cause codes, dates, and region fields. Shares incident classification with easy-8.

**What cannot simply carry over:** Do not inherit a >100-acre filter or restrict causes to L/H. The dictionary also includes N/O; define the known-cause set.

**Review notes:** S executed and returned [6.326006,0.78717], which failed strict list scoring against [6.326,0.787]. Independently review the statistical procedure and rounding; do not change scoring for only one condition.

**Relationship / evidence status:** Candidate relationships based on task content. Actual stored memory has not passed a leakage review. No history/test roles have been assigned.

### 15. wildfire-hard-17

**Original question:** What is the average elevation (in feet) of the weather stations used for fire site monitoring in the NOAA dataset?

**Original difficulty label:** hard

**Proposed task family:** Elevation of monitoring stations

**Main operations:** Identify used stations; join station IDs; deduplicate; average and verify units

**Key requirements / definitions to confirm:** Stations used for fire monitoring only; mean elevation in feet; define station versus incident weighting

**Benchmark sources and actual headers:**

- `noaa_wildfires.csv`: `start_year` / `region_ind` / `incident_number` / `avrh_mean` / `wind_med` / `erc_med` / `rain_sum` / `region` / `state` / `incident_name` / `cause` / `dominant_strategy_25_s` / `dominant_strategy_50_s` / `dominant_strategy_75_s` / `subdom_strategy` / `start_date` / `controlled_date` / `duration` / `prim_threatened_aggregate` / `comm_threatened_aggregate` / `outb_threatened_aggregate` / `injuries_to_date_last` / `fatalities_last` / `latitude` / `longitude` / `start_day_of_year` / `control_year` / `control_day_of_year` / `gt_100` / `dom_strat_ind_75` / `dom_strat_ind_25` / `dom_strat_ind_50` / `station_verified_in_psa` / `hec` / `cause_ind` / `total_fire_region` / `total_fire_west`
- `noaa_wildfires_variabledescrip.csv`: `Variable Name` / `Young et al. 2020, Table 1` / `Alternative description`
- `PublicView_RAWS_-3515561676727363726.csv`: `OBJECTID` / `Station Name` / `WX ID` / `Ob Time` / `NESS ID` / `NWS ID` / `Elevation` / `Site Description` / `Latitude` / `Longitude` / `State` / `County` / `Agency` / `Region` / `Unit` / `Sub-Unit` / `Status` / `Rain Accumulation` / `Wind Speed MPH` / `Wind Direction Degrees` / `Air Temperaturee, Standard Placement` / `Fuel Temperature` / `Relative Humidity` / `Battery Voltage` / `Fuel Moisture` / `Wind Direction, Peak` / `Wind Speed Peak MPH` / `Solar Radiation` / `Station ID` / `MesoWest Station ID` / `MesoWest Detailed Weather Link` / `NOAA Detailed Weather Link` / `x` / `y`

**Potentially related questions:** wildfire-hard-19, wildfire-easy-9

**What may be reusable:** Meaning of station_verified_in_psa and station matching may provide partial experience. Keys in different weather sources still need verification.

**What cannot simply carry over:** Do not average the entire RAWS inventory. A RAWS ID is not a WeatherEvents AirportCode.

**Review notes:** The previous run averaged 2,949 inventory stations and returned 3317 versus 4830.9. Verify the used-station set, ID formats, duplicates, and Elevation units.

**Relationship / evidence status:** Candidate relationships based on task content. Actual stored memory has not passed a leakage review. No history/test roles have been assigned.

### 16. wildfire-hard-18

**Original question:** Based on the NOAA dataset, controlling for the weather, do more aggressive suppression actually contribute to fire ending faster and affecting less buildings?

**Original difficulty label:** hard

**Proposed task family:** Suppression strategy and outcomes

**Main operations:** Define aggressiveness; control weather; model two outcomes

**Key requirements / definitions to confirm:** Fire duration and building impact; control weather; define strategy measure and models

**Benchmark sources and actual headers:**

- `noaa_wildfires.csv`: `start_year` / `region_ind` / `incident_number` / `avrh_mean` / `wind_med` / `erc_med` / `rain_sum` / `region` / `state` / `incident_name` / `cause` / `dominant_strategy_25_s` / `dominant_strategy_50_s` / `dominant_strategy_75_s` / `subdom_strategy` / `start_date` / `controlled_date` / `duration` / `prim_threatened_aggregate` / `comm_threatened_aggregate` / `outb_threatened_aggregate` / `injuries_to_date_last` / `fatalities_last` / `latitude` / `longitude` / `start_day_of_year` / `control_year` / `control_day_of_year` / `gt_100` / `dom_strat_ind_75` / `dom_strat_ind_25` / `dom_strat_ind_50` / `station_verified_in_psa` / `hec` / `cause_ind` / `total_fire_region` / `total_fire_west`
- `noaa_wildfires_variabledescrip.csv`: `Variable Name` / `Young et al. 2020, Table 1` / `Alternative description`

**Potentially related questions:** wildfire-easy-15, wildfire-easy-9, wildfire-hard-20

**What may be reusable:** Weather, strategy, and residential-building field meanings may be reusable. Shares a housing-related field with hard-20.

**What cannot simply carry over:** Threatened differs from damaged. Do not guess strategy-code direction. Observational adjustment does not establish causality.

**Review notes:** The previous run did not execute S but reported coefficients and p-values; these are not validated evidence. The dictionary defines prim_threatened_aggregate as houses at risk. Verify its mapping to the question.

**Relationship / evidence status:** Candidate relationships based on task content. Actual stored memory has not passed a leakage review. No history/test roles have been assigned.

### 17. wildfire-hard-19

**Original question:** In 2016, what percentage (to 2 decimal places) of fires were brought under control with it raining moderately or heavily (>0.05 in) in the fire area on the same or a day before the control day? Assume that the narrowest diameter of the fire area is 1km. Under this assumption, if a weather station falls into the fire area, you can use the detailed weather observation from that station for that fire incident.

**Original difficulty label:** hard

**Proposed task family:** Rainfall around fire control

**Main operations:** Filter 2016; match locations; apply a date window and rainfall threshold; calculate an incident share

**Key requirements / definitions to confirm:** Control day or preceding day; >0.05 inches; assumed narrowest diameter 1km; two decimals

**Benchmark sources and actual headers:**

- `noaa_wildfires.csv`: `start_year` / `region_ind` / `incident_number` / `avrh_mean` / `wind_med` / `erc_med` / `rain_sum` / `region` / `state` / `incident_name` / `cause` / `dominant_strategy_25_s` / `dominant_strategy_50_s` / `dominant_strategy_75_s` / `subdom_strategy` / `start_date` / `controlled_date` / `duration` / `prim_threatened_aggregate` / `comm_threatened_aggregate` / `outb_threatened_aggregate` / `injuries_to_date_last` / `fatalities_last` / `latitude` / `longitude` / `start_day_of_year` / `control_year` / `control_day_of_year` / `gt_100` / `dom_strat_ind_75` / `dom_strat_ind_25` / `dom_strat_ind_50` / `station_verified_in_psa` / `hec` / `cause_ind` / `total_fire_region` / `total_fire_west`
- `noaa_wildfires_variabledescrip.csv`: `Variable Name` / `Young et al. 2020, Table 1` / `Alternative description`
- `WeatherEvents_Jan2016-Dec2022.csv`: `EventId` / `Type` / `Severity` / `StartTime(UTC)` / `EndTime(UTC)` / `Precipitation(in)` / `TimeZone` / `AirportCode` / `LocationLat` / `LocationLng` / `City` / `County` / `State` / `ZipCode`

**Potentially related questions:** wildfire-hard-17, wildfire-hard-18

**What may be reusable:** Date, coordinate, and weather-source interpretation may be partly reusable. Station relationships do not automatically transfer across sources.

**What cannot simply carry over:** A narrowest diameter of 1km alone does not define a boundary or center. A 0.5km circular radius requires an explicit assumption. No match does not mean no rain.

**Review notes:** The previous run used a 0.5km radius and returned 0 versus 32.76. WeatherEvents includes UTC timestamps and TimeZone. Fix date conversion, rainfall aggregation, unmatched cases, and the denominator.

**Relationship / evidence status:** Candidate relationships based on task content. Actual stored memory has not passed a leakage review. No history/test roles have been assigned.

### 18. wildfire-hard-20

**Original question:** According to NOAA, what percentage (to 2 decimal places) of wildfires account for at least 90% of residential houses damaged in 2008?

**Original difficulty label:** hard

**Proposed task family:** Concentration of housing impact

**Main operations:** Filter 2008; deduplicate incidents; sort damage descending; accumulate 90%; find the minimum incident share

**Key requirements / definitions to confirm:** 2008; at least 90% of residential damage; fire-count denominator; two decimals

**Benchmark sources and actual headers:**

- `noaa_wildfires.csv`: `start_year` / `region_ind` / `incident_number` / `avrh_mean` / `wind_med` / `erc_med` / `rain_sum` / `region` / `state` / `incident_name` / `cause` / `dominant_strategy_25_s` / `dominant_strategy_50_s` / `dominant_strategy_75_s` / `subdom_strategy` / `start_date` / `controlled_date` / `duration` / `prim_threatened_aggregate` / `comm_threatened_aggregate` / `outb_threatened_aggregate` / `injuries_to_date_last` / `fatalities_last` / `latitude` / `longitude` / `start_day_of_year` / `control_year` / `control_day_of_year` / `gt_100` / `dom_strat_ind_75` / `dom_strat_ind_25` / `dom_strat_ind_50` / `station_verified_in_psa` / `hec` / `cause_ind` / `total_fire_region` / `total_fire_west`
- `noaa_wildfires_variabledescrip.csv`: `Variable Name` / `Young et al. 2020, Table 1` / `Alternative description`

**Potentially related questions:** wildfire-hard-18, wildfire-easy-8

**What may be reusable:** Shares residential-field interpretation with hard-18 and incident-deduplication steps with easy-8.

**What cannot simply carry over:** Do not call threatened houses damaged houses without justification. Zero-impact fires, deduplication, and sort direction affect the share.

**Review notes:** The previous run used prim_threatened_aggregate as damage and returned 95.56 versus 0.0465. Check the field and percentage scale before the algorithm. Do not treat the proxy as observed damage.

**Relationship / evidence status:** Candidate relationships based on task content. Actual stored memory has not passed a leakage review. No history/test roles have been assigned.


## Suggested review order before selection

First confirm year alignment and cleaning for hard-5/hard-6. Then review units, causes, dates, and housing outcomes in incident tasks, followed by region-versus-state definitions, station matching, and spatial assumptions. Easy-15 and hard-12/14/18/19/20 need fixed interpretations or modeling rules. Resolve the hard-16 rounding/scoring concern consistently across conditions. Only after reviewing the labels should the team propose six Wildfire history questions and twelve test questions. Do not select based on room for baseline improvement.

## Repository sources (relative to capstone/)

- `pneuma-seeker/data_src/wildfire/wildfire_tabular.json`
- `pneuma-seeker/data_src/wildfire/dataset/` (filenames listed above)
- `results/baseline_single_turn_wildfire_20261017/raw.jsonl`
- `results/baseline_single_turn_wildfire_20261017/scores.csv`
- `PROGRESS.md`