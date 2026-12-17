# Perguntas do projeto — Bilheteria do cinema brasileiro (ANCINE)

Congeladas em 13/11/2026, **antes de ver qualquer resultado**. Qualquer mudança depois disso entra na seção "Alterações" no final, com data e motivo.

## Regras gerais (valem para todas)

- **Dados:** relatório de bilheteria diária por exibidoras (ANCINE), no banco `bilheteria.duckdb`.
- **Janela:** 01/01/2017 a 04/11/2026. 2016 fica de fora (cobertura de salas parcial).
- **Chave da obra:** `CPB_ROE`. **Nacional** = prefixo B. **Genéricos** (G) ficam fora.
- **Sucesso** = público (ingressos). Não há renda nos dados.
- **Anos completos para comparar:** 2017, 2018, 2019, 2022, 2023, 2024, 2025. 2020 e 2021 são pandemia e 2026 é parcial.
- **Lançamento** (perguntas por filme): obra com 7 ou mais dias com sessão na corrida principal (a de maior público), com estreia (início dessa corrida) entre 01/01/2017 e 30/09/2026, primeira sessão na base a partir de 01/01/2017 e sem relançamentos fortes (view `vw_final_lancamento`; ver Alterações).
- **Faixa de tamanho** (comparações entre filmes): pequeno (menos de 5 salas no máximo num dia), médio (5 a 19), grande (20 ou mais).
- **Corrida:** período contínuo em cartaz; termina com intervalo maior que 28 dias sem sessões. Sempre testar 14 e 56 dias.
- **O que os dados não têm:** renda, gênero, distribuidora, duração, orçamento, marketing. Nenhuma pergunta afirma causa, só descreve e compara.

---

## 1. A primeira semana pesa mais para filme nacional do que para estrangeiro?
- **Medida:** fração do público da primeira corrida que vem da semana de estreia.
- **Base:** `vw_lancamento`. Comparar nacionais e estrangeiros **dentro de cada faixa de tamanho**.
- **Cuidado:** sem separar por tamanho, a diferença pode ser só "nacional estreia em menos salas".
- **Me faria concluir o contrário:** se dentro das faixas as medianas forem parecidas, a diferença vem do tamanho do lançamento, não da nacionalidade.

## 2. O que as animações brasileiras de maior público têm em comum?
- **Medida:** descrição (não explicação) de salas na estreia, mês de estreia, áudio (dublado ou original), 3D, exibidor, comparando com as demais nacionais.
- **Base:** nacionais com `is_animacao` marcado à mão.
- **Cuidado:** amostra pequena. Sem teste estatístico forte; só descrever.
- **Me faria concluir o contrário:** se as animações de sucesso tiverem o mesmo perfil dos outros nacionais de sucesso, não há padrão próprio da animação.

## 3. O que os nacionais de maior público têm em comum?
- **Medida:** as mesmas variáveis da pergunta 2, comparando o **top 10% por público** contra os demais nacionais. Repetir com top 5% e top 20%.
- **Cuidado:** comparar sempre campeões **contra os demais**; só olhar campeões mostra o que é comum a todos os filmes.
- **Me faria concluir o contrário:** se uma característica for igualmente comum nos dois grupos, ela não distingue sucesso.

## 4. Quais as 5 animações brasileiras de maior público?
- **Medida:** público total (todas as corridas somadas).
- **Base:** todos os nacionais lançados (`vw_final_lancamento`), com animação definida por `tipo_obra_final` (gênero ANCINE em 2017–2023; verificação manual em 2024–2026; decisão 10).
- **Cuidado:** relançamentos e homônimos (conferir o `CPB_ROE`).

## 5. Quais estados mais sustentam o cinema brasileiro?
- **Medida:** (a) público de nacionais por 100 mil habitantes; (b) participação do nacional no público total da UF.
- **Base:** `vw_analise` + população do IBGE por UF. Anos completos.
- **Cuidado:** UF da **sala**, não do espectador. Ranking absoluto só repetiria a população.
- **Me faria concluir o contrário:** se a ordem por habitante for igual à ordem absoluta, não há "estado que sustenta" além do tamanho.

