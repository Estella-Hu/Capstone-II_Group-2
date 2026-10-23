# Environment: Task Labels for 17 Questions — English Review Version

Date: October 23, 2026. Environment only, using the Legal/Wildfire standard. No history/test roles have been assigned. No questions, data, or scores were changed, and no model experiments were run. Easy/hard remains an original descriptive label.

## How to read this document

Questions, source lists, file headers, and saved runs are repository facts. Families, candidate relationships, and review recommendations are proposed annotations, not official labels. Relationships are directional; an unlisted pair may still be related. Baseline correctness does not optimize selection. Execution and passing scores do not certify definitions. This document contains evaluator-only answers and must not be ingested wholesale into memory.

This review recomputed easy-1 under the original-row convention and inspected laboratory, rainfall, and EJ fields. It did not independently recompute the other 16 answers or query the live database. Operation descriptions are a review framework, not certified reference solutions.

## Worked example: hard-11 and hard-13

| Dimension | hard-11 | hard-13 |
|---|---|---|
| Goal | Mean preceding-day rainfall for failing samples | Number of days with both compliant and noncompliant points |
| Location | Two Pleasure Bay sampling points | Constitution North/Middle/South |
| Compliance | <=104 | <104 |
| Failure, for exact readings | >104 | >=104 |
| Aggregation unit | Failing samples and associated rainfall; review sample versus day weighting | Distinct dates with mixed compliance |
| Additional restriction | Exclude Castle Island points in the same file | Restrict to 2024; require at least two classifiable points |

Both require interpreting paired Date, Tag, and Enterococcus fields. Reshaping and sampling-point handling may be reusable, but the CSVs differ, and location, threshold, and aggregation rules cannot simply carry over.

**File observations:** The Pleasure Bay/Castle Island file has 860 rows; Constitution has 1,880. The former contains < tags, and the latter contains both < and >. Do not ignore tags unconditionally. Hard-10 explicitly specifies <x as x/2 and >x as x; this does not automatically become the rule for hard-11 or hard-13.

**Limit on the boundary-conflict example:** Numeric parsing of the Enterococcus value columns found no readings exactly equal to 104 in either file. Thus <= versus < is a potential conflict in task definitions, not demonstrated evidence that this boundary changes the current answers. Inspect the relevant records and the agent's expressed interpretation. Adding artificial boundary cases later would create a new validation variant requiring separate labeling and a recomputed reference answer.

The prior runs returned 0.37 for hard-11 and 11 for hard-13, passing existing scoring. They were not independently recomputed here. Passing alone does not make them reviewed history.

Directional review: with hard-11 as history for hard-13, check incorrect reuse of <= or sample averaging. In the reverse direction, check reuse of <, 2024, or day counting. The numerical answers are not interchangeable, but stored scripts and summaries still need leakage review.

## Other facts checked locally

1. The easy-1 2013 file has 15,388 rows and 738 yes flags. Using all rows as the denominator gives 4.7959449%, rounding to 4.796. The previous deduplicated result was 4.801, illustrating sensitivity to the counting unit. This does not prove each row is scientifically independent or verify closure events.
2. Annual water-quality tables use Fresh/Marine, and Violation capitalization varies, such as no/No. Missing or unknown flags are not automatically safe.
3. Rainfall files contain Max/Min summary rows, extreme-value text with years, and M missing markers. Select actual year rows before medians or annual ranking.
4. The EJ table contains both Percent of EJ block groups and Percent of population in EJ BGs. These percentages are not interchangeable.
5. Easy-6 requests 2002–2023, but data_sources omits the 2023 file. Review actual coverage.
6. Hard-10 asks for preceding three-day rainfall. Verify whether 1-, 2-, and 3-Day Rain are cumulative windows before summing. Fix hard-19's Boolean meaning before scoring.

## Overview of all 17 questions

Related IDs omit the common environment- prefix. These are review candidates, not approved history–test pairs.

