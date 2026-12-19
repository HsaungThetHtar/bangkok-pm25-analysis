-- Bangkok PM2.5 questions, answered in SQL.
-- Table `daily`: one row per day. pm25 is WAQI's PM2.5 air quality index (AQI), not ug/m3.
-- over_limit = 1 when the day is above Thailand's 24-hour limit of 37.5 ug/m3 (AQI 107 or more).
-- Only full years (2017-2025) are used, so years can be compared fairly.

-- name: by_year
SELECT year,
       COUNT(pm25)                    AS days_measured,
       ROUND(AVG(pm25), 1)            AS avg_aqi,
       SUM(over_limit)                AS days_over_limit
FROM daily
WHERE year BETWEEN 2017 AND 2025
GROUP BY year
ORDER BY year;

-- name: by_month
SELECT month,
       ROUND(AVG(pm25), 1)                          AS avg_aqi,
       ROUND(100.0 * SUM(over_limit) / COUNT(pm25), 1) AS pct_days_over_limit
FROM daily
WHERE year BETWEEN 2017 AND 2025 AND pm25 IS NOT NULL
GROUP BY month
ORDER BY month;

-- name: month_year
SELECT year, month, ROUND(AVG(pm25), 1) AS avg_aqi, SUM(over_limit) AS days_over_limit
FROM daily
WHERE year BETWEEN 2017 AND 2025 AND pm25 IS NOT NULL
GROUP BY year, month
ORDER BY year, month;

-- name: by_weekday
SELECT weekday,
       ROUND(AVG(pm25), 1) AS avg_aqi
FROM daily
WHERE year BETWEEN 2017 AND 2025 AND month IN (12, 1, 2, 3)   -- haze season only
GROUP BY weekday
ORDER BY CASE weekday WHEN 'Mon' THEN 1 WHEN 'Tue' THEN 2 WHEN 'Wed' THEN 3
                      WHEN 'Thu' THEN 4 WHEN 'Fri' THEN 5 WHEN 'Sat' THEN 6 ELSE 7 END;

-- name: longest_runs
-- Longest streaks of consecutive over-limit days (the "gaps and islands" pattern).
WITH flagged AS (
    SELECT date, over_limit,
           julianday(date) - ROW_NUMBER() OVER (ORDER BY date) AS grp
    FROM daily
    WHERE over_limit = 1
)
SELECT MIN(date) AS start_date, MAX(date) AS end_date, COUNT(*) AS days
FROM flagged
GROUP BY grp
ORDER BY days DESC
LIMIT 5;

-- name: worst_months
SELECT year, month, ROUND(AVG(pm25), 1) AS avg_aqi
FROM daily
WHERE pm25 IS NOT NULL
GROUP BY year, month
ORDER BY avg_aqi DESC
LIMIT 5;
