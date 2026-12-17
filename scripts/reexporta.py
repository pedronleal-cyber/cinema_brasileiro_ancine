# Refaz as exportações que dependem de flag_suspeita_codigo, sem recriar views:
# executa, de final.py, só os blocos "perguntas 5, 6, 10" e "pergunta 1" (código idêntico).
# Depois rode rodada.py (p01_distribuicao, p07, p08, p09), p03.py, sensibilidade_grande.py, p06_distribuidoras.py e painel.py.
# Uso: python reexporta.py <pasta do projeto>
import duckdb, os, sys
proj = sys.argv[1]
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "final.py"), encoding="utf-8").read()
ini = src.index("# ---------- 4) perguntas 5, 6, 10 ----------"); fim = src.index("# ---------- 2) versao_congelada.md ----------")
con = duckdb.connect(os.path.join(proj, "bilheteria.duckdb"), read_only=True)
def one(s): return con.execute(s).fetchall()[0][0]
n_f = one("SELECT count(*) FROM vw_final_lancamento")
sys.argv = [sys.argv[0], proj, os.path.join(proj, "exportacao", "fonte_ibge", "t4709_uf.json")]
bloco = src[ini:fim]
alvo = "WHERE publico_cp > 0 AND faixa_tamanho = '{fxn}' AND flag_nacional = {nac} {filtro}\"\"\""
assert bloco.count(alvo) == 1
bloco = bloco.replace(alvo, "WHERE publico_cp > 0 AND faixa_tamanho = '{fxn}' AND flag_nacional = {nac} {filtro} ORDER BY cpb_roe\"\"\"")  # 16/11/2026: ordem fixa
exec(compile(bloco, "final.py[4+p1]", "exec"), {"__name__": "reexporta", "con": con, "one": one, "proj": proj, "n_f": n_f, "os": os, "sys": sys})
print("ok p05 p06 p10 p01_primeira_semana")
