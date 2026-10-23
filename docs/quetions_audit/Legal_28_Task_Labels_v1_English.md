# Legal: Task Labels for 28 Questions — English Review Version

Date: October 23, 2026. Scope: Legal only. This is an English translation of `Legal_28_Task_Labels_v1.md`. No questions have been assigned to history or test sets. The analysis did not change the data, original questions, or scores, and did not run new model experiments. The original easy/hard labels are descriptive only.

## How to read this document

- **Source facts:** The English questions, `data_sources`, CSV headers and contents, and saved runs come from the local repository.
- **Proposed annotations:** Task families, operation tags, candidate relationships, and suggested checks were developed during this review. They are not official benchmark annotations.
- **Validation limits:** Apart from arithmetic checks using the endpoint counts for hard-6 and hard-7, the answers have not all been independently recomputed. The operation descriptions are a review framework, not certified reference solutions.
- Candidate relationships may be listed in both directions, but applicability and leakage risks depend on which question becomes history. The same difficulty, domain, or operation does not establish applicability.
- Existing baseline correctness is not a selection criterion. Failures are used only to flag historical records that need repair.
- The relationship lists identify priority pairs for review. An unlisted pair may still have a relationship.
- This document contains evaluator-only answers and diagnostic information. Do not import the entire document into either memory store.

## Worked example: hard-6 and hard-7

Both questions reference `2024_CSN_Top_Three_Identity_Theft_Reports_by_Year.csv`. Inspection of the local CSV found the following:

| Original CSV header | Example value | Meaning indicated by the contents |
|---|---|---|
| Theft Type | 2020 | Year |
| Year | Bank Account | Identity-theft category |
| # of Reports | 89,684 | Report count, formatted with a comma |

The file contains 15 rows: five years, 2020–2024, with Bank Account, Credit Card, and Loan or Lease in each year. This finding concerns the local CSV. The running database has not been independently checked for any additional corrections.

**hard-6** requests the 2024/2020 ratio for Credit Card, not its relative growth rate. Interpreting the fields according to their contents gives 449,032 / 393,446 = **1.1413** to four decimal places, matching the benchmark. The previous run switched to a payment-method table, obtained 108,881, and could not find the 2020 denominator. This suggests a source or field-interpretation problem, but the log alone does not establish the sole cause of failure.

**hard-7** compares relative growth across categories. Restricting the calculation to the three categories in the reference file and using (2024 count − 2020 count) / 2020 count gives Bank Account **27.7909%**, Credit Card **14.1280%**, and Loan or Lease **−13.9898%**. Bank Account has the largest increase, matching the benchmark. The question does not explicitly restrict the comparison to these three categories, so the scope still needs confirmation. This is not a complete validation across all possible identity-theft categories. The previous run asked about category scope, zero denominators, and ties, and did not compute a final answer.

| Dimension | Annotation |
|---|---|
| Difficulty | Both are labeled hard. This does not establish relevance. |
| Task family | Annual comparisons of identity-theft categories. |
| Data relationship | The same reference CSV. |
| Applicable knowledge | Reversed field meanings, category names, aligning 2020 with 2024, and parsing comma-formatted counts. |
| Task difference | A ratio for one category versus ranking relative growth across categories. |
| Conditions that cannot simply carry over | The Credit Card-only filter in hard-6 cannot define the scope of hard-7. A ratio r and a growth rate r−1 are different quantities. |
| hard-6 as history for hard-7 | Counts for one category do not answer a three-category ranking. If the history contains complete annual category statistics, check whether it already covers the test target. |
| hard-7 as history for hard-6 | Credit Card endpoint counts or its precise growth rate can make the hard-6 ratio directly derivable. Review this carefully under the proposed strict held-out protocol. |
| Quality of the existing records | Neither previous run should become trusted completed history without repair and review. |

A candidate reusable observation is that the local table's headers and contents are reversed, so year and category should be identified from the values. Do not add another test question's endpoint counts, result, or solution hints to memory. Generate both stores from the same reviewed history through a procedure fixed in advance, without adding condition-specific hints after inspecting the test questions.

## Overview of all 28 questions

Related IDs below omit the common `legal-` prefix. They are candidates for review, not approved history–test pairs.

