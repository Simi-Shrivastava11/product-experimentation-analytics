-- user_experiment_metrics.sql
-- ─────────────────────────────────────────────────────────────────────────────
-- Builds one row per assigned user with all pre-period features and
-- post-assignment metrics. This is the foundation for all A/B test analysis.
--
-- CRITICAL: all event and order counts are filtered to
--   event_time  >= assignment_date
--   order_time  >= assignment_date
-- Events and orders before assignment are excluded even though events_clean
-- and orders_clean are already pre-filtered (defense in depth).
-- ─────────────────────────────────────────────────────────────────────────────

CREATE OR REPLACE TABLE user_experiment_metrics AS

WITH

-- ── Post-assignment events per user ─────────────────────────────────────────
post_events AS (
    SELECT
        e.user_id,
        e.event_type,
        e.session_id,
        e.event_time
    FROM events          e
    JOIN experiment_assignments a ON e.user_id = a.user_id
    WHERE e.event_time >= a.assignment_date
),

-- ── Aggregate event-level metrics per user ───────────────────────────────────
event_metrics AS (
    SELECT
        user_id,
        COUNT(DISTINCT session_id)                                         AS sessions,
        SUM(CASE WHEN event_type = 'page_view'      THEN 1 ELSE 0 END)   AS page_views,
        SUM(CASE WHEN event_type = 'product_view'   THEN 1 ELSE 0 END)   AS product_views,
        MAX(CASE WHEN event_type = 'add_to_cart'    THEN 1 ELSE 0 END)   AS add_to_cart_flag,
        MAX(CASE WHEN event_type = 'checkout_start' THEN 1 ELSE 0 END)   AS checkout_start_flag
    FROM post_events
    GROUP BY user_id
),

-- ── Post-assignment order metrics per user ───────────────────────────────────
order_metrics AS (
    SELECT
        o.user_id,
        COUNT(DISTINCT o.order_id)    AS purchase_count,
        SUM(o.revenue)                AS revenue,
        MAX(o.discount_used)          AS discount_used_flag
    FROM orders              o
    JOIN experiment_assignments a ON o.user_id = a.user_id
    WHERE o.order_time >= a.assignment_date
    GROUP BY o.user_id
)

-- ── Final join: one row per assigned user ────────────────────────────────────
SELECT
    -- Experiment identifiers
    a.experiment_id,
    a.user_id,
    a.variant,

    -- User attributes
    u.device,
    u.acquisition_channel,
    u.country,
    u.customer_segment,

    -- Pre-period features (covariates for validity checks)
    u.prior_purchases,
    u.prior_revenue,
    u.recency_days,

    -- Primary metric
    CASE WHEN om.purchase_count > 0 THEN 1 ELSE 0 END  AS converted,

    -- Revenue metrics
    COALESCE(om.revenue,         0)                    AS revenue,
    COALESCE(om.purchase_count,  0)                    AS purchase_count,
    COALESCE(om.discount_used_flag, 0)                 AS discount_used_flag,

    -- Funnel metrics
    COALESCE(em.sessions,            0)                AS sessions,
    COALESCE(em.page_views,          0)                AS page_views,
    COALESCE(em.product_views,       0)                AS product_views,
    COALESCE(em.add_to_cart_flag,    0)                AS add_to_cart_flag,
    COALESCE(em.checkout_start_flag, 0)                AS checkout_start_flag

FROM experiment_assignments  a
LEFT JOIN users          u   ON a.user_id = u.user_id
LEFT JOIN event_metrics  em  ON a.user_id = em.user_id
LEFT JOIN order_metrics  om  ON a.user_id = om.user_id