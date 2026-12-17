import duckdb, os, sys
proj = sys.argv[1]
con = duckdb.connect(os.path.join(proj, "bilheteria.duckdb"))
def one(s): return con.execute(s).fetchone()[0]
def br(n): return f"{n:,}".replace(",", ".") if isinstance(n, int) else str(n)

TABS = ["sessao", "obra", "sala", "exibidor", "calendario", "corrida", "corrida_principal"]
fp = lambda: {t: con.execute(f"SELECT count(*), sum(hash(t)) FROM {t} t").fetchone() for t in TABS}
vdef = lambda: dict(con.execute("SELECT view_name, sql FROM duckdb_views() WHERE NOT internal AND NOT temporary").fetchall())
antes, views_antes = fp(), vdef()

# ---------- 1) vw_final_lancamento ----------
con.execute("""
CREATE OR REPLACE VIEW vw_final_lancamento AS
WITH rf AS (
    SELECT l.cpb_roe,
           (l.num_corrida_principal <> 1 AND EXISTS (
               SELECT 1 FROM corrida c WHERE c.cpb_roe = l.cpb_roe AND c.num_corrida <> l.num_corrida_principal
                 AND c.publico > 0.4 * l.publico_total)) AS flag_relancamento_forte
    FROM vw_lancamento_v2 l
)
SELECT l.*, rf.flag_relancamento_forte, s.flag_suspeita_codigo
FROM vw_lancamento_v2 l
JOIN rf USING (cpb_roe)
JOIN vw_obra_suspeita_v2 s USING (cpb_roe)
WHERE l.data_primeira_sessao_base >= DATE '2017-01-01'
  AND NOT rf.flag_relancamento_forte
""")
con.execute("CHECKPOINT")
assert fp() == antes
va = vdef(); assert all(va[k] == v for k, v in views_antes.items())

n_v2 = one("SELECT count(*) FROM vw_lancamento_v2")
n_pre = one("SELECT count(*) FROM vw_lancamento_v2 WHERE data_primeira_sessao_base < DATE '2017-01-01'")
n_rf = one("""SELECT count(*) FROM vw_lancamento_v2 l WHERE data_primeira_sessao_base >= DATE '2017-01-01' AND num_corrida_principal <> 1
              AND EXISTS (SELECT 1 FROM corrida c WHERE c.cpb_roe = l.cpb_roe AND c.num_corrida <> l.num_corrida_principal AND c.publico > 0.4 * l.publico_total)""")
n_f = one("SELECT count(*) FROM vw_final_lancamento")
assert n_f == n_v2 - n_pre - n_rf
assert one("SELECT count(*) FROM vw_final_lancamento WHERE flag_relancamento_forte OR flag_suspeita_codigo IS NULL") == 0
n_sus = one("SELECT count(*) FROM vw_final_lancamento WHERE flag_suspeita_codigo")
fx = {(r[0], r[1]): (r[2], r[3]) for r in con.execute(
    "SELECT faixa_tamanho, flag_nacional, count(*), count(*) FILTER (flag_suspeita_codigo) FROM vw_final_lancamento GROUP BY 1, 2").fetchall()}
n_nac = one("SELECT count(*) FROM vw_final_lancamento WHERE flag_nacional")

# ---------- 4) perguntas 5, 6, 10 ----------
exp = os.path.join(proj, "exportacao"); os.makedirs(exp, exist_ok=True)
con.execute("""CREATE TEMP TABLE a AS
  SELECT v.data_exibicao, year(v.data_exibicao) AS ano, month(v.data_exibicao) AS mes, v.publico, v.cpb_roe,
         o.flag_nacional, coalesce(s.flag_suspeita_codigo, false) AS susp,
         x.uf, x.registro_exibidor, coalesce('G' || e.registro_grupo_exibidor, 'E' || x.registro_exibidor) AS grupo_ou_exibidor
  FROM vw_analise v JOIN obra o USING (cpb_roe) JOIN vw_obra_suspeita_v2 s USING (cpb_roe)
  JOIN sala x USING (registro_sala) JOIN exibidor e USING (registro_exibidor)""")
