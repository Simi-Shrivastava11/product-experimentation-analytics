# Product Experimentation Analytics: A/B Test Framework

I built this after finishing my MS in Data Science at UMD. I kept reading about how companies actually run experiments, things like SRM checks and guardrail metrics and segment readouts, and realized I had only ever done pieces of that in coursework, never the whole thing start to finish. So I built the whole thing.

What I wanted to get right was everything that happens before the p-value. Most tutorials go straight to a t-test. In practice the harder question is whether you should trust the experiment at all. Did assignment actually split evenly, are the two groups comparable before treatment started, is there data leaking in from before the test began. If any of that is broken the p-value does not mean anything.

The question the analysis answers: should the company launch a simplified checkout experience?

---

## The caveat, up front

The transactions are real. The experiment is not.

I used the UCI Online Retail dataset as a behavioral base and simulated a 50/50 A/B assignment on top of it. No checkout redesign was ever tested. I did it this way on purpose. If I inject effects of known size, I have a ground truth to check the framework against. If the analysis finds the effects I planted, the pipeline works. If it does not, something is broken and I can go look for it.

So this validates an analytics framework. It is not evidence about checkout design.

---

## The data

UCI Online Retail, 541,909 transactions from a UK online store. Available on the [UCI repository](https://archive.ics.uci.edu/dataset/352/online+retail).

Cleaning removes cancelled orders, rows with missing customer IDs, and invalid prices. That leaves 397,924 rows across 4,338 customers and 18,536 orders.

The customer count matters more than the transaction count and it took me a while to see why. The unit of analysis here is the user, not the order. 4,338 users is a small experiment, which means only fairly large effects show up as significant. That is worth remembering when reading the results below.

The dataset has no device, channel, or customer segment columns, so I assigned those synthetically to have something to segment on. Real segment analysis would use real attributes. This shows the mechanics.

---

## What I injected

Five treatment effects. The biggest is mobile users in treatment converting at a 15% higher relative rate. These are the ground truth.

Three kinds of data quality problems, which is the part I found most interesting to build:

- 500 duplicate assignment rows
- 120 users assigned to both variants
- 2,000 pre-assignment events

I planted these deliberately so the validity layer had something to catch. A framework that passes every check on clean data has not really been tested. All three were detected and removed before analysis.

---

## Validity checks come first

Before measuring any treatment effect:

- Sample ratio mismatch, chi-square against the expected 50/50 split
- Pre-period covariate balance, t-tests on numeric features and chi-square on categorical
- Leakage confirmation, checking no post-assignment metric is contaminated by pre-assignment behavior

All passed, and nothing downstream runs until they do. Gating the analysis this way means you cannot accidentally report a lift from an experiment that was broken to begin with.

---

## The metric layer

DuckDB builds a single `user_experiment_metrics` table, one row per assigned user, with pre-period features and post-assignment metrics side by side. Event and order counts are filtered to post-assignment dates in SQL rather than in pandas later on.

I would do the filtering in SQL again. Once the date boundary lives in one place it stops being something you can forget in a later notebook.

---

## Results

| Metric | Control | Treatment | Change | Significant? |
|---|---|---|---|---|
| Conversion rate | 34.78% | 38.63% | +3.85 pp (+11.1%) | Yes, p = 0.042 |
| Revenue per user | £152.66 | £155.93 | +2.1% | No, directional only |
| Average order value | £438.90 | £403.60 | -8.0% | No, guardrail passes |

Conversion is the primary metric, revenue per user is supporting, AOV is the guardrail.

The AOV movement is the one I keep thinking about. It dropped 8%, which looks bad at first, but it is not statistically significant so the guardrail passes. There is a plausible story where it is real. An easier checkout could bring in more small orders, so the average order gets smaller even while total conversion goes up. This experiment cannot tell that apart from noise. If this were a real launch I would still put AOV on the monitoring plan, because not significant and not happening are different things.

Tests used: two-proportion z-test for conversion, Welch t-test with bootstrap confidence intervals for revenue per user, and Mann-Whitney U for the revenue distribution since it is heavily skewed.

### By segment

| Segment | Control | Treatment | Lift | p |
|---|---|---|---|---|
| Mobile | 32.77% | 39.13% | +19.4% | 0.034 |
| High value | 70.45% | 79.78% | +13.3% | 0.014 |
| Web | | | +6.4% | not significant |

Mobile and high value customers respond most. Web is positive but I cannot call it at this sample size.

I did not correct for multiple comparisons across segments. With three segment dimensions being tested some of this is probably noise, and a stricter version of this would apply a Bonferroni or Benjamini-Hochberg adjustment. I left it uncorrected and flagged it here rather than report the raw p-values as if the question does not come up.

### Ground truth recovery

All five injected effects came back within expected sampling variance. That is really the result of this project. The pipeline does what it is supposed to do.

---

## Recommendation

Phased launch rather than a straight ship or no-ship call.

1. Mobile now. Strongest and most consistent lift.
2. Web after two weeks of monitoring. Positive but not significant, so it needs more data or more time.
3. Paid Social held back for a follow-up test. Discount rate was slightly elevated for that channel and I would want to know why before rolling it out.

Monitoring plan: daily conversion for 30 days, alert if discount rate goes above 3% on any channel, review revenue per user at 30 and 90 days.

A binary launch decision throws away the segment information, and the segment information is where most of the value is here.

---

## Dashboards

| | |
|---|---|
| Tableau Public | [View dashboard](https://public.tableau.com/app/profile/simi.shrivastava/viz/ProductExperimentationAnalyticsDashboard/Dashboard1) |
| Streamlit | [View app](https://appuct-experimentation-analytics-py.streamlit.app) |

---

## Stack

Python with pandas and NumPy. DuckDB for the SQL metric layer. scipy and statsmodels for testing. matplotlib and plotly for charts. Tableau for the executive view and Streamlit for the interactive one.

```
notebooks/
  01_data_ingestion_and_cleaning.ipynb
  02_create_experiment_layer.ipynb
  03_data_quality_checks.ipynb
  04_sql_metric_layer.ipynb
  05_experiment_validity_checks.ipynb
  06_ab_test_analysis.ipynb
  07_segment_funnel_and_recommendation.ipynb
sql/          create_tables, user_experiment_metrics, experiment_summary
src/          data_cleaning, experiment_simulation, stats_utils
dashboard/    tableau/, streamlit/
```

---

## Limitations

The experiment is simulated, so the results validate the framework and say nothing about checkout design.

4,338 users is a small sample. Only large effects are detectable, and the non-significant results here could easily be real effects the experiment was too small to catch.

I did not run a power analysis or set a minimum detectable effect before analyzing. I should have. Deciding sample size after seeing the data is backwards and it is the main thing I would add if I built this again.

Segment results are not corrected for multiple comparisons.

Device, channel, and customer segment are synthetic attributes, so the segment findings show mechanics rather than real user behavior.

---

## How to run it

```bash
git clone https://github.com/Simi-Shrivastava11/product-experimentation-analytics.git
cd product-experimentation-analytics

python -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Download the dataset from https://archive.ics.uci.edu/dataset/352/online+retail
# Put Online Retail.xlsx in data/raw/

# Run notebooks 01 through 07 in order

cd dashboard/streamlit && streamlit run app.py
```
