# Teste de sensibilidade (16/11/2026): perguntas 1 e 8 com a faixa grande dividida em
# grande 20-99, grande 100-299 e grande 300+ (mesma variável da faixa: max_salas_dia_cp).
# Pequeno e médio iguais. Mesma lógica e mesmo bootstrap de rodada.py.
# Uso: python sensibilidade_grande.py <pasta do projeto>
import duckdb, os, sys, csv, zlib
import numpy as np

proj = sys.argv[1]
con = duckdb.connect(os.path.join(proj, "bilheteria.duckdb"), read_only=True)
exp = os.path.join(proj, "exportacao")
def one(s): return con.execute(s).fetchone()[0]
def write_csv(name, cols, rows):
    def fmt(v):
        if v is None: return ""
        if isinstance(v, (bool, np.bool_)): return "true" if v else "false"
        if isinstance(v, (float, np.floating)):
            return "" if np.isnan(v) else repr(round(float(v), 6)).replace(".", ",")
        return str(v)
    with open(os.path.join(exp, name), "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter=";", lineterminator="\n"); w.writerow(cols)
        w.writerows([[fmt(x) for x in r] for r in rows])
    return len(rows)

B, SEED0 = 10000, 20261113
def seed(label): return SEED0 + zlib.crc32(label.encode("utf-8")) % 1_000_000
def boot_ci(x, label, stat="median", min_n=5):
    x = np.asarray(x, dtype=float)
    if len(x) == 0: return (np.nan, np.nan, np.nan, None)
    f = np.median if stat == "median" else np.mean
    pt = float(f(x))
    if len(x) < min_n: return (pt, np.nan, np.nan, None)
    s = seed(label); rng = np.random.default_rng(s)
    out = np.empty(B); step = max(1, 4_000_000 // len(x))
    for i in range(0, B, step):
        k = min(step, B - i)
        out[i:i+k] = f(rng.choice(x, size=(k, len(x)), replace=True), axis=1)
    lo, hi = np.percentile(out, [2.5, 97.5])
    return (pt, float(lo), float(hi), s)
def boot_diff(a, b, label):
    a = np.asarray(a, float); b = np.asarray(b, float)
    if len(a) < 5 or len(b) < 5: return (float(np.median(a) - np.median(b)) if len(a) and len(b) else np.nan, np.nan, np.nan, None)
    s = seed(label); rng = np.random.default_rng(s)
    ma = np.median(rng.choice(a, size=(B, len(a)), replace=True), axis=1)
    mb = np.median(rng.choice(b, size=(B, len(b)), replace=True), axis=1)
    lo, hi = np.percentile(ma - mb, [2.5, 97.5])
    return (float(np.median(a) - np.median(b)), float(lo), float(hi), s)

VERSOES = [("com suspeitos", lambda r: True), ("sem suspeitos", lambda r: not r["susp"])]
SUB = ["pequeno", "médio", "grande 20-99", "grande 100-299", "grande 300+"]
GRUPOS = [("nacional", True), ("estrangeiro", False)]
FX = """CASE WHEN f.faixa_tamanho <> 'grande' THEN f.faixa_tamanho
             WHEN f.max_salas_dia_cp < 100 THEN 'grande 20-99'
             WHEN f.max_salas_dia_cp < 300 THEN 'grande 100-299' ELSE 'grande 300+' END"""
assert one("SELECT count(*) FROM vw_final_lancamento WHERE faixa_tamanho = 'grande' AND max_salas_dia_cp < 20") == 0

con.execute(f"""CREATE TEMP TABLE sem1 AS
  WITH sd AS (
      SELECT f.cpb_roe, s.data_exibicao, sum(s.publico) pub
      FROM vw_final_lancamento f JOIN sessao s ON s.cpb_roe = f.cpb_roe
       AND s.data_exibicao BETWEEN f.semana_estreia_inicio AND f.semana_estreia_fim
      GROUP BY 1, 2)
  SELECT f.cpb_roe, f.flag_nacional AS nac, {FX} AS faixa, f.flag_suspeita_codigo AS susp,
         f.semana_estreia_inicio AS est, f.inicio_corrida_principal AS ini, f.flag_em_cartaz_covid AS covid,
         f.publico_cp, coalesce(sum(sd.pub), 0) AS pub_sem1
  FROM vw_final_lancamento f LEFT JOIN sd USING (cpb_roe) GROUP BY ALL""")
def fetch(sql):
    cur = con.execute(sql); cols = [d[0] for d in cur.description]
    return [dict(zip(cols, r)) for r in cur.fetchall()]

# ---------- contagem por subfaixa ----------
cont = con.execute("""SELECT faixa, count(*) FILTER (nac), count(*) FILTER (nac AND NOT susp), count(*) FILTER (NOT nac)
                      FROM sem1 GROUP BY 1""").fetchall()
cont = {r[0]: r[1:] for r in cont}
write_csv("sens_grande_contagem.csv", ["subfaixa", "nacionais", "nacionais_sem_suspeitos", "estrangeiras"],
          [[s, *cont[s]] for s in SUB])

# ---------- pergunta 1 ----------
base1 = [r for r in fetch("SELECT * FROM sem1 ORDER BY cpb_roe") if r["publico_cp"] > 0]
for r in base1: r["frac"] = r["pub_sem1"] / r["publico_cp"]
rows1 = []
for vname, vf in VERSOES:
    for fx in SUB:
        g = {}
        for gname, gnac in GRUPOS:
            x = [r["frac"] for r in base1 if vf(r) and r["nac"] == gnac and r["faixa"] == fx]
            g[gname] = x
            m = boot_ci(x, f"sens|p01|{vname}|{fx}|{gname}")
            rows1.append([vname, fx, gname, len(x), *m[:3], None, None, None, m[3]])
        d = boot_diff(g["nacional"], g["estrangeiro"], f"sens|p01|{vname}|{fx}|dif")
        rows1.append([vname, fx, "nacional − estrangeiro", None, None, None, None, *d[:3], d[3]])
# confere pequeno e médio com p01_primeira_semana
p01 = {(r["versao"], r["faixa_tamanho"]): r for r in csv.DictReader(open(os.path.join(exp, "p01_primeira_semana.csv"), encoding="utf-8"), delimiter=";")}
for r in rows1:
    if r[1] in ("pequeno", "médio") and r[2] in ("nacional", "estrangeiro"):
        o = p01[(r[0], r[1])]; suf = "nacionais" if r[2] == "nacional" else "estrangeiras"
        assert int(o[f"n_{suf}"]) == r[3] and abs(float(o[f"mediana_{suf}"].replace(",", ".")) - r[4]) < 1e-5, r
write_csv("sens_grande_p01.csv", ["versao", "subfaixa", "grupo", "n_obras", "mediana_fracao_semana_estreia", "ic95_inf", "ic95_sup",
                                  "dif_medianas_nac_menos_estr", "ic95_inf_dif", "ic95_sup_dif", "semente"], rows1)

# ---------- pergunta 8 ----------
def corrida_sql(limite):
    return f"""
    WITH idx AS (SELECT data, row_number() OVER (ORDER BY data) AS i FROM calendario WHERE tem_dados),
    d AS (SELECT DISTINCT cpb_roe, data_exibicao AS dia FROM sessao WHERE cpb_roe IN (SELECT cpb_roe FROM sem1)),
    d2 AS (SELECT d.*, idx.i, lag(idx.i) OVER (PARTITION BY d.cpb_roe ORDER BY d.dia) AS prev_i FROM d JOIN idx ON idx.data = d.dia),
    d3 AS (SELECT *, CASE WHEN prev_i IS NULL OR i - prev_i - 1 > {limite} THEN 1 ELSE 0 END AS novo FROM d2),
    d4 AS (SELECT *, sum(novo) OVER (PARTITION BY cpb_roe ORDER BY dia ROWS UNBOUNDED PRECEDING) AS num_corrida FROM d3)
    SELECT cpb_roe, num_corrida, min(dia) AS data_inicio, max(dia) AS data_fim FROM d4 GROUP BY 1, 2"""
FILTRO8 = "(year(est) BETWEEN 2017 AND 2019 OR est BETWEEN DATE '2022-01-01' AND DATE '2026-09-30') AND NOT covid"
p08 = {(r["limite_dias"], r["versao"], r["faixa_tamanho"], r["grupo"]): r
       for r in csv.DictReader(open(os.path.join(exp, "p08_vida_util.csv"), encoding="utf-8"), delimiter=";")}
rows8 = []
for lim in [14, 28, 56]:
    con.execute(f"CREATE OR REPLACE TEMP TABLE cl AS {corrida_sql(lim)}")
    con.execute(f"""CREATE OR REPLACE TEMP TABLE b8 AS
        SELECT b.*, c.data_fim AS fim_l, ((c.data_fim - b.est) // 7 + 1)::INTEGER AS semanas
        FROM sem1 b JOIN cl c ON c.cpb_roe = b.cpb_roe AND b.ini BETWEEN c.data_inicio AND c.data_fim WHERE {FILTRO8}""")
    assert one("SELECT count(*) FROM b8") == 3837
    wk = {}
    for cpb, k, p in con.execute("""SELECT b.cpb_roe, ((s.data_exibicao - b.est) // 7 + 1)::INTEGER, sum(s.publico)
                                    FROM b8 b JOIN sessao s ON s.cpb_roe = b.cpb_roe AND s.data_exibicao BETWEEN b.est AND b.fim_l
                                    GROUP BY 1, 2""").fetchall():
        wk.setdefault(cpb, {})[k] = p
    base8 = fetch("SELECT * FROM b8 ORDER BY cpb_roe")
    for r in base8:
        w = [wk.get(r["cpb_roe"], {}).get(k, 0) for k in range(1, r["semanas"] + 1)]
        drops = [1 - w[k+1] / w[k] for k in range(len(w) - 1) if w[k] > 0]
        r["queda_med"] = float(np.median(drops)) if drops else None
        r["queda12"] = (1 - w[1] / w[0]) if len(w) >= 2 and w[0] > 0 else None
    for vname, vf in VERSOES:
        for fx in SUB:
            for gname, gnac in GRUPOS:
                sel = [r for r in base8 if vf(r) and r["nac"] == gnac and r["faixa"] == fx]
                lab = f"sens|p08|{lim}|{vname}|{fx}|{gname}"
                ms = boot_ci([r["semanas"] for r in sel], lab + "|sem")
                qd = [r["queda_med"] for r in sel if r["queda_med"] is not None]; mq = boot_ci(qd, lab + "|queda")
                q12 = [r["queda12"] for r in sel if r["queda12"] is not None]; m12 = boot_ci(q12, lab + "|q12")
                if fx in ("pequeno", "médio"):
                    o = p08[(str(lim), vname, fx, gname)]
                    assert int(o["n_obras"]) == len(sel) and abs(float(o["mediana_semanas"].replace(",", ".")) - ms[0]) < 1e-9
                    assert abs(float(o["mediana_queda_semanal"].replace(",", ".")) - mq[0]) < 1e-5
                rows8.append([lim, vname, fx, gname, len(sel), *ms[:3], len(qd), *mq[:3], len(q12), *m12[:3], B, ms[3]])
write_csv("sens_grande_p08.csv",
          ["limite_dias", "versao", "subfaixa", "grupo", "n_obras", "mediana_semanas", "ic95_inf_semanas", "ic95_sup_semanas",
           "n_com_queda_calculavel", "mediana_queda_semanal", "ic95_inf_queda", "ic95_sup_queda",
           "n_com_semana2", "mediana_queda_semana1_para_2", "ic95_inf_queda12", "ic95_sup_queda12", "reamostragens", "semente_semanas"], rows8)
print("ok", cont)
