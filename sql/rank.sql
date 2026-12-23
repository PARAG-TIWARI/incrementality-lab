-- Rank the same held-out population twice. A second hash breaks ties.
WITH ranked AS (
 SELECT arm, conversion, visit,
        NTILE(20) OVER (ORDER BY p1-p0 DESC, hash(id, 701)) AS uplift,
        NTILE(20) OVER (ORDER BY p1 DESC, hash(id, 701)) AS response
 FROM predictions
)
SELECT uplift, response, arm, COUNT(*) AS users,
       SUM(conversion)::BIGINT AS conversions, SUM(visit)::BIGINT AS visits
FROM ranked GROUP BY ALL ORDER BY uplift, response, arm;
