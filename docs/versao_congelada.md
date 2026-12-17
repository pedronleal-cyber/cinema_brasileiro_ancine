# Versão congelada v1.0

> **Versão vigente: v1.2, congelada em 16/11/2026. Ela está no fim deste arquivo e só muda a v1.1 nos pontos indicados.** As seções abaixo descrevem a v1.0 de 13/11/2026 e os acréscimos que levaram à v1.1.

- **Data:** 13/11/2026
- **Banco:** `bilheteria.duckdb` (nesta pasta)
- **Regras:** `decisoes.md` (entradas 1 a 8) e `perguntas.md`

## Views finais

| Uso | View | Observação |
|---|---|---|
| Perguntas por filme (1, 2, 3, 7, 8, 9) | `vw_final_lancamento` | lançamentos pela corrida principal, com primeira sessão na base a partir de 2017 e sem relançamentos fortes; suspeitos marcados (`flag_suspeita_codigo`), não excluídos |
| Perguntas agregadas (5, 6, 10) | `vw_analise` | sessões de 01/01/2017 a 04/11/2026, sem genéricos |

As views finais dependem de `vw_lancamento_v2`, `vw_estreia_v2`, `vw_obra_suspeita_v2` e das tabelas `corrida_principal`, `corrida`, `sessao`, `obra`, `sala`, `exibidor` e `calendario`.

## `vw_final_lancamento`

Partindo de 4.447 obras em `vw_lancamento_v2`: saem 38 com sessão na base antes de 2017 e mais 20 com relançamento forte (corrida principal ≠ 1ª e outra corrida com mais de 40% do público total). Ficam **4.389 obras** (1.660 nacionais · 2.729 estrangeiras), das quais 7 com `flag_suspeita_codigo`.
A coluna `flag_relancamento_forte` foi mantida, como pedido, mas é sempre falsa nesta view, porque essas obras foram excluídas. Para ver as excluídas, use a mesma regra sobre `vw_lancamento_v2`.

| Faixa | Nacionais | Estrangeiras | Total |
|---|---|---|---|
| pequeno | 518 (4 suspeitas) | 313 | 831 |
| médio | 594 (2 suspeitas) | 732 | 1.326 |
| grande | 548 (1 suspeitas) | 1.684 | 2.232 |
| **Total** | **1.660** | **2.729** | **4.389** |

## Exportações (`exportacao/`)

CSVs com separador `;`, vírgula decimal e UTF-8, sobre `vw_analise`. Frações vão de 0 a 1. Cada medida de nacionais também aparece sem as obras com `flag_suspeita_codigo` (decisão 6).

