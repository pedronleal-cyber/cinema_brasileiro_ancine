import duckdb, os, sys, csv, zlib
import numpy as np
from scipy.stats import spearmanr

proj = sys.argv[1]
con = duckdb.connect(os.path.join(proj, "bilheteria.duckdb"), read_only=True)
exp = os.path.join(proj, "exportacao")
def one(s): return con.execute(s).fetchone()[0]
def br(n, d=0):
    if isinstance(n, int): return f"{n:,}".replace(",", ".")
    s = f"{n:,.{d}f}"; return s.replace(",", "X").replace(".", ",").replace("X", ".")
def sg(x, d=2): return ("+" if x > 0 else "") + br(x, d)
def write_csv(name, cols, rows):
    def fmt(v):
        if v is None: return ""
        if isinstance(v, (bool, np.bool_)): return "true" if v else "false"
        if isinstance(v, (float, np.floating)):
            return "" if np.isnan(v) else repr(round(float(v), 6)).replace(".", ",")
        return str(v)
    with open(os.path.join(exp, name), "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter=";", lineterminator=chr(10)); w.writerow(cols)
        w.writerows([[fmt(x) for x in r] for r in rows])
    return len(rows)

B, SEED0 = 10000, 20261113
def seed(label): return SEED0 + zlib.crc32(label.encode("utf-8")) % 1_000_000
def boot_ci(x, label, stat="median", min_n=5):
    """IC 95% percentil. stat: median | mean. Retorna (ponto, inf, sup, semente)."""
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

VERSOES = [("com suspeitos", lambda r: True), ("sem suspeitos", lambda r: not r["susp"])]
FAIXAS = ["pequeno", "médio", "grande"]
GRUPOS = [("nacional", True), ("estrangeiro", False)]

# =================== PARTE A: 5g ===================
y = {r[0]: r[1:] for r in con.execute("""
  SELECT year(data_exibicao), sum(publico) FILTER (o.flag_nacional), sum(publico) FILTER (o.tipo_codigo = 'E')
  FROM sessao s JOIN obra o USING (cpb_roe) WHERE year(data_exibicao) IN (2019, 2024) GROUP BY 1""").fetchall()}
vn = 100 * (y[2024][0] / y[2019][0] - 1); ve = 100 * (y[2024][1] / y[2019][1] - 1)
OFN, OFE = -47.5, -26.7
path = os.path.join(proj, "conferencia.md")
txt = open(path, encoding="utf-8").read()
assert "## 5. Conferência externa" in txt
ja_tem_5g = "### 5g." in txt
A = ["", "### 5g. Público de 2024 contra 2019 (só 2019, não a média)\n",
     "Variação = público 2024 / público 2019 − 1. Nacional = obras B; estrangeiro = obras E; genéricos (G) fora. Índice = público 2024 / público 2019.\n",
     "| Grupo | Público 2019 (nosso) | Público 2024 (nosso) | Índice 2024/2019 (nosso) | Variação (nosso) | Variação (informe) | Diferença (p.p.) |",
     "|---|---|---|---|---|---|---|",
     f"| Nacionais | {br(y[2019][0])} | {br(y[2024][0])} | {br(y[2024][0]/y[2019][0], 4)} | {sg(vn)}% | {sg(OFN, 1)}% | {sg(vn - OFN)} |",
     f"| Estrangeiros | {br(y[2019][1])} | {br(y[2024][1])} | {br(y[2024][1]/y[2019][1], 4)} | {sg(ve)}% | {sg(OFE, 1)}% | {sg(ve - OFE)} |", ""]
if not ja_tem_5g:
    open(path, "a", encoding="utf-8").write("\n".join(A))

# =================== PARTE B2: p01_distribuicao ===================
rows = con.execute("""
  SELECT f.cpb_roe, f.nome_exibicao, f.faixa_tamanho, f.flag_nacional, f.flag_suspeita_codigo, f.semana_estreia_inicio,
         f.publico_cp, coalesce(sum(s.publico), 0) AS publico_semana_estreia
  FROM vw_final_lancamento f
  LEFT JOIN sessao s ON s.cpb_roe = f.cpb_roe AND s.data_exibicao BETWEEN f.semana_estreia_inicio AND f.semana_estreia_fim
  GROUP BY ALL ORDER BY f.faixa_tamanho, f.flag_nacional DESC, f.cpb_roe""").fetchall()
n_f = one("SELECT count(*) FROM vw_final_lancamento")
assert len(rows) == n_f
dist = [list(r) + [(r[7] / r[6]) if r[6] > 0 else None] for r in rows]
nd = write_csv("p01_distribuicao.csv",
               ["cpb_roe", "nome_exibicao", "faixa_tamanho", "flag_nacional", "flag_suspeita_codigo", "semana_estreia_inicio",
                "publico_corrida_principal", "publico_semana_estreia", "fracao_semana_estreia"], dist)
# confere com p01_primeira_semana (mediana nacional médio, com suspeitos)
chk = np.median([d[8] for d in dist if d[2] == "médio" and d[3] and d[8] is not None])
assert abs(chk - 0.474445) < 1e-6, chk

# =================== base comum: semana de estreia ===================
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

def fetch(sql):
    cur = con.execute(sql); cols = [d[0] for d in cur.description]
    return [dict(zip(cols, r)) for r in cur.fetchall()]

# =================== PARTE B3: pergunta 7 ===================
base7 = fetch("SELECT * FROM sem1 ORDER BY cpb_roe")  # 16/11/2026: ordem fixa -> bootstrap reprodutível
rows7 = []
for vname, vf in VERSOES:
    for fx in FAIXAS + ["todas"]:
        for gname, gnac in GRUPOS:
            sel = [r for r in base7 if vf(r) and r["nac"] == gnac and (fx == "todas" or r["faixa"] == fx)]
            ok = [r for r in sel if r["pub_sem1"] > 0 and r["salas_sem1"] > 0]
            lab = f"p07|{vname}|{fx}|{gname}"
            ms = boot_ci([r["salas_sem1"] for r in sel], lab + "|salas")
            mp = boot_ci([r["pub_sem1"] for r in sel], lab + "|pub")
            ls = np.log([r["salas_sem1"] for r in ok]); lp = np.log([r["pub_sem1"] for r in ok])
            if len(ok) >= 5 and np.ptp(ls) > 0:
                slope = float(np.cov(ls, lp, bias=True)[0, 1] / np.var(ls))
                r_p = float(np.corrcoef(ls, lp)[0, 1]); rho = float(spearmanr(ls, lp).statistic)
                s = seed(lab + "|slope"); rng = np.random.default_rng(s)
                idx = rng.integers(0, len(ok), size=(B, len(ok)))
                X, Y = ls[idx], lp[idx]
                xm, ym = X.mean(1, keepdims=True), Y.mean(1, keepdims=True)
                vx = ((X - xm) ** 2).mean(1)
                bs = np.where(vx > 0, ((X - xm) * (Y - ym)).mean(1) / np.where(vx > 0, vx, 1), np.nan)
                slo, shi = np.nanpercentile(bs, [2.5, 97.5])
                rh = np.array([spearmanr(X[i], Y[i]).statistic for i in range(0, B, 10)])  # 1.000 reamostras para Spearman
                rlo, rhi = np.nanpercentile(rh, [2.5, 97.5])
            else:
                slope = r_p = rho = slo = shi = rlo = rhi = np.nan; s = None
            rows7.append([vname, fx, gname, len(sel), len(sel) - len(ok), *ms[:3], *mp[:3], slope, slo, shi, r_p, rho, rlo, rhi, B, s])
cols7 = ["versao", "faixa_tamanho", "grupo", "n_obras", "n_fora_do_log_publico_ou_salas_zero",
         "mediana_max_salas_semana_estreia", "ic95_inf", "ic95_sup",
         "mediana_publico_semana_estreia", "ic95_inf_publico", "ic95_sup_publico",
         "inclinacao_log_publico_por_log_salas", "ic95_inf_inclinacao", "ic95_sup_inclinacao",
         "pearson_log_log", "spearman", "ic95_inf_spearman", "ic95_sup_spearman", "reamostragens", "semente_inclinacao"]
n7 = write_csv("p07_salas_estreia.csv", cols7, rows7)

# =================== PARTE B3: pergunta 9 ===================
MESES = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]
base9 = fetch("SELECT *, month(est) AS mes FROM sem1 ORDER BY cpb_roe")
rows9 = []
for vname, vf in VERSOES:
    for fx in FAIXAS:
        for gname, gnac in GRUPOS:
            sel = [r for r in base9 if vf(r) and r["nac"] == gnac and r["faixa"] == fx]
            periodos = [(f"{m:02d}-{MESES[m-1]}", lambda r, m=m: r["mes"] == m) for m in range(1, 13)]
            periodos += [("férias (jul+dez)", lambda r: r["mes"] in (7, 12)), ("fora das férias", lambda r: r["mes"] not in (7, 12))]
            for pname, pf in periodos:
                x = [r["pub_sem1"] for r in sel if pf(r)]
                m = boot_ci(x, f"p09|{vname}|{fx}|{gname}|{pname}")
                rows9.append([vname, fx, gname, pname, len(x), *m])