assert one("SELECT count(*) FROM a") == one("SELECT count(*) FROM vw_analise")
assert one("SELECT sum(publico) FROM a") == one("SELECT sum(publico) FROM vw_analise")
ANOS = "(2017, 2018, 2019, 2022, 2023, 2024, 2025)"

import json
COD_UF = {"11":"RO","12":"AC","13":"AM","14":"RR","15":"PA","16":"AP","17":"TO","21":"MA","22":"PI","23":"CE","24":"RN",
          "25":"PB","26":"PE","27":"AL","28":"SE","29":"BA","31":"MG","32":"ES","33":"RJ","35":"SP","41":"PR","42":"SC",
          "43":"RS","50":"MS","51":"MT","52":"GO","53":"DF"}
ibge = json.load(open(sys.argv[2], encoding="utf-8"))[1:]
assert all(r["D2C"] == "93" and r["D3C"] == "2022" for r in ibge)
pop = [(COD_UF[r["D1C"]], r["D1N"], int(r["V"])) for r in ibge]
con.execute("CREATE OR REPLACE TEMP TABLE pop (uf VARCHAR, nome_uf VARCHAR, populacao BIGINT)")
con.executemany("INSERT INTO pop VALUES (?, ?, ?)", pop)
assert one("SELECT count(*) FROM pop") == 27 and one("SELECT sum(populacao) FROM pop") == 203080756
assert one("SELECT count(*) FROM (SELECT DISTINCT uf FROM sala) s FULL JOIN pop p USING (uf) WHERE s.uf IS NULL OR p.uf IS NULL") == 0

def copy(sql, nome):
    path = os.path.join(exp, nome).replace("\\", "/")
    import csv
    cur = con.execute(sql); cols = [d[0] for d in cur.description]; rows = cur.fetchall()
    def fmt(v):
        if v is None: return ""
        if isinstance(v, bool): return "true" if v else "false"
        if isinstance(v, float): return repr(v).replace(".", ",")
        return str(v)
    with open(path, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter=";", lineterminator=chr(10))
        w.writerow(cols); w.writerows([[fmt(x) for x in r] for r in rows])
    return len(rows)

q5 = f"""
SELECT uf, ano,
       sum(publico) FILTER (flag_nacional)                  AS publico_nacional,
       sum(publico) FILTER (flag_nacional AND NOT susp)     AS publico_nacional_sem_suspeitos,
       sum(publico)                                         AS publico_total,
       sum(publico) FILTER (NOT susp)                       AS publico_total_sem_suspeitos,
       round(sum(publico) FILTER (flag_nacional) / sum(publico), 6)                               AS participacao_nacional,
       round(sum(publico) FILTER (flag_nacional AND NOT susp) / sum(publico) FILTER (NOT susp), 6) AS participacao_nacional_sem_suspeitos,
       max(p.populacao) AS populacao_ibge,
       round(sum(publico) FILTER (flag_nacional) * 100000.0 / max(p.populacao), 2)              AS publico_nacional_por_100mil_hab,
       round(sum(publico) FILTER (flag_nacional AND NOT susp) * 100000.0 / max(p.populacao), 2) AS publico_nacional_sem_suspeitos_por_100mil_hab
FROM a JOIN pop p USING (uf) WHERE ano IN {ANOS}
GROUP BY uf, ano ORDER BY uf, ano"""
n5 = copy(q5, "p05_uf_ano.csv")