- `p05_uf_ano.csv` (189 linhas = 27 UFs × 7 anos completos). Pergunta 5: público de nacionais e total por UF da sala e ano, mais a participação do nacional. `populacao_ibge` = população residente do Censo 2022 (IBGE, SIDRA tabela 4709), fixa para todos os anos (decisão 9); `publico_nacional_por_100mil_hab` = público de nacionais × 100.000 / população (também sem suspeitos).
- `p06_concentracao_ano.csv` (10 linhas, 2017 a 2026, com coluna `ano_completo_para_comparar`). Pergunta 6: participação dos nacionais no total, % do público nacional no maior título, nos 3 maiores (com os nomes, separados por ` | `) e nos 10 maiores títulos nacionais do ano, e % do público nacional nos 5 maiores exibidores (`registro_exibidor`). Para conferência, também a mesma medida por grupo exibidor (exibidor sem grupo conta sozinho) e a dos 5 maiores exibidores no público total. 2026 vai até 04/11.
- `p10_recuperacao.csv` (140 linhas). Pergunta 10: público de nacionais e estrangeiros por ano (2022 a 2025, ano completo) e o índice relativo à média de 2017 a 2019; `uf = BR` é o total. 2026 aparece só como `jan-out`, comparado com a média de janeiro a outubro de 2017 a 2019. `indice_nacional_sem_maior_titulo` tira, de cada ano e período (inclusive de 2017, 2018 e 2019 na base), o maior título nacional do Brasil naquele ano e período; o mesmo título sai também das linhas de cada UF. `maior_titulo_excluido` e `maiores_titulos_excluidos_2017_2019` dizem quais foram.
- `p01_primeira_semana.csv` (6 linhas = 3 faixas × com/sem suspeitos). Pergunta 1, sobre `vw_final_lancamento` (não sobre `vw_analise`): fração do público da corrida principal que vem da semana de estreia (`semana_estreia_inicio` a `semana_estreia_fim`, já com a regra de pré-estreia). Quartis pelo método linear (`numpy.percentile`). Diferença das medianas (nacional − estrangeiro) com IC 95% por bootstrap percentil: 10000 reamostragens independentes em cada grupo, semente na coluna `semente`. Obras com público 0 na corrida principal ficam fora (7).
- `p01_distribuicao.csv` (4.389 linhas): uma linha por obra de `vw_final_lancamento`, com faixa, `flag_nacional`, `flag_suspeita_codigo`, semana de estreia, público da corrida principal, público da semana de estreia e a fração (vazia quando o público da corrida é 0).
- `p07_salas_estreia.csv` (16 linhas = com/sem suspeitos × 3 faixas e "todas" × nacional/estrangeiro). Pergunta 7: máximo de salas distintas num dia da semana de estreia e público dessa semana (medianas com IC), inclinação de log(público) contra log(salas) com IC, correlação de Pearson log-log e de Spearman (IC do Spearman com 1.000 reamostragens). Obras com público ou salas zero na semana ficam fora só do cálculo em log (coluna própria).
- `p08_vida_util.csv` (36 linhas = limites 14/28/56 × com/sem suspeitos × 3 faixas × 2 grupos). Pergunta 8: estreias de 2017 a 2019 e de 01/2022 a 09/2026, sem `flag_em_cartaz_covid` (3.837 obras). Semanas = semanas de cinema da semana de estreia até o fim da corrida, refeita com o limite, que contém o início da corrida principal; o universo de obras é o mesmo nos três limites. Queda semanal = mediana, por obra, de 1 − público da semana seguinte / público da semana (semana sem sessão conta como 0); também a queda da semana 1 para a 2 e a fração que sai em até 2 semanas (IC pela média).
- `p09_sazonalidade.csv` (168 linhas). Pergunta 9: mediana do público da semana de estreia por mês da quinta-feira de estreia, e férias (julho + dezembro) contra o resto, por faixa e grupo. IC vazio quando há menos de 5 obras. Estreias de 2020 e 2021 incluídas (a pergunta não as exclui).
- `fonte_ibge/`: respostas da API SIDRA, tabela 4709, por UF (`t4709_uf.json`) e Brasil (`t4709_br.json`), baixadas em 13/11/2026.

Bootstrap (perguntas 1, 7, 8 e 9): IC 95% percentil, 10.000 reamostragens, semente fixa por célula (coluna `semente`).

## Acréscimos de 16/11/2026 (detalhe de cada mudança; o resumo está na v1.1, abaixo)

### `tipo_obra` e `tipo_obra_final` (decisão 10, revista em 16/11/2026)

- **Marcação manual original:** fica na tabela `marcacao_tipo_obra`, inalterada, só para registro. Veio de `animacoes_marcadas.csv`, com os 100 nacionais de maior público sem suspeitos: 92 `acao_real`, 3 `animacao` e 5 `misto`.
- **`obra.tipo_obra`:** a mesma marcação, mas sem `misto`; as 5 obras mistas ficaram vazias.
- **`tipo_obra_final`:** está em `obra` e em `vw_final_lancamento`, que continua com 4.389 linhas. Só vale `animacao` ou vazio. É `animacao` quando o gênero ANCINE é "Animação" (tabela `listagem_ancine`, importada da listagem de lançamentos 2009–2023) ou quando a verificação manual confirmou. Nos nacionais lançados são 24 animações.
- **No painel:** em `painel/dim_obra.csv`, a coluna `tipo_obra` recebe `tipo_obra_final`.
- **Scripts:** `scripts/importa_tipo_obra.py` e `scripts/tipo_obra_final.py`.

### Pergunta 3 (`exportacao/`, `scripts/p03.py`)

Base: os 1.660 nacionais de `vw_final_lancamento`, ordenados por `publico_total`. O top é formado pelas primeiras ⌈p × N⌉ obras (empate desfeito por `cpb_roe`), com p = 5%, 10% (principal) e 20%. Sem suspeitos, o ranking é refeito com N = 1.653. Não usa `tipo_obra`.

