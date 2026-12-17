# Extrai a tabela de "listagem-de-filmes-brasileiros-e-estrangeiros-lancados-2009-a-2023.pdf" (ANCINE) para CSV.
# Uso: python extrai_listagem_ancine.py <pasta do projeto>   (precisa de pdfplumber)
# Saída: exportacao/fonte_ancine/listagem_lancamentos_2009_2023.csv (UTF-8, separador ;), valores como no PDF.
import pdfplumber, csv, os, sys, re
from collections import Counter

proj = sys.argv[1]
pdf = os.path.join(proj, "listagem-de-filmes-brasileiros-e-estrangeiros-lancados-2009-a-2023.pdf")
out_dir = os.path.join(proj, "exportacao", "fonte_ancine"); os.makedirs(out_dir, exist_ok=True)
COLS = ["ano_lancamento", "titulo", "cpb_roe", "genero", "paises_produtores", "nacionalidade", "data_lancamento",
        "distribuidora", "origem_distribuidora", "salas_lancamento", "max_salas_ocupadas", "publico_acumulado", "renda_acumulada"]
HEADER0 = "Ano de Lançamento"
rows = []
with pdfplumber.open(pdf) as p:
    for i, pg in enumerate(p.pages):
        tabs = pg.extract_tables()
        assert len(tabs) == 1, (i, len(tabs))
        for r in tabs[0]:
            r = [(c or "").replace("\n", " ").strip() for c in r]
            assert len(r) == 13, (i, r)
            if r[0].startswith("Listagem de Filmes") or r[0] == HEADER0: continue
            # célula de ano mesclada: vazia nas linhas seguintes; preenche com o ano da data de lançamento
            if not r[0]: r[0] = r[6][-4:]
            rows.append(r)
# conferências
for r in rows:
    assert re.fullmatch(r"20(0[9]|1\d|2[0-3])", r[0]), r
    assert re.fullmatch(r"\d{1,2}/\d{1,2}/\d{4}", r[6]) and r[6][-4:] == r[0], r
with open(os.path.join(out_dir, "listagem_lancamentos_2009_2023.csv"), "w", encoding="utf-8", newline="") as fh:
    w = csv.writer(fh, delimiter=";", lineterminator="\n"); w.writerow(COLS); w.writerows(rows)
print(len(rows), "linhas")
print("por ano:", sorted(Counter(r[0] for r in rows).items()))
print("gênero:", Counter(r[3] for r in rows).most_common())
print("nacionalidade:", Counter(r[5] for r in rows).most_common())
print("códigos fora do padrão [BE]+13 dígitos:", Counter(r[2] for r in rows if not re.fullmatch(r"[BE]\d{13}", r[2])).most_common())
print("cpb_roe repetidos:", sum(1 for k, v in Counter(r[2] for r in rows).items() if v > 1))