| Question ID | Proposed task family | Operations | Related questions to review first |
|---|---|---|---|
| legal-easy-3 | Annual reports by type | Align years; clean numeric fields; calculate a ratio | easy-10, easy-11, easy-20 |
| legal-easy-4 | Reports by submission channel | Filter channels; sum across years | easy-5 |
| legal-easy-5 | Losses by payment method | Parse monetary values; convert units; sum | easy-4, easy-25 |
| legal-hard-6 | Annual comparison of identity-theft categories | Correct field meanings; filter a category; calculate a ratio across years | hard-7, easy-3 |
| legal-hard-7 | Annual comparison of identity-theft categories | Correct field meanings; calculate relative growth by category; identify the maximum | hard-6 |
| legal-hard-8 | Consistency of metropolitan-area data | Standardize place names; match across tables; compare counts | hard-29, hard-30, hard-14 |
| legal-easy-9 | Change in annual report totals | Sort years; obtain the previous year's value; calculate annual growth; identify the maximum | easy-3, hard-17, hard-18 |
| legal-easy-10 | Annual shares by report type | Define the denominator; calculate annual shares; apply a threshold | easy-11, easy-20, easy-3 |
| legal-easy-11 | Annual shares by report type | Calculate annual shares; apply a strict threshold; test whether any year qualifies | easy-10, easy-20 |
| legal-easy-12 | Distribution across report categories | Sort categories in descending order; calculate cumulative shares; find the smallest count | easy-13, hard-17, hard-28 |
| legal-easy-13 | Distribution across report categories | Parse counts; find maximum and minimum; calculate a ratio | easy-12, hard-17, hard-18 |
| legal-hard-14 | Metropolitan-area and regional ranking | Combine files matching a wildcard; match regions; remove duplicates; select the top five | hard-15, hard-16, hard-24, hard-30 |
| legal-hard-15 | Totals for metropolitan areas spanning states | Identify areas spanning states; combine tables; remove duplicates; sum | hard-14, hard-16, hard-30 |
| legal-hard-16 | Concentration within states | Group by state; apply a minimum-area count; calculate shares; handle membership in multiple states | hard-14, hard-15, hard-29 |
| legal-hard-17 | Projection using a later distribution | Retrieve a historical total; apply a current category share; round | hard-18, easy-12, easy-13, easy-9 |
| legal-hard-18 | Projection using a later distribution | Combine proportions from multiple sources; filter ages; project a count | hard-17, hard-22 |
| legal-easy-19 | Distribution of reported losses | Identify intervals; avoid double-counting nested intervals; calculate a share | easy-5 |
| legal-easy-20 | Report share in a specified year | Filter the year; define the denominator; round a percentage | easy-10, easy-11, easy-3 |
| legal-easy-21 | State identity-theft reports | Filter a state; aggregate categories or locate a state total | hard-23, hard-24, hard-22 |
| legal-hard-22 | Share of an identity-theft subtype | Filter a type and subtype; choose the denominator; calculate a ratio | hard-18, easy-21 |
| legal-hard-23 | State-level report ranking | Join on state; combine densities with consistent definitions; identify the maximum | hard-24, easy-21 |
| legal-hard-24 | Ranking a state and then its metropolitan areas | Sum by state; select the state with the largest total; filter and rank its metropolitan areas | hard-23, hard-14, hard-16 |
| legal-easy-25 | Fraud losses across military branches | Parse monetary values; use the median-loss field; identify the maximum | easy-5, hard-28 |
| legal-easy-26 | Category ranking within states | Group by state; identify the largest category; return a state list | easy-27, easy-12 |
| legal-easy-27 | Category ranking within states | Check category membership; count distinct states | easy-26 |
| legal-hard-28 | Comparison of population shares | Use separate numerators and denominators for each population; compare shares | easy-12, easy-13, easy-25 |
| legal-hard-29 | Metropolitan-area shares within states | Combine files matching a wildcard; apply a state-level area-count threshold; rank shares | hard-16, hard-8, hard-30 |
| legal-hard-30 | Comparison of report types within metropolitan areas | Combine two sets of state files; match entities; compare counts; test existence | hard-8, hard-14, hard-15, hard-29 |

## Question-by-question annotations

### 01. legal-easy-3

**Original question:** Give the ratio of identity theft reports in 2024 vs 2001? Round to 4 decimal places

**Original difficulty label:** easy. **Proposed task family:** Annual reports by type.

**Main operations:** Align years; clean numeric fields; calculate a ratio.

**Key requirements / definitions to confirm:** 2024 divided by 2001; Identity Theft; four decimal places.

**Sources listed in the benchmark:**

- `2024_CSN_Number_of_Reports_by_Type.csv`

**Headers in the actual files:**

- `2024_CSN_Number_of_Reports_by_Type.csv`: `Year` / `Fraud` / `Identity Theft` / `Other`.

**Potentially related questions:** legal-easy-10, legal-easy-11, legal-easy-20.

**What may be reusable:** Annual fields, report-type names, and parsing numbers containing commas.

**What cannot simply carry over:** A ratio between two years is different from a share within a year. Review any stored results covering other years.

**Review notes:** Check the attribution of the data source. A correct answer is not the same as reviewed history.

**Relationship / evidence status:** A candidate relationship based on task content. The actual stored memory content has not yet passed a leakage review. No history/test role has been assigned.

### 02. legal-easy-4

**Original question:** How many frauds were reported by FTC over the web between 2022 and 2024 in total?

**Original difficulty label:** easy. **Proposed task family:** Reports by submission channel.

**Main operations:** Filter channels; sum across years.

**Key requirements / definitions to confirm:** 2022–2024 inclusive; FTC web channel; report counts.

**Sources listed in the benchmark:**

- `2024_CSN_FTC_Data_Contributors.csv`

**Headers in the actual files:**

- `2024_CSN_FTC_Data_Contributors.csv`: `Year` / `Data Contributor` / `# of Reports` / `%`.

**Potentially related questions:** legal-easy-5.

**What may be reusable:** At most, similar numeric cleaning and filtering steps. No strong direct relationship has been identified..

**What cannot simply carry over:** Exclude mobile and telephone submissions from the web channel. Fraud and Fraud & Other have different scopes.

**Review notes:** The table uses FTC - Web Reports (Fraud & Other). Summing its three years matches the benchmark answer, but the question says frauds. Agree on the interpretation before testing.

**Relationship / evidence status:** A candidate relationship based on task content. The actual stored memory content has not yet passed a leakage review. No history/test role has been assigned.

### 03. legal-easy-5

**Original question:** What is the total number of money befrauded when summed over all payment methods. Give an integer number in millions of dollars.

**Original difficulty label:** easy. **Proposed task family:** Losses by payment method.

**Main operations:** Parse monetary values; convert units; sum.

**Key requirements / definitions to confirm:** All payment methods; Total $ Loss; integer millions of dollars.

**Sources listed in the benchmark:**

- `2024_CSN_Fraud_Reports_by_Payment_Method.csv`

**Headers in the actual files:**

- `2024_CSN_Fraud_Reports_by_Payment_Method.csv`: `Payment Method` / `# of Reports` / `Total $ Loss`.

**Potentially related questions:** legal-easy-4, legal-easy-25.

**What may be reusable:** Monetary text parsing or basic aggregation, with only a weak methodological relationship.

**What cannot simply carry over:** Money amounts are not report counts. Total loss is not median loss. Credit Cards as a payment method is not Credit Card as an identity-theft category.

**Review notes:** Confusing this source with the source for hard-6 could introduce errors. Similar terms do not establish interchangeable category definitions.

**Relationship / evidence status:** A candidate relationship based on task content. The actual stored memory content has not yet passed a leakage review. No history/test role has been assigned.