n9 = write_csv("p09_sazonalidade.csv",
               ["versao", "faixa_tamanho", "grupo", "mes_estreia", "n_obras", "mediana_publico_semana_estreia", "ic95_inf", "ic95_sup", "semente"], rows9)

# =================== PARTE B3: pergunta 8 ===================
def corrida_sql(limite):
    return f"""
    WITH idx AS (SELECT data, row_number() OVER (ORDER BY data) AS i FROM calendario WHERE tem_dados),
    d AS (SELECT DISTINCT cpb_roe, data_exibicao AS dia FROM sessao WHERE cpb_roe IN (SELECT cpb_roe FROM sem1)),
    d2 AS (SELECT d.*, idx.i, lag(idx.i) OVER (PARTITION BY d.cpb_roe ORDER BY d.dia) AS prev_i FROM d JOIN idx ON idx.data = d.dia),
    d3 AS (SELECT *, CASE WHEN prev_i IS NULL OR i - prev_i - 1 > {limite} THEN 1 ELSE 0 END AS novo FROM d2),
    d4 AS (SELECT *, sum(novo) OVER (PARTITION BY cpb_roe ORDER BY dia ROWS UNBOUNDED PRECEDING) AS num_corrida FROM d3)
    SELECT cpb_roe, num_corrida, min(dia) AS data_inicio, max(dia) AS data_fim FROM d4 GROUP BY 1, 2"""
