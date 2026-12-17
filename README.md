# Cinema brasileiro nas salas, 2017–2026 (dados abertos da ANCINE)

Dashboard em Power BI sobre como os filmes nacionais se comportam em cartaz, comparados aos estrangeiros.

**Pergunta:** o cinema nacional se sustenta em cartaz tanto quanto o estrangeiro? Onde ele vai bem e onde fica para trás?
**Para quem:** produtoras, distribuidoras e qualquer pessoa que acompanhe o mercado audiovisual brasileiro.

**[Ver o dashboard completo em PDF](dashboard_cinema_brasileiro.pdf)** (6 páginas, sem interatividade)

![Visão geral](imagens/pagina-1.png)

## O que descobri

- **Público:** em 2025, os filmes nacionais somaram 11,3 milhões de espectadores, 9,96% do público total.
- **Fôlego em cartaz:** entre os filmes de faixa grande, a mediana da queda semanal de público é de cerca de 55% para os nacionais e 64% para os estrangeiros. O resultado se mantém ao mudar o critério de corrida (14, 28 ou 56 dias).
- **Estados:** por habitante, DF e RJ ficam à frente de SP em todos os anos de 2017 a 2025.
- **Animações:** são 25 animações entre 1.660 filmes nacionais lançados, e três títulos concentram 77,6% do público das animações.

O projeto descreve o que aconteceu e mede a incerteza; não afirma causas.

## Prévia das páginas

![Primeira semana e vida útil](imagens/pagina-2.png)
![Tempo em cartaz](imagens/pagina-3.png)
![Estados](imagens/pagina-4.png)
![Animações](imagens/pagina-5.png)
![Métodos e limites](imagens/pagina-6.png)

## Como foi feito

- **Dados:** relatórios diários de bilheteria da ANCINE, 664 arquivos semanais, cerca de 38,7 milhões de linhas, de 01/01/2017 a 04/11/2026, organizados num banco DuckDB.
- **Tratamento:** as linhas viraram filmes, "corridas" em cartaz (cada período contínuo de exibição) e faixas de tamanho. Nacionais e estrangeiros foram comparados com intervalos de confiança de 95%.
- **Dashboard:** 6 páginas no Power BI: Visão geral, Primeira semana e vida útil, Tempo em cartaz, Estados, Animações, Métodos e limites.

**Código:** tratamento e análise em Python e DuckDB (SQL dentro dos scripts), na pasta [`scripts/`](scripts/), com a ordem de execução explicada. As regras e decisões do projeto estão em [`docs/`](docs/).

## 5 decisões de método

1. **Filme**: uma obra identificada pela chave CPB/ROE, somando todas as semanas.
2. **Corrida**: uma nova corrida começa quando o filme passa mais de 28 dias sem exibição. Testei 14 e 56 dias.
3. **Faixa de tamanho**: pequeno (menos de 5 salas no máximo num dia), médio (5 a 19), grande (20 ou mais).
4. **Códigos suspeitos**: ficam marcados, não são removidos.
5. **Estado**: é a UF da sala, não a de quem assistiu; a população vem do Censo 2022.

Também: intervalos de 95% por bootstrap (10.000 reamostragens); animação = gênero ANCINE até 2023 e, de 2024 a 2026, só títulos com mais de 25 mil espectadores verificados à mão (híbridos contam como ação real); distribuidora só existe de 2017 a 2023.

## O que o projeto não afirma

- Causas: os dados descrevem, não explicam por quê.
- Onde mora o espectador: só sabemos onde fica a sala.
- Anos incompletos: 2026 vai só até 04/11 e fica fora das comparações por ano.

## Arquivos

- `bilheteria_cinema_brasileiro.pbix`: o dashboard (abre no Power BI Desktop).
- `imagens/`: as 6 páginas em PNG.
- `scripts/`: o código em Python e DuckDB (os dados brutos não estão no repositório).
- `docs/`: perguntas, decisões de método e versão congelada.
- `dashboard_cinema_brasileiro.pdf`: as 6 páginas, sem interatividade (filtros no estado padrão: limite de 28 dias; ano 2025).

## Fonte dos dados

Relatório de bilheteria diária da ANCINE, publicado no Portal Brasileiro de Dados Abertos (dados.gov.br); população: IBGE, Censo 2022.
Catálogo da ANCINE no dados.gov.br: https://dados.gov.br/dados/organizacoes/visualizar/agencia-nacional-do-cinema-ancine
Página de dados abertos da ANCINE: https://www.gov.br/ancine/pt-br/oca/dados-abertos
