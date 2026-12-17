import duckdb, os, sys
proj = sys.argv[1]
con = duckdb.connect(os.path.join(proj, "bilheteria.duckdb"))
def one(s): return con.execute(s).fetchone()[0]
def br(n): return f"{n:,}".replace(",", ".")

TABS = ["sessao", "obra", "sala", "exibidor", "calendario", "corrida"]
fp = lambda: {t: con.execute(f"SELECT count(*), sum(hash(t)) FROM {t} t").fetchone() for t in TABS}
vdef = lambda: dict(con.execute("SELECT view_name, sql FROM duckdb_views() WHERE NOT internal").fetchall())
antes, views_antes = fp(), vdef()
assert "vw_lancamento" not in views_antes

con.execute("""
CREATE VIEW vw_lancamento AS
SELECT *,
       CASE WHEN max_salas_dia_c1 < 5  THEN 'pequeno'
            WHEN max_salas_dia_c1 < 20 THEN 'médio'
            ELSE 'grande' END AS faixa_tamanho
FROM vw_estreia_corrida1
WHERE dias_com_sessao_c1 >= 7
""")
con.execute("CHECKPOINT")
assert fp() == antes
va = vdef()
assert all(va[k] == v for k, v in views_antes.items())

con.execute("CREATE TEMP TABLE l AS SELECT * FROM vw_lancamento")
n, n_nac = one("SELECT count(*) FROM l"), one("SELECT count(*) FROM l WHERE flag_nacional")
assert n == one("SELECT count(*) FROM vw_estreia_corrida1 WHERE dias_com_sessao_c1 >= 7") == 4042
assert one("SELECT count(*) FROM l WHERE faixa_tamanho IS NULL") == 0

ordem = ["pequeno", "médio", "grande"]
rows = {r[0]: r[1:] for r in con.execute("""
  SELECT faixa_tamanho,
         count(*) FILTER (flag_nacional), count(*) FILTER (NOT flag_nacional), count(*),
         sum(publico_c1) FILTER (flag_nacional), sum(publico_c1) FILTER (NOT flag_nacional), sum(publico_c1),
         median(publico_c1) FILTER (flag_nacional), median(publico_c1) FILTER (NOT flag_nacional)
  FROM l GROUP BY 1""").fetchall()}
tot = [sum((rows[f][i] or 0) for f in ordem) for i in range(6)]

L = ["# Faixas de tamanho de lançamento\n",
     "Fonte: `bilheteria.duckdb`, view nova `vw_lancamento`. Nenhuma tabela ou view existente foi alterada (tabelas conferidas por contagem e hash, views pela definição).\n",
     "`vw_lancamento` = obras de `vw_estreia_corrida1` com **pelo menos 7 dias com sessão na primeira corrida**. `faixa_tamanho` usa o máximo de salas distintas num único dia da primeira corrida:\n",
     "- **pequeno**: menos de 5 salas;", "- **médio**: 5 a 19 salas;", "- **grande**: 20 salas ou mais.\n",
     f"Total: **{br(n)} obras** ({br(n_nac)} nacionais · {br(n-n_nac)} estrangeiras). \"Nacional\" = `flag_nacional` (código CPB começando com B).\n",
     "## Obras por faixa\n",
     "| Faixa | Nacionais | Estrangeiras | Total | % nacionais na faixa |", "|---|---|---|---|---|"]
for f in ordem:
    a, b, c = rows[f][0:3]
    L.append(f"| {f} | {br(a)} ({100*a/tot[0]:.1f}%) | {br(b)} ({100*b/tot[1]:.1f}%) | {br(c)} ({100*c/tot[2]:.1f}%) | {100*a/c:.1f}% |")
L.append(f"| **Total** | **{br(tot[0])}** | **{br(tot[1])}** | **{br(tot[2])}** | {100*tot[0]/tot[2]:.1f}% |")
L.append("\nEntre parênteses: participação da faixa na coluna.\n")
L += ["## Público da primeira corrida por faixa\n",
      "| Faixa | Nacionais | Estrangeiras | Total | % do público da faixa que é nacional |", "|---|---|---|---|---|"]
for f in ordem:
    a, b, c = rows[f][3:6]
    L.append(f"| {f} | {br(a)} ({100*a/tot[3]:.1f}%) | {br(b)} ({100*b/tot[4]:.1f}%) | {br(c)} ({100*c/tot[5]:.1f}%) | {100*a/c:.1f}% |")