### 04. legal-hard-6

**Original question:** What is the ratio of reported credit card frauds between 2024 and 2020? (2024 reports ) / (2020 reports) and round to 4 decimal places

**Original difficulty label:** hard. **Proposed task family:** Annual comparison of identity-theft categories.

**Main operations:** Correct field meanings; filter a category; calculate a ratio across years.

**Key requirements / definitions to confirm:** Credit Card; 2024 count divided by 2020 count; four decimal places.

**Sources listed in the benchmark:**

- `2024_CSN_Top_Three_Identity_Theft_Reports_by_Year.csv`

**Headers in the actual files:**

- `2024_CSN_Top_Three_Identity_Theft_Reports_by_Year.csv`: `Theft Type` / `Year` / `# of Reports`.

**Potentially related questions:** legal-hard-7, legal-easy-3.

**What may be reusable:** For hard-7: correcting the reversed headers, recognizing the three categories, and parsing years and counts. For easy-3: only the ratio operation is similar..

**What cannot simply carry over:** A ratio is different from relative growth. This task concerns only one category. Do not substitute the payment-method table.

**Review notes:** The shared CSV's headers and contents are reversed. The previous run produced no valid final ratio. Repair and review the analysis before using it as history.

**Relationship / evidence status:** A candidate relationship based on task content. The actual stored memory content has not yet passed a leakage review. No history/test role has been assigned.

### 05. legal-hard-7

**Original question:** Which identity theft category was growing the fastest between 2020 and 2024 in relative terms?

**Original difficulty label:** hard. **Proposed task family:** Annual comparison of identity-theft categories.

**Main operations:** Correct field meanings; calculate relative growth by category; identify the maximum.

**Key requirements / definitions to confirm:** 2020–2024; relative growth; define the candidate categories; return a category.

**Sources listed in the benchmark:**

- `2024_CSN_Top_Three_Identity_Theft_Reports_by_Year.csv`

**Headers in the actual files:**

- `2024_CSN_Top_Three_Identity_Theft_Reports_by_Year.csv`: `Theft Type` / `Year` / `# of Reports`.

**Potentially related questions:** legal-hard-6.

**What may be reusable:** Correcting the reversed headers, aligning the two years within each category, and cleaning numeric values.

**What cannot simply carry over:** Do not retain a Credit Card-only filter. Storing growth rates for every category could make the answer to hard-6 directly derivable.

**Review notes:** The shared file contains only three categories. Clarify the category scope, zero-baseline rule, and tie rule. The previous run stopped to ask for clarification.

**Relationship / evidence status:** A candidate relationship based on task content. The actual stored memory content has not yet passed a leakage review. No history/test role has been assigned.

### 06. legal-hard-8

**Original question:** Are the report counts of for 'frauds and other data' in 2024 consistent for the Metropolitan area of Miami-Fort Lauderdale-West Palm Beach? Answer True or False. No explanation needed.

**Original difficulty label:** hard. **Proposed task family:** Consistency of metropolitan-area data.

**Main operations:** Standardize place names; match across tables; compare counts.

**Key requirements / definitions to confirm:** 2024; Miami-Fort Lauderdale-West Palm Beach; Fraud and Other; True/False.

**Sources listed in the benchmark:**

- `state_msa_fraud_and_other_data_Florida.csv`
- `2024_CSN_Metropolitan_Areas_Fraud_and_Other_Reports.csv`

**Headers in the actual files:**

- `2024_CSN_Metropolitan_Areas_Fraud_and_Other_Reports.csv`: `Rank` / `Metropolitan Area` / `Reports per 100K Population` / `# of Reports`.
- `state_msa_fraud_and_other_data_Florida.csv`: `Metropolitan Area` / `# of Reports`.

**Potentially related questions:** legal-hard-29, legal-hard-30, legal-hard-14.

**What may be reusable:** Metropolitan-area name standardization and locating state files. Verify each report type separately..

**What cannot simply carry over:** Checking count consistency is different from ranking. Fraud and Other is not necessarily equivalent to Fraud.

**Review notes:** The previous run did not execute a script. Source-table names do not establish that the statistical definitions match.

**Relationship / evidence status:** A candidate relationship based on task content. The actual stored memory content has not yet passed a leakage review. No history/test role has been assigned.

### 07. legal-easy-9

**Original question:** Between 2002 and 2024 inclusive, which year saw the greatest relative increase in total reports (Fraud, Identity Theft and Other) compared to the previous year?

**Original difficulty label:** easy. **Proposed task family:** Change in annual report totals.

**Main operations:** Sort years; obtain the previous year's value; calculate annual growth; identify the maximum.

**Key requirements / definitions to confirm:** Evaluate 2002–2024; include 2001 as the first baseline; (current year minus previous year) divided by previous year.

**Sources listed in the benchmark:**

- `2024_CSN_Report_Count.csv`

**Headers in the actual files:**

- `2024_CSN_Report_Count.csv`: `Year` / `# of Reports`.

**Potentially related questions:** legal-easy-3, legal-hard-17, legal-hard-18.

**What may be reusable:** Parsing annual counts and using the year key. Shares the annual-total table with hard-17 and hard-18..

**What cannot simply carry over:** Do not arbitrarily sum potentially overlapping report types to obtain annual totals. Annual growth is different from a ratio between two selected years.

**Review notes:** Stored growth results for all years could already answer this question. Review the actual stored output.

**Relationship / evidence status:** A candidate relationship based on task content. The actual stored memory content has not yet passed a leakage review. No history/test role has been assigned.

### 08. legal-easy-10

**Original question:** In which years were Fraud reports at least 50% of the total reports?

**Original difficulty label:** easy. **Proposed task family:** Annual shares by report type.

**Main operations:** Define the denominator; calculate annual shares; apply a threshold.

**Key requirements / definitions to confirm:** Fraud divided by total; at least 50%, meaning >=0.5; return a list of years.

