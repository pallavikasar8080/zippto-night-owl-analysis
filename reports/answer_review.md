# Answer review — Zippto Night Owl

## Important verification note
The figures below were pasted by the candidate in the conversation. They were not independently recalculated from the full challenge dataset in this build. Only `orders.csv` was available in the attached files. The store, rider, cost sheet and experiment-assignment files were not attached. Customer repeat rate was calculated using customer_id in orders.csv.

| # | Business question | Candidate-provided figure | Verification status |
|---|---|---|---|
| 1 | Cleaned delivered orders, all 16 weeks | 316,981 | Reproduced from attached orders.csv |
| 2 | Net GMV by city since launch | Bengaluru ₹32,123,771.74; Mumbai ₹29,164,027.49; Gurugram ₹17,017,372.66; Hyderabad ₹16,815,852.52 | Reproduced from attached orders.csv after refund ID normalization |
| 3 | Night order share since launch | 16.89% (29,343 / 173,726) | Reproduced from attached orders.csv |
| 4 | Night/day AOV | Night ₹475.08; Day ₹575.30 | Reproduced from attached orders.csv |
| 5 | Night/day on-time rate | Night 80.31%; Day 66.58% | Reproduced from attached orders.csv |
| 6 | Night/day contribution margin per order | Night -₹21.52; Day ₹97.17 | Cannot validate without cost sheet and store-night schedule |
| 7 | City with most negative night CM | Hyderabad -₹52.14/order | Cannot validate without cost sheet and store-night schedule |
| 8 | Night repeat rate | 85.72% (7,687 / 8,968) | Reproduced from customer_id in attached orders.csv |
| 9 | Refund rate | Night 2.72%; Day 1.81% | Reproduced from attached orders.csv after -R refund linkage |
| 10 | Duplicate order rows removed | 3,702 | Reproduced using (order_id, status) deduplication |
| 11 | UTC-stamped raw rows | 102,224 | Supported by source_system count; verify trailing-Z rule |
| 12 | Experiment night orders per assigned user and lift | Free 0.7467; Control 0.6501; Lift +14.85% | Cannot validate without assignment-level data |

## Required follow-up data
- store table and night-enabled store schedule
- rider cost per order by hour
- packaging cost and night store cost sheet
- experiment assignment table

## Definitions to preserve
- Night = orders placed 00:00 to 04:00 IST (hours 0, 1, 2, 3).
- Since launch = timestamp >= 2026-09-28 00:00 IST.
- Use delivered, non-test orders for the business questions.
- Convert legacy_pos UTC timestamps to Asia/Kolkata before assigning night/day.
- Refund rows use a -R order ID suffix; normalize to the base order ID before joining refunds.