q6 = """
WITH t AS (SELECT ano, cpb_roe, sum(publico) p FROM a WHERE flag_nacional GROUP BY 1, 2),
t10 AS (SELECT ano, sum(p) FILTER (rk <= 10) top10, sum(p) tot FROM (SELECT *, row_number() OVER (PARTITION BY ano ORDER BY p DESC, cpb_roe) rk FROM t) GROUP BY 1),
tns AS (SELECT ano, cpb_roe, sum(publico) p FROM a WHERE flag_nacional AND NOT susp GROUP BY 1, 2),
t10ns AS (SELECT ano, sum(p) FILTER (rk <= 10) top10, sum(p) tot FROM (SELECT *, row_number() OVER (PARTITION BY ano ORDER BY p DESC, cpb_roe) rk FROM tns) GROUP BY 1),
t3 AS (SELECT r.ano,
              max(o.nome_exibicao) FILTER (r.rk = 1)                          AS maior_titulo_nacional,
              round(sum(r.p) FILTER (r.rk = 1) / max(r.tot), 6)               AS pct_publico_nacional_maior_titulo,
              round(sum(r.p) FILTER (r.rk <= 3) / max(r.tot), 6)              AS pct_publico_nacional_top3_titulos,
              string_agg(o.nome_exibicao, ' | ' ORDER BY r.rk) FILTER (r.rk <= 3) AS top3_titulos_nacionais
       FROM (SELECT t.*, row_number() OVER (PARTITION BY ano ORDER BY p DESC, cpb_roe) rk, sum(p) OVER (PARTITION BY ano) tot FROM t) r
       JOIN obra o USING (cpb_roe) GROUP BY r.ano),
ex AS (SELECT ano, registro_exibidor k, sum(publico) FILTER (flag_nacional) pn, sum(publico) pt FROM a GROUP BY 1, 2),
e5 AS (SELECT ano,
              (SELECT sum(pn) FROM (SELECT pn FROM ex e2 WHERE e2.ano = e1.ano ORDER BY pn DESC NULLS LAST LIMIT 5)) top5n,
              (SELECT sum(pt) FROM (SELECT pt FROM ex e2 WHERE e2.ano = e1.ano ORDER BY pt DESC LIMIT 5)) top5t,
              sum(pn) totn, sum(pt) tott, count(*) n_exib
       FROM ex e1 GROUP BY ano),
gr AS (SELECT ano, grupo_ou_exibidor k, sum(publico) FILTER (flag_nacional) pn FROM a GROUP BY 1, 2),
g5 AS (SELECT ano, sum(pn) FILTER (rk <= 5) top5g, sum(pn) tot FROM (SELECT *, row_number() OVER (PARTITION BY ano ORDER BY pn DESC NULLS LAST, k) rk FROM gr) GROUP BY 1),
tot AS (SELECT ano, sum(publico) FILTER (flag_nacional) pn, sum(publico) pt,
               sum(publico) FILTER (flag_nacional AND NOT susp) pn_ns, sum(publico) FILTER (NOT susp) pt_ns,
               max(data_exibicao) ultimo_dia FROM a GROUP BY 1)
SELECT tot.ano,
       tot.ano IN (2017, 2018, 2019, 2022, 2023, 2024, 2025) AS ano_completo_para_comparar,
       tot.ultimo_dia,
       tot.pn AS publico_nacional, tot.pt AS publico_total,
       round(tot.pn / tot.pt, 6)                    AS participacao_nacional,
       round(tot.pn_ns / tot.pt_ns, 6)              AS participacao_nacional_sem_suspeitos,
       round(t10.top10 / t10.tot, 6)                AS pct_publico_nacional_top10_titulos,
       round(t10ns.top10 / t10ns.tot, 6)            AS pct_publico_nacional_top10_titulos_sem_suspeitos,
       t3.maior_titulo_nacional, t3.pct_publico_nacional_maior_titulo, t3.pct_publico_nacional_top3_titulos, t3.top3_titulos_nacionais,
       round(e5.top5n / e5.totn, 6)                 AS pct_publico_nacional_top5_exibidores,
       round(e5.top5t / e5.tott, 6)                 AS pct_publico_total_top5_exibidores,
       round(g5.top5g / g5.tot, 6)                  AS pct_publico_nacional_top5_grupos_exibidores,
       e5.n_exib                                    AS exibidores_no_ano
FROM tot JOIN t10 USING (ano) JOIN t10ns USING (ano) JOIN e5 USING (ano) JOIN g5 USING (ano) JOIN t3 USING (ano)
ORDER BY ano"""
n6 = copy(q6, "p06_concentracao_ano.csv")

