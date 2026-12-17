# Importa a listagem ANCINE 2009-2023 para o banco (tabela listagem_ancine) e cria tipo_obra_final:
# Decisão 10 (revista em 16/11/2026): tipo_obra_final = 'animacao' se o gênero ANCINE (por CPB_ROE) = Animação
# ou se a verificação manual (marcacao_tipo_obra) = animacao; senão vazio. Só 'animacao' ou vazio.
# 'misto' descartado: obra.tipo_obra passa a vazio nessas obras; marcacao_tipo_obra fica inalterada (registro).  Uso: python tipo_obra_final.py <pasta do projeto>
import duckdb, os, sys
proj = sys.argv[1]
con = duckdb.connect(os.path.join(proj, "bilheteria.duckdb"))
def one(s): return con.execute(s).fetchall()[0][0]
src = os.path.join(proj, "exportacao", "fonte_ancine", "listagem_lancamentos_2009_2023.csv").replace("\\", "/")
n_antes = one("SELECT count(*) FROM vw_final_lancamento")
marc_antes = con.execute("SELECT * FROM marcacao_tipo_obra ORDER BY cpb_roe").fetchall()
con.execute("BEGIN")
con.execute(f"""CREATE OR REPLACE TABLE listagem_ancine AS
  SELECT CAST(ano_lancamento AS INTEGER) AS ano_lancamento, titulo, cpb_roe, genero, paises_produtores, nacionalidade,
         strptime(data_lancamento, '%d/%m/%Y')::DATE AS data_lancamento, trim(distribuidora) AS distribuidora, origem_distribuidora,
         TRY_CAST(salas_lancamento AS INTEGER) AS salas_lancamento, TRY_CAST(max_salas_ocupadas AS INTEGER) AS max_salas_ocupadas,
         TRY_CAST(replace(publico_acumulado, '.', '') AS BIGINT) AS publico_acumulado,
         TRY_CAST(replace(replace(renda_acumulada, '.', ''), ',', '.') AS DECIMAL(18, 2)) AS renda_acumulada,
         regexp_full_match(cpb_roe, '[BE][0-9]{{13}}') AS cpb_roe_valido,
         'listagem-de-filmes-brasileiros-e-estrangeiros-lancados-2009-a-2023.pdf' AS fonte
  FROM read_csv('{src}', delim=';', header=true, all_varchar=true)""")
assert one("SELECT count(*) FROM listagem_ancine") == 5642
assert one("SELECT count(*) FROM (SELECT cpb_roe FROM listagem_ancine WHERE cpb_roe_valido GROUP BY 1 HAVING count(*) > 1)") == 0
# Verificação por pesquisa das obras de 2024-2026 sem par na ANCINE (decisão 10). Só confirmações de animação.
con.execute("""CREATE OR REPLACE TABLE verificacao_animacao (cpb_roe VARCHAR PRIMARY KEY, tipo_obra VARCHAR, fonte VARCHAR, data_verificacao DATE)""")
con.execute("""INSERT INTO verificacao_animacao VALUES
  ('B2500237700000', 'animacao', 'pesquisa: AdoroCinema lista como Animação, Família; estreia 16/10/2025; Pinguim Content / H2O Films', DATE '2026-11-16')""")
assert one("SELECT count(*) FROM verificacao_animacao ANTI JOIN obra USING (cpb_roe)") == 0
con.execute("ALTER TABLE obra ADD COLUMN IF NOT EXISTS tipo_obra_final VARCHAR")
con.execute("""UPDATE obra SET tipo_obra_final = CASE
    WHEN l.genero = 'Animação' OR m.tipo_obra = 'animacao' OR va.tipo_obra = 'animacao' THEN 'animacao' END
  FROM obra o2 LEFT JOIN (SELECT cpb_roe, genero FROM listagem_ancine WHERE cpb_roe_valido) l USING (cpb_roe)
  LEFT JOIN marcacao_tipo_obra m USING (cpb_roe) LEFT JOIN verificacao_animacao va USING (cpb_roe) WHERE obra.cpb_roe = o2.cpb_roe""")
con.execute("""CREATE OR REPLACE VIEW vw_final_lancamento AS
  WITH rf AS (SELECT l.cpb_roe, ((l.num_corrida_principal != 1) AND EXISTS(SELECT 1 FROM corrida AS c WHERE ((c.cpb_roe = l.cpb_roe)
              AND (c.num_corrida != l.num_corrida_principal) AND (c.publico > (0.4 * l.publico_total))))) AS flag_relancamento_forte
              FROM vw_lancamento_v2 AS l)
  SELECT l.*, rf.flag_relancamento_forte, s.flag_suspeita_codigo, o.tipo_obra, o.tipo_obra_final
  FROM vw_lancamento_v2 AS l INNER JOIN rf USING (cpb_roe) INNER JOIN vw_obra_suspeita_v2 AS s USING (cpb_roe)
       INNER JOIN obra AS o ON o.cpb_roe = l.cpb_roe
  WHERE ((l.data_primeira_sessao_base >= CAST('2017-01-01' AS DATE)) AND (NOT rf.flag_relancamento_forte))""")
assert one("SELECT count(*) FROM vw_final_lancamento") == n_antes == 4389
assert con.execute("SELECT * FROM marcacao_tipo_obra ORDER BY cpb_roe").fetchall() == marc_antes
con.execute("UPDATE obra SET tipo_obra = NULL WHERE tipo_obra = 'misto'")
assert one("SELECT count(*) FROM obra WHERE tipo_obra = 'misto'") == 0
assert one("SELECT count(*) FROM obra o JOIN marcacao_tipo_obra m USING (cpb_roe) WHERE m.tipo_obra <> 'misto' AND o.tipo_obra IS DISTINCT FROM m.tipo_obra") == 0
assert one("SELECT count(*) FROM obra WHERE tipo_obra_final IS NOT NULL AND tipo_obra_final <> 'animacao'") == 0
assert one("SELECT count(*) FROM marcacao_tipo_obra WHERE tipo_obra = 'misto'") == 5
con.execute("COMMIT")
print("obra:", con.execute("SELECT tipo_obra_final, count(*) FROM obra GROUP BY 1 ORDER BY 1").fetchall())
print("vw_final_lancamento nacionais:", con.execute("SELECT tipo_obra_final, count(*) FROM vw_final_lancamento WHERE flag_nacional GROUP BY 1 ORDER BY 1").fetchall())
print("DIVERGÊNCIAS marcação manual × gênero ANCINE (obras marcadas):")
for r in con.execute("""SELECT m.cpb_roe, m.nome_exibicao, m.tipo_obra AS manual, coalesce(l.genero, '(sem par)') AS genero_ancine, o.tipo_obra_final
    FROM marcacao_tipo_obra m JOIN obra o USING (cpb_roe) LEFT JOIN listagem_ancine l ON l.cpb_roe = m.cpb_roe AND l.cpb_roe_valido
    WHERE (l.genero = 'Animação') <> (m.tipo_obra = 'animacao') OR (m.tipo_obra = 'animacao' AND l.genero IS NULL) OR m.tipo_obra = 'misto'
    ORDER BY m.publico_total_na_marcacao DESC""").fetchall(): print(r)
