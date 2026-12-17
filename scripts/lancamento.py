import duckdb, os, sys
proj = sys.argv[1]
con = duckdb.connect(os.path.join(proj, "bilheteria.duckdb"))
def one(s): return con.execute(s).fetchone()[0]
def br(n): return f"{n:,}".replace(",", ".")

TABS = ["sessao", "obra", "sala", "exibidor", "calendario", "corrida"]
fp = lambda: {t: con.execute(f"SELECT count(*), sum(hash(t)) FROM {t} t").fetchone() for t in TABS}
antes = fp()
vdef = lambda: dict(con.execute("SELECT view_name, sql FROM duckdb_views() WHERE NOT internal").fetchall())
views_antes = vdef()

con.execute("""
CREATE OR REPLACE VIEW vw_estreia_corrida1 AS
WITH c1 AS (SELECT * FROM corrida WHERE num_corrida = 1),
salas_dia AS (
    SELECT s.cpb_roe, s.data_exibicao, count(DISTINCT s.registro_sala) AS salas
    FROM sessao s JOIN c1 ON c1.cpb_roe = s.cpb_roe
     AND s.data_exibicao BETWEEN c1.data_inicio AND c1.data_fim
    WHERE s.cpb_roe IN (SELECT cpb_roe FROM vw_estreia)
    GROUP BY 1, 2
)
SELECT e.cpb_roe, e.nome_exibicao, e.flag_nacional, e.tipo_codigo, e.semana_estreia_inicio,
       c1.data_inicio AS inicio_corrida1, c1.data_fim AS fim_corrida1,
       c1.dias_com_sessao AS dias_com_sessao_c1,
       max(sd.salas)      AS max_salas_dia_c1,
       c1.publico         AS publico_c1
FROM vw_estreia e
JOIN c1 USING (cpb_roe)
JOIN salas_dia sd USING (cpb_roe)
GROUP BY ALL
""")
con.execute("CHECKPOINT")
assert fp() == antes
va = vdef()
assert all(va[k] == v for k, v in views_antes.items())

con.execute("CREATE TEMP TABLE l AS SELECT * FROM vw_estreia_corrida1")
n, n_nac = one("SELECT count(*) FROM l"), one("SELECT count(*) FROM l WHERE flag_nacional")
assert n == one("SELECT count(*) FROM vw_estreia") == one("SELECT count(DISTINCT cpb_roe) FROM l")
# conferências cruzadas
assert one("SELECT count(*) FROM l JOIN vw_estreia e USING (cpb_roe) WHERE l.publico_c1 <> e.publico_corrida1") == 0
assert one("SELECT count(*) FROM l WHERE max_salas_dia_c1 IS NULL OR max_salas_dia_c1 < 1 OR dias_com_sessao_c1 < 1") == 0

D, S = [3, 7, 14], [1, 5, 20]
L = ["# Lançamento comercial — limiares na primeira corrida\n",
     "Fonte: `bilheteria.duckdb`, view nova `vw_estreia_corrida1`. Nenhuma tabela ou view existente foi alterada: tabelas conferidas por contagem e hash, views pela definição.\n",
     "Universo: as obras de `vw_estreia`, com a primeira corrida da tabela `corrida` (limite de 28 dias). Medidas por obra, só dentro da corrida 1:\n",
     "- **dias com sessão**: dias distintos com pelo menos uma sessão (`dias_com_sessao_c1`);",
     "- **máximo de salas num dia**: maior número de `registro_sala` distintos com sessão da obra em um mesmo dia (`max_salas_dia_c1`);",
     "- **público**: soma do público da corrida 1 (`publico_c1`).\n",
     f"\"Permanece\" = dias com sessão **≥** limiar de dias **e** máximo de salas num dia **≥** limiar de salas. Base: **{br(n)} obras ({br(n_nac)} nacionais)**. Nenhum limiar foi escolhido aqui.\n",
     "## Obras que permanecem: total (nacionais)\n",
     "| Dias com sessão ≥ | Salas num dia ≥ 1 | Salas num dia ≥ 5 | Salas num dia ≥ 20 |",
     "|---|---|---|---|"]
pct = []
for d in D:
    cells = []
    for s in S:
        t, k = con.execute(f"SELECT count(*), count(*) FILTER (flag_nacional) FROM l WHERE dias_com_sessao_c1 >= {d} AND max_salas_dia_c1 >= {s}").fetchone()
        cells.append(f"{br(t)} ({br(k)})")
        pct.append((d, s, t, k))
    L.append(f"| {d} | " + " | ".join(cells) + " |")
