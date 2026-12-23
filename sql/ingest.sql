-- Single reader keeps source row identity stable for the deterministic split.
SET threads=1;
SET memory_limit='5GB';
SET preserve_insertion_order=true;
CREATE OR REPLACE TABLE experiment AS
WITH numbered AS (
 SELECT row_number() OVER () AS id, *
 FROM read_csv('data/criteo.csv.gz', header=true, parallel=false, auto_detect=false, columns={'f0':'FLOAT','f1':'FLOAT','f2':'FLOAT','f3':'FLOAT','f4':'FLOAT','f5':'FLOAT','f6':'FLOAT','f7':'FLOAT','f8':'FLOAT','f9':'FLOAT','f10':'FLOAT','f11':'FLOAT','treatment':'TINYINT','conversion':'TINYINT','visit':'TINYINT','exposure':'TINYINT'})
)
SELECT id, hash(id, 2026) % 100 AS bucket,
       COLUMNS('^f[0-9]+$'),
       treatment::TINYINT AS arm, visit::TINYINT AS visit,
       conversion::TINYINT AS conversion, exposure::TINYINT AS exposure
FROM numbered;