## 6. O público de nacionais é concentrado em poucos títulos e poucos exibidores?
- **Medida:** % do público de nacionais nos 10 maiores títulos de cada ano; participação dos nacionais no público total por ano; % do público nos 5 maiores exibidores.
- **Cuidado:** distribuidora não existe neste conjunto. Só filme e exibidor.

## 7. O número de salas na estreia explica o público da primeira semana?
- **Medida:** relação entre máximo de salas na semana de estreia e público da semana (escala logarítmica), nacionais e estrangeiros.
- **Base:** `vw_lancamento`.
- **Me faria concluir o contrário:** se a relação for fraca entre os nacionais, o público não depende só de distribuição.

## 8. Quanto tempo um nacional fica em cartaz, comparado a um estrangeiro?
- **Medida:** semanas na primeira corrida, queda semanal mediana de público e % que sai em até 2 semanas. Por faixa de tamanho.
- **Base:** `vw_lancamento`, estreias 2017–2019 e 2022 a 09/2026. Excluir `flag_em_cartaz_covid`. Mostrar os três limites (14, 28, 56 dias).
- **Cuidado:** a conclusão depende do limite de corrida; declarar isso.

## 9. Os nacionais vão melhor em certas épocas do ano?
- **Medida:** público da semana de estreia por mês de estreia (e férias de julho e dezembro), **dentro de cada faixa de tamanho**.
- **Me faria concluir o contrário:** se, controlando o tamanho, o efeito do mês desaparecer, não há sazonalidade própria do nacional.

## 10. O público de nacionais já voltou ao nível pré-pandemia?
- **Medida:** público anual de nacionais e de estrangeiros em 2022 a 2025, relativo à média de 2017 a 2019. Total e por UF.
- **Cuidado:** 2026 só entra comparando o mesmo período do ano (janeiro a outubro).

---

## Alterações (preencher depois, com data e motivo)

- **13/11/2026 — Estreia e base de lançamento.** A estreia passou de "primeira corrida" para "corrida principal (maior público)", com primeira sessão na base a partir de 2017 e relançamentos fortes fora. A base das perguntas por filme passa de `vw_lancamento` para `vw_final_lancamento` (linha "Lançamento" das Regras gerais atualizada). **Motivo:** corrida fantasma, isto é, sessões com público mínimo meses antes do lançamento real, que erram a data de estreia e distorcem a primeira semana (entrada 7 do `decisoes.md`).

- **16/11/2026 — Teste de sensibilidade: faixa grande subdividida (perguntas 1 e 8).** As perguntas 1 e 8 foram refeitas com a faixa grande dividida em três subfaixas: 20 a 99, 100 a 299 e 300 ou mais salas. A variável é a mesma que define a faixa: máximo de salas num dia da corrida principal. Pequeno e médio continuam iguais. O resultado principal **não muda**: as faixas de tamanho da regra geral continuam as mesmas, e isto é só um teste complementar. **Motivo:** a faixa grande é heterogênea. Nela, a mediana do máximo de salas num dia da semana de estreia (pergunta 7) é de 38 nos nacionais e de 145,5 nos estrangeiros, então a comparação dentro da faixa ainda pode refletir o tamanho do lançamento. Obras por subfaixa (nacionais / estrangeiras): 20–99: 295 / 566; 100–299: 109 / 358; 300+: 144 / 760. Script: `scripts/sensibilidade_grande.py`. Saídas: `exportacao/sens_grande_contagem.csv`, `sens_grande_p01.csv` e `sens_grande_p08.csv`, com n, mediana e IC 95% por bootstrap (10.000 reamostragens) por grupo, com e sem suspeitos.

