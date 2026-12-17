import duckdb, os, sys
proj = sys.argv[1]
con = duckdb.connect(os.path.join(proj, "bilheteria.duckdb"))
def one(s): return con.execute(s).fetchone()[0]
def br(n): return f"{n:,}".replace(",", ".")

TABS = ["sessao", "obra", "sala", "exibidor", "calendario"]
def fingerprint():
    return {t: con.execute(f"SELECT count(*), sum(hash(t)) FROM {t} t").fetchone() for t in TABS}
antes = fingerprint()
views_antes = set(r[0] for r in con.execute("SELECT view_name FROM duckdb_views() WHERE NOT internal").fetchall())

COVID = "DATE '2020-03-15'"

def corrida_sql(limite):
    # intervalo efetivo = dias sem sessão da obra, contando só dias em que a base tem alguma linha
    return f"""
    WITH idx AS (
        SELECT data, row_number() OVER (ORDER BY data) AS i FROM calendario WHERE tem_dados
    ), d AS (
        SELECT cpb_roe, data_exibicao AS dia, count(*) AS n_sessoes, sum(publico) AS publico
        FROM sessao GROUP BY 1, 2
    ), d2 AS (
        SELECT d.*, idx.i,
               lag(idx.i) OVER w AS prev_i, lag(d.dia) OVER w AS prev_dia
        FROM d JOIN idx ON idx.data = d.dia
        WINDOW w AS (PARTITION BY d.cpb_roe ORDER BY d.dia)
    ), d3 AS (
        SELECT *, i - prev_i - 1 AS gap_ef, (dia - prev_dia - 1)::INTEGER AS gap_cal,
               CASE WHEN prev_i IS NULL OR i - prev_i - 1 > {limite} THEN 1 ELSE 0 END AS novo
        FROM d2
    ), d4 AS (
        SELECT *, sum(novo) OVER (PARTITION BY cpb_roe ORDER BY dia ROWS UNBOUNDED PRECEDING)::INTEGER AS num_corrida
        FROM d3
    )
    SELECT cpb_roe,
           num_corrida,
           min(dia)                          AS data_inicio,
           max(dia)                          AS data_fim,
           (max(dia) - min(dia) + 1)::INTEGER AS dias_corridos,
           count(*)::INTEGER                 AS dias_com_sessao,
           sum(n_sessoes)::BIGINT            AS sessoes,
           sum(publico)::BIGINT              AS publico,
           arg_min(gap_ef, dia)::INTEGER     AS intervalo_antes_dias_efetivos,
           arg_min(gap_cal, dia)             AS intervalo_antes_dias_corridos,
           coalesce(max(gap_ef) FILTER (novo = 0), 0)::INTEGER AS maior_intervalo_interno_efetivo,
           min(dia) <= {COVID} AND max(dia) >= {COVID} AS flag_em_cartaz_covid,
           {limite}                          AS limite_dias
    FROM d4 GROUP BY cpb_roe, num_corrida
    """

# ---------- tabela corrida (limite 28) ----------
con.execute("DROP TABLE IF EXISTS corrida")
con.execute(f"CREATE TABLE corrida AS SELECT * FROM ({corrida_sql(28)}) ORDER BY cpb_roe, num_corrida")
con.execute("ALTER TABLE corrida ADD PRIMARY KEY (cpb_roe, num_corrida)")