q10 = """
WITH base AS (
    SELECT uf, ano, mes <= 10 AS jan_out, flag_nacional, susp, cpb_roe, publico FROM a
    UNION ALL
    SELECT 'BR', ano, mes <= 10, flag_nacional, susp, cpb_roe, publico FROM a
), tops AS (   -- maior título nacional do Brasil em cada ano e período comparado
    SELECT ano, periodo, cpb_roe AS top FROM (
        SELECT ano, periodo, cpb_roe, row_number() OVER (PARTITION BY ano, periodo ORDER BY p DESC, cpb_roe) rk FROM (
            SELECT ano, 'ano completo' AS periodo, cpb_roe, sum(publico) p FROM a
            WHERE flag_nacional AND ano IN (2017, 2018, 2019, 2022, 2023, 2024, 2025) GROUP BY 1, 2, 3
            UNION ALL
            SELECT ano, 'jan-out', cpb_roe, sum(publico) FROM a
            WHERE flag_nacional AND mes <= 10 AND ano IN (2017, 2018, 2019, 2026) GROUP BY 1, 2, 3))
    WHERE rk = 1
), ano_cheio AS (
    SELECT uf, b.ano, 'ano completo' AS periodo,
           sum(publico) FILTER (flag_nacional) pn, sum(publico) FILTER (flag_nacional AND NOT susp) pn_ns, sum(publico) FILTER (NOT flag_nacional) pe,
           sum(publico) FILTER (flag_nacional AND cpb_roe <> t.top) pn_sm
    FROM base b JOIN tops t ON t.ano = b.ano AND t.periodo = 'ano completo'
    WHERE b.ano IN (2017, 2018, 2019, 2022, 2023, 2024, 2025) GROUP BY 1, 2
), jo AS (
    SELECT uf, b.ano, 'jan-out' AS periodo,
           sum(publico) FILTER (flag_nacional) pn, sum(publico) FILTER (flag_nacional AND NOT susp) pn_ns, sum(publico) FILTER (NOT flag_nacional) pe,
           sum(publico) FILTER (flag_nacional AND cpb_roe <> t.top) pn_sm
    FROM base b JOIN tops t ON t.ano = b.ano AND t.periodo = 'jan-out'
    WHERE jan_out AND b.ano IN (2017, 2018, 2019, 2026) GROUP BY 1, 2
), ref AS (
    SELECT uf, x.periodo, avg(coalesce(pn, 0)) rn, avg(coalesce(pn_ns, 0)) rn_ns, avg(coalesce(pe, 0)) re, avg(coalesce(pn_sm, 0)) rn_sm,
           string_agg(o.nome_exibicao, ' | ' ORDER BY x.ano) AS titulos_excluidos_base
    FROM (SELECT * FROM ano_cheio UNION ALL SELECT * FROM jo) x
    JOIN tops t ON t.ano = x.ano AND t.periodo = x.periodo JOIN obra o ON o.cpb_roe = t.top
    WHERE x.ano BETWEEN 2017 AND 2019 GROUP BY 1, 2
)
SELECT x.uf, x.ano, x.periodo,
       coalesce(x.pn, 0) AS publico_nacional, coalesce(x.pn_ns, 0) AS publico_nacional_sem_suspeitos, coalesce(x.pe, 0) AS publico_estrangeiro,
       round(r.rn, 1) AS media_nacional_2017_2019, round(r.rn_ns, 1) AS media_nacional_sem_suspeitos_2017_2019, round(r.re, 1) AS media_estrangeiro_2017_2019,
       ot.nome_exibicao AS maior_titulo_excluido, coalesce(x.pn_sm, 0) AS publico_nacional_sem_maior_titulo,
       r.titulos_excluidos_base AS maiores_titulos_excluidos_2017_2019, round(r.rn_sm, 1) AS media_nacional_sem_maior_titulo_2017_2019,
       round(coalesce(x.pn, 0) / nullif(r.rn, 0), 4)       AS indice_nacional,
       round(coalesce(x.pn_sm, 0) / nullif(r.rn_sm, 0), 4) AS indice_nacional_sem_maior_titulo,
       round(coalesce(x.pn_ns, 0) / nullif(r.rn_ns, 0), 4) AS indice_nacional_sem_suspeitos,
       round(coalesce(x.pe, 0) / nullif(r.re, 0), 4)       AS indice_estrangeiro
FROM (SELECT * FROM ano_cheio WHERE ano >= 2022 UNION ALL SELECT * FROM jo WHERE ano = 2026) x
JOIN ref r USING (uf, periodo)
JOIN tops t ON t.ano = x.ano AND t.periodo = x.periodo JOIN obra ot ON ot.cpb_roe = t.top
ORDER BY x.uf = 'BR' DESC, x.uf, x.ano"""
n10 = copy(q10, "p10_recuperacao.csv")

