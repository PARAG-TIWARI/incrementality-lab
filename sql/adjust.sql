-- Nuisance functions were fitted on the training sample only.
WITH scored AS (
 SELECT p.*, a.propensity, LEAST(0.98,GREATEST(0.02,propensity)) AS e,
        NTILE(20) OVER (ORDER BY p1-p0 DESC, hash(id,701)) AS uplift,
        NTILE(20) OVER (ORDER BY p1 DESC, hash(id,701)) AS response
 FROM predictions p JOIN assignment a USING(id)
), adjusted AS (
 SELECT *, p1-p0 + arm*(conversion-p1)/e
                - (1-arm)*(conversion-p0)/(1-e) AS dr
 FROM scored
)
SELECT uplift,response,COUNT(*) AS n, SUM(dr) AS total, SUM(dr*dr) AS squares,
       COUNT(*) FILTER (WHERE e<>propensity) AS clipped
FROM adjusted GROUP BY ALL ORDER BY uplift,response;