# ---------- vw_estreia ----------
con.execute("""
CREATE OR REPLACE VIEW vw_estreia AS
WITH base AS (
    SELECT o.*, c.semana_cinema_inicio AS semana_primeira_sessao
    FROM obra o JOIN calendario c ON c.data = o.data_primeira_exibicao
    WHERE NOT o.flag_generico
      AND o.data_primeira_exibicao BETWEEN DATE '2017-01-01' AND DATE '2026-09-30'
), sem AS (
    SELECT b.cpb_roe,
           count(DISTINCT s.data_exibicao) FILTER (s.data_exibicao <= b.semana_primeira_sessao + 6) AS dias_com_sessao_semana1,
           count(*) FILTER (s.data_exibicao >= b.semana_primeira_sessao + 7) > 0 AS continua_semana_seguinte
    FROM base b JOIN sessao s
      ON s.cpb_roe = b.cpb_roe
     AND s.data_exibicao BETWEEN b.semana_primeira_sessao AND b.semana_primeira_sessao + 13
    GROUP BY b.cpb_roe
), cor AS (
    SELECT cpb_roe, count(*) AS num_corridas, bool_or(flag_em_cartaz_covid) AS flag_em_cartaz_covid,
           max(data_fim) FILTER (num_corrida = 1) AS fim_corrida1,
           max(publico)  FILTER (num_corrida = 1) AS publico_corrida1,
           sum(publico) AS publico_total
    FROM corrida GROUP BY cpb_roe
), est AS (
    SELECT b.*, s.dias_com_sessao_semana1, s.continua_semana_seguinte,
           (s.dias_com_sessao_semana1 < 3 AND s.continua_semana_seguinte) AS flag_estreia_ajustada
    FROM base b JOIN sem s USING (cpb_roe)
)
SELECT e.cpb_roe, e.nome_exibicao, e.titulo_original, e.titulo_brasil, e.pais_obra, e.tipo_codigo,
       e.flag_nacional, e.flag_e_com_brasil, e.pais_parceiro, e.is_animacao,
       e.data_primeira_exibicao AS data_primeira_sessao,
       e.semana_primeira_sessao,
       e.dias_com_sessao_semana1,
       e.continua_semana_seguinte,
       e.flag_estreia_ajustada,
       c.semana_cinema_inicio AS semana_estreia_inicio,
       c.semana_cinema_fim    AS semana_estreia_fim,
       c.ano_semana_cinema    AS ano_semana_estreia,
       c.num_semana_cinema    AS num_semana_estreia,
       c.flag_pandemia        AS flag_pandemia_estreia,
       r.num_corridas, r.fim_corrida1, r.publico_corrida1, r.publico_total,
       r.flag_em_cartaz_covid
FROM est e
JOIN calendario c ON c.data = CASE WHEN e.flag_estreia_ajustada THEN e.semana_primeira_sessao + 7 ELSE e.semana_primeira_sessao END
JOIN cor r USING (cpb_roe)
""")
con.execute("CHECKPOINT")

# ---------- checagens ----------
depois = fingerprint()
assert antes == depois, (antes, depois)
views_depois = set(r[0] for r in con.execute("SELECT view_name FROM duckdb_views() WHERE NOT internal").fetchall())
assert views_antes <= views_depois

n_obras_sessao = one("SELECT count(DISTINCT cpb_roe) FROM sessao")
assert one("SELECT count(DISTINCT cpb_roe) FROM corrida") == n_obras_sessao
assert one("SELECT sum(publico) FROM corrida") == one("SELECT sum(publico) FROM sessao")
assert one("SELECT sum(sessoes) FROM corrida") == one("SELECT count(*) FROM sessao")
# corridas não se sobrepõem e são numeradas 1..n
assert one("""SELECT count(*) FROM (SELECT cpb_roe, num_corrida, data_inicio,
              lag(data_fim) OVER (PARTITION BY cpb_roe ORDER BY num_corrida) pf,
              row_number() OVER (PARTITION BY cpb_roe ORDER BY num_corrida) rn FROM corrida)
              WHERE data_inicio <= pf OR rn <> num_corrida""") == 0
# toda corrida >1 começa após intervalo efetivo > 28; nenhum intervalo interno > 28
assert one("SELECT count(*) FROM corrida WHERE num_corrida > 1 AND intervalo_antes_dias_efetivos <= 28") == 0
assert one("SELECT count(*) FROM corrida WHERE maior_intervalo_interno_efetivo > 28") == 0
n_cand = one("SELECT count(*) FROM obra WHERE NOT flag_generico AND data_primeira_exibicao BETWEEN DATE '2017-01-01' AND DATE '2026-09-30'")
n_est = one("SELECT count(*) FROM vw_estreia")
assert n_est == n_cand == one("SELECT count(DISTINCT cpb_roe) FROM vw_estreia")
assert one("SELECT count(*) FROM vw_estreia WHERE dayname(semana_estreia_inicio) <> 'Thursday'") == 0

