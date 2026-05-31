# Product Experimentation Analytics Framework

A full-stack experimentation analytics project built to simulate how a real analytics team evaluates whether to launch a product change — from raw data ingestion through statistical testing, segment analysis, and business recommendation.

---

## Project Summary

**Business question:** Should the company launch a simplified checkout experience?

**Approach:** Used the UCI Online Retail dataset (real ecommerce transactions) as a behavioral base, then simulated an A/B test assignment on top of it. This provides realistic customer purchase patterns while giving a known ground truth to validate the analytics framework against.

**Result:** The simplified checkout produced a statistically significant improvement in purchase conversion rate (+3.85 percentage points, p = 0.042). Recommended phased launch starting with Mobile users.

---

## Live Dashboards

| Dashboard | Link |
|---|---|
| Tableau Public | [View Dashboard](https://public.tableau.com/app/profile/simi.shrivastava/viz/ProductExperimentationAnalyticsDashboard/Dashboard1) |
| Streamlit App | [View App](https://appuct-experimentation-analytics-py.streamlit.app) |

---

## Key Results

| Metric | Control | Treatment | Lift | Significant? |
|---|---|---|---|---|
| Conversion rate | 34.78% | 38.63% | +3.85 pp (+11.1%) | Yes — p = 0.042 |
| Revenue per user | £152.66 | £155.93 | +2.1% | No — directional |
| Avg order value | £438.90 | £403.60 | -8.0% | No — guardrail passes |
| Mobile conversion | 32.77% | 39.13% | +19.4% | Yes — p = 0.034 |
| High Value segment | 70.45% | 79.78% | +13.3% | Yes — p = 0.014 |

---

## Tech Stack

| Tool | Purpose |
|---|---|
| Python | Core language |
| pandas / NumPy | Data manipulation |
| DuckDB | SQL metric layer |
| scipy / statsmodels | Statistical testing |
| matplotlib / plotly | Charts and visualizations |
| Tableau Public | Executive dashboard |
| Streamlit | Interactive analytics app |
| GitHub | Version control |

---

## Project Structure

    product-experimentation-analytics/
    ├── data/
    │   ├── raw/                          
    │   └── processed/                    
    ├── notebooks/
    │   ├── 01_data_ingestion_and_cleaning.ipynb
    │   ├── 02_create_experiment_layer.ipynb
    │   ├── 03_data_quality_checks.ipynb
    │   ├── 04_sql_metric_layer.ipynb
    │   ├── 05_experiment_validity_checks.ipynb
    │   ├── 06_ab_test_analysis.ipynb
    │   └── 07_segment_funnel_and_recommendation.ipynb
    ├── sql/
    │   ├── create_tables.sql
    │   ├── user_experiment_metrics.sql
    │   └── experiment_summary.sql
    ├── src/
    │   ├── data_cleaning.py
    │   ├── experiment_simulation.py
    │   └── stats_utils.py
    ├── dashboard/
    │   ├── tableau/
    │   └── streamlit/
    │       └── app.py
    └── requirements.txt

---

## How It Works

### Step 1 — Real ecommerce data as the base
The UCI Online Retail dataset contains 541,909 real transactions from a UK online store. After cleaning (removing cancelled orders, missing customer IDs, invalid prices) the dataset reduces to 397,924 clean rows across 4,338 customers and 18,536 orders.

### Step 2 — Simulated experiment layer
Customers are randomly assigned 50/50 to control (old checkout) or treatment (new checkout). Known treatment effects are injected — for example, Mobile users in treatment convert at a 15% higher relative rate. This gives a ground truth to validate the framework against.

### Step 3 — Data quality checks
Three types of intentional data issues are injected and then detected:
- 500 duplicate assignment rows
- 120 users assigned to both variants
- 2,000 pre-assignment events (leakage test)

All three are detected and removed before analysis.

### Step 4 — SQL metric layer
DuckDB builds a single `user_experiment_metrics` table — one row per assigned user with all pre-period features and post-assignment metrics. All event and order counts are filtered to post-assignment dates in SQL.

### Step 5 — Experiment validity checks
Before measuring any treatment effect, the experiment is validated:
- Sample ratio mismatch check (chi-square test against 50/50)
- Pre-period covariate balance (t-test for numeric, chi-square for categorical)
- Data leakage confirmation

All checks passed.

### Step 6 — Statistical analysis
- Two-proportion z-test for conversion rate
- Welch t-test and bootstrap confidence intervals for revenue per user
- Mann-Whitney U test for skewed revenue distribution
- Segment analysis by device, acquisition channel, and customer segment
- Funnel analysis to identify where in the journey treatment helped most

### Step 7 — Ground truth recovery validation
The framework correctly recovered all five injected effects within expected sampling variance. This confirms the analytics pipeline is working correctly end to end.

---

## Business Recommendation

**Decision: Launch with phased rollout**

- **Phase 1:** Launch to all Mobile users immediately. Mobile showed the strongest and most consistent lift (+19.4% relative, p = 0.034).
- **Phase 2:** Launch to Web users after a 2-week monitoring period. Web lift is positive (+6.4%) but smaller and not significant at this sample size.
- **Phase 3:** Run a follow-up experiment for Paid Social traffic. Discount rate was slightly elevated for this channel — investigate before full rollout.

**Monitoring plan:** Track daily conversion rate for 30 days. Alert if discount rate rises above 3% for any channel. Review revenue per user at 30-day and 90-day marks.

---

## Dataset

UCI Online Retail Dataset — publicly available at the [UCI Machine Learning Repository](https://archive.ics.uci.edu/dataset/352/online+retail).

> This project uses the UCI Online Retail dataset as a behavioral base and simulates an A/B test assignment on top of it. The experiment layer is entirely simulated — no real checkout redesign was tested. The simulation allows evaluation of the analytics framework against a known ground truth while preserving realistic customer purchase patterns.

---

## Setup

```bash
# Clone the repo
git clone https://github.com/Simi-Shrivastava11/product-experimentation-analytics.git
cd product-experimentation-analytics

# Create virtual environment
python -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Download the dataset
# Go to https://archive.ics.uci.edu/dataset/352/online+retail
# Download and place Online Retail.xlsx in data/raw/

# Run notebooks in order
# 01 through 07 in the notebooks/ folder
```

---

## Running the Streamlit App Locally

```bash
cd dashboard/streamlit
streamlit run app.py
```
