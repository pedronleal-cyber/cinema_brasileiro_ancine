# Camada de painel: exporta tabelas dim_/fato_ e resultados_estatisticos para painel/.
# Uso: python painel.py <pasta do projeto>
# Só lê o banco (read_only) e os CSVs de exportacao/. Não muda números nem regras (v1.0).
import duckdb, os, sys, csv, json
import numpy as np

proj = sys.argv[1]
con = duckdb.connect(os.path.join(proj, "bilheteria.duckdb"), read_only=True)
exp = os.path.join(proj, "exportacao")
out = os.path.join(proj, "painel"); os.makedirs(out, exist_ok=True)
def one(s): return con.execute(s).fetchone()[0]

def fmt(v):
    if v is None: return ""
    if isinstance(v, (bool, np.bool_)): return "true" if v else "false"
    if isinstance(v, (float, np.floating)):
        return "" if np.isnan(v) else repr(round(float(v), 6)).replace(".", ",")
    return str(v)
def write(name, cols, rows):
    # UTF-8 com BOM (abre certo no Excel), separador ;, vírgula decimal (mesmo padrão de exportacao/)
    with open(os.path.join(out, name), "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.writer(fh, delimiter=";", lineterminator="\n"); w.writerow(cols)
        w.writerows([[fmt(x) for x in r] for r in rows])
    return len(rows)
def export(sql, name):
    cur = con.execute(sql); cols = [d[0] for d in cur.description]
    return write(name, cols, cur.fetchall())
def read_exp(name):
    def conv(v):
        if v == "": return None
        try: return float(v.replace(",", "."))
        except ValueError: return v
    with open(os.path.join(exp, name), encoding="utf-8") as fh:
        return [{k: conv(v) for k, v in r.items()} for r in csv.DictReader(fh, delimiter=";")]

n_f = one("SELECT count(*) FROM vw_final_lancamento")

# ---------------- base por obra (mesma lógica de rodada.py) ----------------
con.execute("""CREATE TEMP TABLE sem1 AS
  WITH sd AS (
      SELECT f.cpb_roe, s.data_exibicao, count(DISTINCT s.registro_sala) salas, sum(s.publico) pub
      FROM vw_final_lancamento f JOIN sessao s ON s.cpb_roe = f.cpb_roe
       AND s.data_exibicao BETWEEN f.semana_estreia_inicio AND f.semana_estreia_fim
      GROUP BY 1, 2)
  SELECT f.cpb_roe, f.flag_nacional AS nac, f.faixa_tamanho AS faixa, f.flag_suspeita_codigo AS susp,
         f.semana_estreia_inicio AS est, f.inicio_corrida_principal AS ini, f.flag_em_cartaz_covid AS covid,
         coalesce(max(sd.salas), 0) AS salas_sem1, coalesce(sum(sd.pub), 0) AS pub_sem1
  FROM vw_final_lancamento f LEFT JOIN sd USING (cpb_roe) GROUP BY ALL""")
assert one("SELECT count(*) FROM sem1") == n_f

def corrida_sql(limite):
    return f"""
    WITH idx AS (SELECT data, row_number() OVER (ORDER BY data) AS i FROM calendario WHERE tem_dados),
    d AS (SELECT DISTINCT cpb_roe, data_exibicao AS dia FROM sessao WHERE cpb_roe IN (SELECT cpb_roe FROM sem1)),
    d2 AS (SELECT d.*, idx.i, lag(idx.i) OVER (PARTITION BY d.cpb_roe ORDER BY d.dia) AS prev_i FROM d JOIN idx ON idx.data = d.dia),
    d3 AS (SELECT *, CASE WHEN prev_i IS NULL OR i - prev_i - 1 > {limite} THEN 1 ELSE 0 END AS novo FROM d2),
    d4 AS (SELECT *, sum(novo) OVER (PARTITION BY cpb_roe ORDER BY dia ROWS UNBOUNDED PRECEDING) AS num_corrida FROM d3)
    SELECT cpb_roe, num_corrida, min(dia) AS data_inicio, max(dia) AS data_fim FROM d4 GROUP BY 1, 2"""
FILTRO8 = "(year(est) BETWEEN 2017 AND 2019 OR est BETWEEN DATE '2022-01-01' AND DATE '2026-09-30') AND NOT covid"

vida = {}  # (limite, cpb) -> dict(semanas, queda_med, queda12)
semanas_28 = {}  # cpb -> lista de público por semana relativa (limite 28), todas as obras
for lim in [14, 28, 56]:
    con.execute(f"CREATE OR REPLACE TEMP TABLE cl AS {corrida_sql(lim)}")
    con.execute(f"""CREATE OR REPLACE TEMP TABLE b8 AS
        SELECT b.*, c.data_fim AS fim_l, ((c.data_fim - b.est) // 7 + 1)::INTEGER AS semanas, ({FILTRO8}) AS universo_p08
        FROM sem1 b JOIN cl c ON c.cpb_roe = b.cpb_roe AND b.ini BETWEEN c.data_inicio AND c.data_fim""")
    assert one("SELECT count(*) FROM b8") == n_f and one("SELECT count(*) FROM b8 WHERE semanas < 1") == 0
    wk = {}
    for cpb, k, p in con.execute("""SELECT b.cpb_roe, ((s.data_exibicao - b.est) // 7 + 1)::INTEGER, sum(s.publico)
                                    FROM b8 b JOIN sessao s ON s.cpb_roe = b.cpb_roe AND s.data_exibicao BETWEEN b.est AND b.fim_l
                                    GROUP BY 1, 2""").fetchall():
        wk.setdefault(cpb, {})[k] = p
    for cpb, sem, u in con.execute("SELECT cpb_roe, semanas, universo_p08 FROM b8").fetchall():
        w = [wk.get(cpb, {}).get(k, 0) for k in range(1, sem + 1)]
        drops = [1 - w[k+1] / w[k] for k in range(len(w) - 1) if w[k] > 0]
        vida[(lim, cpb)] = dict(semanas=sem, universo_p08=u,
                                queda_med=float(np.median(drops)) if drops else None,
                                queda12=(1 - w[1] / w[0]) if len(w) >= 2 and w[0] > 0 else None)
    if lim == 28:
        con.execute("CREATE TEMP TABLE b28 AS SELECT * FROM b8")

# ---------------- dim_uf ----------------
COD_UF = {"11":"RO","12":"AC","13":"AM","14":"RR","15":"PA","16":"AP","17":"TO","21":"MA","22":"PI","23":"CE","24":"RN",
          "25":"PB","26":"PE","27":"AL","28":"SE","29":"BA","31":"MG","32":"ES","33":"RJ","35":"SP","41":"PR","42":"SC",
          "43":"RS","50":"MS","51":"MT","52":"GO","53":"DF"}
REG = {"1": "Norte", "2": "Nordeste", "3": "Sudeste", "4": "Sul", "5": "Centro-Oeste"}
ibge = json.load(open(os.path.join(exp, "fonte_ibge", "t4709_uf.json"), encoding="utf-8"))[1:]
assert all(r["D2C"] == "93" and r["D3C"] == "2022" for r in ibge)
pop = sorted((COD_UF[r["D1C"]], r["D1N"], REG[r["D1C"][0]], int(r["D1C"]), int(r["V"])) for r in ibge)
con.execute("CREATE TEMP TABLE dim_uf (uf VARCHAR, nome_uf VARCHAR, regiao VARCHAR, codigo_ibge INTEGER, populacao_censo_2022 BIGINT)")
con.executemany("INSERT INTO dim_uf VALUES (?, ?, ?, ?, ?)", pop)
assert one("SELECT count(*) FROM dim_uf") == 27 and one("SELECT sum(populacao_censo_2022) FROM dim_uf") == 203080756
assert one("SELECT count(*) FROM (SELECT DISTINCT uf FROM sala) s FULL JOIN dim_uf p USING (uf) WHERE s.uf IS NULL OR p.uf IS NULL") == 0
cont = {}
cont["dim_uf"] = export("SELECT * FROM dim_uf ORDER BY uf", "dim_uf.csv")

# ---------------- dim_obra ----------------
cont["dim_obra"] = export("""
  SELECT o.cpb_roe, o.nome_exibicao, o.titulo_original, o.titulo_brasil, o.tipo_codigo, o.flag_nacional,
         o.pais_obra, o.flag_e_com_brasil, o.pais_parceiro, o.is_animacao, o.tipo_obra_final AS tipo_obra,
         l.genero AS genero_ancine, l.distribuidora, l.origem_distribuidora, l.cpb_roe IS NOT NULL AS tem_par_listagem_ancine,
         o.data_primeira_exibicao, o.data_ultima_exibicao,
         coalesce(s.flag_suspeita_codigo, false) AS flag_suspeita_codigo,
         f.cpb_roe IS NOT NULL AS flag_lancamento_analisado,
         f.faixa_tamanho, f.semana_estreia_inicio,
         year(f.semana_estreia_inicio) AS ano_estreia, month(f.semana_estreia_inicio) AS mes_estreia
  FROM obra o LEFT JOIN vw_obra_suspeita_v2 s USING (cpb_roe) LEFT JOIN vw_final_lancamento f USING (cpb_roe)
  LEFT JOIN (SELECT * FROM listagem_ancine WHERE cpb_roe_valido) l ON l.cpb_roe = o.cpb_roe
  WHERE NOT o.flag_generico ORDER BY o.cpb_roe""", "dim_obra.csv")

# ---------------- fato_ano / fato_uf_ano (sobre vw_analise) ----------------
con.execute("""CREATE TEMP TABLE a AS
  SELECT year(v.data_exibicao) AS ano, v.data_exibicao, v.publico, v.cpb_roe, v.registro_sala,
         o.flag_nacional, coalesce(s.flag_suspeita_codigo, false) AS susp, x.uf
  FROM vw_analise v JOIN obra o USING (cpb_roe) LEFT JOIN vw_obra_suspeita_v2 s USING (cpb_roe) JOIN sala x USING (registro_sala)""")
assert one("SELECT count(*) FROM a") == one("SELECT count(*) FROM vw_analise")
MED = """
       sum(publico) FILTER (flag_nacional)                   AS publico_nacional,
       sum(publico) FILTER (flag_nacional AND NOT susp)      AS publico_nacional_sem_suspeitos,
       sum(publico) FILTER (NOT flag_nacional)               AS publico_estrangeiro,
       sum(publico)                                          AS publico_total,
       round(sum(publico) FILTER (flag_nacional) / sum(publico), 6) AS participacao_nacional,
       round(sum(publico) FILTER (flag_nacional AND NOT susp) / sum(publico) FILTER (NOT susp), 6) AS participacao_nacional_sem_suspeitos,
       count(DISTINCT cpb_roe) FILTER (flag_nacional)        AS obras_nacionais_exibidas,
       count(DISTINCT cpb_roe) FILTER (NOT flag_nacional)    AS obras_estrangeiras_exibidas,
       count(DISTINCT registro_sala)                         AS salas_com_sessao"""
COMPLETO = "ano <> 2026 AS ano_completo, max(data_exibicao) AS ultimo_dia"
cont["fato_ano"] = export(f"""
  WITH e AS (SELECT year(semana_estreia_inicio) AS ano, count(*) FILTER (flag_nacional) AS estreias_nacionais,
                    count(*) FILTER (NOT flag_nacional) AS estreias_estrangeiras FROM vw_final_lancamento GROUP BY 1)
  SELECT ano, {COMPLETO}, {MED}, max(e.estreias_nacionais) AS estreias_nacionais, max(e.estreias_estrangeiras) AS estreias_estrangeiras
  FROM a LEFT JOIN e USING (ano) GROUP BY ano ORDER BY ano""", "fato_ano.csv")
cont["fato_uf_ano"] = export(f"""
  SELECT uf, ano, {COMPLETO}, {MED},
         round(sum(publico) FILTER (flag_nacional) * 100000.0 / max(p.populacao_censo_2022), 2) AS publico_nacional_por_100mil_hab,
         round(sum(publico) FILTER (flag_nacional AND NOT susp) * 100000.0 / max(p.populacao_censo_2022), 2) AS publico_nacional_sem_suspeitos_por_100mil_hab
  FROM a JOIN dim_uf p USING (uf) GROUP BY uf, ano ORDER BY uf, ano""", "fato_uf_ano.csv")

# confere com p05 e p06
p05 = {(r["uf"], int(r["ano"])): r for r in read_exp("p05_uf_ano.csv")}
fu = {(u, a): (pn, pt) for u, a, pn, pt in con.execute("SELECT uf, ano, sum(publico) FILTER (flag_nacional), sum(publico) FROM a GROUP BY 1, 2").fetchall()}
for k, r in p05.items(): assert fu[k] == (r["publico_nacional"], r["publico_total"]), k
for r in read_exp("p06_concentracao_ano.csv"):
    assert one(f"SELECT sum(publico) FILTER (flag_nacional) FROM a WHERE ano = {int(r['ano'])}") == r["publico_nacional"]

# ---------------- fato_obra ----------------
rows = con.execute("""
  SELECT f.cpb_roe, f.faixa_tamanho, f.flag_nacional, f.flag_suspeita_codigo, f.semana_estreia_inicio,
         year(f.semana_estreia_inicio), month(f.semana_estreia_inicio),
         f.inicio_corrida_principal, f.fim_corrida_principal, f.num_corridas, f.dias_com_sessao_cp, f.max_salas_dia_cp,
         f.flag_pandemia_estreia, f.flag_em_cartaz_covid,
         f.publico_total, f.publico_cp, s.pub_sem1, s.salas_sem1
  FROM vw_final_lancamento f JOIN sem1 s USING (cpb_roe) ORDER BY f.cpb_roe""").fetchall()
fo = []
for r in rows:
    cpb = r[0]; v = {lim: vida[(lim, cpb)] for lim in (14, 28, 56)}
    fo.append(list(r) + [(r[16] / r[15]) if r[15] > 0 else None, v[28]["universo_p08"],
              v[14]["semanas"], v[28]["semanas"], v[56]["semanas"],
              v[28]["queda_med"], v[28]["queda12"]])
cont["fato_obra"] = write("fato_obra.csv",
    ["cpb_roe", "faixa_tamanho", "flag_nacional", "flag_suspeita_codigo", "semana_estreia_inicio", "ano_estreia", "mes_estreia",
     "inicio_corrida_principal", "fim_corrida_principal", "num_corridas", "dias_com_sessao_corrida_principal", "max_salas_dia_corrida_principal",
     "flag_pandemia_estreia", "flag_em_cartaz_covid", "publico_total", "publico_corrida_principal",
     "publico_semana_estreia", "max_salas_semana_estreia", "fracao_semana_estreia", "universo_p08",
     "semanas_em_cartaz_14d", "semanas_em_cartaz_28d", "semanas_em_cartaz_56d", "queda_semanal_mediana_28d", "queda_semana1_para_2_28d"], fo)
# confere com p01_distribuicao
d01 = {r["cpb_roe"]: r for r in read_exp("p01_distribuicao.csv")}
assert len(d01) == len(fo)
for r in fo: assert d01[r[0]]["publico_semana_estreia"] == r[16] and d01[r[0]]["publico_corrida_principal"] == r[15], r[0]

# ---------------- fato_obra_semana (corrida principal com limite 28, semanas sem sessão = 0) ----------------
cont["fato_obra_semana"] = export("""
  WITH sem AS (SELECT cpb_roe, est, unnest(range(1, semanas + 1))::INTEGER AS semana_relativa FROM b28),
  agg AS (SELECT b.cpb_roe, ((s.data_exibicao - b.est) // 7 + 1)::INTEGER AS semana_relativa,
                 sum(s.publico) AS publico, count(*) AS sessoes, count(DISTINCT s.registro_sala) AS salas_distintas,
                 count(DISTINCT s.data_exibicao) AS dias_com_sessao
          FROM b28 b JOIN sessao s ON s.cpb_roe = b.cpb_roe AND s.data_exibicao BETWEEN b.est AND b.fim_l GROUP BY 1, 2)
  SELECT sem.cpb_roe, sem.semana_relativa, (sem.est + 7 * (sem.semana_relativa - 1))::DATE AS semana_cinema_inicio,
         coalesce(publico, 0) AS publico, coalesce(sessoes, 0) AS sessoes,
         coalesce(salas_distintas, 0) AS salas_distintas, coalesce(dias_com_sessao, 0) AS dias_com_sessao
  FROM sem LEFT JOIN agg USING (cpb_roe, semana_relativa) ORDER BY 1, 2""", "fato_obra_semana.csv")

# ---------------- resultados_estatisticos (formato longo) ----------------
fo_d = [dict(cpb=r[0], faixa=r[1], nac=r[2], susp=r[3], mes=r[6], pub_sem1=r[16], salas_sem1=r[17], frac=r[18]) for r in fo]
def sel(base, susp_ok, faixa, nac):
    return [r for r in base if (susp_ok or not r["susp"]) and r["nac"] == nac and (faixa == "todas" or r["faixa"] == faixa)]
def quart(x):
    x = np.asarray([v for v in x if v is not None], dtype=float)
    return (np.nan, np.nan, np.nan) if len(x) == 0 else tuple(float(v) for v in np.percentile(x, [50, 25, 75]))
def chk(med_calc, med_csv, lab):
    assert (med_csv is None and np.isnan(med_calc)) or abs(med_calc - med_csv) < 1e-5, (lab, med_calc, med_csv)
GRP = {"nacional": True, "estrangeiro": False}
COLS = ["pergunta", "medida", "recorte", "faixa", "grupo", "mediana", "q1", "q3", "n", "diferenca", "ic_inf", "ic_sup", "com_suspeitos"]
res = []
# p01
for r in read_exp("p01_primeira_semana.csv"):
    cs = r["versao"] == "com suspeitos"
    for g, sufx in (("nacional", "nacionais"), ("estrangeiro", "estrangeiras")):
        res.append(["p01", "fracao_publico_semana_estreia", "", r["faixa_tamanho"], g, r[f"mediana_{sufx}"], r[f"q1_{sufx}"], r[f"q3_{sufx}"],
                    int(r[f"n_{sufx}"]), None, None, None, cs])
    res.append(["p01", "fracao_publico_semana_estreia", "", r["faixa_tamanho"], "nacional − estrangeiro", None, None, None, None,
                r["dif_medianas_nac_menos_estr"], r["ic95_inf_bootstrap"], r["ic95_sup_bootstrap"], cs])
# p07
for r in read_exp("p07_salas_estreia.csv"):
    cs = r["versao"] == "com suspeitos"; x = sel(fo_d, cs, r["faixa_tamanho"], GRP[r["grupo"]])
    assert len(x) == r["n_obras"]
    for med, campo, ci in (("max_salas_semana_estreia", "salas_sem1", ("ic95_inf", "ic95_sup")),
                           ("publico_semana_estreia", "pub_sem1", ("ic95_inf_publico", "ic95_sup_publico"))):
        m, q1, q3 = quart([o[campo] for o in x]); col = "mediana_max_salas_semana_estreia" if campo == "salas_sem1" else "mediana_publico_semana_estreia"
        chk(m, r[col], ("p07", r))
        res.append(["p07", med, "", r["faixa_tamanho"], r["grupo"], r[col], q1, q3, len(x), None, r[ci[0]], r[ci[1]], cs])
# p08
for r in read_exp("p08_vida_util.csv"):
    lim = int(r["limite_dias"]); cs = r["versao"] == "com suspeitos"
    x = [dict(o, **vida[(lim, o["cpb"])]) for o in sel(fo_d, cs, r["faixa_tamanho"], GRP[r["grupo"]])]
    x = [o for o in x if o["universo_p08"]]
    assert len(x) == r["n_obras"]
    for med, campo, ncol, mcol, i1, i2 in (("semanas_em_cartaz", "semanas", "n_obras", "mediana_semanas", "ic95_inf_semanas", "ic95_sup_semanas"),
                                           ("queda_semanal", "queda_med", "n_com_queda_calculavel", "mediana_queda_semanal", "ic95_inf_queda", "ic95_sup_queda"),
                                           ("queda_semana1_para_2", "queda12", "n_com_semana2", "mediana_queda_semana1_para_2", "ic95_inf_queda12", "ic95_sup_queda12")):
        vals = [o[campo] for o in x if o[campo] is not None]; assert len(vals) == r[ncol]
        m, q1, q3 = quart(vals); chk(m, r[mcol], ("p08", med, r))
        res.append(["p08", med, f"limite {lim} dias", r["faixa_tamanho"], r["grupo"], r[mcol], q1, q3, len(vals), None, r[i1], r[i2], cs])
# p09
for r in read_exp("p09_sazonalidade.csv"):
    cs = r["versao"] == "com suspeitos"; p = r["mes_estreia"]
    if p == "férias (jul+dez)": f = lambda o: o["mes"] in (7, 12)
    elif p == "fora das férias": f = lambda o: o["mes"] not in (7, 12)
    else: mm = int(p[:2]); f = lambda o, mm=mm: o["mes"] == mm
    x = [o["pub_sem1"] for o in sel(fo_d, cs, r["faixa_tamanho"], GRP[r["grupo"]]) if f(o)]
    assert len(x) == r["n_obras"]
    m, q1, q3 = quart(x); chk(m, r["mediana_publico_semana_estreia"], ("p09", r))
    res.append(["p09", "publico_semana_estreia", p, r["faixa_tamanho"], r["grupo"], r["mediana_publico_semana_estreia"], q1, q3, len(x),
                None, r["ic95_inf"], r["ic95_sup"], cs])
cont["resultados_estatisticos"] = write("resultados_estatisticos.csv", COLS, res)
print(cont)