# ---------- números para o relatório ----------
R = {}
R["n_est"] = n_est
R["n_est_nac"] = one("SELECT count(*) FROM vw_estreia WHERE flag_nacional")
R["n_est_estr"] = one("SELECT count(*) FROM vw_estreia WHERE NOT flag_nacional")
R["n_aj"] = one("SELECT count(*) FROM vw_estreia WHERE flag_estreia_ajustada")
R["n_aj_nac"] = one("SELECT count(*) FROM vw_estreia WHERE flag_estreia_ajustada AND flag_nacional")
R["n_s1_menos3"] = one("SELECT count(*) FROM vw_estreia WHERE dias_com_sessao_semana1 < 3")
R["n_s1_menos3_para"] = one("SELECT count(*) FROM vw_estreia WHERE dias_com_sessao_semana1 < 3 AND NOT continua_semana_seguinte")
R["dist_dias_s1"] = con.execute("SELECT dias_com_sessao_semana1, count(*), count(*) FILTER (flag_estreia_ajustada) FROM vw_estreia GROUP BY 1 ORDER BY 1").fetchall()
R["n_corridas_tab"] = one("SELECT count(*) FROM corrida")
R["covid_sessao_no_dia"] = one(f"SELECT count(DISTINCT cpb_roe) FROM sessao s JOIN obra o USING (cpb_roe) WHERE NOT o.flag_generico AND s.data_exibicao = {COVID}")
R["exemplos_aj"] = con.execute("""SELECT cpb_roe, nome_exibicao, data_primeira_sessao, semana_primeira_sessao, dias_com_sessao_semana1, semana_estreia_inicio
                                   FROM vw_estreia WHERE flag_estreia_ajustada ORDER BY publico_total DESC LIMIT 10""").fetchall()

# comparação por limite (14 / 28 / 56), sempre sem alterar a tabela corrida
sens = []
for lim in [14, 28, 56]:
    con.execute(f"CREATE OR REPLACE TEMP TABLE c_lim AS {corrida_sql(lim)}")
    est = "SELECT cpb_roe FROM vw_estreia"
    row = con.execute(f"""
      WITH o AS (SELECT c.cpb_roe, count(*) n, bool_or(c.flag_em_cartaz_covid) covid, any_value(ob.flag_nacional) nac
                 FROM c_lim c JOIN obra ob USING (cpb_roe) WHERE NOT ob.flag_generico GROUP BY 1)
      SELECT (SELECT count(*) FROM c_lim c JOIN obra ob USING (cpb_roe) WHERE NOT ob.flag_generico),
             count(*) FILTER (n > 1),
             count(*) FILTER (n > 1 AND nac),
             count(*) FILTER (n > 1 AND cpb_roe IN ({est})),
             count(*) FILTER (n > 1 AND nac AND cpb_roe IN ({est})),
             count(*) FILTER (covid),
             count(*) FILTER (covid AND cpb_roe IN ({est})),
             max(n)
      FROM o""").fetchone()
    dist = con.execute("""SELECT CASE WHEN n >= 5 THEN '5+' ELSE n::VARCHAR END k, count(*) FROM
                          (SELECT c.cpb_roe, count(*) n FROM c_lim c JOIN obra ob USING (cpb_roe) WHERE NOT ob.flag_generico GROUP BY 1)
                          GROUP BY 1 ORDER BY min(n)""").fetchall()
    sens.append((lim, row, dist))
