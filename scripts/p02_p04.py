# Pergunta 2 (descritiva): animações nacionais (tipo_obra_final = animacao) contra as demais nacionais lançadas,
# só estreias de 2017-2023 com par na listagem ANCINE. Medianas e proporções com IC 95% por bootstrap.
# Pergunta 4: as 5 animações nacionais de maior público total (todos os nacionais lançados; decisão 10).
# Uso: python p02_p04.py <pasta do projeto>
import duckdb, os, sys, csv, zlib
import numpy as np
proj = sys.argv[1]
con = duckdb.connect(os.path.join(proj, "bilheteria.duckdb"), read_only=True)
exp = os.path.join(proj, "exportacao")
def one(s): return con.execute(s).fetchall()[0][0]
def write_csv(name, cols, rows):
    def fmt(v):
        if v is None: return ""
        if isinstance(v, (bool, np.bool_)): return "true" if v else "false"
        if isinstance(v, (float, np.floating)): return "" if np.isnan(v) else repr(round(float(v), 6)).replace(".", ",")
        return str(v)
    with open(os.path.join(exp, name), "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter=";", lineterminator="\n"); w.writerow(cols); w.writerows([[fmt(x) for x in r] for r in rows])
B, SEED0 = 10000, 20261113
def seed(label): return SEED0 + zlib.crc32(label.encode("utf-8")) % 1_000_000
def boot(x, label, f):
    x = np.asarray(x, float); s = seed(label); rng = np.random.default_rng(s)
    return f(rng.choice(x, size=(B, len(x)), replace=True), axis=1), s

fo = os.path.join(proj, "painel", "fato_obra.csv").replace("\\", "/")
con.execute(f"""CREATE TEMP TABLE b AS
  SELECT f.cpb_roe, f.nome_exibicao, f.tipo_obra_final = 'animacao' AS anim, f.flag_suspeita_codigo AS susp, f.faixa_tamanho AS faixa,
         month(f.semana_estreia_inicio) AS mes, month(f.semana_estreia_inicio) IN (7, 12) AS ferias,
         p.max_salas_semana_estreia AS salas, f.publico_total::BIGINT AS publico_total
  FROM vw_final_lancamento f JOIN listagem_ancine l ON l.cpb_roe = f.cpb_roe AND l.cpb_roe_valido
  JOIN read_csv('{fo}', delim=';', header=true) p ON p.cpb_roe = f.cpb_roe
  WHERE f.flag_nacional AND year(f.semana_estreia_inicio) BETWEEN 2017 AND 2023 ORDER BY f.cpb_roe""")
assert one("SELECT count(*) FROM b") == 967 and one("SELECT count(*) FILTER (anim) FROM b") == 23
cur = con.execute("SELECT * FROM b ORDER BY cpb_roe"); cols = [d[0] for d in cur.description]
obras = [dict(zip(cols, r)) for r in cur.fetchall()]
rows, rows_cat = [], []
for vname, vf in (("com suspeitos", lambda o: True), ("sem suspeitos", lambda o: not o["susp"])):
    A = [o for o in obras if vf(o) and o["anim"]]; D = [o for o in obras if vf(o) and not o["anim"]]
    for var, campo, stat in (("salas_na_estreia", "salas", "mediana"), ("publico_total", "publico_total", "mediana"),
                             ("estreia_nas_ferias", "ferias", "proporcao")):
        f = np.median if stat == "mediana" else np.mean
        a = [float(o[campo]) for o in A]; d = [float(o[campo]) for o in D]
        lab = f"p02|{vname}|{var}"
        ba, sa = boot(a, lab + "|anim", f); bd, sd = boot(d, lab + "|demais", f)
        qa = np.percentile(a, [25, 75]) if stat == "mediana" else (np.nan, np.nan)
        qd = np.percentile(d, [25, 75]) if stat == "mediana" else (np.nan, np.nan)
        rows.append([vname, var, stat, len(a), float(f(a)), *np.percentile(ba, [2.5, 97.5]), *qa,
                     len(d), float(f(d)), *np.percentile(bd, [2.5, 97.5]), *qd,
                     float(f(a) - f(d)), *np.percentile(ba - bd, [2.5, 97.5]), sa])
    for grp, sel in (("animacao", A), ("demais nacionais", D)):
        for fx in ("pequeno", "médio", "grande"):
            n = sum(o["faixa"] == fx for o in sel); rows_cat.append([vname, grp, "faixa", fx, n, n / len(sel)])
        for m in range(1, 13):
            n = sum(o["mes"] == m for o in sel); rows_cat.append([vname, grp, "mes_estreia", m, n, n / len(sel)])
write_csv("p02_animacao_vs_demais.csv",
  ["versao", "variavel", "estatistica", "n_animacao", "valor_animacao", "ic95_inf_animacao", "ic95_sup_animacao", "q1_animacao", "q3_animacao",
   "n_demais", "valor_demais", "ic95_inf_demais", "ic95_sup_demais", "q1_demais", "q3_demais",
   "diferenca_anim_menos_demais", "ic95_inf_dif", "ic95_sup_dif", "semente"], rows)
write_csv("p02_faixa_mes.csv", ["versao", "grupo", "variavel", "categoria", "n_obras", "fracao"], rows_cat)
for r in rows: print(r[:17])

# ---------- pergunta 4 ----------
r4 = con.execute("""SELECT row_number() OVER (ORDER BY f.publico_total DESC, f.cpb_roe) AS posicao, f.cpb_roe, f.nome_exibicao,
         year(f.semana_estreia_inicio) AS ano_estreia, f.publico_total::BIGINT AS publico_total, f.faixa_tamanho,
         coalesce(l.distribuidora, CASE f.cpb_roe WHEN 'B2400283000000' THEN 'Imagem Filmes' WHEN 'B2500237700000' THEN 'H2O Films' END) AS distribuidora,
         CASE WHEN l.distribuidora IS NOT NULL THEN 'listagem ANCINE 2009-2023' WHEN f.cpb_roe = 'B2400283000000' THEN 'imprensa'
              WHEN f.cpb_roe = 'B2500237700000' THEN 'pesquisa (AdoroCinema)' END AS fonte_distribuidora,
         CASE WHEN l.genero = 'Animação' THEN 'gênero ANCINE' ELSE 'verificação manual' END AS fonte_animacao, f.flag_suspeita_codigo
  FROM vw_final_lancamento f LEFT JOIN listagem_ancine l ON l.cpb_roe = f.cpb_roe AND l.cpb_roe_valido
  WHERE f.flag_nacional AND f.tipo_obra_final = 'animacao' ORDER BY f.publico_total DESC, f.cpb_roe LIMIT 5""")
c4 = [d[0] for d in r4.description]; r4 = r4.fetchall()
write_csv("p04_top5_animacoes.csv", c4, r4)
for r in r4: print(r)