- `p03_top_vs_demais.csv` (120 linhas = 3 cortes × com/sem suspeitos × 2 comparações × 10 linhas de variável). Comparações: top contra os demais nacionais, e top contra os demais nacionais da faixa grande (controle de tamanho). Variáveis, todas medidas na corrida principal:
  - salas na estreia (máximo de salas num dia da semana de estreia; mesmo valor da p07);
  - estreia em julho ou dezembro (proporção);
  - fração do público em sessões `DUBLADO` (mediana e média) e se há alguma sessão dublada;
  - fração do público em 3D (média) e se há alguma sessão 3D;
  - número de grupos exibidores (exibidor sem grupo conta sozinho);
  - fração do público no grupo exibidor que mais exibiu a obra;
  - fração do público nos 5 maiores grupos exibidores do mercado.

  Colunas: valor (mediana, média ou proporção), Q1 e Q3 para as medianas, n de cada lado e diferença top − demais com IC 95% por bootstrap percentil (10.000 reamostragens independentes em cada grupo; semente na coluna `semente`). Obras com público 0 na corrida principal (4) ficam fora das frações.
- `p03_mes_estreia.csv` e `p03_faixa.csv`: número e fração de obras por mês de estreia e por faixa de tamanho, no top e nos demais.
- `p03_top10_obras.csv`: as obras do top 10% (com e sem suspeitos).
- `p03_top5_grupos_exibidores.csv`: os 5 maiores grupos exibidores por público em `vw_analise` (2017 a 04/11/2026), usados na última variável.
- **Ressalva:** em obra nacional, `DUBLADO` deve ser como o exibidor registra o áudio em português, não uma dublagem; não foi verificado.

### Listagem ANCINE de lançamentos 2009–2023

- **Fonte:** `listagem-de-filmes-brasileiros-e-estrangeiros-lancados-2009-a-2023.pdf`, nesta pasta, com 89 páginas. Extraída com pdfplumber por `scripts/extrai_listagem_ancine.py` para `exportacao/fonte_ancine/listagem_lancamentos_2009_2023.csv` (5.642 linhas, valores como no PDF). Carregada no banco como `listagem_ancine` por `scripts/tipo_obra_final.py`.
- **Problemas de dados:** 10 linhas têm código fora do padrão ("Sem ROE", "Sem CPB" e um código com um dígito a menos); a coluna `cpb_roe_valido` marca essas linhas. 23 linhas têm "ND" em público ou renda.
- **Cruzamento por CPB_ROE** (`scripts/cruza_listagem_ancine.py`, `exportacao/fonte_ancine/cruzamento_nacionais_lancadas.csv`):
  - das 1.090 estreias nacionais de 2017–2023 em `vw_final_lancamento`, 967 casam e 123 ficam sem par (264.558 espectadores, 0,3%);
  - de 2024 a 2026, só 3 de 570 casam.
- **Usos:** gênero (decisão 10) e distribuidora (decisão 11). No painel: `genero_ancine`, `distribuidora`, `origem_distribuidora` e `tem_par_listagem_ancine` em `dim_obra`.

### Pergunta 6 com distribuidora (decisão 11)

`scripts/p06_distribuidoras.py`. A base são as sessões de nacionais em `vw_analise`, de 2017 a 2023, por ano da sessão; o público nacional por ano confere com `p06_concentracao_ano.csv`. A distribuidora vem de `listagem_ancine`, por `cpb_roe`.
- `p06_distribuidoras_2017_2023.csv` (versão principal): nomes como estão na listagem, e cada codistribuição conta como uma distribuidora. Traz a % do público nacional nas 5 maiores e na maior distribuidora, a % nas 5 maiores só entre as obras com par, os nomes das 5 maiores e as obras e o público sem par. Tudo com e sem suspeitos.
- `p06_distribuidoras_2017_2023_sens_downtown_paris.csv` (sensibilidade): igual à principal, mas juntando só "Downtown", "Paris" e "Downtown/Paris" numa entidade. As outras variantes com Downtown ou Paris (por exemplo, "Downtown/Paris/Riofilme") ficam separadas e pesam no máximo 0,03% do público nacional do ano.
- `p06_distribuidoras_obras_sem_par.csv`: as obras nacionais exibidas sem par, por ano.

### Perguntas 2 e 4 (`scripts/p02_p04.py`)

- `p02_animacao_vs_demais.csv`: pergunta 2, descritiva. Compara as animações (`tipo_obra_final = animacao`, **n = 23**) com os demais nacionais lançados (944; 943 sem suspeitos), só estreias de 2017–2023 com par na listagem ANCINE (967 obras). Variáveis:
  - salas na estreia (a medida da p07) e público total, com mediana, Q1 e Q3;
  - estreia em julho ou dezembro, como proporção;
  - IC 95% por bootstrap para cada grupo e para a diferença.
