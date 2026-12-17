# Exceção manual à regra de códigos suspeitos (decisão 6): obras marcadas à mão em suspeita_manual.
# vw_obra_suspeita_v2 passa a ter flag_suspeita_codigo = (regra automática) OU (exceção manual),
# e a coluna nova flag_suspeita_manual. Uso: python suspeita_manual.py <pasta do projeto>
import duckdb, os, sys
con = duckdb.connect(os.path.join(sys.argv[1], "bilheteria.duckdb"))
def one(s): return con.execute(s).fetchall()[0][0]
con.execute("DROP TABLE IF EXISTS suspeita_manual_tmp")
MANUAIS = ('B0500409500000', 'B1900391400000')
n_auto = one(f"SELECT count(*) FROM vw_obra_suspeita_v2 WHERE flag_suspeita_codigo AND cpb_roe NOT IN {MANUAIS}")
con.execute("BEGIN")
con.execute("""CREATE OR REPLACE TABLE suspeita_manual (cpb_roe VARCHAR PRIMARY KEY, motivo VARCHAR, data_decisao DATE)""")
con.execute("""INSERT INTO suspeita_manual VALUES ('B0500409500000',
  'Código B com sessões de Homem-Aranha: Sem Volta para Casa (corrida de 15/12/2021 a 23/02/2022, 56.839 espectadores) e da versão estendida (set/2022, 569), em 3 a 5 exibidores pequenos; total da obra 57.595; a regra automática não pega (título diferente e 1ª sessão em 25/07/2019).',
  DATE '2026-11-16')""")
con.execute("""INSERT INTO suspeita_manual VALUES ('B1900391400000',
  'O CORINGA DO CINEMA: 72% do público (43.913 de 61.000) em sessões DUBLADO e o resto legendado, incomum em obra brasileira; 1ª sessão em 02/10/2019, a 6 dias da de Coringa (E1900357300000, 26/09/2019); sem par na listagem ANCINE 2009-2023. A regra automática não pega (título diferente).',
  DATE '2026-11-16')""")
con.execute(r"""CREATE OR REPLACE VIEW vw_obra_suspeita_v2 AS
WITH norm AS (SELECT cpb_roe, tipo_codigo, data_primeira_exibicao,
                     nullif(trim(regexp_replace(strip_accents(upper(titulo_original)), '\s+', ' ', 'g')), '') AS t_orig,
                     nullif(trim(regexp_replace(strip_accents(upper(titulo_brasil)), '\s+', ' ', 'g')), '') AS t_br FROM obra),
tt AS (SELECT cpb_roe, tipo_codigo, data_primeira_exibicao, t FROM norm, unnest(list_value(t_orig, t_br)) AS u(t) WHERE t IS NOT NULL),
pub AS (SELECT cpb_roe, sum(publico) AS publico FROM corrida GROUP BY 1),
pares AS (SELECT DISTINCT b.cpb_roe AS cpb_b, e.cpb_roe AS cpb_e, abs(b.data_primeira_exibicao - e.data_primeira_exibicao) AS dif_dias
          FROM tt AS b JOIN tt AS e ON b.t = e.t
          WHERE b.tipo_codigo = 'B' AND e.tipo_codigo = 'E' AND abs(b.data_primeira_exibicao - e.data_primeira_exibicao) <= 7),
menor AS (SELECT CASE WHEN pe.publico < pb.publico THEN p.cpb_e ELSE p.cpb_b END AS cpb_menor,
                 CASE WHEN pe.publico < pb.publico THEN p.cpb_b ELSE p.cpb_e END AS cpb_maior,
                 least(pb.publico, pe.publico) AS publico_menor, greatest(pb.publico, pe.publico) AS publico_maior, p.dif_dias
          FROM pares AS p JOIN pub AS pb ON pb.cpb_roe = p.cpb_b JOIN pub AS pe ON pe.cpb_roe = p.cpb_e),
agg AS (SELECT cpb_menor, arg_max(cpb_maior, publico_maior) AS cpb_roe_par_maior, max(publico_maior) AS publico_par_maior,
               min(dif_dias) AS dif_dias_primeira_sessao, count(*) AS n_pares FROM menor GROUP BY 1)
SELECT o.cpb_roe, (a.cpb_menor IS NOT NULL OR m.cpb_roe IS NOT NULL) AS flag_suspeita_codigo, a.cpb_roe_par_maior,
       p.publico AS publico_obra, a.publico_par_maior, a.dif_dias_primeira_sessao, a.n_pares,
       m.cpb_roe IS NOT NULL AS flag_suspeita_manual
FROM obra AS o LEFT JOIN agg AS a ON a.cpb_menor = o.cpb_roe LEFT JOIN pub AS p ON p.cpb_roe = o.cpb_roe
LEFT JOIN suspeita_manual AS m ON m.cpb_roe = o.cpb_roe""")
assert one("SELECT count(*) FROM vw_obra_suspeita_v2 WHERE flag_suspeita_codigo") == n_auto + len(MANUAIS)
assert one("SELECT count(*) FROM vw_obra_suspeita_v2 WHERE flag_suspeita_codigo AND NOT flag_suspeita_manual") == n_auto
assert one("SELECT count(*) FROM vw_final_lancamento") == 4389
con.execute("COMMIT")
print("suspeitas:", n_auto, "->", n_auto + len(MANUAIS),
      "| na vw_final_lancamento:", one("SELECT count(*) FILTER (flag_suspeita_codigo) FROM vw_final_lancamento"),
      "| publico HA em corridas:", one("SELECT sum(publico) FROM corrida WHERE cpb_roe='B0500409500000'"))
