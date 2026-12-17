# Pergunta 6 com distribuidora (2017-2023): participação das 5 maiores distribuidoras no público de obras nacionais, por ano.
# Distribuidora = listagem ANCINE 2009-2023 (tabela listagem_ancine), por CPB_ROE. Base de sessões: vw_analise (como a p06).
# Também: lista das 23+1 animações (item 2) e nacionais 2024-2026 com 25 a 96 mil de público (item 3).
# Uso: python p06_distribuidoras.py <pasta do projeto>
import duckdb, os, sys, csv
proj = sys.argv[1]
con = duckdb.connect(os.path.join(proj, "bilheteria.duckdb"), read_only=True)
exp = os.path.join(proj, "exportacao")
def one(s): return con.execute(s).fetchall()[0][0]
def dump(sql, name):
    cur = con.execute(sql); cols = [d[0] for d in cur.description]; rows = cur.fetchall()
    def fmt(v):
        if v is None: return ""
        if isinstance(v, bool): return "true" if v else "false"
        if isinstance(v, float): return repr(round(v, 6)).replace(".", ",")
        return str(v)
    with open(os.path.join(exp, name), "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter=";", lineterminator="\n"); w.writerow(cols); w.writerows([[fmt(x) for x in r] for r in rows])
    return cols, rows

con.execute("""CREATE TEMP TABLE a AS
  SELECT year(v.data_exibicao) AS ano, v.cpb_roe, v.publico, coalesce(s.flag_suspeita_codigo, false) AS susp,
         l.distribuidora, l.cpb_roe IS NOT NULL AS tem_par,
         -- sensibilidade (16/11/2026): junta só os três nomes Downtown, Paris e Downtown/Paris
         CASE WHEN l.distribuidora IN ('Downtown', 'Paris', 'Downtown/Paris') THEN 'Downtown + Paris (agrupado)' ELSE l.distribuidora END AS dist_sens
  FROM vw_analise v JOIN obra o USING (cpb_roe) LEFT JOIN vw_obra_suspeita_v2 s USING (cpb_roe)
  LEFT JOIN (SELECT cpb_roe, distribuidora FROM listagem_ancine WHERE cpb_roe_valido) l USING (cpb_roe)
  WHERE o.flag_nacional AND year(v.data_exibicao) BETWEEN 2017 AND 2023""")
# confere o público nacional por ano com p06
for ano, pn in con.execute("SELECT ano, sum(publico) FROM a GROUP BY 1").fetchall():
    with open(os.path.join(exp, "p06_concentracao_ano.csv"), encoding="utf-8") as fh:
        ref = {int(r["ano"]): int(r["publico_nacional"]) for r in csv.DictReader(fh, delimiter=";")}
    assert ref[ano] == pn, (ano, pn, ref[ano])

def bloco(filtro, suf, col='distribuidora'):
    return f"""
  d AS (SELECT ano, {col} AS distribuidora, sum(publico) p FROM a WHERE tem_par AND {filtro} GROUP BY 1, 2),
  r AS (SELECT *, row_number() OVER (PARTITION BY ano ORDER BY p DESC, distribuidora) rk FROM d),
  t AS (SELECT ano, sum(publico) tot, sum(publico) FILTER (tem_par) tot_par,
               count(DISTINCT cpb_roe) obras, count(DISTINCT cpb_roe) FILTER (NOT tem_par) obras_sem_par,
               coalesce(sum(publico) FILTER (NOT tem_par), 0) pub_sem_par FROM a WHERE {filtro} GROUP BY 1)
  SELECT t.ano, t.obras AS obras_nacionais_exibidas{suf}, t.obras_sem_par AS obras_sem_par{suf},
         t.pub_sem_par AS publico_obras_sem_par{suf}, round(t.pub_sem_par / t.tot, 6) AS fracao_publico_sem_par{suf},
         t.tot AS publico_nacional{suf},
         round(sum(r.p) FILTER (r.rk <= 5) / t.tot, 6) AS pct_publico_nacional_top5_distribuidoras{suf},
         round(sum(r.p) FILTER (r.rk <= 5) / t.tot_par, 6) AS pct_publico_com_par_top5_distribuidoras{suf},
         round(max(r.p) / t.tot, 6) AS pct_publico_nacional_maior_distribuidora{suf},
         string_agg(r.distribuidora || ' (' || round(100.0 * r.p / t.tot, 1) || '%)', ' | ' ORDER BY r.rk) FILTER (r.rk <= 5) AS top5_distribuidoras{suf},
         count(DISTINCT r.distribuidora) AS distribuidoras_no_ano{suf}
  FROM t JOIN r USING (ano) GROUP BY t.ano, t.obras, t.obras_sem_par, t.pub_sem_par, t.tot, t.tot_par"""
con.execute(f"CREATE TEMP TABLE com AS WITH {bloco('true', '')}")
con.execute(f"CREATE TEMP TABLE sem AS WITH {bloco('NOT susp', '_sem_suspeitos')}")
cols, rows = dump("SELECT * FROM com JOIN sem USING (ano) ORDER BY ano", "p06_distribuidoras_2017_2023.csv")
con.execute(f"CREATE TEMP TABLE com_s AS WITH {bloco('true', '', 'dist_sens')}")
con.execute(f"CREATE TEMP TABLE sem_s AS WITH {bloco('NOT susp', '_sem_suspeitos', 'dist_sens')}")
cols_s, rows_s = dump("SELECT * FROM com_s JOIN sem_s USING (ano) ORDER BY ano", "p06_distribuidoras_2017_2023_sens_downtown_paris.csv")
# outras variantes com Downtown ou Paris que NÃO foram juntadas (peso no público nacional do ano)
print(con.execute("""SELECT ano, round(100.0 * sum(publico) FILTER (distribuidora NOT IN ('Downtown', 'Paris', 'Downtown/Paris')
        AND regexp_matches(distribuidora, 'Downtown|Paris')) / sum(publico), 2) FROM a GROUP BY 1 ORDER BY 1""").fetchall())
for r, q in zip(rows, rows_s):
    d, e = dict(zip(cols, r)), dict(zip(cols_s, q))
    print(d["ano"], "| principal:", round(100 * d["pct_publico_nacional_top5_distribuidoras"], 1), d["top5_distribuidoras"],
          "| sens:", round(100 * e["pct_publico_nacional_top5_distribuidoras"], 1), e["top5_distribuidoras"],
          "| sem susp:", round(100 * d["pct_publico_nacional_top5_distribuidoras_sem_suspeitos"], 1), round(100 * e["pct_publico_nacional_top5_distribuidoras_sem_suspeitos"], 1),
          "| sem par:", d["obras_sem_par"], d["obras_nacionais_exibidas"], round(100 * d["fracao_publico_sem_par"], 2))
# obras sem par com mais público (para conferência)
dump("""SELECT ano, cpb_roe, any_value(o.nome_exibicao) nome, sum(publico) publico, bool_or(susp) suspeita FROM a JOIN obra o USING (cpb_roe)
        WHERE NOT tem_par GROUP BY 1, 2 ORDER BY 1, 4 DESC, 2""", "p06_distribuidoras_obras_sem_par.csv")

# ---------- item 2: animações que casaram ----------
fo = os.path.join(proj, "painel", "fato_obra.csv").replace("\\", "/")
c2, r2 = dump(f"""SELECT f.cpb_roe, f.nome_exibicao, year(f.semana_estreia_inicio) AS ano_estreia, f.publico_total, l.distribuidora,
         p.max_salas_semana_estreia AS salas_na_estreia, f.faixa_tamanho, month(f.semana_estreia_inicio) AS mes_estreia,
         f.tipo_obra AS marcacao_manual, f.flag_suspeita_codigo
  FROM vw_final_lancamento f JOIN listagem_ancine l ON l.cpb_roe = f.cpb_roe AND l.cpb_roe_valido
  JOIN read_csv('{fo}', delim=';', header=true) p ON p.cpb_roe = f.cpb_roe
  WHERE f.flag_nacional AND l.genero = 'Animação' ORDER BY f.publico_total DESC""", "animacoes_ancine_nacionais.csv")
print(len(r2)); [print(x) for x in r2]
# ---------- item 3: nacionais 2024-2026 com 25 a 96 mil ----------
c3, r3 = dump("""SELECT nome_exibicao, year(semana_estreia_inicio) AS ano_estreia, publico_total, flag_suspeita_codigo FROM vw_final_lancamento
  WHERE flag_nacional AND year(semana_estreia_inicio) BETWEEN 2024 AND 2026 AND publico_total BETWEEN 25000 AND 96000
  ORDER BY publico_total DESC""", "nacionais_2024_2026_25a96mil.csv")
print(len(r3)); [print(x) for x in r3]