**Sources listed in the benchmark:**

- `2024_CSN_Number_of_Reports_by_Type.csv`

**Headers in the actual files:**

- `2024_CSN_Number_of_Reports_by_Type.csv`: `Year` / `Fraud` / `Identity Theft` / `Other`.

**Potentially related questions:** legal-easy-11, legal-easy-20, legal-easy-3.

**What may be reusable:** Annual report-type data, numeric parsing, and the structure of share calculations.

**What cannot simply carry over:** Fraud differs from Other; >= differs from >. Use a consistent, justified source for the total-report denominator.

**Review notes:** The benchmark lists only the report-type table, while the previous script also used the total-report table. Verify the denominator and overlap between categories.

**Relationship / evidence status:** A candidate relationship based on task content. The actual stored memory content has not yet passed a leakage review. No history/test role has been assigned.

### 09. legal-easy-11

**Original question:** Was there ever a year between 2001-2024 inclusive where 'Other' reports were more than half of the total reports? Answer Yes or No. No explanation needed.

**Original difficulty label:** easy. **Proposed task family:** Annual shares by report type.

**Main operations:** Calculate annual shares; apply a strict threshold; test whether any year qualifies.

**Key requirements / definitions to confirm:** 2001–2024; Other divided by total >0.5; Yes/No.

**Sources listed in the benchmark:**

- `2024_CSN_Number_of_Reports_by_Type.csv`

**Headers in the actual files:**

- `2024_CSN_Number_of_Reports_by_Type.csv`: `Year` / `Fraud` / `Identity Theft` / `Other`.

**Potentially related questions:** legal-easy-10, legal-easy-20.

**What may be reusable:** Report-type counts, years, shares, and existence checks.

**What cannot simply carry over:** Change the category and distinguish strictly more than from at least. Do not assume that adding the three types gives the number of unique reports.

**Review notes:** The previous answer passed scoring but attributed the source to the FBI. Review the explanation and denominator.

**Relationship / evidence status:** A candidate relationship based on task content. The actual stored memory content has not yet passed a leakage review. No history/test role has been assigned.

### 10. legal-easy-12

**Original question:** What is the minimum number of report categories that collectively account for at least 50% of reports in 2024?

**Original difficulty label:** easy. **Proposed task family:** Distribution across report categories.

**Main operations:** Sort categories in descending order; calculate cumulative shares; find the smallest count.

**Key requirements / definitions to confirm:** 2024; cumulative coverage of at least 50%; minimum number of categories.

**Sources listed in the benchmark:**

- `2024_CSN_Report_Categories.csv`

**Headers in the actual files:**

- `2024_CSN_Report_Categories.csv`: `Rank` / `Category` / `# of Reports` / `Percentage`.

**Potentially related questions:** legal-easy-13, legal-hard-17, legal-hard-28.

**What may be reusable:** Category and count fields, and parsing percentages.

**What cannot simply carry over:** Cumulative coverage differs from a maximum/minimum ratio. Do not replace the denominator with an arbitrary sum of category counts.

**Review notes:** Confirm the percentage definitions and category-overlap rules. A complete ranked output could directly reveal another task's result.

**Relationship / evidence status:** A candidate relationship based on task content. The actual stored memory content has not yet passed a leakage review. No history/test role has been assigned.

### 11. legal-easy-13

**Original question:** In 2024, what was the ratio of reports between the most frequent and the least frequent category (rounded to two decimal places)?

**Original difficulty label:** easy. **Proposed task family:** Distribution across report categories.

**Main operations:** Parse counts; find maximum and minimum; calculate a ratio.

**Key requirements / definitions to confirm:** 2024; most frequent category divided by least frequent category; two decimal places.

**Sources listed in the benchmark:**

- `2024_CSN_Report_Categories.csv`

**Headers in the actual files:**

- `2024_CSN_Report_Categories.csv`: `Rank` / `Category` / `# of Reports` / `Percentage`.

**Potentially related questions:** legal-easy-12, legal-hard-17, legal-hard-18.

**What may be reusable:** Category fields and numeric cleaning.

**What cannot simply carry over:** This ratio does not measure cumulative coverage. Review any complete category-count table for leakage.

**Review notes:** Check boundary cases such as a zero minimum. Do not generalize the maximum/minimum result to other ranking tasks.

**Relationship / evidence status:** A candidate relationship based on task content. The actual stored memory content has not yet passed a leakage review. No history/test role has been assigned.

### 12. legal-hard-14

**Original question:** What are the top 5 distinct Metropolitan areas in New England that have the most Identity Theft reports in 2024?

**Original difficulty label:** hard. **Proposed task family:** Metropolitan-area and regional ranking.

**Main operations:** Combine files matching a wildcard; match regions; remove duplicates; select the top five.

**Key requirements / definitions to confirm:** 2024; New England; Identity Theft; distinct metropolitan areas.

**Sources listed in the benchmark:**

- `state_msa_identity_theft_data_*.csv`
- `new_england_states.csv`

**Headers in the actual files:**

- `new_england_states.csv`: `Name`.
- `state_msa_identity_theft_data_Alabama.csv` (and 51 other files with these headers): `Metropolitan Area` / `# of Reports`.

**Potentially related questions:** legal-hard-15, legal-hard-16, legal-hard-24, legal-hard-30.

**What may be reusable:** Standardizing metropolitan-area identities, state membership, and combining tables.

**What cannot simply carry over:** Removing duplicates across states differs from counting an area separately in each state in hard-16. This task is limited to New England.

**Review notes:** There is an existing naming/scoring concern. Verify whether to include metropolitan areas that extend outside the region.

**Relationship / evidence status:** A candidate relationship based on task content. The actual stored memory content has not yet passed a leakage review. No history/test role has been assigned.

### 13. legal-hard-15

**Original question:** How many total Identity Theft reports were there in 2024 from cross-state Metropolitan Statistical Areas?

**Original difficulty label:** hard. **Proposed task family:** Totals for metropolitan areas spanning states.

