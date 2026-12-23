-- Standardized differences across the two randomized arms, before ranking.
WITH features AS (
 UNPIVOT (SELECT COLUMNS('^f[0-9]+$'), arm FROM experiment WHERE bucket>=60)
 ON COLUMNS('^f[0-9]+$') INTO NAME feature VALUE x
), stats AS (
 SELECT feature,arm,AVG(x) AS mu,VAR_SAMP(x) AS variance
 FROM features GROUP BY ALL
)
SELECT t.feature, t.mu AS treatment_mean,c.mu AS control_mean,
 (t.mu-c.mu)/NULLIF(SQRT((t.variance+c.variance)/2),0) AS smd
FROM stats t JOIN stats c USING(feature)
WHERE t.arm=1 AND c.arm=0 ORDER BY ABS(smd) DESC, feature;