L.append("")
L.append("Mesma tabela em % da base (total / nacionais):\n")
L.append("| Dias com sessão ≥ | Salas ≥ 1 | Salas ≥ 5 | Salas ≥ 20 |")
L.append("|---|---|---|---|")
for d in D:
    L.append(f"| {d} | " + " | ".join(f"{100*t/n:.1f}% / {100*k/n_nac:.1f}%" for dd, s, t, k in pct if dd == d) + " |")
L.append("")
L.append("Público da corrida 1 que fica nas obras que permanecem (% do público total da corrida 1 das obras da base; total / nacionais):\n")
L.append("| Dias com sessão ≥ | Salas ≥ 1 | Salas ≥ 5 | Salas ≥ 20 |")
L.append("|---|---|---|---|")
pt, pn = one("SELECT sum(publico_c1) FROM l"), one("SELECT sum(publico_c1) FROM l WHERE flag_nacional")
for d in D:
    cells = []
    for s in S:
        a, b = con.execute(f"SELECT sum(publico_c1), sum(publico_c1) FILTER (flag_nacional) FROM l WHERE dias_com_sessao_c1 >= {d} AND max_salas_dia_c1 >= {s}").fetchone()
        cells.append(f"{100*a/pt:.2f}% / {100*b/pn:.2f}%")
    L.append(f"| {d} | " + " | ".join(cells) + " |")
L.append("")

ex_n = one("SELECT count(*) FROM l WHERE flag_nacional AND (dias_com_sessao_c1 < 7 OR max_salas_dia_c1 < 5)")
motivos = con.execute("""SELECT count(*) FILTER (dias_com_sessao_c1 < 7 AND max_salas_dia_c1 >= 5),
                                count(*) FILTER (dias_com_sessao_c1 >= 7 AND max_salas_dia_c1 < 5),
                                count(*) FILTER (dias_com_sessao_c1 < 7 AND max_salas_dia_c1 < 5)
                         FROM l WHERE flag_nacional""").fetchone()
L.append("## Exemplos: nacionais excluídos com dias ≥ 7 e salas ≥ 5\n")
L.append(f"Com esse par de limiares, saem {br(ex_n)} nacionais: {br(motivos[0])} só por dias, {br(motivos[1])} só por salas e {br(motivos[2])} pelos dois. "
         "Abaixo, as 10 excluídas com **maior público na corrida 1**, que são os casos mais duvidosos. Para comparar, também mostro 5 excluídas tiradas no meio da distribuição de público.\n")
hdr = ["| CPB_ROE | Título | 1ª corrida | Dias com sessão | Máx. salas num dia | Público corrida 1 | Falha em |", "|---|---|---|---|---|---|---|"]
def rows(sql):
    out = []
    for r in con.execute(sql).fetchall():
        falha = " e ".join(x for x, c in [("dias", r[4] < 7), ("salas", r[5] < 5)] if c)
        out.append(f"| {r[0]} | {r[1]} | {r[2]} a {r[3]} | {r[4]} | {r[5]} | {br(r[6])} | {falha} |")
    return out
base_ex = "SELECT cpb_roe, nome_exibicao, inicio_corrida1, fim_corrida1, dias_com_sessao_c1, max_salas_dia_c1, publico_c1 FROM l WHERE flag_nacional AND (dias_com_sessao_c1 < 7 OR max_salas_dia_c1 < 5)"
L += ["**10 com maior público:**\n"] + hdr + rows(base_ex + " ORDER BY publico_c1 DESC, cpb_roe LIMIT 10") + [""]
L += ["**5 do meio da distribuição (em torno da mediana de público das excluídas):**\n"] + hdr + rows(f"""
    WITH x AS ({base_ex}), r AS (SELECT *, row_number() OVER (ORDER BY publico_c1, cpb_roe) rn, count(*) OVER () tot FROM x)
    SELECT * EXCLUDE (rn, tot) FROM r WHERE rn BETWEEN tot//2 - 2 AND tot//2 + 2 ORDER BY publico_c1""") + [""]

open(os.path.join(proj, "lancamento_comercial.md"), "w", encoding="utf-8").write("\n".join(L))
print("\n".join(L))
