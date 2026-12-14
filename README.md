# Cinema brasileiro nas salas, 2017–2026 (dados abertos da ANCINE)

Dashboard em Power BI sobre como os filmes nacionais se comportam em cartaz, comparados aos estrangeiros.

## Prévia

![Visão geral](imagens/pagina-1.png)
![Primeira semana e vida útil](imagens/pagina-2.png)
![Tempo em cartaz](imagens/pagina-3.png)
![Estados](imagens/pagina-4.png)
![Animações](imagens/pagina-5.png)
![Métodos e limites](imagens/pagina-6.png)

## Em 4 frases

1. Usei os relatórios diários de bilheteria da ANCINE (664 arquivos semanais, cerca de 38,7 milhões de linhas, de 01/01/2017 a 04/11/2026), organizados num banco DuckDB.
2. Transformei as linhas em filmes, "corridas" em cartaz e faixas de tamanho, e comparei nacionais e estrangeiros com intervalos de confiança de 95%.
3. O dashboard tem 6 páginas: Visão geral, Primeira semana e vida útil, Tempo em cartaz, Estados, Animações, Métodos e limites.
4. O projeto descreve o que aconteceu e mede a incerteza; não afirma causas.

## O que o dashboard mostra (exemplos)

- Em 2025, os filmes nacionais tiveram 11,3 milhões de espectadores, 9,96% do público total.
- Entre os filmes de faixa grande, a mediana da queda semanal de público é de cerca de 55% para os nacionais e 64% para os estrangeiros, e esse resultado se mantém com limites de corrida de 14, 28 ou 56 dias.
- Por habitante, DF e RJ ficam à frente de SP em todos os anos de 2017 a 2025.
- São 25 animações entre 1.660 filmes nacionais lançados; três títulos concentram 77,6% do público das animações.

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
- `dashboard_cinema_brasileiro.pdf`: as 6 páginas, sem interatividade (filtros no estado padrão: limite de 28 dias; ano 2025).

## Fonte dos dados

Relatório de bilheteria diária da ANCINE, publicado no Portal Brasileiro de Dados Abertos (dados.gov.br); população: IBGE, Censo 2022.
Catálogo da ANCINE no dados.gov.br: https://dados.gov.br/dados/organizacoes/visualizar/agencia-nacional-do-cinema-ancine
Página de dados abertos da ANCINE: https://www.gov.br/ancine/pt-br/oca/dados-abertos