| Question ID | Proposed task family | Operations | Related questions to review first |
|---|---|---|---|
| environment-easy-1 | Annual sample exceedance | Filter year; normalize Violation; count; calculate a percentage | easy-3, easy-4, easy-6 |
| environment-easy-2 | Freshwater exceedance across years | Combine annual files; filter Fresh; calculate annual rates; compare with an average | easy-6, hard-15, hard-18, easy-3 |
| environment-easy-3 | Change between two years by beach | Join years; calculate beach rates; exclude missing baselines; count beaches | easy-1, easy-2, hard-15 |
| environment-easy-4 | Compliance at a specified beach | Filter community and site; combine years; calculate compliance | easy-1, easy-6, hard-10 |
| environment-easy-5 | Regional summer rainfall | Select actual year rows; sum three months; identify the largest regional total | hard-14, hard-17, hard-18, hard-19, hard-20 |
| environment-easy-6 | Historical marine exceedance | Combine years; filter Marine; calculate an average or pooled rate | easy-2, hard-16, hard-19, easy-1 |
| environment-hard-7 | Exceedance differences by EJ population | Join communities; filter EJ population shares; calculate group rates and a difference | hard-10, easy-6 |
| environment-hard-10 | EJ selection and laboratory correlation | Filter communities; reshape sampling points; transform censored readings; correlate three-day rainfall | hard-7, hard-11, hard-13, easy-4 |
| environment-hard-11 | Rainfall before failing samples | Select the two Pleasure Bay points; reshape; apply a threshold; average | hard-13, hard-10 |
| environment-hard-13 | Agreement across sampling points within a day | Filter 2024; classify three points; test mixed compliance by date; count | hard-11, hard-10 |
| environment-hard-14 | Comparison of monthly rainfall–exceedance correlations | Select summers 2007–2009; map regions; impute by month; align months; correlate | easy-5, easy-2, easy-6, hard-18 |
| environment-hard-15 | Freshwater beach pollution ranking | Filter Fresh; require four-year coverage; calculate beach-year rates; average and rank | easy-2, easy-3, hard-16, hard-20 |
| environment-hard-16 | Marine beaches without recorded exceedances | Filter Marine; combine years; identify beaches; test for any violation | easy-6, hard-15, easy-3 |
| environment-hard-17 | Select the wettest summer, then calculate a beach rate | Sum Chatham summer rainfall; impute by month; select year; calculate a seasonal beach rate | easy-5, hard-14, hard-19, hard-20 |
| environment-hard-18 | Agreement in annual direction of change | Calculate 2020–2023 annual rates; aggregate rainfall; impute; compare successive directions | hard-14, easy-2, easy-5, hard-19 |
| environment-hard-19 | Compare years of largest annual changes | Calculate Marine annual mean rates; difference years; sum Boston/Chatham summers; compare maxima | hard-18, hard-14, easy-6, hard-17 |
| environment-hard-20 | Select the driest city, then rank polluted beaches | Sum 2015 summer rainfall; select city minimum; rank three beaches | easy-5, hard-17, hard-15 |

## Question-by-question annotations

### 01. environment-easy-1

**Original question:** What percentage (to 3 decimal places) of water samples collected from Massachusetts beaches during the 2013 bathing season exceeded bacterial standards, leading to temporary closures?

**Original difficulty label:** easy

**Proposed task family:** Annual sample exceedance

**Main operations:** Filter year; normalize Violation; count; calculate a percentage

**Key requirements / definitions to confirm:** 2013; Massachusetts; water-sample denominator; three decimals

**Sources listed in the benchmark:**

- `water-body-testing-2013.csv`

**Actual headers (files with identical headers grouped):**

- `water-body-testing-2013.csv`: `Community Code` / `Community` / `County Code` / `County Description` / `Year` / `Sample Date` / `Beach Name` / `Beach Type Description` / `Organism` / `Indicator Level` / `Violation`

**Potentially related questions:** environment-easy-3, environment-easy-4, environment-easy-6

**What may be reusable:** Violation meaning, annual fields, and yes/no normalization.

**What cannot simply carry over:** Sample rows are not beach-days. Exceedance alone does not independently verify a temporary closure event.

**Review notes:** The local file has 15,388 rows and 738 yes flags; 738/15,388×100 rounds to 4.796, matching the benchmark. The prior run deduplicated and returned 4.801. Do not treat that deduplication as a universal rule. Isolate any existing same-question development memory.

**Status:** Candidate relationships based on content. Actual memory content awaits leakage review. No history/test roles assigned.

### 02. environment-easy-2

**Original question:** Between 2002 and 2023 (inclusive), which years had a bacterial exceedance rate in water samples collected from freshwater beaches higher than the average freshwater beach exceedance rate (to 2 decimal places)?

**Original difficulty label:** easy

**Proposed task family:** Freshwater exceedance across years

**Main operations:** Combine annual files; filter Fresh; calculate annual rates; compare with an average

**Key requirements / definitions to confirm:** 2002–2023; freshwater; above the historical average; define rounding and its order

**Sources listed in the benchmark:**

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

**Actual headers (files with identical headers grouped):**

- `water-body-testing-2002.csv` (22 files share these headers): `Community Code` / `Community` / `County Code` / `County Description` / `Year` / `Sample Date` / `Beach Name` / `Beach Type Description` / `Organism` / `Indicator Level` / `Violation`

