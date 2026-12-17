# Importa animacoes_marcadas.csv e cria tipo_obra (animacao / acao_real / misto) em obra e vw_final_lancamento.
# Uso: python importa_tipo_obra.py <pasta do projeto>
# 16/11/2026: categoria 'misto' descartada (decisão 10). marcacao_tipo_obra guarda a marcação original;
# em obra.tipo_obra, 'misto' fica vazio.
import duckdb, os, sys
proj = sys.argv[1]
con = duckdb.connect(os.path.join(proj, "bilheteria.duckdb"))
def one(s): return con.execute(s).fetchall()[0][0]
n_antes = one("SELECT count(*) FROM vw_final_lancamento")
con.execute("BEGIN")
con.execute(f"""CREATE OR REPLACE TABLE marcacao_tipo_obra AS
  SELECT cpb_roe, trim(tipo) AS tipo_obra, nome_exibicao, CAST(publico_total AS BIGINT) AS publico_total_na_marcacao,
         DATE '2026-11-16' AS data_importacao, 'animacoes_marcadas.csv' AS arquivo
  FROM read_csv('{os.path.join(proj, "animacoes_marcadas.csv").replace(chr(92), "/")}', delim=';', header=true, all_varchar=true, encoding='utf-8')""")
assert one("SELECT count(*) FROM marcacao_tipo_obra") == 100
assert one("SELECT count(DISTINCT cpb_roe) FROM marcacao_tipo_obra") == 100
assert one("SELECT count(*) FROM marcacao_tipo_obra WHERE tipo_obra NOT IN ('animacao', 'acao_real', 'misto') OR tipo_obra IS NULL") == 0
assert one("SELECT count(*) FROM marcacao_tipo_obra ANTI JOIN obra USING (cpb_roe)") == 0
con.execute("ALTER TABLE obra ADD COLUMN IF NOT EXISTS tipo_obra VARCHAR")
con.execute("UPDATE obra SET tipo_obra = NULL")
con.execute("UPDATE obra SET tipo_obra = m.tipo_obra FROM marcacao_tipo_obra m WHERE obra.cpb_roe = m.cpb_roe AND m.tipo_obra <> 'misto'")
assert one("SELECT count(tipo_obra) FROM obra") == 95
con.execute("""CREATE OR REPLACE VIEW vw_final_lancamento AS
  WITH rf AS (SELECT l.cpb_roe, ((l.num_corrida_principal != 1) AND EXISTS(SELECT 1 FROM corrida AS c WHERE ((c.cpb_roe = l.cpb_roe)
              AND (c.num_corrida != l.num_corrida_principal) AND (c.publico > (0.4 * l.publico_total))))) AS flag_relancamento_forte
              FROM vw_lancamento_v2 AS l)
  SELECT l.*, rf.flag_relancamento_forte, s.flag_suspeita_codigo, o.tipo_obra
  FROM vw_lancamento_v2 AS l INNER JOIN rf USING (cpb_roe) INNER JOIN vw_obra_suspeita_v2 AS s USING (cpb_roe)
       INNER JOIN obra AS o ON o.cpb_roe = l.cpb_roe
  WHERE ((l.data_primeira_sessao_base >= CAST('2017-01-01' AS DATE)) AND (NOT rf.flag_relancamento_forte))""")
assert one("SELECT count(*) FROM vw_final_lancamento") == n_antes == 4389
assert one("SELECT count(tipo_obra) FROM vw_final_lancamento") == 95
con.execute("COMMIT")
print(con.execute("SELECT tipo_obra, count(*) FROM vw_final_lancamento WHERE tipo_obra IS NOT NULL GROUP BY 1 ORDER BY 1").fetchall())