- **16/11/2026 — Pergunta 4: sem casos mistos.** Sai da Base a frase "casos mistos (animação e ação real) listados à parte". **Motivo:** a categoria "misto" foi descartada (decisão 10 do `decisoes.md`). O critério de animação passa a ser o gênero ANCINE "Animação" (listagem de lançamentos, para 2017–2023) ou a verificação manual por pesquisa (2024–2026), na coluna `tipo_obra_final`.
- **16/11/2026 — Pergunta 2: análise só descritiva, de 2017 a 2023.** A pergunta 2 será uma análise descritiva, sem teste estatístico, e a comparação fica restrita a 2017–2023. **Motivo:** há só 24 animações nacionais lançadas (`tipo_obra_final`), poucas para inferência. Além disso, de 2017 a 2023 o gênero vem da ANCINE, e de 2024 em diante só há verificação manual.
- **16/11/2026 — Pergunta 6: inclui distribuidora, de 2017 a 2023.** A pergunta 6 passa a medir também a participação das 5 maiores distribuidoras no público de obras nacionais, por ano, mas só de 2017 a 2023 (`exportacao/p06_distribuidoras_2017_2023.csv`). As obras sem par na listagem são contadas à parte. **Motivo:** a distribuidora não existe na base de sessões e vem da listagem ANCINE de lançamentos, que vai só até 2023 (decisão 11 do `decisoes.md`).
- **16/11/2026 — Pergunta 4: base ampliada.** A Base deixa de ser "top 100 nacionais por público, com marcação manual de animação" e passa a ser "todos os nacionais lançados (`vw_final_lancamento`), com animação definida por `tipo_obra_final` (gênero ANCINE em 2017–2023; verificação manual em 2024–2026; decisão 10)". **Motivo:** com o gênero ANCINE, a animação fica definida para todos os nacionais de 2017–2023, e não só para os 100 marcados à mão. Isso evita o viés de seleção da marcação restrita ao top 100.
- **16/11/2026 — Exceção manual de suspeito: HOMEM ARANHA.** A obra B0500409500000 passa a ser suspeita por exceção manual (tabela `suspeita_manual`; decisão 6 do `decisoes.md`). As versões "sem suspeitos" de todas as exportações foram refeitas. **Motivo:** erro claro de código. As sessões são de Homem-Aranha: Sem Volta para Casa (56.839 espectadores em dez/2021–fev/2022) e da versão estendida, e a regra automática não pega o caso porque o título é diferente.
- **16/11/2026 — Bootstrap reprodutível.** As consultas que alimentam o bootstrap passaram a ter ordem fixa (por `cpb_roe`). Os ICs de todas as perguntas mudaram na 3ª casa decimal em relação a 13/11/2026; medianas, quartis e n não mudaram. **Motivo:** sem ordem fixa, a mesma semente sorteava amostras diferentes a cada execução, e os ICs não eram reproduzíveis.
- **16/11/2026 — Exceção manual de suspeito: O CORINGA DO CINEMA.** A obra B1900391400000 passa a ser suspeita por exceção manual (decisão 6 do `decisoes.md`). As versões "sem suspeitos" de todas as exportações foram refeitas. **Motivo:** erro claro de código, com três sinais: 72% do público em sessões dubladas e o resto em legendadas; primeira sessão a 6 dias da de Coringa (E1900357300000); nenhum par na listagem ANCINE.
- **16/11/2026 — Congelamento da v1.1.** As regras e as exportações foram congeladas como v1.1 (`versao_congelada.md`), com a regra de exceções manuais de suspeito (decisão 6) e as "Limitações conhecidas" do `decisoes.md`. **Motivo:** fechar a rodada de 16/11/2026: animação, listagem ANCINE, distribuidora, exceções de suspeito, reprodutibilidade dos ICs e teste da faixa grande.
- **16/11/2026 — v1.2.** A verificação de animação das obras nacionais de 2024–2026 com mais de 25 mil espectadores foi concluída e incluiu Eu e Meu Avô Nihonjin. O 5º lugar da pergunta 4 passa a ser essa obra (42.090), no lugar de Historietas Assombradas (33.494). **Motivo:** concluir a verificação prevista na decisão 10.