**Potentially related questions:** environment-easy-6, environment-hard-15, environment-hard-18, environment-easy-3

**What may be reusable:** Annual table structure, Fresh labels, and Violation cleaning.

**What cannot simply carry over:** An unweighted mean of annual rates differs from a pooled sample rate. Beach-date deduplication is not explicitly requested.

**Review notes:** The prior answer passed, but its script collapsed beach-date records and rounded the overall proportion before comparison. Independently verify the unit, weighting, and comparison scale rather than relying on the passing score.

**Status:** Candidate relationships based on content. Actual memory content awaits leakage review. No history/test roles assigned.

### 03. environment-easy-3

**Original question:** How many beaches had a higher bacterial exceedance rate for water samples collected in 2013 compared to 2012, excluding those with no samples in 2012?

**Original difficulty label:** easy

**Proposed task family:** Change between two years by beach

**Main operations:** Join years; calculate beach rates; exclude missing baselines; count beaches

**Key requirements / definitions to confirm:** 2013 rate >2012 rate; exclude beaches with no 2012 samples; return a beach count

**Sources listed in the benchmark:**

- `water-body-testing-2012.csv`
- `water-body-testing-2013.csv`

**Actual headers (files with identical headers grouped):**

- `water-body-testing-2012.csv` (2 files share these headers): `Community Code` / `Community` / `County Code` / `County Description` / `Year` / `Sample Date` / `Beach Name` / `Beach Type Description` / `Organism` / `Indicator Level` / `Violation`

**Potentially related questions:** environment-easy-1, environment-easy-2, environment-hard-15

**What may be reusable:** Annual-file parsing, beach identification, and beach-level aggregation.

**What cannot simply carry over:** Do not inherit an overall single-year denominator. Missing years are not automatically safe. Beach names may not be globally unique.

**Review notes:** The prior answer passed and was not recomputed here. Check community–beach keys, missing 2013 observations, and the definition of duplicate samples.

**Status:** Candidate relationships based on content. Actual memory content awaits leakage review. No history/test roles assigned.

### 04. environment-easy-4

**Original question:** What is the percentage (to integer) of time in 2019 to 2023 (inclusive) that the water quality at Quincy's Wollaston Beach has met swimming standards?

**Original difficulty label:** easy

**Proposed task family:** Compliance at a specified beach

**Main operations:** Filter community and site; combine years; calculate compliance

**Key requirements / definitions to confirm:** Quincy, Wollaston; 2019–2023; integer percentage; confirm time versus sample unit

**Sources listed in the benchmark:**

- `water-body-testing-2019.csv`
- `water-body-testing-2020.csv`
- `water-body-testing-2021.csv`
- `water-body-testing-2022.csv`
- `water-body-testing-2023.csv`

**Actual headers (files with identical headers grouped):**

- `water-body-testing-2019.csv` (5 files share these headers): `Community Code` / `Community` / `County Code` / `County Description` / `Year` / `Sample Date` / `Beach Name` / `Beach Type Description` / `Organism` / `Indicator Level` / `Violation`

**Potentially related questions:** environment-easy-1, environment-easy-6, environment-hard-10

**What may be reusable:** Place-name matching and Violation cleaning. Shares a location with hard-10.

**What cannot simply carry over:** Compliance is the opposite direction from exceedance. A routine-sample proportion is not automatically a time proportion. Annual and laboratory tables differ.

**Review notes:** The prior answer of 86 passed using a sample-based interpretation of time. Review multiple Wollaston names, missing flags, and the sample/day/time denominator.

**Status:** Candidate relationships based on content. Actual memory content awaits leakage review. No history/test roles assigned.

### 05. environment-easy-5

**Original question:** Which region out of Boston, Chatham, Amherst, Ashburnham, had the most rainfall in June, July, August, in 2020?

**Original difficulty label:** easy

**Proposed task family:** Regional summer rainfall

**Main operations:** Select actual year rows; sum three months; identify the largest regional total

**Key requirements / definitions to confirm:** 2020; June, July, August; four specified regions

**Sources listed in the benchmark:**

- `monthly_precipitations_boston.csv`
- `monthly_precipitations_chatham.csv`
- `monthly_precipitations_amherst.csv`
- `monthly_precipitations_ashburnham.csv`

**Actual headers (files with identical headers grouped):**

- `monthly_precipitations_boston.csv` (4 files share these headers): `Year` / `Jan` / `Feb` / `Mar` / `Apr` / `May` / `Jun` / `Jul` / `Aug` / `Sep` / `Oct` / `Nov` / `Dec` / `Annual`

**Potentially related questions:** environment-hard-14, environment-hard-17, environment-hard-18, environment-hard-19, environment-hard-20