# conferências das exportações
assert n5 == 27 * 7, n5
assert one(f"SELECT sum(publico_total) FROM ({q5})") == one(f"SELECT sum(publico) FROM a WHERE ano IN {ANOS}")
assert one(f"SELECT sum(publico_nacional) FROM ({q10}) WHERE uf <> 'BR'") == one(f"SELECT sum(publico_nacional) FROM ({q10}) WHERE uf = 'BR'")
assert n10 == 28 * 5
br10 = con.execute(f"SELECT ano, periodo, maior_titulo_excluido, indice_nacional, indice_nacional_sem_maior_titulo, indice_estrangeiro, maiores_titulos_excluidos_2017_2019 FROM ({q10}) WHERE uf = 'BR' ORDER BY ano").fetchall()
assert one(f"SELECT sum(publico_nacional_sem_maior_titulo) FROM ({q10}) WHERE uf <> 'BR'") == one(f"SELECT sum(publico_nacional_sem_maior_titulo) FROM ({q10}) WHERE uf = 'BR'")
assert one(f"SELECT sum(populacao_ibge) FROM ({q5}) WHERE ano = 2017") == 203080756
assert one(f"SELECT count(*) FROM ({q5}) WHERE populacao_ibge IS NULL OR publico_nacional_por_100mil_hab IS NULL") == 0
r6 = con.execute(q6).fetchall()

# ---------- pergunta 1 ----------
import numpy as np, csv
B, SEED = 10000, 20261113
con.execute("""CREATE OR REPLACE TEMP TABLE p1 AS
  SELECT f.cpb_roe, f.flag_nacional, f.faixa_tamanho, f.flag_suspeita_codigo, f.publico_cp,
         coalesce(sum(s.publico), 0) AS publico_semana_estreia
  FROM vw_final_lancamento f
  LEFT JOIN sessao s ON s.cpb_roe = f.cpb_roe AND s.data_exibicao BETWEEN f.semana_estreia_inicio AND f.semana_estreia_fim
  GROUP BY ALL""")
assert one("SELECT count(*) FROM p1") == n_f
assert one("SELECT count(*) FROM p1 WHERE publico_semana_estreia > publico_cp") == 0
n_p1_zero = one("SELECT count(*) FROM p1 WHERE publico_cp = 0")
rows1 = []
for versao, filtro in [("com suspeitos", ""), ("sem suspeitos", "AND NOT flag_suspeita_codigo")]:
    for k, fxn in enumerate(["pequeno", "médio", "grande"]):
        def vals(nac):
            return np.array([r[0] for r in con.execute(f"""SELECT publico_semana_estreia / publico_cp FROM p1
                WHERE publico_cp > 0 AND faixa_tamanho = '{fxn}' AND flag_nacional = {nac} {filtro}""").fetchall()], dtype=float)
        xn, xe = vals("true"), vals("false")
        qn, qe = np.percentile(xn, [25, 50, 75]), np.percentile(xe, [25, 50, 75])
        rng = np.random.default_rng(SEED + k)
        bn = np.median(rng.choice(xn, size=(B, len(xn)), replace=True), axis=1)
        be = np.median(rng.choice(xe, size=(B, len(xe)), replace=True), axis=1)
        lo, hi = np.percentile(bn - be, [2.5, 97.5])
        rows1.append([versao, fxn, len(xn), *[round(float(v), 6) for v in qn], len(xe), *[round(float(v), 6) for v in qe],
                      round(float(qn[1] - qe[1]), 6), round(float(lo), 6), round(float(hi), 6), B, SEED + k])