- `p02_faixa_mes.csv`: número e fração de obras por faixa e por mês de estreia, nas animações e nos demais.
- `p04_top5_animacoes.csv`: as 5 animações nacionais de maior público total, entre todos os nacionais lançados. Traz a fonte da animação (gênero ANCINE ou verificação manual) e a fonte da distribuidora. A de Arca de Noé (Imagem Filmes) vem da imprensa, porque o filme não está na listagem.

### Teste de sensibilidade da faixa grande (`scripts/sensibilidade_grande.py`)

As perguntas 1 e 8 foram refeitas com a faixa grande dividida em 20–99, 100–299 e 300 ou mais salas, pelo máximo de salas num dia da corrida principal (Alterações de 16/11/2026 no `perguntas.md`). Arquivos: `sens_grande_contagem.csv`, `sens_grande_p01.csv` e `sens_grande_p08.csv`, com n, mediana e IC 95% por grupo, com e sem suspeitos, e na p08 os limites de 14, 28 e 56 dias. Pequeno e médio conferem com `p01` e `p08`.

### Exceção manual de suspeito: HOMEM ARANHA (decisão 6)

- **No banco:** a tabela `suspeita_manual` (`cpb_roe`, motivo e data) guarda a exceção. `vw_obra_suspeita_v2` foi recriada: `flag_suspeita_codigo` vale "regra automática OU exceção manual", e há a coluna nova `flag_suspeita_manual`. A regra automática não mudou (conferido contra o banco anterior: só a linha B0500409500000 muda). Script: `scripts/suspeita_manual.py`.
- **Efeito:** são 16 suspeitas (eram 15); na base final, 8 de 4.389 (eram 7), na faixa médio, nacional. Mudam só as versões **sem suspeitos**:
  - p05, p06 e p10 em 2019, 2021 e 2022 (e a média 2017–2019 sem suspeitos da p10);
  - p01, p07, p09, p03 e sens_grande (médio, nacional);
  - o painel.
- **Pergunta 8:** não muda, porque a estreia é de 2021 e fica fora do universo.
- **Como as exportações foram refeitas:**
  - `scripts/reexporta.py` executa os blocos de p05, p06, p10 e p01 do código original de `final.py`, sem recriar views;
  - depois rodaram `rodada.py`, `p03.py`, `sensibilidade_grande.py`, `p06_distribuidoras.py`, `painel.py` e `resumo.py`.
- **Reprodutibilidade (16/11/2026):** as consultas que alimentam o bootstrap em `final.py` (p01), `rodada.py`, `p03.py` e `sensibilidade_grande.py` não tinham `ORDER BY`. Como a ordem das linhas variava, a mesma semente dava ICs diferentes (na 3ª casa decimal) a cada execução. Agora a ordem é fixa por `cpb_roe`, e duas execuções seguidas dão arquivos idênticos. Por isso **todos os ICs por bootstrap** das exportações mudaram na 3ª casa decimal em relação a 13/11/2026, inclusive nas versões com suspeitos. Medianas, quartis e n das versões com suspeitos não mudaram.

### Exceção manual de suspeito: O CORINGA DO CINEMA (decisão 6)

- **No banco:** B1900391400000 entrou em `suspeita_manual` (`scripts/suspeita_manual.py`, agora com as duas exceções). São 17 suspeitas; na base final, 9 de 4.389, faixa grande, nacional, estreia em 2019.
- **Exportações refeitas:** todas, na mesma ordem descrita na seção do HOMEM ARANHA. Mudam só as versões sem suspeitos. Como a obra é de 2019, mudam:
  - a média 2017–2019 sem suspeitos da p10 e, com ela, todos os índices sem suspeitos;
  - a p06 de 2019 e 2020;
  - a p06 com distribuidora de 2019 e 2020.
- **Perguntas 2 e 4:** não mudam. A obra não tem par na listagem, então fica fora da base da p02, e não é animação.
- **Varredura:** `scripts/varredura_dublado.py` gera `exportacao/varredura_b_dublado.csv` com as obras B com mais de 50% do público em sessões "DUBLADO" e mais de 5 mil espectadores na base inteira. Traz ano, público, fração dublada e legendada, par e gênero ANCINE, se é lançada e se já é suspeita. Só lista; não marca nada.

---

# Versão congelada v1.1