**Main operations:** Identify areas spanning states; combine tables; remove duplicates; sum.

**Key requirements / definitions to confirm:** 2024; cross-state metropolitan areas; total Identity Theft reports.

**Sources listed in the benchmark:**

- `state_msa_identity_theft_data_*.csv`

**Headers in the actual files:**

- `state_msa_identity_theft_data_Alabama.csv` (and 51 other files with these headers): `Metropolitan Area` / `# of Reports`.

**Potentially related questions:** legal-hard-14, legal-hard-16, legal-hard-30.

**What may be reusable:** Identifying areas that span states and duplicate appearances across state files.

**What cannot simply carry over:** Do not automatically count an area's full total once per state in a national sum. Hard-16 explicitly counts membership separately by state.

**Review notes:** Confirm the deduplication key and the population covered by each row before establishing a reference calculation.

**Relationship / evidence status:** A candidate relationship based on task content. The actual stored memory content has not yet passed a leakage review. No history/test role has been assigned.

### 14. legal-hard-16

**Original question:** Among states with at least two metropolitan areas, considering each multi-state metropolitan area separately in each state it belongs to, which state has the highest concentration of identity theft reports in a single metropolitan area?

**Original difficulty label:** hard. **Proposed task family:** Concentration within states.

**Main operations:** Group by state; apply a minimum-area count; calculate shares; handle membership in multiple states.

**Key requirements / definitions to confirm:** At least two metropolitan areas per state; count each multi-state area separately in every state it belongs to; identify the highest concentration.

**Sources listed in the benchmark:**

- `state_msa_identity_theft_data_*.csv`

**Headers in the actual files:**

- `state_msa_identity_theft_data_Alabama.csv` (and 51 other files with these headers): `Metropolitan Area` / `# of Reports`.

**Potentially related questions:** legal-hard-14, legal-hard-15, legal-hard-29.

**What may be reusable:** State–area relationships, name handling, and grouping within states.

**What cannot simply carry over:** Global deduplication can remove membership that the question explicitly requires. Do not substitute a population denominator.

**Review notes:** Define the concentration denominator and whether Micropolitan areas are included. The previous run had a script but did not execute it.

**Relationship / evidence status:** A candidate relationship based on task content. The actual stored memory content has not yet passed a leakage review. No history/test role has been assigned.

### 15. legal-hard-17

**Original question:** If the 2007 report category distribution were exactly like the 2024 ones, how many reports in 2007 would be Auto Related (rounded to the nearest integer)?

**Original difficulty label:** hard. **Proposed task family:** Projection using a later distribution.

**Main operations:** Retrieve a historical total; apply a current category share; round.

**Key requirements / definitions to confirm:** 2007 total multiplied by the 2024 Auto Related share; nearest integer.

**Sources listed in the benchmark:**

- `2024_CSN_Report_Count.csv`
- `2024_CSN_Report_Categories.csv`

**Headers in the actual files:**

- `2024_CSN_Report_Categories.csv`: `Rank` / `Category` / `# of Reports` / `Percentage`.
- `2024_CSN_Report_Count.csv`: `Year` / `# of Reports`.

**Potentially related questions:** legal-hard-18, legal-easy-12, legal-easy-13, legal-easy-9.

**What may be reusable:** Annual totals, category percentages, and proportional projection.

**What cannot simply carry over:** Do not carry the Auto Related filter into an identity-theft age-group task. Rounding to an integer differs from rounding to the nearest thousand.

**Review notes:** Check the precision and source of the category percentage. A shared intermediate total is not automatically leakage.

**Relationship / evidence status:** A candidate relationship based on task content. The actual stored memory content has not yet passed a leakage review. No history/test role has been assigned.

### 16. legal-hard-18

**Original question:** If the 2007 reports were distributed exactly like the 2024 ones, how many identity theft reports in 2007 would concern people ages 40 or older (rounded to the nearest thousand)?

**Original difficulty label:** hard. **Proposed task family:** Projection using a later distribution.

**Main operations:** Combine proportions from multiple sources; filter ages; project a count.

**Key requirements / definitions to confirm:** 2007 total; 2024 identity-theft and age distributions; age >=40; nearest thousand.

**Sources listed in the benchmark:**

- `2024_CSN_Report_Count.csv`
- `2024_CSN_Report_Categories.csv`
- `2024_CSN_Identity_Theft_Reports_by_Age.csv`

**Headers in the actual files:**

- `2024_CSN_Identity_Theft_Reports_by_Age.csv`: `Age Range` / `# of Reports`.
- `2024_CSN_Report_Categories.csv`: `Rank` / `Category` / `# of Reports` / `Percentage`.
- `2024_CSN_Report_Count.csv`: `Year` / `# of Reports`.

**Potentially related questions:** legal-hard-17, legal-hard-22.

**What may be reusable:** Tracking denominator levels from an overall population to a subgroup. Verify the particular fields and categories..

**What cannot simply carry over:** An overall share differs from a share within a subgroup. Age restrictions and units of analysis differ.

**Review notes:** Independently check how the reference handles unknown ages, proportion denominators, and the order of rounding.

**Relationship / evidence status:** A candidate relationship based on task content. The actual stored memory content has not yet passed a leakage review. No history/test role has been assigned.

### 17. legal-easy-19

**Original question:** What is the proportion (round to 3 decimal places) of fraud reporters who lost between $1-$500 in 2024?

**Original difficulty label:** easy. **Proposed task family:** Distribution of reported losses.

**Main operations:** Identify intervals; avoid double-counting nested intervals; calculate a share.

**Key requirements / definitions to confirm:** 2024; losses of $1–$500; three decimal places; verify the denominator.

**Sources listed in the benchmark:**

- `2024_CSN_Fraud_Reports_by_Amount_Lost.csv`

**Headers in the actual files:**

- `2024_CSN_Fraud_Reports_by_Amount_Lost.csv`: `Amount Lost` / `# of Reports`.

