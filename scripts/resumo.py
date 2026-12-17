# Resumo em texto de p01, p07, p08 e p09 a partir de painel/resultados_estatisticos.csv.
# Uso: python resumo.py <pasta do projeto>   -> grava resumo_p07_p08_p09.md
import csv, os, sys
proj = sys.argv[1]
rows = list(csv.DictReader(open(os.path.join(proj, "painel", "resultados_estatisticos.csv"), encoding="utf-8-sig"), delimiter=";"))
def f(v): return None if v == "" else float(v.replace(",", "."))
def num(v, kind):
    if v is None: return "—"
    if kind == "pct": s = f"{100*v:.1f}%"
    elif kind == "int": s = f"{v:,.0f}".replace(",", ".")
    else: s = f"{v:.1f}"
    return s.replace(".", ",") if kind != "int" else s
def pp(v):
    return "—" if v is None else f"{100*v:+.1f}".replace(".", ",") + " p.p."
def grupo(r, kind):
    m, q1, q3, lo, hi = (f(r[k]) for k in ("mediana", "q1", "q3", "ic_inf", "ic_sup"))
    ic = f"IC 95% {num(lo, kind)} a {num(hi, kind)}; " if lo is not None else ("sem IC (n < 5); " if r["pergunta"] != "p01" else "")
    return f"mediana {num(m, kind)} ({ic}Q1–Q3 {num(q1, kind)} a {num(q3, kind)}; n = {r['n']})"
KIND = {"fracao_publico_semana_estreia": "pct", "max_salas_semana_estreia": "dec", "publico_semana_estreia": "int",
        "semanas_em_cartaz": "dec", "queda_semanal": "pct", "queda_semana1_para_2": "pct"}
TIT = {"fracao_publico_semana_estreia": "fração do público da corrida principal na semana de estreia",
       "max_salas_semana_estreia": "máximo de salas num dia da semana de estreia",
       "publico_semana_estreia": "público da semana de estreia",
       "semanas_em_cartaz": "semanas em cartaz", "queda_semanal": "queda semanal (mediana por obra)",
       "queda_semana1_para_2": "queda da semana 1 para a 2"}
PERG = {"p01": "Pergunta 1 — primeira semana (formato de referência)", "p07": "Pergunta 7 — salas na estreia × público da primeira semana",
        "p08": "Pergunta 8 — tempo em cartaz", "p09": "Pergunta 9 — sazonalidade (público da semana de estreia por mês da estreia)"}
FAIXAS = ["pequeno", "médio", "grande", "todas"]

L = ["# Resumo das perguntas 7, 8 e 9", "",
     "Fonte: `painel/resultados_estatisticos.csv` (mesmos números de `exportacao/`). Medianas com IC 95% por bootstrap "
     "(10.000 reamostragens), quartis pelo método linear. Faixas por salas: pequeno, médio e grande (cortes 5 e 20). "
     "Versão principal: com suspeitos. Em \"sem suspeitos\" só aparecem as linhas que mudam: os nacionais mudam de fato; nos estrangeiros só o IC muda um pouco, porque cada célula tem sua própria semente de bootstrap.",
     "A pergunta 1 vem primeiro, como referência do formato.", ""]
for p in ["p01", "p07", "p08", "p09"]:
    L += [f"## {PERG[p]}", ""]
    rp = [r for r in rows if r["pergunta"] == p]
    blocos = list(dict.fromkeys((r["medida"], r["recorte"]) for r in rp))
    for med, rec in blocos:
        kind = KIND[med]
        L.append(f"### {TIT[med]}" + (f" — {rec}" if rec and p == "p08" else ""))
        if p == "p09": L[-1] = f"### {rec}"
        L.append("")
        for versao in ("true", "false"):
            for fx in FAIXAS:
                sel = {r["grupo"]: r for r in rp if r["medida"] == med and r["recorte"] == rec and r["faixa"] == fx and r["com_suspeitos"] == versao}
                if not sel: continue
                if versao == "false":
                    com = {r["grupo"]: r for r in rp if r["medida"] == med and r["recorte"] == rec and r["faixa"] == fx and r["com_suspeitos"] == "true"}
                    chave = lambda d: {g: tuple(d[g][k] for k in ("mediana", "q1", "q3", "n", "diferenca", "ic_inf", "ic_sup")) for g in d}
                    if chave(sel) == chave(com): continue
                pre = f"- **{fx.capitalize()}**" + (" (sem suspeitos)" if versao == "false" else "") + ": "
                txt = f"nacional {grupo(sel['nacional'], kind)}; estrangeiro {grupo(sel['estrangeiro'], kind)}"
                d = sel.get("nacional − estrangeiro")
                if d:
                    txt += (f". Diferença nacional − estrangeiro: {pp(f(d['diferenca']))}"
                            f" (IC 95% {pp(f(d['ic_inf']))} a {pp(f(d['ic_sup']))})")
                L.append(pre + txt + ".")
        L.append("")
    if p == "p07":
        L += ["Inclinação log-log e correlações (Pearson e Spearman) estão em `exportacao/p07_salas_estreia.csv`; não entram aqui porque não são medianas.", ""]
    if p == "p08":
        L += ["A fração que sai em até 2 semanas (média, com IC) está em `exportacao/p08_vida_util.csv`.", ""]
open(os.path.join(proj, "resumo_p07_p08_p09.md"), "w", encoding="utf-8").write("\n".join(L))
print(len(L))
