import duckdb, time, sys
src, stg = sys.argv[1], sys.argv[2]
t=time.time()
con = duckdb.connect(stg)
con.execute("SET preserve_insertion_order=false")
cols = {"DATA_EXIBICAO":"VARCHAR","SESSAO":"VARCHAR","TITULO_ORIGINAL":"VARCHAR","TITULO_BRASIL":"VARCHAR","CPB_ROE":"VARCHAR","AUDIO":"VARCHAR","LEGENDADA":"VARCHAR","PAIS_OBRA":"VARCHAR","REGISTRO_SALA":"BIGINT","NOME_SALA":"VARCHAR","PUBLICO":"BIGINT","REGISTRO_GRUPO_EXIBIDOR":"BIGINT","REGISTRO_EXIBIDOR":"BIGINT","REGISTRO_COMPLEXO":"BIGINT","MUNICIPIO_SALA_COMPLEXO":"VARCHAR","UF_SALA_COMPLEXO":"VARCHAR","RAZAO_SOCIAL_EXIBIDORA":"VARCHAR","CNPJ_EXIBIDORA":"VARCHAR","TIPO_PROJECAO":"VARCHAR"}
colspec = "{" + ",".join(f"'{k}':'{v}'" for k,v in cols.items()) + "}"
con.execute(f"""CREATE OR REPLACE TABLE raw AS
SELECT *, filename AS arquivo FROM read_csv('{src}/*.csv', delim=';', header=true, quote='', escape='',
  columns={colspec}, filename=true, auto_detect=false, strict_mode=true, null_padding=false)""")
print(con.execute("select count(*), count(distinct arquivo), sum(publico) from raw").fetchall(), round(time.time()-t), "s")
