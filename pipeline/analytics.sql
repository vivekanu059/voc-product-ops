-- DuckDB Product Operations Analytics Queries
-- Table `voc_triaged` is loaded from data/voc_triaged.csv

-- 1. Release Health Gate by App Version
-- Gate rule: HOLD if P0 rate >= 1.0% OR P0+P1 Bug/Crash rate >= 6.0%
CREATE OR REPLACE VIEW v_release_health AS
SELECT
    app_version,
    COUNT(*) AS total_feedback,
    ROUND(AVG(rating), 2) AS avg_rating,
    SUM(CASE WHEN severity = 'P0' THEN 1 ELSE 0 END) AS p0_count,
    SUM(CASE WHEN severity = 'P1' AND category = 'Bug / Crash' THEN 1 ELSE 0 END) AS p1_bug_count,
    ROUND(100.0 * SUM(CASE WHEN severity = 'P0' THEN 1 ELSE 0 END) / COUNT(*), 2) AS p0_rate_pct,
    ROUND(100.0 * SUM(CASE WHEN severity IN ('P0', 'P1') AND category = 'Bug / Crash' THEN 1 ELSE 0 END) / COUNT(*), 2) AS critical_bug_rate_pct,
    CASE
        WHEN 100.0 * SUM(CASE WHEN severity = 'P0' THEN 1 ELSE 0 END) / COUNT(*) >= 1.0 THEN 'HOLD / BLOCKED'
        WHEN 100.0 * SUM(CASE WHEN severity IN ('P0', 'P1') AND category = 'Bug / Crash' THEN 1 ELSE 0 END) / COUNT(*) >= 6.0 THEN 'WATCH'
        ELSE 'HEALTHY'
    END AS release_gate_status
FROM voc_triaged
GROUP BY app_version
ORDER BY MIN(created_at);

-- 2. VoC Pain-Point Matrix (Excluding Positive Feedback)
CREATE OR REPLACE VIEW v_pain_points AS
SELECT
    issue_cluster,
    category,
    journey_stage,
    assigned_team,
    COUNT(*) AS total_mentions,
    SUM(CASE WHEN severity = 'P0' THEN 1 ELSE 0 END) AS p0_mentions,
    SUM(CASE WHEN severity = 'P1' THEN 1 ELSE 0 END) AS p1_mentions,
    ROUND(AVG(rating), 2) AS avg_rating,
    ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM voc_triaged WHERE category != 'Positive'), 1) AS share_of_issues_pct
FROM voc_triaged
WHERE category != 'Positive'
GROUP BY issue_cluster, category, journey_stage, assigned_team
ORDER BY total_mentions DESC;

-- 3. Support SLA Compliance by Severity & User Tier
CREATE OR REPLACE VIEW v_sla_compliance AS
SELECT
    severity,
    user_tier,
    COUNT(*) AS ticket_count,
    ROUND(AVG(first_response_hrs), 2) AS avg_first_response_hrs,
    ROUND(AVG(resolution_hrs), 2) AS avg_resolution_hrs,
    MAX(sla_target_hrs) AS sla_target_hrs,
    SUM(sla_breached) AS breached_count,
    ROUND(100.0 * (1.0 - AVG(sla_breached)), 1) AS sla_compliance_pct
FROM voc_triaged
WHERE channel = 'support_ticket'
  AND sla_breached IS NOT NULL
GROUP BY severity, user_tier
ORDER BY severity, user_tier;

-- 4. Weekly Trend by Category
CREATE OR REPLACE VIEW v_weekly_trend AS
SELECT
    STRFTIME(DATE_TRUNC('week', created_at), '%Y-%m-%d') AS week_start,
    category,
    COUNT(*) AS mentions
FROM voc_triaged
GROUP BY 1, 2
ORDER BY 1, 2;

-- 5. RICE-Prioritized PM Backlog
-- Reach = mentions in dataset; Impact = weighted by severity & low rating;
-- Confidence = 0.9 for bugs/ops, 0.8 for UX, 0.7 for feature requests;
-- Effort = engineering/product weeks estimate.
CREATE OR REPLACE VIEW v_rice_backlog AS
WITH issue_stats AS (
    SELECT
        issue_cluster,
        category,
        journey_stage,
        assigned_team,
        COUNT(*) AS reach,
        ROUND(AVG(CASE severity WHEN 'P0' THEN 3.0 WHEN 'P1' THEN 2.0 WHEN 'P2' THEN 1.0 ELSE 0.5 END), 2) AS impact_score,
        CASE category
            WHEN 'Bug / Crash' THEN 0.95
            WHEN 'Delivery / Ops' THEN 0.90
            WHEN 'UX Friction' THEN 0.80
            ELSE 0.70
        END AS confidence,
        CASE issue_cluster
            WHEN 'UPI Checkout Crash / Freeze' THEN 1.0
            WHEN 'OTP & Login Failure' THEN 1.5
            WHEN 'Hidden Checkout / Surge Fees' THEN 1.0
            WHEN 'Missing / Damaged Items & Refund Delay' THEN 2.0
            WHEN 'Peak-Hour Delivery Delays' THEN 3.0
            WHEN 'Coupon & Promo UX Errors' THEN 1.5
            WHEN 'App Search & Cart Lag' THEN 2.5
            WHEN 'Map Pin & Address Editing' THEN 2.0
            WHEN 'Scheduled Delivery & Subscriptions' THEN 4.0
            ELSE 2.5
        END AS effort_weeks
    FROM voc_triaged
    WHERE category != 'Positive'
      AND issue_cluster != 'General Uncategorized Friction'
    GROUP BY issue_cluster, category, journey_stage, assigned_team
)
SELECT
    issue_cluster,
    category,
    journey_stage,
    assigned_team,
    reach,
    impact_score,
    confidence,
    effort_weeks,
    ROUND((reach * impact_score * confidence) / effort_weeks, 1) AS rice_score
FROM issue_stats
ORDER BY rice_score DESC;