cols1 = ["versao", "faixa_tamanho", "n_nacionais", "q1_nacionais", "mediana_nacionais", "q3_nacionais",
         "n_estrangeiras", "q1_estrangeiras", "mediana_estrangeiras", "q3_estrangeiras",
         "dif_medianas_nac_menos_estr", "ic95_inf_bootstrap", "ic95_sup_bootstrap", "reamostragens", "semente"]
with open(os.path.join(exp, "p01_primeira_semana.csv"), "w", encoding="utf-8", newline="") as fh:
    w = csv.writer(fh, delimiter=";", lineterminator=chr(10)); w.writerow(cols1)
    w.writerows([[str(v).replace(".", ",") if isinstance(v, float) else v for v in r] for r in rows1])

# ---------- 2) versao_congelada.md ----------
ORD = ["pequeno", "médio", "grande"]
L = ["# Versão congelada v1.0\n",
     "- **Data:** 13/11/2026",
     "- **Banco:** `bilheteria.duckdb` (nesta pasta)",
     "- **Regras:** `decisoes.md` (entradas 1 a 8) e `perguntas.md`\n",
     "## Views finais\n",
     "| Uso | View | Observação |", "|---|---|---|",
     "| Perguntas por filme (1, 2, 3, 7, 8, 9) | `vw_final_lancamento` | lançamentos pela corrida principal, com primeira sessão na base a partir de 2017 e sem relançamentos fortes; suspeitos marcados (`flag_suspeita_codigo`), não excluídos |",
     "| Perguntas agregadas (5, 6, 10) | `vw_analise` | sessões de 01/01/2017 a 04/11/2026, sem genéricos |",
     "",
     "As views finais dependem de `vw_lancamento_v2`, `vw_estreia_v2`, `vw_obra_suspeita_v2` e das tabelas `corrida_principal`, `corrida`, `sessao`, `obra`, `sala`, `exibidor` e `calendario`.\n",
     "## `vw_final_lancamento`\n",
     f"Partindo de {br(n_v2)} obras em `vw_lancamento_v2`: saem {br(n_pre)} com sessão na base antes de 2017 e mais {br(n_rf)} com relançamento forte (corrida principal ≠ 1ª e outra corrida com mais de 40% do público total). Ficam **{br(n_f)} obras** ({br(n_nac)} nacionais · {br(n_f-n_nac)} estrangeiras), das quais {br(n_sus)} com `flag_suspeita_codigo`.",
     "A coluna `flag_relancamento_forte` foi mantida, como pedido, mas é sempre falsa nesta view, porque essas obras foram excluídas. Para ver as excluídas, use a mesma regra sobre `vw_lancamento_v2`.\n",
     "| Faixa | Nacionais | Estrangeiras | Total |", "|---|---|---|---|"]
for f in ORD:
    a, sa = fx.get((f, True), (0, 0)); b, sb = fx.get((f, False), (0, 0))
    L.append(f"| {f} | {br(a)}" + (f" ({sa} suspeitas)" if sa else "") + f" | {br(b)}" + (f" ({sb} suspeitas)" if sb else "") + f" | {br(a+b)} |")