- **Data:** 16/11/2026
- **Banco:** `bilheteria.duckdb` (nesta pasta). Backup do estado anterior às últimas mudanças em `backup/bilheteria_antes_coringa.duckdb`.
- **Regras:** `decisoes.md` (decisões 1 a 11 e "Limitações conhecidas") e `perguntas.md` (com Alterações até 16/11/2026). Mudanças depois desta data só com erro claro, registradas em Alterações (decisão 8).

## Regras vigentes

1. **Chave da obra:** `CPB_ROE`.
2. **Janela:** a partir de 01/01/2017; sessões até 04/11/2026.
3. **Nacional:** prefixo B; E estrangeira; G genérica e fora.
4. **Corrida:** termina com mais de 28 dias sem sessão; testar 14 e 56 dias.
5. **Lançamento:** 7 ou mais dias com sessão na corrida principal. Faixas: pequeno (menos de 5 salas), médio (5 a 19) e grande (20 ou mais), pelo máximo de salas num dia da corrida principal. A faixa grande também foi testada dividida em três (sens_grande).
6. **Códigos suspeitos:**
   - A regra automática marca o membro de menor público de cada par B/E com o mesmo título e primeira sessão a até 7 dias.
   - Há também exceções manuais, pela regra da decisão 6:
     - (a) candidato: obra B com mais de 0,1% do público nacional do ano e dois sinais mecânicos (dublado alto, sem par na ANCINE, primeira sessão a até 7 dias de uma obra E de título relacionado);
     - (b) só o caso confirmado pela verificação do título entra em `suspeita_manual`;
     - (c) falsos positivos e casos não resolvidos vão para "Limitações conhecidas".
   - O limiar de 0,1% foi calibrado depois de identificados HOMEM ARANHA (5,6%) e O CORINGA DO CINEMA (0,26%). O 0,5% inicial foi descartado por ser alto demais.
   - Os suspeitos não são corrigidos nem excluídos: toda medida de nacionais sai com e sem eles.
7. **Estreia:** início da corrida principal (a de maior público), com primeira sessão na base a partir de 2017 e sem relançamentos fortes.
8. **Congelamento:** v1.0 em 13/11/2026; v1.1 em 16/11/2026.
9. **População:** Censo 2022 (SIDRA 4709), fixa para todos os anos.
10. **Animação:** `tipo_obra_final` = `animacao` quando o gênero ANCINE é "Animação" (2017–2023) ou quando a verificação manual confirmou (2024–2026); senão, vazio. A categoria "misto" foi descartada. Ação real com personagem animado ou em CG conta como ação real.
11. **Distribuidora:** só de 2017 a 2023, pela listagem ANCINE; nomes como estão na listagem, com a sensibilidade "Downtown + Paris" à parte.
- **Bootstrap:** IC 95% percentil, 10.000 reamostragens, semente fixa por célula e linhas em ordem fixa (por `cpb_roe`), o que torna o resultado reprodutível.

## O que mudou desde a v1.0

| Mudança | Onde | Efeito nos números |
|---|---|---|
| `tipo_obra_final` (gênero ANCINE ou verificação manual; "misto" descartado) | `obra`, `vw_final_lancamento`, `painel/dim_obra.csv`; decisão 10 | novo; as perguntas 2 e 4 foram calculadas com ele (24 animações nacionais lançadas) |
| Listagem ANCINE 2009–2023 extraída do PDF e carregada | tabela `listagem_ancine`, `exportacao/fonte_ancine/` | novo; 967 das 1.090 estreias nacionais de 2017–2023 casam por CPB_ROE |
| Distribuidora na pergunta 6, só 2017–2023 | `p06_distribuidoras_*.csv`; decisão 11 | novo |
| Exceções manuais HOMEM ARANHA e O CORINGA DO CINEMA | tabela `suspeita_manual`, `vw_obra_suspeita_v2`; decisão 6 | mudam só as versões **sem suspeitos** (P1, P3, P5, P6, P7, P9, P10, sens_grande e painel) |
| Reprodutibilidade dos ICs (ordem fixa por `cpb_roe` antes do bootstrap) | `rodada.py`, `reexporta.py`, `p03.py`, `sensibilidade_grande.py`; desempate da ordem em `p06_distribuidoras.py` | todos os ICs mudaram na 3ª casa decimal; medianas, quartis e n com suspeitos não mudaram. Duas execuções dão arquivos idênticos. |
| Teste de sensibilidade da faixa grande (20–99, 100–299, 300+) | `sens_grande_*.csv` | novo; não muda as faixas da regra |
| Pergunta 3 sem depender da marcação; perguntas 2 e 4 calculadas | `p03_*.csv`, `p02_*.csv`, `p04_top5_animacoes.csv` | novo |
| Camada de painel | `painel/` | novo |
| Regra de exceções manuais, limiar de 0,1% e "Limitações conhecidas" | `decisoes.md` | não muda nenhum número: nenhum script lê o limiar. Conferido em 16/11/2026: ao rodar de novo `reexporta.py`, `p06_distribuidoras.py`, `p02_p04.py` e `painel.py`, dos 34 CSVs comparados (`exportacao/`, `fonte_ancine/` e `painel/`), 33 saíram idênticos e 1 diferia só na ordem das linhas, corrigido com desempate. |

