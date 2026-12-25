# Zippto Night Owl

Analysis of Zippto's night delivery launch (India AI Open, Round 2, Data Analyst Build).

**Business question:** does night delivery (00:00 to 04:00 IST) make money, and should free night delivery be rolled out?

**Answer:** no to free delivery. Restore the ₹25 night fee. Keep night delivery in Bengaluru and Mumbai, and pause it in Gurugram and Hyderabad unless a trial with fewer stores reaches break-even.

| Link | URL |
|---|---|
| Live dashboard | _add your Streamlit link here_ |
| Report | [report/report.pdf](report/report.pdf) |
| CFO memo | [report/cfo_memo.pdf](report/cfo_memo.pdf) |
| Answer table | [answers.md](answers.md) |

## Contents

1. [Key results](#1-key-results)
2. [Project structure](#2-project-structure)
3. [How to run](#3-how-to-run)
4. [Input data](#4-input-data)
5. [Definitions](#5-definitions)
6. [Cleaning and margin: sql/01_clean.sql](#6-cleaning-and-margin-sql01_cleansql)
7. [The 12 questions: sql/02_questions.sql](#7-the-12-questions-sql02_questionssql)
8. [pipeline.py](#8-pipelinepy)
9. [experiment.py](#9-experimentpy)
10. [bonus.py](#10-bonuspy)
11. [app.py (dashboard)](#11-apppy-dashboard)
12. [report/build.py](#12-reportbuildpy)
13. [Other files](#13-other-files)
14. [Limitations](#14-limitations)
15. [AI usage](#15-ai-usage)
16. [Troubleshooting](#16-troubleshooting)

---

## 1. Key results

Figures are for the period since launch unless stated.

| # | Question | Answer |
|---|---|---|
| 1 | Delivered orders after cleaning (all 16 weeks) | 316,981 |
| 2 | Net GMV by city | Bengaluru ₹32,123,771.74; Mumbai ₹29,164,027.49; Gurugram ₹17,017,372.66; Hyderabad ₹16,815,852.52 |
| 3 | Night share of orders | 16.89% |
| 4 | Average order value | Night ₹475.08; day ₹575.30 |
| 5 | On-time | Night 80.31%; day 66.58% |
| 6 | Contribution margin per order | Night −₹21.52; day ₹97.17 |
| 7 | Most negative night city | Hyderabad (−₹52.14) |
| 8 | Night repeat rate | 85.72% (7,687 of 8,968) |
| 9 | Refund rate | Night 2.719%; day 1.810% |
| 10 | Duplicate rows removed | 3,702 |
| 11 | Raw rows stamped in UTC | 102,224 |
| 12 | Night orders per assigned user | Free 0.7467; control 0.6501; lift 14.85% |

## 2. Project structure

```
.
├── README.md              this file
├── requirements.txt       Python packages
├── .gitignore             files Git should skip
├── pipeline.py            runs the SQL and saves the dashboard data
├── experiment.py          free delivery vs control analysis
├── bonus.py               day-ordering check and demand forecast
├── app.py                 Streamlit dashboard
├── answers.md             answer and query for each question
├── sql/
│   ├── 01_clean.sql       cleaning and unit economics
│   └── 02_questions.sql   the 12 queries
├── data/                  inputs and cleaned outputs
└── report/
    ├── build.py           builds the two PDFs and answers.md
    ├── report.pdf         full report
    ├── cfo_memo.pdf       one-page decision memo
    └── novelty.png        weekly experiment effect chart
```

**Flow of data**

```
orders.csv + dimension files
      │  sql/01_clean.sql (run by pipeline.py)
      ▼
orders table ──► 02_questions.sql ──► 12 answers
      ├──► data/orders_clean.parquet ──► app.py
      └──► experiment.py, bonus.py ──► report/build.py ──► PDFs, answers.md
```

## 3. How to run

You need a recent version of Python 3 (the project was built on 3.12).

### Dashboard only

The cleaned data is included, so the raw orders file is not needed.

```bash
pip install -r requirements.txt
streamlit run app.py
```

Open `http://localhost:8501`.

### Full rebuild

First copy the raw `orders.csv` into `data/`. It is not stored in this repo.

```bash
python pipeline.py        # clean, answer Q1-Q12, write dashboard data
python report/build.py    # report.pdf, cfo_memo.pdf, novelty.png, answers.md
streamlit run app.py
```

Run every command from the project's top folder, because file paths are relative to it.

### Deploy online

1. Push the project to a public GitHub repo.
2. Sign in at share.streamlit.io with GitHub.
3. Create an app, choose the repo and set the main file to `app.py`.
4. Put the app's link in the table at the top of this file.

## 4. Input data

| File | What it holds |
|---|---|
| `orders.csv` | 340,249 raw order rows over 16 weeks from 3 August 2026 |
| `customers.csv` | 42,000 customers: id, city, signup date |
| `stores.csv` | 28 stores: id, city, whether night delivery is enabled (16 are) |
| `riders.csv` | 240 riders: id and city |
| `experiment_assignment.csv` | each customer's group: `free_delivery` or `control` |
| `cost_sheet.json` | gross margin 22%, packaging ₹7, night store cost ₹2,300 |
| `cost_rider_by_hour.csv` | rider cost per order for each hour |
| `questions.md` | the 12 questions and definitions |

Columns in `orders.csv`:

| Column | Meaning |
|---|---|
| `order_id` | order identifier; refund rows end in `-R` |
| `customer_id`, `store_id`, `rider_id` | links to the other files |
| `city` | city name, spelled inconsistently in the raw data |
| `created_at` | time of the row; IST, or UTC when it ends in `Z` |
| `source_system` | `app` (IST) or `legacy_pos` (UTC) |
| `status` | `DELIVERED`, `CANCELLED` or `REFUNDED` |
| `gmv` | order value; negative on refund rows |
| `discount` | discount amount |
| `delivery_fee` | fee charged to the customer |
| `promo_code` | `SAVE15`, `NIGHT15` or empty |
| `promised_minutes`, `delivered_minutes` | promised and actual delivery time |
| `is_test` | marks internal test orders |

Rider cost per order:

| Hour (IST) | Cost |
|---|---|
| 00 to 03 | ₹58 |
| 04 to 05 | ₹42 |
| 06 to 21 | ₹34 |
| 22 to 23 | ₹42 |

`cost_sheet.json` and the margin, packaging and store-cost values in the SQL are kept in step by hand. If you change the JSON, change `sql/01_clean.sql` too.

## 5. Definitions

| Term | Meaning |
|---|---|
| Night | order placed 00:00 to 03:59 IST |
| Day | every other order |
| Since launch | on or after 28 September 2026, 00:00 IST (week 9) |
| Week | 7-day block counted from 3 August 2026 (weeks 1 to 16) |
| Delivered order | status `DELIVERED`, not a test, after removing duplicates |
| GMV | order value before discount |
| Net GMV | GMV minus refunds |
| Net revenue | 22% × (GMV − discount) + delivery fee |
| Contribution margin | net revenue − rider cost − packaging − night store cost |
| AOV | average GMV per order |
| On-time | delivered minutes ≤ promised minutes |

## 6. Cleaning and margin: sql/01_clean.sql

The file creates tables in this order.

### Step 1: `raw`

Loads `orders.csv` with every column as text, so nothing is converted or lost silently. 340,249 rows.

### Step 2: `normalised`

| Line or expression | What it does |
|---|---|
| `lower(trim(city))` | removes spaces and ignores capital letters |
| `CASE ... END AS city` | maps 13 spellings to Bengaluru, Mumbai, Gurugram, Hyderabad |
| `created_at LIKE '%Z'` | detects a UTC timestamp |
| `+ INTERVAL 330 MINUTE` | converts UTC to IST (5 hours 30 minutes) |
| `AS ist` | one consistent time column |
| `::DOUBLE`, `::INT` | converts text to numbers |
| `TRY_CAST(delivered_minutes ...)` | leaves empty values as NULL |
| `coalesce(promo_code,'')` | replaces a missing promo code with empty text |
| `is_test` | turns the text into true or false |

`source_system` is left out here on purpose. Copies of one order differ in it, so keeping it would stop them matching.

### Step 3: `dedup`

`SELECT DISTINCT` removes repeated rows, leaving 336,547 (3,702 removed).

This must come **after** step 2. Only 1,133 of the duplicates are exact copies in the raw file. The rest differ in city spelling or time zone.

### Step 4: `refunds`

| Expression | What it does |
|---|---|
| `status='REFUNDED'` | selects refund rows |
| `regexp_replace(order_id,'-R$','')` | removes `-R` to get the original order id |
| `-sum(gmv)` | turns the negative amount into a positive refund |

### Step 5: `orders`

The `base` part:

| Expression | What it does |
|---|---|
| `LEFT JOIN refunds` | attaches any refund to its order |
| `coalesce(r.refund,0)` | 0 when there is no refund |
| `JOIN stores` | adds `night_enabled` |
| `JOIN experiment_assignment` | adds the group, named `grp` |
| `WHERE status='DELIVERED' AND NOT is_test` | keeps real delivered orders |
| `hour(d.ist) hr`, `night` | hour of day and night flag |
| `since_launch` | true from 28 September |
| `week`, `day` | week number and calendar date |

The `costed` part:

| Expression | What it does |
|---|---|
| `0.22*(gmv-discount)+delivery_fee` | net revenue |
| `JOIN cost_rider_by_hour` | rider cost for the order's hour |
| `7.0 AS packaging` | packaging cost |
| `2300.0/count(*) OVER (PARTITION BY store_id, day, night)` | splits one store-night's cost across its orders |

The final select adds `cm` (contribution margin) and `band`:

| Band | Hours |
|---|---|
| Night | 00 to 03 |
| Early | 04 to 05 |
| Morning | 06 to 11 |
| Afternoon | 12 to 16 |
| Evening | 17 to 21 |
| Late | 22 to 23 |

### Step 6: `empty_nights`

Lists every night-enabled store-night from 28 September to 22 November that had no orders, at ₹2,300 each. In this dataset there are none, but the check keeps the margin correct if that changes. The end date is fixed in the query, so update it for newer data.

### Row reconciliation

| Stage | Rows |
|---|---|
| Raw | 340,249 |
| After removing duplicates | 336,547 |
| Less refund rows (10,005) | 326,542 |
| Less cancelled (8,691) | 317,851 |
| Less delivered test orders (870) | 316,981 |

## 7. The 12 questions: sql/02_questions.sql

Each query starts with a `-- Q` comment, which `pipeline.py` uses to split the file. Full query text is in the file and in `answers.md`.

| Query | How it works |
|---|---|
| Q1 | counts all rows in `orders` |
| Q2 | sums GMV, refunds and net GMV by city, highest first |
| Q3 | averages the night flag to get the night share |
| Q4 | average GMV, grouped by night and day |
| Q5 | share of orders delivered within the promise |
| Q6 | total margin minus empty-night cost, divided by orders; also shows two refund cases |
| Q7 | night margin per order for each city, worst first |
| Q8 | counts night orders per customer, then the share with 2 or more |
| Q9 | refunds divided by GMV |
| Q10 | raw row count minus de-duplicated row count |
| Q11 | raw rows whose timestamp ends in `Z` |
| Q12 | night orders divided by all assigned users in each group, including users with none |

**Refunds and Q6.** The headline figure follows the cost sheet and does not deduct refunds. Two other readings:

| Treatment | Night | Day |
|---|---|---|
| Refunds not deducted (headline) | −₹21.52 | ₹97.17 |
| 22% margin on refunded value reversed | −₹24.36 | ₹94.88 |
| Full refund deducted | −₹34.44 | ₹86.76 |

A refund is counted against the original order's time and city, not the refund row's time.

## 8. pipeline.py

| Code | What it does |
|---|---|
| `con = duckdb.connect()` | starts an in-memory database |
| `con.execute(... 01_clean.sql ...)` | builds all the tables |
| `re.split(r'^-- (?=Q\d+)', ...)` | splits the question file into Q1 to Q12 |
| `QUERIES[name] = sql.strip()` | stores each query by name |
| `if __name__ == '__main__':` | runs the next lines only when executed directly |
| `print(con.sql(q).df() ...)` | prints each answer |
| `COPY orders TO ... parquet` | saves the cleaned orders for the dashboard |
| `COPY empty_nights TO ... csv` | saves the empty store-nights |

Other scripts import `con` and `QUERIES` from here, so all of them use the same cleaned data.

## 9. experiment.py

### User table `U`

One row for each of the 42,000 assigned customers, including those with no orders.

| Column | Meaning |
|---|---|
| `tenure` | days from signup to launch |
| `pre_orders`, `pre_gmv` | orders and spend before launch |
| `night_orders`, `day_orders`, `orders` | counts since launch |
| `night_cm_full` | night margin including store cost |
| `night_var`, `var_cm` | night and all-day margin excluding store cost |
| `night_gmv` | night spend |
| `converted` | 1 if the user placed any night order |
| `repeat` | for converters, 1 if they placed 2 or more |

`T` is the free delivery group and `C` is control.

### Functions

`diff(t, c)` compares two group means. It returns both means, the difference, a 95% confidence interval (difference ± 1.96 standard errors), the percentage lift and a p-value.

`ratio(num, den)` compares per-order metrics such as AOV. It uses the delta method, because users were randomised, not orders.

### Randomisation checks

| Check | Method | Result |
|---|---|---|
| Group sizes (20,902 vs 21,098) | chi-square | p = 0.34 |
| City mix | chi-square of independence | p = 0.49 |
| Pre-launch orders | difference in means | p = 0.83 |
| Pre-launch spend | difference in means | p = 0.53 |
| Signup tenure | difference in means | p = 0.009 |

Free delivery users signed up about 3 days later on average. Tenure barely correlates with night orders.

### Effects

`effects` holds the comparison of conversion, frequency, repeat, AOV and margin.

| Finding | Result |
|---|---|
| Night conversion | no clear change (21.2% vs 21.5%, p = 0.38) |
| Night orders per user | up 14.85% |
| Night AOV | no clear change |
| Night margin per order | down ₹24.6 |
| All-day margin per user, excluding store cost | down ₹7.5 |

Night repeat among converters is descriptive only, because conversion happens after assignment.

### Adjusted estimate (CUPED)

`th` measures how pre-launch orders predict night orders. `adj` removes that part, and the lift is recalculated. It stays at about 14.9%.

### Novelty check

|      Code      | What it does |
|       ---      |.        ---       |
| `w`, `P`       | night orders for each user in each week |
| `weekly`       | group difference and interval per week |
| `early`, `late`| each user's average in weeks 9-10 and 13-16 |
| `fade`         | tests whether the effect shrank |
| `late_eff`     | effect in weeks 13-16 |

The lift was about 37% in week 9, 7.5% across weeks 13-16 and about zero in week 16.

## 10. bonus.py

### Do night users order more during the day?

`adopter` marks users who ordered at night. `chg` is each user's change in weekly day orders, after launch minus before. `did` compares that change between adopters and others (difference-in-differences).

There is no clear evidence of an effect. Adopters chose to order at night, so this is not causal.

### 4-week night demand forecast

| Code | What it does |
|---|---|
| `s` | night orders per day |
| `dow` | day-of-week pattern from the last 28 days |
| `train.iloc[-14:].mean()` | recent level from the last 14 days |
| `fc(train, h)` | forecasts `h` days as level × day pattern |
| `bt`, `mape` | tests the method on the last 14 days (error about 3.3%) |
| `forecast` | the next 28 days, about 3,550 orders a week |
| `band` | rough daily range, about ±33 orders |

The forecast ignores holidays and fee changes.

## 11. app.py (dashboard)

| Part | What it does |
|---|---|
| `set_page_config`, `title` | wide layout and heading |
| `load()` with `@st.cache_data` | reads the parquet file once and reuses it |
| Sidebar multiselects | filter by city, hour band, experiment group; empty means all |
| Week slider | weeks 1 to 16, starting at 9 to 16 |
| `d.empty` check | shows a message if nothing matches |
| `kpis(g)` | orders, GMV, AOV, margin per order, repeat rate, on-time % |
| Six metric cards | the KPIs for the current filters |
| Chart metric and "Split by" | weekly line chart by city, band or group |
| `table(g, col)` | KPI table grouped by a column |
| Drill-down | city, then store, then day, then individual orders |

Notes for reading it:

- Repeat rate here counts customers with 2 or more orders **within the current filter**. It is not the same as Q8 unless you filter to the night band.
- Margin does not deduct refunds.
- Empty store-nights are not added in the dashboard. There are none in this data.

## 12. report/build.py

| Part | What it does |
|---|---|
| Imports | loads the data, queries and analysis results |
| `P`, `H`, `T` | helpers for paragraphs, headings and tables |
| `doc()` | writes an A4 PDF |
| Scenarios `sc` | night contribution under four policies |
| `memo` | builds `cfo_memo.pdf` |
| `fig` | draws `novelty.png` |
| `story` | builds `report.pdf`, ending with the memo |
| Last line | writes `answers.md` |

Scenarios for 8 weeks:

| Policy | Night contribution |
|---|---|
| Actual (half the users get free delivery) | −₹631,513 |
| Free delivery for everyone | −₹892,316 |
| ₹25 fee for everyone | −₹368,266 |
| ₹25 fee, Bengaluru and Mumbai only | ₹68,020 |

These are projections, not test results.

Some report text and answers are typed into the script rather than calculated. If the data changes, check `memo`, `story` and `ans` by hand.

## 13. Other files

| File | Purpose |
|---|---|
| `requirements.txt` | streamlit, pandas, pyarrow, plotly, duckdb, scipy, reportlab, matplotlib (versions not pinned) |
| `.gitignore` | keeps `__pycache__/` and `data/orders.csv` out of Git |
| `data/orders_clean.parquet` | cleaned orders with costs and margin |
| `data/empty_nights.csv` | empty store-nights (header only here) |

## 14. Limitations

- The experiment began at launch, so launch excitement may be mixed into the early effect.
- Both groups share riders and stores, so one group can affect the other.
- Only 8 weeks and one fee level were tested.
- p-values are not adjusted for testing many metrics.
- Store-cost savings assume the ₹2,300 disappears when a store stops night delivery.
- The city recommendation assumes demand behaves as in the ₹25 control group.
- Night's better on-time rate partly reflects a longer promise (15 minutes, against 10 by day). Night deliveries are actually slower (12.5 vs 9.1 minutes).
- The "ask the data" chat bonus was not built.

## 15. AI usage

Claude (AI) wrote the SQL, Python, dashboard, report and this README.

**Checks in the work:** row counts were reconciled stage by stage, every refund matched one delivered order, no duplicates remained after normalisation, and order city matched store city.

**Where it went wrong:**

- The first experiment script crashed because of mismatched row labels.
- It printed percentage lifts, such as 683%, where the baseline was near zero and the percentage meant nothing.
- The dashboard's store drill-down crashed on a date column.

Both crashes were fixed and the misleading percentages were not used.

_Add your own checks here before submitting._

## 16. Troubleshooting

| Problem | Fix |
|---|---|
| `python` not found | try `python3`, or reinstall Python and add it to PATH |
| `streamlit` not found | run `python -m streamlit run app.py` |
| `No files found ... orders.csv` | copy `orders.csv` into `data/` |
| `orders_clean.parquet` not found | run commands from the top folder, or run `python pipeline.py` |
| Error about `width="stretch"` | run `pip install -U streamlit` |
| Port 8501 in use | add `--server.port 8502` |