**Potentially related questions:** legal-easy-5.

**What may be reusable:** Only a weak relationship through monetary concepts and numeric cleaning. The tables and goals differ..

**What cannot simply carry over:** The $1–$1,000 aggregate interval and its ten smaller intervals both appear in the file. Do not add them all into the denominator.

**Review notes:** Overlapping intervals have been confirmed in the file. Determine whether people with no loss or unreported loss belong in the denominator.

**Relationship / evidence status:** A candidate relationship based on task content. The actual stored memory content has not yet passed a leakage review. No history/test role has been assigned.

### 18. legal-easy-20

**Original question:** What is the percentage of fraud reporters in 2024? Express the number as an integer.

**Original difficulty label:** easy. **Proposed task family:** Report share in a specified year.

**Main operations:** Filter the year; define the denominator; round a percentage.

**Key requirements / definitions to confirm:** 2024; Fraud share; integer percentage; distinguish reporters from reports.

**Sources listed in the benchmark:**

- `2024_CSN_Number_of_Reports_by_Type.csv`

**Headers in the actual files:**

- `2024_CSN_Number_of_Reports_by_Type.csv`: `Year` / `Fraud` / `Identity Theft` / `Other`.

**Potentially related questions:** legal-easy-10, legal-easy-11, legal-easy-3.

**What may be reusable:** Annual report-type fields and share calculations.

**What cannot simply carry over:** Only 2024 is requested. Do not retain a 50% threshold or treat people and reports as the same unit.

**Review notes:** The previous run did not execute a script. The denominator is implicit in the question and needs a fixed interpretation.

**Relationship / evidence status:** A candidate relationship based on task content. The actual stored memory content has not yet passed a leakage review. No history/test role has been assigned.

### 19. legal-easy-21

**Original question:** What is the total number of identity theft reporters in Alabama in 2024?

**Original difficulty label:** easy. **Proposed task family:** State identity-theft reports.

**Main operations:** Filter a state; aggregate categories or locate a state total.

**Key requirements / definitions to confirm:** Alabama; 2024; total identity theft.

**Sources listed in the benchmark:**

- `2024_CSN_State_Identity_Theft_Reports.csv`

**Headers in the actual files:**

- `2024_CSN_State_Identity_Theft_Reports.csv`: `State` / `Theft Type` / `# of Reports` / `Percentage`.

**Potentially related questions:** legal-hard-23, legal-hard-24, legal-hard-22.

**What may be reusable:** State names and the identity-theft report concept may be relevant. Aggregate totals and category details are not directly interchangeable..

**What cannot simply carry over:** Categories may overlap. Do not assume their counts can be summed without duplication.

**Review notes:** The benchmark and previous response differ. Independently check total reports, unique reporters, and category counts.

**Relationship / evidence status:** A candidate relationship based on task content. The actual stored memory content has not yet passed a leakage review. No history/test role has been assigned.

### 20. legal-hard-22

**Original question:** What is the proportion (round to 4 decimal places) of all reports who reported identity theft with Back Account (Theft Type) and New Accounts (Theft Subtype)?

**Original difficulty label:** hard. **Proposed task family:** Share of an identity-theft subtype.

**Main operations:** Filter a type and subtype; choose the denominator; calculate a ratio.

**Key requirements / definitions to confirm:** Bank Account, then New Accounts; the question says all reports; four decimal places.

**Sources listed in the benchmark:**

- `2024_CSN_Report_Types.csv`
- `2024_CSN_Identity_Theft_Reports_by_Type.csv`

**Headers in the actual files:**

- `2024_CSN_Identity_Theft_Reports_by_Type.csv`: `Theft Type` / `Theft Subtype` / `# of Reports` / `% Difference From Previous Year`.
- `2024_CSN_Report_Types.csv`: `Report Type` / `# of Reports` / `% of Total Reports`.

**Potentially related questions:** legal-hard-18, legal-easy-21.

**What may be reusable:** Distinguishing overall and subgroup denominators, and recognizing type names.

**What cannot simply carry over:** The denominator is unresolved. Do not automatically treat the identity-theft subgroup as all reports.

**Review notes:** The original question says Back Account. New Accounts has 62,982 reports; dividing by 1,135,291 identity-theft reports gives about 0.0555, while dividing by the sum of three report types gives about 0.0097. Check the reference solution rather than silently changing the question.

**Relationship / evidence status:** A candidate relationship based on task content. The actual stored memory content has not yet passed a leakage review. No history/test role has been assigned.

### 21. legal-hard-23

**Original question:** What state (including DC and PR) has the highest report density (reports per 100K population) considering all type of reports (identity theft, fraud and others)?

**Original difficulty label:** hard. **Proposed task family:** State-level report ranking.

**Main operations:** Join on state; combine densities with consistent definitions; identify the maximum.

**Key requirements / definitions to confirm:** Include DC and PR; all report types; reports per 100,000 population.

**Sources listed in the benchmark:**

- `2024_CSN_State_Rankings_Identity_Theft_Reports.csv`
- `2024_CSN_State_Rankings_Fraud_and_Other_Reports.csv`

**Headers in the actual files:**

- `2024_CSN_State_Rankings_Fraud_and_Other_Reports.csv` (and 1 other files with these headers): `Rank` / `State` / `Reports per 100K Population` / `# of Reports`.

**Potentially related questions:** legal-hard-24, legal-easy-21.

**What may be reusable:** Matching state names and using the two state-ranking tables.

**What cannot simply carry over:** Density differs from an absolute count. Add densities only after checking that their population denominators are consistent.

**Review notes:** Do not add Rank values as a substitute for density. Check consistent state coverage.

**Relationship / evidence status:** A candidate relationship based on task content. The actual stored memory content has not yet passed a leakage review. No history/test role has been assigned.

### 22. legal-hard-24

**Original question:** For the state (including DC and PR) with the highest # of reporter of all type of reports (identity theft, fraud and others), which one of its metropolitan area has the highest # of reports for identity theft?