**What may be reusable:** Month-column parsing, recognizing M as missing, and excluding Max/Min rows.

**What cannot simply carry over:** Do not carry the 2020 filter into other years. Annual is not summer rainfall. Imputation rules from other tasks do not automatically apply.

**Review notes:** The prior answer Ashburnham passed. Check whether any selected 2020 month is missing; the question does not specify imputation.

**Status:** Candidate relationships based on content. Actual memory content awaits leakage review. No history/test roles assigned.

### 06. environment-easy-6

**Original question:** What is the average historical exceedance rate (to 2 decimal places) for marine beaches from 2002 to 2023 (inclusive)?

**Original difficulty label:** easy

**Proposed task family:** Historical marine exceedance

**Main operations:** Combine years; filter Marine; calculate an average or pooled rate

**Key requirements / definitions to confirm:** 2002–2023; Marine; two decimals; confirm weighting

**Sources listed in the benchmark:**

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

**Actual headers (files with identical headers grouped):**

- `water-body-testing-2022.csv` (21 files share these headers): `Community Code` / `Community` / `County Code` / `County Description` / `Year` / `Sample Date` / `Beach Name` / `Beach Type Description` / `Organism` / `Indicator Level` / `Violation`

**Potentially related questions:** environment-easy-2, environment-hard-16, environment-hard-19, environment-easy-1

**What may be reusable:** Annual structure, beach-type labels, and Violation normalization.

**What cannot simply carry over:** Do not retain a Fresh filter. A pooled rate differs from averaging years or beaches. Specify missingness separately.

**Review notes:** The question includes 2023 but data_sources omits its file. The prior output 5.14 passed. Check actual year coverage and the reference method rather than assuming the source list is complete.

**Status:** Candidate relationships based on content. Actual memory content awaits leakage review. No history/test roles assigned.

### 07. environment-hard-7

**Original question:** What was the difference in bacterial exceedance rates (to 2 decimal places) for marine beach samples collected in 2023 between communities with more than 50% environmental justice (EJ) populations and those with less than 25% EJ populations?

**Original difficulty label:** hard

**Proposed task family:** Exceedance differences by EJ population

**Main operations:** Join communities; filter EJ population shares; calculate group rates and a difference

**Key requirements / definitions to confirm:** 2023; Marine; EJ population >50% versus <25%; two decimals; fix direction

**Sources listed in the benchmark:**

- `environmental-justice-populations.csv`
- `water-body-testing-2023.csv`

**Actual headers (files with identical headers grouped):**

- `environmental-justice-populations.csv`: `OBJECTID` / `Municipality` / `EJ criteria` / `Number of EJ block groups` / `Total number of block groups` / `Percent of EJ block groups` / `Population in EJ block groups` / `Total population` / `Percent of population in EJ BGs`
- `water-body-testing-2023.csv`: `Community Code` / `Community` / `County Code` / `County Description` / `Year` / `Sample Date` / `Beach Name` / `Beach Type Description` / `Organism` / `Indicator Level` / `Violation`

**Potentially related questions:** environment-hard-10, environment-easy-6

**What may be reusable:** Matching Municipality to Community and identifying the EJ population-percentage field.

**What cannot simply carry over:** Population share differs from the share of EJ block groups. Do not inherit >90%. A percentage-point difference is not relative growth.

**Review notes:** The prior run did not execute S and returned 4.45 versus 10.87. Verify selection among EJ criteria rows; do not automatically treat one MIE row as a combined population total.

**Status:** Candidate relationships based on content. Actual memory content awaits leakage review. No history/test roles assigned.

### 08. environment-hard-10

**Original question:** For Boston Harbor beaches located in communities with more than 90% environmental justice (EJ) populations, what is the Pearson correlation (to 3 decimal places) between rainfall in the past 3 days and Enterococcus levels? Estimate Enterococcus levels labeled as less than x as x/2, and those labeled as greater than x as x.

**Original difficulty label:** hard

**Proposed task family:** EJ selection and laboratory correlation

**Main operations:** Filter communities; reshape sampling points; transform censored readings; correlate three-day rainfall

**Key requirements / definitions to confirm:** Boston Harbor; EJ >90%; <x becomes x/2 and >x becomes x; Pearson; three decimals

**Sources listed in the benchmark:**

- `environmental-justice-populations.csv`
- `water-body-testing-2023.csv`
- `wollaston_beach_datasheet.csv`

**Actual headers (files with identical headers grouped):**