assert sens[1][1][1] == one("SELECT count(*) FROM (SELECT cpb_roe FROM corrida JOIN obra USING (cpb_roe) WHERE NOT flag_generico GROUP BY 1 HAVING count(*) > 1)")
n_obras_ng = one("SELECT count(DISTINCT cpb_roe) FROM sessao JOIN obra USING (cpb_roe) WHERE NOT flag_generico")

# ---------- regras_corrida.md ----------
L = ["# Regras de corrida e estreia — bilheteria.duckdb\n",
     "Objetos criados: tabela `corrida` e view `vw_estreia`. As tabelas que já existiam (`sessao`, `obra`, `sala`, `exibidor`, `calendario`) e as views antigas não foram alteradas: contagem de linhas e hash de todas as linhas são iguais antes e depois.\n",
     "## Resumo (limite de 28 dias)\n",
     "| Pergunta | Resposta |", "|---|---|",
     f"| Obras em `vw_estreia` | **{br(R['n_est'])}** ({br(R['n_est_nac'])} nacionais · {br(R['n_est_estr'])} estrangeiras) |",
     f"| Semana de estreia ajustada pela regra de pré-estreia | **{br(R['n_aj'])}** ({100*R['n_aj']/R['n_est']:.1f}% · {br(R['n_aj_nac'])} nacionais) |",
     f"| Obras com mais de uma corrida (todas as obras não genéricas, {br(n_obras_ng)}) | **{br(sens[1][1][1])}** ({br(sens[1][1][2])} nacionais) |",
     f"| Obras com mais de uma corrida, só dentro de `vw_estreia` | **{br(sens[1][1][3])}** ({br(sens[1][1][4])} nacionais) |",
     f"| `flag_em_cartaz_covid` (obras não genéricas · dentro de `vw_estreia`) | {br(sens[1][1][5])} · {br(sens[1][1][6])} |",
     "",
     "## Comparação com limites de 14 e 56 dias\n",
     "Só a corrida depende do limite. A entrada em `vw_estreia` (data da primeira sessão) e a regra de pré-estreia (semana 1 × semana 2) não usam o limite, então esses números são iguais nos três cenários: "
     f"{br(R['n_est'])} obras, {br(R['n_est_nac'])} nacionais, {br(R['n_aj'])} ajustadas.\n",
     "| Limite | Corridas (obras não genéricas) | Obras com >1 corrida | nacionais | Em `vw_estreia` com >1 corrida | nacionais | em cartaz em 15/03/2020 (todas · vw_estreia) | Máx. corridas de uma obra |",
     "|---|---|---|---|---|---|---|---|"]
for lim, r, _ in sens:
    tag = " (tabela)" if lim == 28 else ""
    L.append(f"| {lim} dias{tag} | {br(r[0])} | {br(r[1])} ({100*r[1]/n_obras_ng:.1f}%) | {br(r[2])} | {br(r[3])} ({100*r[3]/R['n_est']:.1f}%) | {br(r[4])} | {br(r[5])} · {br(r[6])} | {r[7]} |")
L.append("")
L.append("Obras não genéricas por número de corridas:\n")
L.append("| Limite | " + " | ".join(k for k, _ in sens[0][2]) + " |")
L.append("|---|" + "---|" * len(sens[0][2]))
for lim, _, dist in sens:
    d = dict(dist)
    L.append(f"| {lim} dias | " + " | ".join(br(d.get(k, 0)) for k, _ in sens[0][2]) + " |")
L.append("")