L.append(f"| **Total** | **{br(tot[3])}** | **{br(tot[4])}** | **{br(tot[5])}** | {100*tot[3]/tot[5]:.1f}% |")
L.append("\nEntre parênteses: participação da faixa no público da coluna.\n")
L += ["Público mediano por obra na primeira corrida:\n",
      "| Faixa | Nacionais | Estrangeiras |", "|---|---|---|"]
for f in ordem:
    L.append(f"| {f} | {br(int(rows[f][6]))} | {br(int(rows[f][7]))} |")
L.append("")

L += ["## Anexo: obras com título MARIGHELLA ou VIÚVA NEGRA\n",
      "Busca por título igual (original ou no Brasil). Máximo de salas num dia e público consideram toda a base.\n",
      "| CPB_ROE | Título original | Título no Brasil | País | 1ª sessão | Última sessão | Público total | Máx. salas num dia | Corridas |",
      "|---|---|---|---|---|---|---|---|---|"]
for r in con.execute("""
  WITH a AS (SELECT * FROM obra WHERE upper(titulo_original) IN ('MARIGHELLA','VIÚVA NEGRA') OR upper(titulo_brasil) IN ('MARIGHELLA','VIÚVA NEGRA')),
  sd AS (SELECT cpb_roe, data_exibicao, count(DISTINCT registro_sala) salas, sum(publico) pub FROM sessao WHERE cpb_roe IN (SELECT cpb_roe FROM a) GROUP BY 1,2)
  SELECT a.cpb_roe, a.titulo_original, coalesce(a.titulo_brasil,'—'), a.pais_obra, a.data_primeira_exibicao, a.data_ultima_exibicao, sum(pub), max(salas),
         (SELECT count(*) FROM corrida c WHERE c.cpb_roe = a.cpb_roe)
  FROM a JOIN sd USING (cpb_roe) GROUP BY ALL ORDER BY a.titulo_original, sum(pub) DESC""").fetchall():
    L.append("| " + " | ".join(br(x) if isinstance(x, int) else str(x) for x in r) + " |")
L += ["",
      "Os códigos pequenos parecem erro de cadastro do exibidor, e não obras homônimas exibidas de verdade. Nada foi corrigido no banco:\n",
      "- **B1201622800000 (MARIGHELLA)**: aparece só no Cine Belas Artes (Belo Horizonte, salas 1 a 3), de 02/11/2021 a 26/01/2022, colado no lançamento do longa (B2000006700000). Esse complexo nunca usou o código do longa. Pode ser o documentário homônimo de 2012, mas o período sugere o longa lançado com o código errado.",
      "- **B1600791900000 (VIÚVA NEGRA)**: aparece só no Cine Dourada (Cabo de Santo Agostinho, PE), de 08/07 a 11/08/2021, a mesma data de estreia de *Black Widow* (E2000343300000), sempre em sessões **dubladas**. Esse complexo nunca usou o código da Marvel. É quase certamente *Black Widow* com o código errado.",
      "- Efeito em `vw_lancamento`: os dois códigos pequenos têm 71 e 35 dias com sessão, então **entram** como nacionais na faixa \"pequeno\" (1 e 2 salas).",
      "- **B2000006700000 (MARIGHELLA, o longa)**: a primeira corrida é uma semana isolada no Cine Glauber Rocha (Salvador), de 19 a 25/11/2020, com 1.126 espectadores. O lançamento comercial (302.882 espectadores) é a corrida 2, a partir de 01/11/2021. Por isso `vw_estreia` põe a estreia em 19/11/2020, e em `vw_estreia_corrida1` o filme aparece com 7 dias, 1 sala e 1.126 espectadores. Ele entra em `vw_lancamento` como \"pequeno\".",
      ""]
open(os.path.join(proj, "faixas.md"), "w", encoding="utf-8").write("\n".join(L))
print("ok", n, n_nac)
for f in ordem: print(f, rows[f])
print(con.execute("SELECT cpb_roe, faixa_tamanho, dias_com_sessao_c1, max_salas_dia_c1, publico_c1 FROM l WHERE cpb_roe IN ('B1201622800000','B1600791900000','B2000006700000','E2000343300000')").fetchall())
