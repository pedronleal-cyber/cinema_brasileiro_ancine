# Cruza a listagem ANCINE 2009-2023 (extraída do PDF) com obra / vw_final_lancamento por CPB_ROE.
# Uso: python cruza_listagem_ancine.py <pasta do projeto>
import duckdb, os, sys, csv
proj = sys.argv[1]
con = duckdb.connect(os.path.join(proj, "bilheteria.duckdb"), read_only=True)
src = os.path.join(proj, "exportacao", "fonte_ancine", "listagem_lancamentos_2009_2023.csv").replace("\\", "/")
out = os.path.join(proj, "exportacao", "fonte_ancine")
con.execute(f"""CREATE TEMP TABLE lst AS SELECT *, CAST(ano_lancamento AS INTEGER) AS ano,
  TRY_CAST(replace(publico_acumulado, '.', '') AS BIGINT) AS publico_listagem
  FROM read_csv('{src}', delim=';', header=true, all_varchar=true)""")
def q(s): return con.execute(s).fetchall()
def dump(sql, name):
    cur = con.execute(sql); cols = [d[0] for d in cur.description]
    with open(os.path.join(out, name), "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter=";", lineterminator="\n"); w.writerow(cols)
        w.writerows([["" if v is None else ("true" if v is True else "false" if v is False else v) for v in r] for r in cur.fetchall()])
print("repetidos na listagem:", q("SELECT cpb_roe, list(titulo), list(ano) FROM lst GROUP BY 1 HAVING count(*) > 1"))
print("listagem brasileira por ano:", q("SELECT ano, count(*) FROM lst WHERE nacionalidade = 'Brasileira' GROUP BY 1 ORDER BY 1"))
print("listagem: casam com obra:", q("SELECT count(*) FILTER (o.cpb_roe IS NOT NULL), count(*) FROM lst LEFT JOIN obra o USING (cpb_roe)"))
# nossas 1.660 nacionais lançadas
con.execute("""CREATE TEMP TABLE cruz AS
  SELECT f.cpb_roe, f.nome_exibicao, year(f.semana_estreia_inicio) AS ano_estreia, f.publico_total, f.tipo_obra, f.flag_suspeita_codigo,
         l.cpb_roe IS NOT NULL AS casou, l.titulo AS titulo_listagem, l.genero, l.ano AS ano_listagem, l.distribuidora,
         l.origem_distribuidora, l.publico_listagem
  FROM vw_final_lancamento f
  LEFT JOIN (SELECT * FROM lst QUALIFY row_number() OVER (PARTITION BY cpb_roe ORDER BY ano) = 1) l USING (cpb_roe)
  WHERE f.flag_nacional""")
assert q("SELECT count(*) FROM cruz")[0][0] == 1660
print("por ano (ano de estreia nosso): ano | nacionais | casam | sem par")
for r in q("SELECT ano_estreia, count(*), count(*) FILTER (casou), count(*) FILTER (NOT casou) FROM cruz GROUP BY 1 ORDER BY 1"): print(r)
print("ano diferente entre nós e listagem:", q("SELECT ano_estreia - ano_listagem d, count(*) FROM cruz WHERE casou AND ano_estreia <> ano_listagem GROUP BY 1 ORDER BY 1"))
print("gênero das que casaram:", q("SELECT genero, count(*) FROM cruz WHERE casou GROUP BY 1 ORDER BY 2 DESC"))
dump("SELECT * FROM cruz ORDER BY casou, ano_estreia, publico_total DESC", "cruzamento_nacionais_lancadas.csv")
# animações que casaram
print("ANIMACOES:")
for r in q("""SELECT cpb_roe, nome_exibicao, ano_estreia, publico_total, coalesce(tipo_obra, '(não marcada)'), flag_suspeita_codigo
              FROM cruz WHERE genero = 'Animação' ORDER BY publico_total DESC"""): print(r)
print("DIVERGÊNCIAS com a marcação (marcadas):")
for r in q("""SELECT cpb_roe, nome_exibicao, ano_estreia, publico_total, tipo_obra, coalesce(genero, '(sem par na listagem)')
              FROM cruz WHERE tipo_obra IS NOT NULL AND ((tipo_obra = 'animacao') <> (coalesce(genero, '') = 'Animação') OR tipo_obra = 'misto')
              ORDER BY publico_total DESC"""): print(r)
print("marcadas sem par:", q("SELECT count(*) FROM cruz WHERE tipo_obra IS NOT NULL AND NOT casou"))
