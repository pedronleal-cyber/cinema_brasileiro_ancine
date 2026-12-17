import duckdb, os, sys, time

stg, out = sys.argv[1], sys.argv[2]
if os.path.exists(out):
    os.remove(out)
t = time.time()
con = duckdb.connect(out)
con.execute(f"ATTACH '{stg}' AS stg (READ_ONLY)")

def run(sql):
    con.execute(sql)

# ---------- sessao: uma linha por linha original, só as 8 colunas ----------
run("""
CREATE TABLE sessao AS
SELECT
    strptime(data_exibicao, '%d/%m/%Y')::DATE          AS data_exibicao,
    strptime(sessao, '%d/%m/%Y %H:%M:%S')              AS sessao_ts,
    cpb_roe,
    registro_sala::INTEGER                             AS registro_sala,
    audio,
    CASE legendada WHEN 'SIM' THEN TRUE WHEN 'NÃO' THEN FALSE END AS legendada,
    tipo_projecao,
    publico::INTEGER                                   AS publico
FROM stg.raw
ORDER BY data_exibicao, sessao_ts, registro_sala
""")

# ---------- obra ----------
run("""
CREATE TABLE obra (
    cpb_roe                VARCHAR PRIMARY KEY,
    titulo_original        VARCHAR,
    titulo_brasil          VARCHAR,
    nome_exibicao          VARCHAR,
    pais_obra              VARCHAR,
    tipo_codigo            VARCHAR,
    flag_nacional          BOOLEAN,
    flag_generico          BOOLEAN,
    flag_e_com_brasil      BOOLEAN,
    pais_parceiro          VARCHAR,
    data_primeira_exibicao DATE,
    data_ultima_exibicao   DATE,
    is_animacao            BOOLEAN
)""")
run("""
INSERT INTO obra
WITH b AS (
    SELECT cpb_roe,
           max(titulo_original) AS titulo_original,
           max(titulo_brasil)   AS titulo_brasil,
           max(pais_obra)       AS pais_obra,
           min(strptime(data_exibicao, '%d/%m/%Y')::DATE) AS data_primeira_exibicao,
           max(strptime(data_exibicao, '%d/%m/%Y')::DATE) AS data_ultima_exibicao
    FROM stg.raw GROUP BY cpb_roe
)
SELECT cpb_roe, titulo_original, titulo_brasil,
       replace(coalesce(titulo_brasil, titulo_original), '´', '''') AS nome_exibicao,
       pais_obra,
       left(cpb_roe, 1)                                   AS tipo_codigo,
       left(cpb_roe, 1) = 'B'                             AS flag_nacional,
       left(cpb_roe, 1) = 'G'                             AS flag_generico,
       coalesce(left(cpb_roe, 1) = 'E' AND pais_obra = 'BRASIL', FALSE) AS flag_e_com_brasil,
       CASE WHEN left(cpb_roe, 1) = 'B' AND pais_obra <> 'BRASIL' THEN pais_obra END AS pais_parceiro,
       data_primeira_exibicao, data_ultima_exibicao,
       NULL::BOOLEAN AS is_animacao
FROM b ORDER BY cpb_roe
""")

# ---------- sala ----------
run("""
CREATE TABLE sala (
    registro_sala     INTEGER PRIMARY KEY,
    nome_sala         VARCHAR,
    registro_complexo INTEGER,
    municipio         VARCHAR,
    uf                VARCHAR,
    registro_exibidor INTEGER
)""")
run("""
INSERT INTO sala
SELECT registro_sala, max(nome_sala), max(registro_complexo), max(municipio_sala_complexo),
       max(uf_sala_complexo), max(registro_exibidor)
FROM stg.raw GROUP BY registro_sala ORDER BY registro_sala
""")

# ---------- exibidor ----------
run("""
CREATE TABLE exibidor (
    registro_exibidor       INTEGER PRIMARY KEY,
    razao_social            VARCHAR,
    cnpj                    VARCHAR,
    registro_grupo_exibidor INTEGER
)""")
run("""
INSERT INTO exibidor
SELECT registro_exibidor, max(razao_social_exibidora), max(cnpj_exibidora), max(registro_grupo_exibidor)
FROM stg.raw GROUP BY registro_exibidor ORDER BY registro_exibidor
""")

# ---------- calendario: anos completos que cobrem os dados ----------
run("""
CREATE TABLE calendario (
    data                 DATE PRIMARY KEY,
    ano                  INTEGER,
    mes                  INTEGER,
    dia                  INTEGER,
    dia_semana           INTEGER,   -- ISO: 1=segunda ... 7=domingo
    nome_dia_semana      VARCHAR,
    semana_cinema_inicio DATE,      -- quinta-feira
    semana_cinema_fim    DATE,      -- quarta-feira
    ano_semana_cinema    INTEGER,   -- ano da quinta-feira de início
    num_semana_cinema    INTEGER,   -- 1 = semana da primeira quinta do ano
    flag_pandemia        BOOLEAN,
    tem_dados            BOOLEAN    -- existe ao menos uma sessão nesse dia nos CSVs
)""")
run("""
INSERT INTO calendario
WITH d AS (
    SELECT unnest(generate_series(DATE '2014-01-01', DATE '2026-12-31', INTERVAL 1 DAY))::DATE AS data
), dias_com_dados AS (SELECT DISTINCT data_exibicao FROM sessao)
SELECT d.data, year(d.data), month(d.data), day(d.data), isodow(d.data),
       ['segunda','terça','quarta','quinta','sexta','sábado','domingo'][isodow(d.data)],
       (d.data - ((isodow(d.data) + 3) % 7)::INTEGER)::DATE        AS semana_cinema_inicio,
       (d.data - ((isodow(d.data) + 3) % 7)::INTEGER + 6)::DATE    AS semana_cinema_fim,
       year(d.data - ((isodow(d.data) + 3) % 7)::INTEGER)          AS ano_semana_cinema,
       (dayofyear(d.data - ((isodow(d.data) + 3) % 7)::INTEGER) + 6) // 7 AS num_semana_cinema,
       year(d.data) IN (2020, 2021)                       AS flag_pandemia,
       c.data_exibicao IS NOT NULL                        AS tem_dados
FROM d LEFT JOIN dias_com_dados c ON c.data_exibicao = d.data
ORDER BY d.data
""")

# ---------- views (nenhuma linha removida das tabelas) ----------
run("""
CREATE VIEW vw_sessao_marcada AS
SELECT s.*,
       o.flag_generico,
       s.data_exibicao BETWEEN DATE '2017-01-01' AND DATE '2026-11-04' AS flag_janela,
       c.flag_pandemia,
       c.semana_cinema_inicio
FROM sessao s
JOIN obra o USING (cpb_roe)
JOIN calendario c ON c.data = s.data_exibicao
""")
run("""
CREATE VIEW vw_analise AS
SELECT * EXCLUDE (flag_generico, flag_janela)
FROM vw_sessao_marcada
WHERE flag_janela AND NOT flag_generico
""")
run("""
CREATE VIEW vw_analise_obra AS
SELECT o.* FROM obra o
WHERE NOT o.flag_generico
  AND EXISTS (SELECT 1 FROM vw_analise a WHERE a.cpb_roe = o.cpb_roe)
""")

con.execute("CHECKPOINT")
con.close()
print("ok", round(time.time() - t), "s")