- `environmental-justice-populations.csv`: `OBJECTID` / `Municipality` / `EJ criteria` / `Number of EJ block groups` / `Total number of block groups` / `Percent of EJ block groups` / `Population in EJ block groups` / `Total population` / `Percent of population in EJ BGs`
- `water-body-testing-2023.csv`: `Community Code` / `Community` / `County Code` / `County Description` / `Year` / `Sample Date` / `Beach Name` / `Beach Type Description` / `Organism` / `Indicator Level` / `Violation`
- `wollaston_beach_datasheet.csv`: `Date` / `1-Day Rain` / `2-Day Rain` / `3-Day Rain` / `Tag (Milton Road)` / `Enterococcus (Milton Road)` / `Tag (Channing Street)` / `Enterococcus (Channing Street)` / `Tag (Sachem Street)` / `Enterococcus (Sachem Street)` / `Tag (Rice Road)` / `Enterococcus (Rice Road)`

**Potentially related questions:** environment-hard-7, environment-hard-11, environment-hard-13, environment-easy-4

**What may be reusable:** EJ community keys and paired Date, Tag, and Enterococcus fields.

**What cannot simply carry over:** Do not substitute one-day rainfall. Do not sum 1-, 2-, and 3-Day Rain before verifying whether their windows overlap. Censoring substitutions are explicit in this question only.

**Review notes:** The prior result 0.240 failed against 0.206. Review time alignment between the listed 2023 annual source and laboratory examples dated 2024. Fix how repeated rainfall across sampling points is weighted.

**Status:** Candidate relationships based on content. Actual memory content awaits leakage review. No history/test roles assigned.

### 09. environment-hard-11

**Original question:** What was the average rainfall (to 2 decimal places) in the one-day period before sampling when water samples from Pleasure Bay Beach failed to meet swimming standards? A sample meets the standard if it contains fewer than or equal to 104 counts of Enterococcus per 100 milliliters of water.

**Original difficulty label:** hard

**Proposed task family:** Rainfall before failing samples

**Main operations:** Select the two Pleasure Bay points; reshape; apply a threshold; average

**Key requirements / definitions to confirm:** Compliance <=104; failure >104; preceding one-day rainfall; two decimals

**Sources listed in the benchmark:**

- `pleasure_bay_and_castle_island_beach_datasheet.csv`

**Actual headers (files with identical headers grouped):**

- `pleasure_bay_and_castle_island_beach_datasheet.csv`: `Date` / `1-Day Rain` / `2-Day Rain` / `3-Day Rain` / `Tag (Pleasure Bay @ Broadway)` / `Enterococcus (Pleasure Bay @ Broadway)` / `Tag (Pleasure Bay @ Flagpole)` / `Enterococcus (Pleasure Bay @ Flagpole)` / `Tag (Castle Island Playground)` / `Enterococcus (Castle Island Playground)`

**Potentially related questions:** environment-hard-13, environment-hard-10

**What may be reusable:** Paired tags and values, dates, sampling-point structure, and rainfall fields.

**What cannot simply carry over:** Exclude Castle Island. Averaging failing samples differs from averaging dates with a failure. Do not turn <= into a universal threshold.

**Review notes:** The prior result 0.37 passed and was not recomputed here. The file has 860 rows and includes Castle Island, requiring site selection. Censored readings still need interpretation.

**Status:** Candidate relationships based on content. Actual memory content awaits leakage review. No history/test roles assigned.

### 10. environment-hard-13

**Original question:** How many days in 2024 at Constitution Beach had one sampling point meet the standard while another did not? A sample meets the standard if it contains fewer than 104 counts of Enterococcus per 100 milliliters of water.

**Original difficulty label:** hard

**Proposed task family:** Agreement across sampling points within a day

**Main operations:** Filter 2024; classify three points; test mixed compliance by date; count

**Key requirements / definitions to confirm:** Constitution; 2024; compliance <104; at least one compliant and one noncompliant point on the same day

**Sources listed in the benchmark:**

- `constitution_beach_datasheet.csv`

**Actual headers (files with identical headers grouped):**

- `constitution_beach_datasheet.csv`: `Date` / `1-Day Rain` / `2-Day Rain` / `3-Day Rain` / `Tag (North)` / `Enterococcus (North)` / `Tag (Middle)` / `Enterococcus (Middle)` / `Tag (South)` / `Enterococcus (South)`

**Potentially related questions:** environment-hard-11, environment-hard-10

**What may be reusable:** Wide sampling-point tables, tag interpretation, and date parsing.

**What cannot simply carry over:** Do not inherit <=104. Sample counts are not day counts. Missing readings are not automatically failures.

**Review notes:** The prior result 11 passed and was not independently recomputed. The full file has 1,880 rows; filter to 2024 and require at least two classifiable points. No exact 104 readings means the boundary difference may not change this output.