**Original difficulty label:** hard. **Proposed task family:** Ranking a state and then its metropolitan areas.

**Main operations:** Sum by state; select the state with the largest total; filter and rank its metropolitan areas.

**Key requirements / definitions to confirm:** First rank states by absolute report counts, then areas by identity-theft counts; include DC and PR.

**Sources listed in the benchmark:**

- `2024_CSN_State_Rankings_Identity_Theft_Reports.csv`
- `2024_CSN_State_Rankings_Fraud_and_Other_Reports.csv`
- `state_msa_identity_theft_data_*.csv`

**Headers in the actual files:**

- `2024_CSN_State_Rankings_Fraud_and_Other_Reports.csv` (and 1 other files with these headers): `Rank` / `State` / `Reports per 100K Population` / `# of Reports`.
- `state_msa_identity_theft_data_Alabama.csv` (and 51 other files with these headers): `Metropolitan Area` / `# of Reports`.

**Potentially related questions:** legal-hard-23, legal-hard-14, legal-hard-16.

**What may be reusable:** Joining the two state tables and handling metropolitan-area identities.

**What cannot simply carry over:** Do not retain hard-23's population-density ranking or a New England filter.

**Review notes:** There is an existing place-name formatting/scoring concern. Review the analytical steps separately from the output format.

**Relationship / evidence status:** A candidate relationship based on task content. The actual stored memory content has not yet passed a leakage review. No history/test role has been assigned.

### 23. legal-easy-25

**Original question:** Which branch of the U.S. Military had the largest "Median Fraud Loss" reported by its service members in 2024?

**Original difficulty label:** easy. **Proposed task family:** Fraud losses across military branches.

**Main operations:** Parse monetary values; use the median-loss field; identify the maximum.

**Key requirements / definitions to confirm:** 2024; military branch; Median Fraud Loss.

**Sources listed in the benchmark:**

- `2024_CSN_Fraud, Identity Theft, and Other Reports by Military Branch.csv`

**Headers in the actual files:**

- `2024_CSN_Fraud, Identity Theft, and Other Reports by Military Branch.csv`: `Military Branch` / `# of Reports` / `# of Fraud Reports` / `% Reporting Fraud Loss` / `Total Fraud Loss` / `Median Fraud Loss`.

**Potentially related questions:** legal-easy-5, legal-hard-28.

**What may be reusable:** A weak monetary-parsing relationship with easy-5. Only a similar population theme with hard-28..

**What cannot simply carry over:** Median differs from Total. Comparing branches differs from comparing military consumers with the general population.

**Review notes:** This uses a separate table. No strong direct reuse relationship has been identified; that does not prove complete irrelevance.

**Relationship / evidence status:** A candidate relationship based on task content. The actual stored memory content has not yet passed a leakage review. No history/test role has been assigned.

### 24. legal-easy-26

**Original question:** Which states had "Identity Theft" as their top report category?

**Original difficulty label:** easy. **Proposed task family:** Category ranking within states.

**Main operations:** Group by state; identify the largest category; return a state list.

**Key requirements / definitions to confirm:** Identity Theft ranked first; state-level list.

**Sources listed in the benchmark:**

- `2024_CSN_State_Top_Ten_Report_Categories.csv`

**Headers in the actual files:**

- `2024_CSN_State_Top_Ten_Report_Categories.csv`: `State` / `Category` / `# of Reports` / `Percentage`.

**Potentially related questions:** legal-easy-27, legal-easy-12.

**What may be reusable:** The same state-category table, count fields, and state-level unit.

**What cannot simply carry over:** Top one differs from top ten. The table has no explicit Rank field; verify whether to use counts or the original ordering.

**Review notes:** Fix tie handling and state coverage. Storing complete rankings for every state could cover easy-27.

**Relationship / evidence status:** A candidate relationship based on task content. The actual stored memory content has not yet passed a leakage review. No history/test role has been assigned.

### 25. legal-easy-27

**Original question:** How many states had "Prizes, Sweepstakes and Lotteries" in their top-10 report categories in 2024?

**Original difficulty label:** easy. **Proposed task family:** Category ranking within states.

**Main operations:** Check category membership; count distinct states.

**Key requirements / definitions to confirm:** 2024; Prizes, Sweepstakes and Lotteries in the top ten.

**Sources listed in the benchmark:**

- `2024_CSN_State_Top_Ten_Report_Categories.csv`

**Headers in the actual files:**

- `2024_CSN_State_Top_Ten_Report_Categories.csv`: `State` / `Category` / `# of Reports` / `Percentage`.

**Potentially related questions:** legal-easy-26.

**What may be reusable:** The same table and the per-state category structure.

**What cannot simply carry over:** Do not restrict the search to first place. Deduplicate states and verify the scope of the table's top-ten coverage.

**Review notes:** Count states, not matching rows. Specify how duplicates are handled.

**Relationship / evidence status:** A candidate relationship based on task content. The actual stored memory content has not yet passed a leakage review. No history/test role has been assigned.

### 26. legal-hard-28

**Original question:** In 2024, as a percentage of all reports for the same demographic, did military consumers report a higher percentage of Imposter Scams than the general population? Answer Yes or No. No explanation needed.

**Original difficulty label:** hard. **Proposed task family:** Comparison of population shares.

**Main operations:** Use separate numerators and denominators for each population; compare shares.

**Key requirements / definitions to confirm:** 2024; Imposter Scams; all reports within each population as that population's denominator.

**Sources listed in the benchmark:**

- `2024_CSN_Top_10_Fraud_Categories_by_Military_Consumers.csv`
- `2024_CSN_Report_Categories.csv`

**Headers in the actual files:**

- `2024_CSN_Report_Categories.csv`: `Rank` / `Category` / `# of Reports` / `Percentage`.
- `2024_CSN_Top_10_Fraud_Categories_by_Military_Consumers.csv`: `Rank` / `Category` / `Num of Reports` / `% Reporting $ Loss` / `Total $ Loss` / `Median $ Loss`.