## Contagem final de suspeitos

- **Total:** 17 obras com `flag_suspeita_codigo` (15 B e 2 E); 15 pela regra automática e 2 por exceção manual.
- **Na base final** (`vw_final_lancamento`, 4.389 obras): 9, todas nacionais (0,54% das 1.660).

| Faixa | Nacionais | Suspeitas | Estrangeiras | Total |
|---|---|---|---|---|
| pequeno | 518 | 4 (Cicatrizes, Maya, Memória, Viúva Negra) | 313 | 831 |
| médio | 594 | 3 (Greta, Homem Aranha*, Resistência) | 732 | 1.326 |
| grande | 548 | 2 (O Coringa do Cinema*, Obsessão) | 1.684 | 2.232 |
| **Total** | **1.660** | **9** | **2.729** | **4.389** |

\* exceção manual.

## Para reproduzir

Com o banco no estado atual, rode nesta ordem (pasta do projeto como argumento):

`suspeita_manual` → `reexporta` → `rodada` → `p03` → `sensibilidade_grande` → `p06_distribuidoras` → `painel` → `resumo` → `p02_p04`

`final.py` não deve ser rodado inteiro, porque recria `vw_final_lancamento` sem `tipo_obra` e `tipo_obra_final`; `reexporta.py` usa só os blocos de exportação dele. A extração do PDF (`extrai_listagem_ancine.py`) precisa de `pdfplumber`.

---

# Versão congelada v1.2

- **Data:** 16/11/2026
- **Base:** a v1.1, com as mesmas regras e o mesmo banco, mudando só os dois pontos abaixo.

## O que mudou desde a v1.1

1. **Conclusão da verificação de animação de 2024–2026 (decisão 10).** As obras nacionais lançadas de 2024 a 2026 com mais de 25 mil espectadores foram verificadas por pesquisa. São duas animações:
   - Arca de Noé (já marcada);
   - Eu e Meu Avô Nihonjin (B2500237700000, 2025, 42.090 espectadores). Fonte: AdoroCinema a lista como "Animação, Família"; estreia em 16/10/2025; Pinguim Content / H2O Films. Fica registrada na nova tabela `verificacao_animacao`.

   Nas 28 obras com mais de 96 mil espectadores, só Arca de Noé é animação. Com isso, os nacionais lançados passam a ter 25 animações (eram 24), e `obra` passa a ter 244 (eram 243).
2. **Novo 5º lugar da pergunta 4.** Eu e Meu Avô Nihonjin (42.090; distribuidora H2O Films, segundo pesquisa no AdoroCinema) entra no lugar de Historietas Assombradas - O Filme (33.494). Os quatro primeiros não mudam: Arca de Noé, Lino, Bugigangue no Espaço e Chef Jack.

## Arquivos que mudaram (hash antes × depois, rodando a cadeia inteira)

- `exportacao/p04_top5_animacoes.csv`: novo 5º lugar.
- `painel/dim_obra.csv`: uma linha, Eu e Meu Avô Nihonjin com `tipo_obra = animacao`.
- `painel/LEIAME.md`: contagem de animações.
- `exportacao/p03_top5_grupos_exibidores.csv`: só a coluna `razao_social_exemplo`. Ela vinha de um `any_value` que variava entre execuções e agora é a razão social do exibidor de maior público no grupo. Grupos e públicos não mudaram.

Todos os outros arquivos de `exportacao/` e `painel/`, e o `resumo_p07_p08_p09.md`, ficaram idênticos byte a byte, inclusive a pergunta 2, que usa só estreias de 2017–2023 com par na ANCINE. Os suspeitos continuam 17, com 9 na base final. As limitações novas (itens 6 a 8) estão em "Limitações conhecidas" no `decisoes.md`.