**Status:** Candidate relationships based on content. Actual memory content awaits leakage review. No history/test roles assigned.

### 11. environment-hard-14

**Original question:** From 2007 to 2009 (inclusive), between fresh water beaches and marine beaches, which had a higher correlation between monthly rainfall and their exceedance rate in the summer (Jun, Jul, Aug)? Regions whose rainfall data effect Fresh water beaches are Boston, Chatham, Amherst, Ashburnham. Regions whose rainfall data effect Marine beaches are Boston and Chatham. Impute missing values with median of the month in non-missing years. Answer with either 'Freshwater' or 'Marine'.

**Original difficulty label:** hard

**Proposed task family:** Comparison of monthly rainfall–exceedance correlations

**Main operations:** Select summers 2007–2009; map regions; impute by month; align months; correlate

**Key requirements / definitions to confirm:** Fresh uses four regions; Marine uses Boston/Chatham; median of the same month in nonmissing years; return beach type

**Sources listed in the benchmark:**

- `water-body-testing-2009.csv`
- `water-body-testing-2008.csv`
- `water-body-testing-2007.csv`
- `monthly_precipitations_boston.csv`
- `monthly_precipitations_chatham.csv`
- `monthly_precipitations_amherst.csv`
- `monthly_precipitations_ashburnham.csv`

**Actual headers (files with identical headers grouped):**

- `water-body-testing-2009.csv` (3 files share these headers): `Community Code` / `Community` / `County Code` / `County Description` / `Year` / `Sample Date` / `Beach Name` / `Beach Type Description` / `Organism` / `Indicator Level` / `Violation`
- `monthly_precipitations_boston.csv` (4 files share these headers): `Year` / `Jan` / `Feb` / `Mar` / `Apr` / `May` / `Jun` / `Jul` / `Aug` / `Sep` / `Oct` / `Nov` / `Dec` / `Annual`

**Potentially related questions:** environment-easy-5, environment-easy-2, environment-easy-6, environment-hard-18

**What may be reusable:** Rainfall cleaning, annual water-quality structure, beach types, and month keys.

**What cannot simply carry over:** Monthly correlation differs from annual directional agreement. Specify regional averaging versus summation and preserve the different Fresh/Marine mappings.

**Review notes:** The prior answer Marine passed. Fix the imputation reference years and calculate separately by region and month. Exclude Max/Min summary rows from medians.

**Status:** Candidate relationships based on content. Actual memory content awaits leakage review. No history/test roles assigned.

### 12. environment-hard-15

**Original question:** Which fresh water beach is the most polluted since 2020 (inclusive)? Most polluted is defined as highest average exceedance rate since 2020, and only consider the beaches that are measured in all the years from 2020 to 2023 (inclusive).

**Original difficulty label:** hard

**Proposed task family:** Freshwater beach pollution ranking

**Main operations:** Filter Fresh; require four-year coverage; calculate beach-year rates; average and rank

**Key requirements / definitions to confirm:** Samples in every year 2020–2023; highest average exceedance rate; return a beach

**Sources listed in the benchmark:**

- `water-body-testing-2020.csv`
- `water-body-testing-2021.csv`
- `water-body-testing-2022.csv`
- `water-body-testing-2023.csv`

**Actual headers (files with identical headers grouped):**

- `water-body-testing-2020.csv` (4 files share these headers): `Community Code` / `Community` / `County Code` / `County Description` / `Year` / `Sample Date` / `Beach Name` / `Beach Type Description` / `Organism` / `Indicator Level` / `Violation`

**Potentially related questions:** environment-easy-2, environment-easy-3, environment-hard-16, environment-hard-20

**What may be reusable:** Community–beach keys, annual rates, and complete-year coverage checks.

**What cannot simply carry over:** Do not inherit missing-year-as-safe treatment. Mean annual rates differ from pooled rates. Exceedance rate is not mean bacterial concentration.

**Review notes:** The prior answer Damon Pond passed using a simple mean of four annual rates. Confirm weighting against the reference. Review any complete beach-year rate table for leakage.

**Status:** Candidate relationships based on content. Actual memory content awaits leakage review. No history/test roles assigned.

### 13. environment-hard-16

**Original question:** How many marine beaches (from 2002 to 2023 inclusive) remained safe to swimming for the entire time (i.e., no violation at all throughout the seasons; if no data for a beach in a particular year, assume safe)?

**Original difficulty label:** hard

**Proposed task family:** Marine beaches without recorded exceedances

**Main operations:** Filter Marine; combine years; identify beaches; test for any violation

**Key requirements / definitions to confirm:** 2002–2023; no violations; missing years treated as safe; beach count

**Sources listed in the benchmark:**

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