# o SQL acima é o mesmo da tabela corrida; confere em 28 dias
con.execute(f"CREATE TEMP TABLE c28chk AS {corrida_sql(28)}")
assert one("""SELECT count(*) FROM c28chk a FULL JOIN (SELECT * FROM corrida WHERE cpb_roe IN (SELECT cpb_roe FROM sem1)) b
              USING (cpb_roe, num_corrida) WHERE a.data_inicio IS DISTINCT FROM b.data_inicio OR a.data_fim IS DISTINCT FROM b.data_fim""") == 0

FILTRO8 = "(year(est) BETWEEN 2017 AND 2019 OR est BETWEEN DATE '2022-01-01' AND DATE '2026-09-30') AND NOT covid"
n8_base = one(f"SELECT count(*) FROM sem1 WHERE {FILTRO8}")
rows8 = []
for lim in [14, 28, 56]:
    con.execute(f"CREATE OR REPLACE TEMP TABLE cl AS {corrida_sql(lim)}")
    con.execute(f"""CREATE OR REPLACE TEMP TABLE b8 AS
        SELECT b.*, c.data_fim AS fim_l, ((c.data_fim - b.est) // 7 + 1)::INTEGER AS semanas
        FROM sem1 b JOIN cl c ON c.cpb_roe = b.cpb_roe AND b.ini BETWEEN c.data_inicio AND c.data_fim
        WHERE {FILTRO8}""")
    assert one("SELECT count(*) FROM b8") == n8_base
    assert one("SELECT count(*) FROM b8 WHERE semanas < 1") == 0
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
        for fx in FAIXAS:
            for gname, gnac in GRUPOS:
                sel = [r for r in base8 if vf(r) and r["nac"] == gnac and r["faixa"] == fx]
                lab = f"p08|{lim}|{vname}|{fx}|{gname}"
                ms = boot_ci([r["semanas"] for r in sel], lab + "|sem")
                qd = [r["queda_med"] for r in sel if r["queda_med"] is not None]
                mq = boot_ci(qd, lab + "|queda")
                q12 = [r["queda12"] for r in sel if r["queda12"] is not None]
                m12 = boot_ci(q12, lab + "|q12")
                ate2 = boot_ci([1.0 if r["semanas"] <= 2 else 0.0 for r in sel], lab + "|ate2", stat="mean")
                rows8.append([lim, vname, fx, gname, len(sel), *ms[:3], len(qd), *mq[:3], len(q12), *m12[:3], *ate2[:3], B, ms[3]])
cols8 = ["limite_dias", "versao", "faixa_tamanho", "grupo", "n_obras",
         "mediana_semanas", "ic95_inf_semanas", "ic95_sup_semanas",
         "n_com_queda_calculavel", "mediana_queda_semanal", "ic95_inf_queda", "ic95_sup_queda",
         "n_com_semana2", "mediana_queda_semana1_para_2", "ic95_inf_queda12", "ic95_sup_queda12",
         "fracao_sai_ate_2_semanas", "ic95_inf_fracao", "ic95_sup_fracao", "reamostragens", "semente_semanas"]
n8 = write_csv("p08_vida_util.csv", cols8, rows8)

with open(os.path.join(os.path.dirname(sys.argv[0]), "rodada_out.txt"), "w", encoding="utf-8") as fh:
    fh.write("\n".join(A) + "\n")
    fh.write(f"p01_distribuicao {nd} | p07 {n7} | p09 {n9} | p08 {n8} | base8 {n8_base}\n")
print("ok", nd, n7, n9, n8, n8_base)