L.append(f"| **Total** | **{br(n_nac)}** | **{br(n_f-n_nac)}** | **{br(n_f)}** |")
L.append("")
L += ["## Exportações (`exportacao/`)\n",
      "CSVs com separador `;`, vírgula decimal e UTF-8, sobre `vw_analise`. Frações vão de 0 a 1. Cada medida de nacionais também aparece sem as obras com `flag_suspeita_codigo` (decisão 6).\n",
      f"- `p05_uf_ano.csv` ({n5} linhas = 27 UFs × 7 anos completos). Pergunta 5: público de nacionais e total por UF da sala e ano, mais a participação do nacional. `populacao_ibge` = população residente do Censo 2022 (IBGE, SIDRA tabela 4709), fixa para todos os anos (decisão 9); `publico_nacional_por_100mil_hab` = público de nacionais × 100.000 / população (também sem suspeitos).",
      f"- `p06_concentracao_ano.csv` ({n6} linhas, 2017 a 2026, com coluna `ano_completo_para_comparar`). Pergunta 6: participação dos nacionais no total, % do público nacional no maior título, nos 3 maiores (com os nomes, separados por ` | `) e nos 10 maiores títulos nacionais do ano, e % do público nacional nos 5 maiores exibidores (`registro_exibidor`). Para conferência, também a mesma medida por grupo exibidor (exibidor sem grupo conta sozinho) e a dos 5 maiores exibidores no público total. 2026 vai até 04/11.",
      f"- `p10_recuperacao.csv` ({n10} linhas). Pergunta 10: público de nacionais e estrangeiros por ano (2022 a 2025, ano completo) e o índice relativo à média de 2017 a 2019; `uf = BR` é o total. 2026 aparece só como `jan-out`, comparado com a média de janeiro a outubro de 2017 a 2019. `indice_nacional_sem_maior_titulo` tira, de cada ano e período (inclusive de 2017, 2018 e 2019 na base), o maior título nacional do Brasil naquele ano e período; o mesmo título sai também das linhas de cada UF. `maior_titulo_excluido` e `maiores_titulos_excluidos_2017_2019` dizem quais foram.",
      f"- `p01_primeira_semana.csv` (6 linhas = 3 faixas × com/sem suspeitos). Pergunta 1, sobre `vw_final_lancamento` (não sobre `vw_analise`): fração do público da corrida principal que vem da semana de estreia (`semana_estreia_inicio` a `semana_estreia_fim`, já com a regra de pré-estreia). Quartis pelo método linear (`numpy.percentile`). Diferença das medianas (nacional − estrangeiro) com IC 95% por bootstrap percentil: {B} reamostragens independentes em cada grupo, semente na coluna `semente`. Obras com público 0 na corrida principal ficam fora ({n_p1_zero}).",
      '- `p01_distribuicao.csv` (4.389 linhas): uma linha por obra de `vw_final_lancamento`, com faixa, `flag_nacional`, `flag_suspeita_codigo`, semana de estreia, público da corrida principal, público da semana de estreia e a fração (vazia quando o público da corrida é 0).',
      '- `p07_salas_estreia.csv` (16 linhas = com/sem suspeitos × 3 faixas e "todas" × nacional/estrangeiro). Pergunta 7: máximo de salas distintas num dia da semana de estreia e público dessa semana (medianas com IC), inclinação de log(público) contra log(salas) com IC, correlação de Pearson log-log e de Spearman (IC do Spearman com 1.000 reamostragens). Obras com público ou salas zero na semana ficam fora só do cálculo em log (coluna própria).',
      '- `p08_vida_util.csv` (36 linhas = limites 14/28/56 × com/sem suspeitos × 3 faixas × 2 grupos). Pergunta 8: estreias de 2017 a 2019 e de 01/2022 a 09/2026, sem `flag_em_cartaz_covid` (3.837 obras). Semanas = semanas de cinema da semana de estreia até o fim da corrida, refeita com o limite, que contém o início da corrida principal; o universo de obras é o mesmo nos três limites. Queda semanal = mediana, por obra, de 1 − público da semana seguinte / público da semana (semana sem sessão conta como 0); também a queda da semana 1 para a 2 e a fração que sai em até 2 semanas (IC pela média).',
      '- `p09_sazonalidade.csv` (168 linhas). Pergunta 9: mediana do público da semana de estreia por mês da quinta-feira de estreia, e férias (julho + dezembro) contra o resto, por faixa e grupo. IC vazio quando há menos de 5 obras. Estreias de 2020 e 2021 incluídas (a pergunta não as exclui).',
      '- `fonte_ibge/`: respostas da API SIDRA, tabela 4709, por UF (`t4709_uf.json`) e Brasil (`t4709_br.json`), baixadas em 13/11/2026.',
      '',
      'Bootstrap (perguntas 1, 7, 8 e 9): IC 95% percentil, 10.000 reamostragens, semente fixa por célula (coluna `semente`).',
      ""]
open(os.path.join(proj, "versao_congelada.md"), "w", encoding="utf-8").write("\n".join(L))

print("final", n_v2, n_pre, n_rf, n_f, n_nac, n_sus, fx)
print("p10 BR", br10)
print("p1 zero", n_p1_zero)
for r in rows1: print(r)
for r in r6: print(r)