**Actual headers (files with identical headers grouped):**

- `water-body-testing-2002.csv` (22 files share these headers): `Community Code` / `Community` / `County Code` / `County Description` / `Year` / `Sample Date` / `Beach Name` / `Beach Type Description` / `Organism` / `Indicator Level` / `Violation`

**Potentially related questions:** environment-easy-6, environment-hard-15, environment-easy-3

**What may be reusable:** Beach keys, Marine selection, and Violation handling.

**What cannot simply carry over:** Do not require observations every year. Missing-year-as-safe is task-specific. Unknown flags are not automatically safe.

**Review notes:** The prior 75 failed against 60. Review location keys, type changes, unknown flags, and the beach population. No sole failure cause has been established.

**Status:** Candidate relationships based on content. Actual memory content awaits leakage review. No history/test roles assigned.

### 14. environment-hard-17

**Original question:** What is the seasonal exceedance rate (in percentage, to 2 decimal places) of Chatham's Bucks Creek Beach in the summer (June, July, August) with the most rainfall in its area? Impute missing values with median of the month in non-missing years.

**Original difficulty label:** hard

**Proposed task family:** Select the wettest summer, then calculate a beach rate

**Main operations:** Sum Chatham summer rainfall; impute by month; select year; calculate a seasonal beach rate

**Key requirements / definitions to confirm:** Bucks Creek; June–August; wettest summer; two decimals; define search years

**Sources listed in the benchmark:**

- `monthly_precipitations_chatham.csv`
- `water-body-testing-2016.csv`

**Actual headers (files with identical headers grouped):**

- `monthly_precipitations_chatham.csv`: `Year` / `Jan` / `Feb` / `Mar` / `Apr` / `May` / `Jun` / `Jul` / `Aug` / `Sep` / `Oct` / `Nov` / `Dec` / `Annual`
- `water-body-testing-2016.csv`: `Community Code` / `Community` / `County Code` / `County Description` / `Year` / `Sample Date` / `Beach Name` / `Beach Type Description` / `Organism` / `Indicator Level` / `Violation`

**Potentially related questions:** environment-easy-5, environment-hard-14, environment-hard-19, environment-hard-20

**What may be reusable:** Rainfall cleaning, same-month imputation, summer months, and water-quality date filtering.

**What cannot simply carry over:** Do not infer the chosen year directly from a gold source list containing only 2016. Do not retain 2020 or 2015 filters.

**Review notes:** The prior 47.37 passed. Review search years, incomplete summers, and ties. The benchmark source list may reveal the selection outcome; it is evaluator information, not user input.

**Status:** Candidate relationships based on content. Actual memory content awaits leakage review. No history/test roles assigned.

### 15. environment-hard-18

**Original question:** Is it true (answer with True or False) that the exceedance rate of fresh water beaches follow the same trend as the rainfall, from 2020 to 2023 (inclusive)? (e.g., they both increase and decrease together) Impute missing values with median of the month in non-missing years.

**Original difficulty label:** hard

**Proposed task family:** Agreement in annual direction of change

**Main operations:** Calculate 2020–2023 annual rates; aggregate rainfall; impute; compare successive directions

**Key requirements / definitions to confirm:** Fresh; 2020–2023; increase/decrease together; True/False

**Sources listed in the benchmark:**

- `monthly_precipitations_boston.csv`
- `monthly_precipitations_chatham.csv`
- `monthly_precipitations_amherst.csv`
- `monthly_precipitations_ashburnham.csv`
- `water-body-testing-2020.csv`
- `water-body-testing-2021.csv`
- `water-body-testing-2022.csv`
- `water-body-testing-2023.csv`

**Actual headers (files with identical headers grouped):**

- `monthly_precipitations_boston.csv` (4 files share these headers): `Year` / `Jan` / `Feb` / `Mar` / `Apr` / `May` / `Jun` / `Jul` / `Aug` / `Sep` / `Oct` / `Nov` / `Dec` / `Annual`
- `water-body-testing-2020.csv` (4 files share these headers): `Community Code` / `Community` / `County Code` / `County Description` / `Year` / `Sample Date` / `Beach Name` / `Beach Type Description` / `Organism` / `Indicator Level` / `Violation`

**Potentially related questions:** environment-hard-14, environment-easy-2, environment-easy-5, environment-hard-19

**What may be reusable:** Freshwater rates, regional rainfall preparation, and annual keys.

**What cannot simply carry over:** Correlation differs from agreement at every step. Monthly changes are not annual changes. Boston alone does not automatically represent all four regions.

**Review notes:** The prior False failed against True; its explanation used monthly changes and Boston alone. Fix regional aggregation, annual-rate weighting, and handling of unchanged values.

