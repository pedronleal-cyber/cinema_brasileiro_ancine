# Scripts

Tratamento e análise feitos em **Python + DuckDB** (as consultas SQL estão dentro dos scripts). Os dados brutos não estão no repositório: são 664 CSVs da ANCINE, cerca de 38,7 milhões de linhas, em dados.gov.br.

Dependências: `duckdb`, `numpy`, `scipy`; `pdfplumber` só para extrair a listagem da ANCINE em PDF.

## Construção do banco

| Script | O que faz |
|---|---|
| `stage.py` | lê os 664 CSVs e grava uma tabela bruta, sem alterar os arquivos |
| `build.py` | cria o banco `bilheteria.duckdb` (sessões, obras, salas, exibidores, calendário) |

## Regras de análise

| Script | O que faz |
|---|---|
| `corrida.py` | define as "corridas" em cartaz (limite de 28 dias; testa 14 e 56) |
| `lancamento.py` | define estreia e lançamento comercial |
| `faixas.py` | faixas de tamanho: pequeno, médio e grande, por número de salas |
| `suspeita_manual.py` | marca códigos suspeitos, sem corrigir nem excluir |
| `extrai_listagem_ancine.py` | extrai a listagem de lançamentos 2009–2023 do PDF da ANCINE |
| `cruza_listagem_ancine.py` | cruza a listagem com as obras nacionais lançadas |
| `importa_tipo_obra.py`, `tipo_obra_final.py` | importam a marcação manual e a listagem da ANCINE e definem o que é animação (gênero ANCINE até 2023; verificação manual de 2024 a 2026) |

## Perguntas e exportações

| Script | O que faz |
|---|---|
| `final.py` | cria a view final de lançamentos e as primeiras exportações (ver aviso abaixo) |
| `reexporta.py` | refaz as exportações das perguntas 1, 5, 6 e 10 que dependem dos códigos suspeitos |
| `rodada.py` | primeira semana, salas na estreia, tempo em cartaz (vida útil) e sazonalidade, com bootstrap |
| `p03.py` | o que os nacionais de maior público têm em comum (top 10%, com 5% e 20% como teste) |
| `p02_p04.py` | animações brasileiras: comparação e as 5 de maior público |
| `p06_distribuidoras.py` | concentração nas 5 maiores distribuidoras, 2017–2023 |
| `sensibilidade_grande.py` | teste: faixa grande dividida em 20–99, 100–299 e 300+ salas |
| `painel.py` | gera as tabelas que alimentam o Power BI |
| `resumo.py` | resumo em texto de primeira semana, salas na estreia, tempo em cartaz e sazonalidade |

## Ordem de reprodução

Todos recebem a pasta do projeto como argumento (`python script.py <pasta>`). Com o banco já montado, a versão congelada registra esta ordem:

`suspeita_manual` → `reexporta` → `rodada` → `p03` → `sensibilidade_grande` → `p06_distribuidoras` → `painel` → `resumo` → `p02_p04`

Atenção: `final.py` não deve ser rodado inteiro, porque recria `vw_final_lancamento` sem as colunas `tipo_obra` e `tipo_obra_final`. Ele fica no repositório como registro da versão anterior; `reexporta.py` usa só os blocos de exportação dele.

## Documentação

As regras, decisões e limites do projeto estão em [`../docs/`](../docs): `perguntas.md`, `decisoes.md` e `versao_congelada.md`.