L += ["## Como as regras foram implementadas\n",
      "### Tabela `corrida` (uma linha por obra e corrida, limite 28)\n",
      f"- {br(R['n_corridas_tab'])} linhas, cobrindo todas as {br(n_obras_sessao)} obras com sessão, inclusive os 4 códigos genéricos G (para filtrá-los, use `obra.flag_generico`).",
      "- Para cada obra, pego os dias distintos com sessão. O **intervalo efetivo** entre dois dias seguidos com sessão conta só os dias do meio em que a base inteira tem alguma linha (`calendario.tem_dados`). Dias em que a base está vazia não entram na conta.",
      "- A primeira sessão abre a corrida 1. Quando o intervalo efetivo passa de 28 dias (ou seja, 29 ou mais), o dia seguinte abre a corrida 2, e assim por diante. Um intervalo de exatamente 28 dias não abre corrida nova.",
      "- Colunas: `cpb_roe`, `num_corrida`, `data_inicio`, `data_fim`, `dias_corridos`, `dias_com_sessao`, `sessoes`, `publico`, `intervalo_antes_dias_efetivos` / `intervalo_antes_dias_corridos` (o intervalo que abriu a corrida; nulo na corrida 1), `maior_intervalo_interno_efetivo`, `flag_em_cartaz_covid`, `limite_dias` (= 28).",
      "- Checagens: a soma de `sessoes` dá as 38.669.847 linhas de `sessao`, a soma de `publico` bate com o total, as corridas de uma obra não se sobrepõem e são numeradas 1..n, nenhum intervalo dentro de uma corrida passa de 28 e toda corrida ≥ 2 começa depois de um intervalo > 28.\n",
      "### View `vw_estreia`\n",
      "- Entram as obras não genéricas cuja primeira sessão em toda a base (`obra.data_primeira_exibicao`, sem a janela de análise) está entre 2017-01-01 e 2026-09-30.",
      "- `semana_primeira_sessao` = semana de cinema (quinta a quarta) da primeira sessão. `dias_com_sessao_semana1` = dias distintos com sessão nessa semana. `continua_semana_seguinte` = existe pelo menos uma sessão na semana seguinte.",
      "- `flag_estreia_ajustada` = menos de 3 dias com sessão na semana 1 **e** a obra continua na semana seguinte. Nesse caso, `semana_estreia_inicio` é a semana seguinte; se não, é a semana da primeira sessão.",
      "- Outras colunas: dados da obra, `semana_estreia_fim`, `ano_semana_estreia`, `num_semana_estreia`, `flag_pandemia_estreia`, `num_corridas`, `fim_corrida1`, `publico_corrida1`, `publico_total`, `flag_em_cartaz_covid`.\n",
      f"Dias com sessão na semana da primeira sessão (todas as {br(R['n_est'])} obras da view). {br(R['n_s1_menos3'])} obras têm menos de 3 dias; {br(R['n_s1_menos3_para'])} delas **não** foram ajustadas porque não têm sessão na semana seguinte (sessão única, evento, festival) e ficam com a semana da primeira sessão.\n",
      "| Dias com sessão na semana 1 | Obras | Ajustadas |", "|---|---|---|"]
for d, c, a in R["dist_dias_s1"]:
    L.append(f"| {d} | {br(c)} | {br(a)} |")
L.append("")
L.append("10 obras ajustadas com maior público (para conferir à mão):\n")
L.append("| CPB_ROE | Obra | 1ª sessão | Semana da 1ª sessão | Dias na semana 1 | Semana de estreia |")
L.append("|---|---|---|---|---|---|")
for r in R["exemplos_aj"]:
    L.append(f"| {r[0]} | {r[1]} | {r[2]} | {r[3]} | {r[4]} | {r[5]} |")
L.append("")
L += ["### `flag_em_cartaz_covid`\n",
      "- Na `corrida`: a corrida começou em ou antes de 15/03/2020 e teve sessão em ou depois de 15/03/2020. Ou seja, 15/03/2020 está entre o início e o fim dela.",
      "- Na `vw_estreia`: verdadeiro se alguma corrida da obra tem a marca. Como usa a corrida, o número muda com o limite (tabela acima).",
      f"- Para comparação, o critério mais estrito \"teve sessão exatamente em 15/03/2020\" dá {br(R['covid_sessao_no_dia'])} obras não genéricas.\n"]
open(os.path.join(proj, "regras_corrida.md"), "w", encoding="utf-8").write("\n".join(L))
print("OK", R["n_est"], R["n_est_nac"], R["n_aj"], [(s[0], s[1]) for s in sens])
