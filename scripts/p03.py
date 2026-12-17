# Pergunta 3: o que o top 10% nacional (por público total) tem em comum, contra os demais nacionais.
# Sensibilidade: top 5% e top 20%. Não usa a marcação de animação. Base: vw_final_lancamento (nacionais).
# Variáveis da pergunta 2: salas na estreia, mês de estreia, áudio (dublado), 3D, exibidor.
# Uso: python p03.py <pasta do projeto>
import duckdb, os, sys, csv, zlib, math
import numpy as np

proj = sys.argv[1]
con = duckdb.connect(os.path.join(proj, "bilheteria.duckdb"), read_only=True)
exp = os.path.join(proj, "exportacao")
def one(s): return con.execute(s).fetchall()[0][0]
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
def boot_diff(a, b, label, stat):
    """Diferença (top − demais) da mediana ou da média, IC 95% percentil, reamostragem independente nos dois grupos."""
    f = np.median if stat == "mediana" else np.mean
    a = np.asarray(a, float); b = np.asarray(b, float)
    pt = float(f(a) - f(b)) if len(a) and len(b) else np.nan
    if len(a) < 5 or len(b) < 5: return pt, np.nan, np.nan, None
    s = seed(label); rng = np.random.default_rng(s)
    def bs(x):
        out = np.empty(B); step = max(1, 4_000_000 // len(x))
        for i in range(0, B, step):
            k = min(step, B - i); out[i:i+k] = f(rng.choice(x, size=(k, len(x)), replace=True), axis=1)
        return out
    lo, hi = np.percentile(bs(a) - bs(b), [2.5, 97.5])
    return pt, float(lo), float(hi), s

# ---------- base por obra ----------
con.execute("""CREATE TEMP TABLE ses AS
  SELECT f.cpb_roe, s.data_exibicao, s.registro_sala, s.publico, s.AUDIO = 'DUBLADO' AS dub, s.TIPO_PROJECAO = '3D' AS d3,
         coalesce('G' || e.registro_grupo_exibidor, 'E' || x.registro_exibidor) AS grupo_exib,
         s.data_exibicao BETWEEN f.semana_estreia_inicio AND f.semana_estreia_fim AS na_estreia
  FROM vw_final_lancamento f
  JOIN sessao s ON s.cpb_roe = f.cpb_roe AND s.data_exibicao BETWEEN f.inicio_corrida_principal AND f.fim_corrida_principal
  JOIN sala x USING (registro_sala) JOIN exibidor e USING (registro_exibidor)
  WHERE f.flag_nacional""")
# 5 maiores grupos exibidores do mercado (público total em vw_analise, 2017 a 04/11/2026; exibidor sem grupo conta sozinho)
# 16/11/2026: razão social de exemplo = a do exibidor de maior público no grupo (antes any_value, que variava entre execuções)
top5 = con.execute("""WITH ex AS (SELECT coalesce('G' || e.registro_grupo_exibidor, 'E' || x.registro_exibidor) g, e.registro_exibidor, e.razao_social, sum(v.publico) pe
                 FROM vw_analise v JOIN sala x USING (registro_sala) JOIN exibidor e USING (registro_exibidor) GROUP BY 1, 2, 3)
  SELECT g, arg_max(razao_social, (pe, -registro_exibidor)), sum(pe) p FROM ex GROUP BY 1 ORDER BY p DESC LIMIT 5""").fetchall()
con.execute("CREATE TEMP TABLE top5 (g VARCHAR)"); con.executemany("INSERT INTO top5 VALUES (?)", [(t[0],) for t in top5])
con.execute("""CREATE TEMP TABLE base AS
  WITH sd AS (SELECT cpb_roe, data_exibicao, count(DISTINCT registro_sala) salas FROM ses WHERE na_estreia GROUP BY 1, 2),
  sal AS (SELECT cpb_roe, max(salas) AS salas_estreia FROM sd GROUP BY 1),
  ge AS (SELECT cpb_roe, grupo_exib, sum(publico) p FROM ses GROUP BY 1, 2),
  gx AS (SELECT cpb_roe, count(*) AS grupos_exibidores, max(p) / nullif(sum(p), 0) AS fr_maior_grupo,
                coalesce(sum(p) FILTER (grupo_exib IN (SELECT g FROM top5)), 0) / nullif(sum(p), 0) AS fr_top5_mercado
         FROM ge GROUP BY 1),
  au AS (SELECT cpb_roe, coalesce(sum(publico) FILTER (dub), 0) / nullif(sum(publico), 0) AS fr_dublado,
                coalesce(sum(publico) FILTER (d3), 0) / nullif(sum(publico), 0) AS fr_3d,
                bool_or(dub) AS tem_dublado, bool_or(d3) AS tem_3d FROM ses GROUP BY 1)
  SELECT f.cpb_roe, f.nome_exibicao, f.flag_suspeita_codigo AS susp, f.faixa_tamanho AS faixa, f.publico_total,
         month(f.semana_estreia_inicio) AS mes, month(f.semana_estreia_inicio) IN (7, 12) AS ferias,
         coalesce(sal.salas_estreia, 0) AS salas_estreia,
         au.fr_dublado, au.fr_3d, coalesce(au.tem_dublado, false) AS tem_dublado, coalesce(au.tem_3d, false) AS tem_3d,
         gx.grupos_exibidores, gx.fr_maior_grupo, gx.fr_top5_mercado
  FROM vw_final_lancamento f LEFT JOIN sal USING (cpb_roe) LEFT JOIN gx USING (cpb_roe) LEFT JOIN au USING (cpb_roe)
  WHERE f.flag_nacional""")
assert one("SELECT count(*) FROM base") == 1660
assert one("SELECT count(*) FROM base WHERE fr_dublado IS NULL OR fr_3d IS NULL OR fr_top5_mercado IS NULL") == one("SELECT count(*) FROM vw_final_lancamento WHERE flag_nacional AND publico_cp = 0")
# salas na estreia confere com fato_obra (mesma regra da p07)
assert one("""SELECT count(*) FROM base b JOIN (SELECT cpb_roe, max_salas_semana_estreia FROM read_csv('""" +
           os.path.join(proj, "painel", "fato_obra.csv").replace("\\", "/") +
           """', delim=';', header=true)) p USING (cpb_roe) WHERE p.max_salas_semana_estreia <> b.salas_estreia""") == 0
cur = con.execute("SELECT * FROM base ORDER BY cpb_roe"); cols = [d[0] for d in cur.description]
obras = [dict(zip(cols, r)) for r in cur.fetchall()]

VARS = [  # (variavel, campo, estatistica, descrição)
    ("salas_na_estreia", "salas_estreia", "mediana", "máximo de salas num dia da semana de estreia"),
    ("estreia_nas_ferias", "ferias", "proporcao", "estreia em julho ou dezembro"),
    ("fracao_publico_dublado", "fr_dublado", "mediana", "fração do público da corrida principal em sessões dubladas"),
    ("fracao_publico_dublado", "fr_dublado", "media", ""),
    ("tem_sessao_dublada", "tem_dublado", "proporcao", "alguma sessão dublada na corrida principal"),
    ("fracao_publico_3d", "fr_3d", "media", "fração do público da corrida principal em sessões 3D"),
    ("tem_sessao_3d", "tem_3d", "proporcao", "alguma sessão 3D na corrida principal"),
    ("grupos_exibidores", "grupos_exibidores", "mediana", "grupos exibidores distintos na corrida principal"),
    ("fracao_maior_grupo_exibidor", "fr_maior_grupo", "mediana", "fração do público no grupo exibidor que mais exibiu a obra"),
    ("fracao_top5_grupos_mercado", "fr_top5_mercado", "mediana", "fração do público nos 5 maiores grupos exibidores do mercado"),
]
CORTES = [(0.05, "top 5%"), (0.10, "top 10%"), (0.20, "top 20%")]
VERSOES = [("com suspeitos", lambda o: True), ("sem suspeitos", lambda o: not o["susp"])]

rows, rows_mes, rows_fx, rows_top = [], [], [], []
for vname, vf in VERSOES:
    univ = sorted([o for o in obras if vf(o)], key=lambda o: (-o["publico_total"], o["cpb_roe"]))
    for pc, cname in CORTES:
        k = math.ceil(pc * len(univ)); top = univ[:k]; resto = univ[k:]
        corte_pub = top[-1]["publico_total"]
        comps = [("demais nacionais", resto), ("demais nacionais da faixa grande", [o for o in resto if o["faixa"] == "grande"])]
        if cname == "top 10%":
            for i, o in enumerate(top, 1): rows_top.append([vname, i, o["cpb_roe"], o["nome_exibicao"], o["publico_total"], o["faixa"]])
        for comp, dem in comps:
            for var, campo, stat, desc in VARS:
                a = [float(o[campo]) for o in top if o[campo] is not None]
                b = [float(o[campo]) for o in dem if o[campo] is not None]
                f = np.median if stat == "mediana" else np.mean
                d = boot_diff(a, b, f"p03|{vname}|{cname}|{comp}|{var}|{stat}", "mediana" if stat == "mediana" else "media")
                qa = np.percentile(a, [25, 75]) if stat == "mediana" and a else (np.nan, np.nan)
                qb = np.percentile(b, [25, 75]) if stat == "mediana" and b else (np.nan, np.nan)
                rows.append([cname, vname, comp, k, corte_pub, var, stat, len(a), float(f(a)) if a else np.nan, *qa,
                             len(b), float(f(b)) if b else np.nan, *qb, *d])
        for grp, sel in (("top", top), ("demais nacionais", resto)):
            for m in range(1, 13):
                n = sum(1 for o in sel if o["mes"] == m); rows_mes.append([cname, vname, grp, m, n, n / len(sel)])
            for fx in ("pequeno", "médio", "grande"):
                n = sum(1 for o in sel if o["faixa"] == fx); rows_fx.append([cname, vname, grp, fx, n, n / len(sel)])

c1 = write_csv("p03_top_vs_demais.csv",
    ["corte", "versao", "comparacao", "n_top", "publico_total_minimo_no_top", "variavel", "estatistica",
     "n_top_validos", "valor_top", "q1_top", "q3_top", "n_demais", "valor_demais", "q1_demais", "q3_demais",
     "diferenca_top_menos_demais", "ic95_inf", "ic95_sup", "semente"], rows)
c2 = write_csv("p03_mes_estreia.csv", ["corte", "versao", "grupo", "mes_estreia", "n_obras", "fracao_obras"], rows_mes)
c3 = write_csv("p03_faixa.csv", ["corte", "versao", "grupo", "faixa_tamanho", "n_obras", "fracao_obras"], rows_fx)
c4 = write_csv("p03_top10_obras.csv", ["versao", "posicao", "cpb_roe", "nome_exibicao", "publico_total", "faixa_tamanho"], rows_top)
write_csv("p03_top5_grupos_exibidores.csv", ["grupo_exibidor", "razao_social_exemplo", "publico_2017_2026"], top5)
print(c1, c2, c3, c4, top5)
