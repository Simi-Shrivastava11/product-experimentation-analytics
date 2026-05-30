-- experiment_summary.sql
-- ─────────────────────────────────────────────────────────────────────────────
-- High-level experiment summary by variant.
-- Requires user_experiment_metrics to already exist.
-- ─────────────────────────────────────────────────────────────────────────────

SELECT
    experiment_id,
    variant,

    -- Sample
    COUNT(*)                                                    AS users,

    -- Primary metric
    SUM(converted)                                              AS converters,
    ROUND(SUM(converted) * 100.0 / COUNT(*), 4)                AS conversion_rate_pct,

    -- Revenue
    ROUND(SUM(revenue), 2)                                      AS total_revenue,
    ROUND(AVG(revenue), 4)                                      AS revenue_per_user,
    ROUND(SUM(revenue) / NULLIF(SUM(converted), 0), 2)          AS avg_order_value,

    -- Funnel rates
    ROUND(AVG(add_to_cart_flag)    * 100, 4)                   AS add_to_cart_rate_pct,
    ROUND(AVG(checkout_start_flag) * 100, 4)                   AS checkout_start_rate_pct,

    -- Guardrails
    ROUND(AVG(discount_used_flag)  * 100, 4)                   AS discount_rate_pct,
    ROUND(AVG(page_views),  4)                                  AS avg_page_views,
    ROUND(AVG(sessions),    4)                                  AS avg_sessions

FROM user_experiment_metrics
GROUP BY experiment_id, variant
ORDER BY experiment_id, variant