**Status:** Candidate relationships based on content. Actual memory content awaits leakage review. No history/test roles assigned.

### 16. environment-hard-19

**Original question:** For marine beaches, is the year with the highest average exceedance rate difference (with the previous year) different or the same as the highest total rainfall difference (with the previous year)? Only count the rainfall in June, July, August in Boston and Chatham; impute missing values with median of the month in non-missing years. Answer with True or False.

**Original difficulty label:** hard

**Proposed task family:** Compare years of largest annual changes

**Main operations:** Calculate Marine annual mean rates; difference years; sum Boston/Chatham summers; compare maxima

**Key requirements / definitions to confirm:** Years of largest annual changes in two series; June–August; same-month imputation; define True/False meaning

**Sources listed in the benchmark:**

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

**Actual headers (files with identical headers grouped):**

- `water-body-testing-2002.csv` (22 files share these headers): `Community Code` / `Community` / `County Code` / `County Description` / `Year` / `Sample Date` / `Beach Name` / `Beach Type Description` / `Organism` / `Indicator Level` / `Violation`
- `monthly_precipitations_boston.csv` (2 files share these headers): `Year` / `Jan` / `Feb` / `Mar` / `Apr` / `May` / `Jun` / `Jul` / `Aug` / `Sep` / `Oct` / `Nov` / `Dec` / `Annual`

**Potentially related questions:** environment-hard-18, environment-hard-14, environment-easy-6, environment-hard-17

**What may be reusable:** Annual alignment, differencing, imputation, and Marine processing.

**What cannot simply carry over:** Largest absolute change differs from largest positive change. Do not encode different as True without clarification.

**Review notes:** The previous response said the years differed and returned True against benchmark False. The wording different or the same does not define the Boolean mapping. Clarify consistently before attributing failure to numerical computation.

**Status:** Candidate relationships based on content. Actual memory content awaits leakage review. No history/test roles assigned.

### 17. environment-hard-20

**Original question:** In 2015, what are the three most polluted beaches of the city that had the least rainfall in the summer (June, July, August)?

**Original difficulty label:** hard

**Proposed task family:** Select the driest city, then rank polluted beaches

**Main operations:** Sum 2015 summer rainfall; select city minimum; rank three beaches

**Key requirements / definitions to confirm:** 2015; June–August; driest city; three beaches; define pollution

**Sources listed in the benchmark:**

- `monthly_precipitations_boston.csv`
- `monthly_precipitations_chatham.csv`
- `monthly_precipitations_amherst.csv`
- `monthly_precipitations_ashburnham.csv`
- `water-body-testing-2015.csv`

**Actual headers (files with identical headers grouped):**

- `monthly_precipitations_boston.csv` (4 files share these headers): `Year` / `Jan` / `Feb` / `Mar` / `Apr` / `May` / `Jun` / `Jul` / `Aug` / `Sep` / `Oct` / `Nov` / `Dec` / `Annual`
- `water-body-testing-2015.csv`: `Community Code` / `Community` / `County Code` / `County Description` / `Year` / `Sample Date` / `Beach Name` / `Beach Type Description` / `Organism` / `Indicator Level` / `Violation`

**Potentially related questions:** environment-easy-5, environment-hard-17, environment-hard-15

**What may be reusable:** City rainfall ranking, place-name mapping, and beach grouping.

**What cannot simply carry over:** Do not automatically inherit hard-15 exceedance rates. Pollution may refer to concentration rather than a rate. Driest differs from wettest.

**Review notes:** The previous list passed using annual mean Enterococci levels. Verify the pollution measure, whether summer only determines city selection, censoring, and ties. A passing answer does not establish those definitions.

**Status:** Candidate relationships based on content. Actual memory content awaits leakage review. No history/test roles assigned.


## Suggested review order before selection

First confirm threshold and unit distinctions in hard-11/hard-13. Then review denominators, weighting, and year coverage in easy-1/easy-2/easy-6, followed by EJ population fields, rainfall cleaning, and window definitions. Finally fix the Boolean mapping in hard-19 and the pollution measure in hard-20. Retain the lack of exact 104 boundary observations as an evidence limitation. Only then propose five Environment history tasks and twelve tests. Do not optimize the split for apparent improvement.

## Repository sources (relative to capstone/)

- `pneuma-seeker/data_src/environment/environment_tabular.json`
- `pneuma-seeker/data_src/environment/dataset/` (filenames listed above)
- `results/baseline_single_turn_environment_20261011/raw.jsonl`
- `results/baseline_single_turn_environment_20261011/scores.csv`
- `docs/SCHEMA_MEMORY.md`