**Potentially related questions:** legal-easy-12, legal-easy-13, legal-easy-25.

**What may be reusable:** Recognizing fraud categories and overall proportions. The military-branch task shares only a population theme..

**What cannot simply carry over:** % Reporting $ Loss is not the share of all reports that concern Imposter Scams. Do not substitute median military-branch losses.

**Review notes:** The listed military top-ten fraud table does not directly provide the all-reports denominator for that population. The previous run had no T/S. Verify any additional sources needed.

**Relationship / evidence status:** A candidate relationship based on task content. The actual stored memory content has not yet passed a leakage review. No history/test role has been assigned.

### 27. legal-hard-29

**Original question:** Among states with 5 or more metro areas, which metropolitan area had the largest percentage of fraud reports in its own state?

**Original difficulty label:** hard. **Proposed task family:** Metropolitan-area shares within states.

**Main operations:** Combine files matching a wildcard; apply a state-level area-count threshold; rank shares.

**Key requirements / definitions to confirm:** At least five metropolitan areas per state; a within-state denominator; Fraud share.

**Sources listed in the benchmark:**

- `state_msa_fraud_and_other_data_*.csv`

**Headers in the actual files:**

- `state_msa_fraud_and_other_data_Alabama.csv` (and 51 other files with these headers): `Metropolitan Area` / `# of Reports`.

**Potentially related questions:** legal-hard-16, legal-hard-8, legal-hard-30.

**What may be reusable:** State membership of metropolitan areas, grouping within states, and share calculations.

**What cannot simply carry over:** At least five differs from at least two. Fraud differs from Fraud and Other. Do not copy the denominator without checking it.

**Review notes:** The files combine Fraud and Other, while the question says fraud. Fix the report definition and metropolitan-area scope.

**Relationship / evidence status:** A candidate relationship based on task content. The actual stored memory content has not yet passed a leakage review. No history/test role has been assigned.

### 28. legal-hard-30

**Original question:** Does there exist a metropolitan area in which the number of reports of identity theft exceeded the number of reports of fraud in 2024? Answer with Yes or No. No explanation needed.

**Original difficulty label:** hard. **Proposed task family:** Comparison of report types within metropolitan areas.

**Main operations:** Combine two sets of state files; match entities; compare counts; test existence.

**Key requirements / definitions to confirm:** 2024; Identity Theft > Fraud within the same metropolitan area; Yes/No.

**Sources listed in the benchmark:**

- `state_msa_fraud_and_other_data_*.csv`
- `state_msa_identity_theft_data_*.csv`

**Headers in the actual files:**

- `state_msa_fraud_and_other_data_Alabama.csv` (and 103 other files with these headers): `Metropolitan Area` / `# of Reports`.

**Potentially related questions:** legal-hard-8, legal-hard-14, legal-hard-15, legal-hard-29.

**What may be reusable:** Matching metropolitan areas and identifying duplication across files.

**What cannot simply carry over:** Do not assume Fraud and Other equals Fraud. This goal differs from aggregation or ranking.

**Review notes:** The previous run raised a data gap. First verify whether separate Fraud counts are available and how the reference answer was obtained.

**Relationship / evidence status:** A candidate relationship based on task content. The actual stored memory content has not yet passed a leakage review. No history/test role has been assigned.

## Definitions that need priority review

1. **hard-6 / hard-7: reversed headers and category scope.** The reversed CSV headers are a confirmed local-file observation. The category scope and reference method still require confirmation. Correcting field meanings and recovering an omitted user requirement are different mechanisms.
2. **easy-4: frauds versus Fraud & Other.** The web-channel rows are labeled Fraud & Other. Their three-year sum is 2,111,635, matching the benchmark. This does not establish that the counts contain only fraud reports.
3. **easy-19: overlapping loss intervals.** The file contains the $1–$1,000 aggregate and ten $100 subintervals. Its 21 rows cannot all be treated as mutually exclusive intervals. The denominator still needs confirmation against the reference basis.
4. **hard-22: denominator discrepancy.** Dividing 62,982 New Accounts reports by 1,135,291 Identity Theft reports gives approximately 0.0555, matching the benchmark, although the question says all reports. Using the sum of the three report types gives approximately 0.0097. This flags a possible inconsistency; it does not authorize changing the question or reference answer.
5. **Metropolitan-area definitions.** Hard-14 requests distinct areas, whereas hard-16 explicitly counts each area separately in every state it belongs to. Some files also contain Micropolitan rows. Deduplication, regional inclusion, and the unit of analysis cannot follow one universal rule.
6. **hard-28: the military-population denominator.** The listed military top-ten fraud table includes `% Reporting $ Loss`, which is not a category's share of all reports. Verify the all-reports denominator separately. The previous run passed answer scoring but had no T/S.
7. **hard-29 / hard-30: report-type boundaries.** The files use Fraud and Other, while the questions say Fraud. Verify whether separate Fraud counts exist and which definition the reference answer uses.

## Suggested review order before selection

First confirm the annotation approach, especially the applicability and directional risks for hard-6 and hard-7. Then prioritize annual shares (easy-10, easy-11, easy-20), metropolitan-area rules (hard-14, hard-15, hard-16), and denominators (hard-22, hard-28, hard-30).

Only after that review should the team propose nine Legal history questions and nineteen Legal test questions. Base the choices on task content and review evidence, not on which split would make memory look more effective.

## Repository sources

Paths are relative to the `capstone/` repository so teammates can locate the same material in their own checkout.

- Original Legal questions: `pneuma-seeker/data_src/legal/legal_tabular.json`
- Saved baseline runs: `results/baseline_single_turn_legal_20261018/raw.jsonl`
- Shared category-by-year CSV: `pneuma-seeker/data_src/legal/dataset/2024_CSN_Top_Three_Identity_Theft_Reports_by_Year.csv`
- Other source files: the Legal dataset directory above, using the filenames listed for each question.
