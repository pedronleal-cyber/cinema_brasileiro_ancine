# Decisões do projeto

1. Chave da obra: CPB_ROE, não o título. O título se repete (101 títulos têm mais de 
   um código, como remakes e homônimos), falta em 14,2% das linhas e tem erros de 
   caractere. A chave precisa ser única, sempre preenchida e estável.
2. Análise a partir de 2017: em 2016 poucas salas reportavam (12 em jan/2016, 2.497 em 
   ago/2016, 3.010 em jan/2017). Comparar 2016 com 2017 mostraria um "crescimento" 
   que é só cobertura. Decisão natural, vinda dos dados.
3. Nacional: prefixo B do CPB_ROE (E estrangeira, G genérica). As 107 obras B com país 
   estrangeiro (ex.: Bacurau) contam como nacionais; as 14 E com Brasil (ex.: Ad Astra) 
   não. Genéricos (mostras, eventos) ficam fora.
4. Corrida e 28 dias: corrida é um período contínuo em cartaz; termina quando passam mais 
   de 28 dias sem sessões. Serve para separar relançamentos (ex.: As Memórias de 
   Marnie, de 2016 a 2026). Não há corte natural nos dados: 28 é convenção. Sempre 
   testar 14 e 56 dias (obras com mais de uma corrida: 47%, 41%, 34%).
5. Lançamento (perguntas por filme): exige 7 ou mais dias com sessão na corrida 
   considerada. Motivo: a "primeira semana" precisa de uma semana para comparar com o 
   resto, e isso tira eventos curtos (shows). Não cortar por número de salas, porque 
   filme nacional estreia em poucas salas por natureza e cortar criaria viés de seleção. 
   Em vez disso, comparar dentro de faixas: pequeno (menos de 5 salas), médio (5 a 19), 
   grande (20 ou mais). Os cortes 5 e 20 são convenção; testar outros valores.
6. Códigos suspeitos: algumas obras parecem ter sido cadastradas com código errado 
   por cinemas pequenos, geralmente um B (brasileiro) no lugar do E de um filme 
   estrangeiro (ex.: Viúva Negra). Em 2 casos é o contrário: o E pequeno é o errado 
   (Aquarius, Não Sou Nada). A checagem é um piso, porque só pega pares com o mesmo 
   título e primeira sessão a até 7 dias, e tem falso positivo (Greta). São 15 obras 
   marcadas (13 B e 2 E); na base final, 7 de 4.389 obras de lançamento (0,16%), 
   todas nacionais (0,42% dos 1.660 nacionais). Decisão: marcar 
   o membro de menor público do par, não corrigir nem excluir por padrão, e rodar 
   as análises com e sem eles. 
   Exceção manual (16/11/2026): HOMEM ARANHA (B0500409500000) também é suspeito, pela 
   tabela `suspeita_manual`, que `vw_obra_suspeita_v2` lê (coluna `flag_suspeita_manual`). 
   As sessões caem junto das estreias de Homem-Aranha: Sem Volta para Casa (corrida de 
   15/12/2021 a 23/02/2022, 56.839 espectadores) e da versão estendida (set/2022, 569), 
   sempre em 3 a 5 exibidores pequenos; o total da obra é 57.595. A regra automática não 
   pega o caso: o título normalizado é diferente ("HOMEM ARANHA" × "HOMEM-ARANHA: SEM 
   VOLTA PARA CASA") e a primeira sessão do código B (25/07/2019) está longe de qualquer 
   E com o mesmo título. Achado no cruzamento com a listagem ANCINE (obra B sem par). 
   Exceção manual (16/11/2026): O CORINGA DO CINEMA (B1900391400000) também é suspeito, 
   pelos mesmos motivos e na mesma tabela, com três sinais: 
   (a) 72% do público (43.913 de 61.000) em sessões "DUBLADO" e o resto em sessões 
   legendadas, o que não faz sentido em obra brasileira; 
   (b) primeira sessão em 02/10/2019, a 6 dias da de Coringa (E1900357300000, 26/09/2019); 
   (c) não tem par na listagem ANCINE de lançamentos 2009–2023. 
   A regra automática não pega o caso porque o título é diferente ("O CORINGA DO CINEMA" 
   × "CORINGA"). 
   Com as duas exceções, são 17 suspeitas (15 B e 2 E); na base final, 9 de 4.389, todas 
   nacionais (0,54% dos 1.660). 
   Regra para exceções manuais (redação final, 16/11/2026): 
   (a) Candidato: obra B com mais de 0,1% do público nacional em algum ano e pelo menos dois 
   destes sinais mecânicos: dublado alto (mais de 50% do público em sessões "DUBLADO"); 
   sem par na listagem ANCINE de lançamentos 2009–2023; primeira sessão a até 7 dias da 
   de uma obra E de título relacionado. 
   (b) Confirmação: verificação do título (de que filme estrangeiro as sessões parecem 
   ser). Só o caso confirmado entra em `suspeita_manual`. 
   (c) Falsos positivos verificados e casos não resolvidos vão para "Limitações 
   conhecidas", no fim deste arquivo. 
   Sobre o limiar de 0,1%: ele não foi definido antes dos dados. Foi calibrado depois 
   que HOMEM ARANHA (5,6% do público nacional de 2021) e O CORINGA DO CINEMA (0,26% do de 
   2019) foram identificados e confirmados. Um limiar inicial de 0,5% foi descartado por 
   ser alto demais: deixaria de fora O CORINGA, um caso confirmado. 
   Os sinais mecânicos dos dois casos confirmados: HOMEM ARANHA tem dublado alto (91%) e 
   não tem par; O CORINGA tem os três. 
   Sobre o sinal da data: ele só vale com título relacionado, porque quase toda obra tem 
   alguma obra E estreando a até 7 dias.
7. Corrida fantasma (DECIDIDA): algumas obras têm sessões com público 
   mínimo meses antes do lançamento real (ex.: Avatar 2, 35 espectadores em set/2022). 
   Usar a primeira sessão como estreia erra a data e distorce a primeira semana. 
   Estreia = início da corrida de maior público; exige primeira sessão na base a 
   partir de 2017; relançamentos fortes ficam fora das perguntas por filme. 
   Alternativa testada (primeira corrida com 10% ou mais do público): discorda em 
   250 obras, quase todas relançamentos.
8. Regras congeladas em 13/11/2026 (v1.0) e de novo em 16/11/2026 (v1.1, descrita em 
   `versao_congelada.md`). Mudanças só com erro claro, registradas em Alterações no 
   perguntas.md.
9. População por UF (pergunta 5): população residente do Censo Demográfico 2022 do IBGE, 
   SIDRA tabela 4709 ("População residente, variação absoluta de população residente e 
   taxa de crescimento geométrico"), variável 93, nível UF. Página: 
   https://sidra.ibge.gov.br/tabela/4709 · consulta usada: 
   https://apisidra.ibge.gov.br/values/t/4709/n3/all/v/93/p/2022 (baixada em 13/11/2026). 
   Soma das 27 UFs = 203.080.756, igual ao total Brasil da mesma tabela. Usamos o Censo 
   2022 como população fixa para todos os anos (2017 a 2025), sem estimativas anuais.
10. Critério de animação (revisto em 16/11/2026): uma obra é animação quando o gênero 
   dela na listagem ANCINE de lançamentos 2009–2023 é "Animação" (tabela 
   `listagem_ancine`, cruzada por CPB_ROE), o que vale para as estreias de 2017 a 2023. 
   Para obras sem par na listagem (2024 a 2026), conta a verificação manual por pesquisa. 
   A verificação das obras nacionais lançadas de 2024 a 2026 com mais de 25 mil 
   espectadores foi concluída em 16/11/2026. Duas são animação: Arca de Noé 
   (B2400283000000, 2024, pela marcação manual) e Eu e Meu Avô Nihonjin (B2500237700000, 
   2025, pela tabela `verificacao_animacao`; fonte: AdoroCinema a lista como "Animação, 
   Família", estreia em 16/10/2025, Pinguim Content / H2O Films). As demais dessa faixa 
   são ação real. Entre as 28 obras B lançadas de 2024 a 2026 com mais de 96 mil 
   espectadores, só Arca de Noé é animação. Cinco foram conferidas por pesquisa: 100 
   Dias, Agentes Muito Especiais, (Des)Controle, O Rei da Feira e C.I.C - Central de 
   Inteligência Cearense. As demais foram classificadas pelo gênero conhecido. A coluna `tipo_obra_final` (em `obra` 
   e em `vw_final_lancamento`) só tem dois valores: `animacao` ou vazio (não é animação 
   ou não foi verificada). Nos 1.660 nacionais lançados, são 25 animações: 23 pela ANCINE, 
   Arca de Noé e Eu e Meu Avô Nihonjin. 
   Filmes de ação real com personagem animado ou feito em CG contam como ação real. 
   A categoria "misto" foi descartada em 16/11/2026, por três motivos: o critério era 
   subjetivo; só cobria as 100 maiores obras, o que cria viés de seleção; e a ANCINE não 
   tem essa classe. 
   As 5 obras que estavam como `misto` (O Auto da Compadecida 2, Turma da Mônica - Laços, 
   Chico Bento e a Goiabeira Maraviosa, Turma da Mônica: Lições e Pluft, o Fantasminha) 
   passaram a vazio em `obra.tipo_obra` e em `tipo_obra_final`. Nenhuma delas é animação 
   pela ANCINE: as três de 2019 a 2022 são Ficção, e as duas de 2024 e 2025 não têm par. 
   A tabela `marcacao_tipo_obra` guarda a marcação original sem alteração (92 
   `acao_real`, 3 `animacao`, 5 `misto`), só para registro. 
   Nenhuma obra marcada como `acao_real` aparece como Animação na ANCINE. 
   Limite: obras de 2024 a 2026 com até 25 mil espectadores não foram verificadas e ficam 
   vazias, mesmo que sejam animação. A verificação também não alcança obras fora da 
   janela de lançamento: Galinha Pintadinha, O Filme (B2600281500000, 142.246 
   espectadores) estreou em 01/10/2026, depois do corte de 30/09/2026, e não está em 
   `vw_final_lancamento`.
11. Distribuidora só de 2017 a 2023 (16/11/2026): a distribuidora vem da listagem ANCINE 
   de lançamentos 2009–2023, cruzada por CPB_ROE; a base de sessões não tem distribuidora. 
   Por isso, análises com distribuidora (como a pergunta 6 com distribuidora, em 
   `exportacao/p06_distribuidoras_2017_2023.csv`) usam só as sessões de 2017 a 2023. 
   Obras lançadas a partir de 2024 não têm par: das estreias nacionais de 2024 a 2026, 
   só 3 de 570 casam. 
   De 2017 a 2023, as obras nacionais sem par somam de 0,07% a 0,8% do público nacional 
   do ano, exceto em 2021 (6,6%), que inclui o código B "HOMEM ARANHA" (B0500409500000), 
   aparentemente sessões de Homem-Aranha: Sem Volta para Casa cadastradas com código 
   nacional; a regra de suspeitos da decisão 6 não pega esse caso. A quantidade de obras 
   sem par por ano está no mesmo CSV. 
   A revisar: os nomes de distribuidora são usados como estão na listagem, e cada 
   codistribuição conta como uma entidade própria (ex.: "Downtown/Paris" separada de 
   "Paris" e de "Downtown").

12. Fonte dos dados e arquivo dos originais (16/11/2026): os dados brutos são o 
   relatório de bilheteria diária de obras por exibidoras da ANCINE, publicado no portal 
   de dados abertos (dados.gov.br / ANCINE) e baixado em novembro de 2026: 664 arquivos 
   `bilheteria-diaria-obras-por-exibidoras-AAAA-MM-sNN.csv`, com 8.949.226.648 bytes. 
   Os CSVs não foram alterados (`conferencia.md`, seção 4). Para a reprodução do projeto, 
   os 664 originais estão em `csv_originais.zip` (1.224.739.925 bytes, compressão 
   deflate), com o SHA-256 em `csv_originais.sha256.txt` 
   (62aacb6f6eacbdd89846c97d44a7e516b57a5821d91ec0981f7204ec8a058898). O zip foi conferido: 
   tem 664 arquivos, o tamanho descompactado é igual ao dos originais, o CRC de todos os 
   arquivos está correto e 3 CSVs extraídos têm o mesmo SHA-256 dos originais 
   (`scripts/zip_originais.py`). 
   Os 664 CSVs soltos foram removidos da pasta em 16/11/2026, depois de conferidos o 
   tamanho e o SHA-256 do zip e a presença de cada CSV nele, com o mesmo tamanho. O zip é 
   o original preservado, com cópia no OneDrive do autor. 
   Para refazer o banco do zero, é preciso descompactar o zip antes. Descompacte numa 
   pasta própria, por exemplo `dados_brutos/csv/`, e não na raiz: `scripts/stage.py` lê 
   `<pasta>/*.csv`, e na raiz estão também `animacoes_marcadas.csv` e 
   `animacoes_para_marcar.csv`, que têm outras colunas. Depois rode `stage.py <pasta dos 
   CSVs> <staging>` e `build.py <staging> <banco>`, e confira com `conf.py`.

## Limitações conhecidas

Registradas em 16/11/2026, pela regra de exceções manuais da decisão 6, item (c).

1. "Dublado" sozinho gera falsos positivos. Em obra brasileira, o exibidor costuma 
   registrar o áudio em português como "DUBLADO", com pouco ou nenhum público em sessões 
   legendadas. A varredura (`exportacao/varredura_b_dublado.csv`: obras B com mais de 50% 
   do público dublado e mais de 5 mil espectadores) achou 16 obras. Estes são falsos 
   positivos verificados (obras brasileiras legítimas, não marcadas):
   - Os Dez Mandamentos (B1600036400000): 81% dublado, 0% legendado, tem par na ANCINE; 
     0,53% do público nacional de 2016.
   - Mais Forte que o Mundo - A História de José Aldo (B1600294500000): 63% dublado, tem 
     par; 0,29% (2016).
   - Porta dos Fundos - Contrato Vitalício (B1600368700000): 68% dublado, tem par; 
     0,25% (2016).
   - Mãe Só Há Uma (B1600416100000): 67% dublado, tem par; 0,11% (2016).
   - BABENCO - Alguém Tem que Ouvir o Coração e Dizer: Parou (B2000006500000): é 
     candidato pelo item (a), com 0,27% do público nacional de 2021 e dois sinais (54% 
     dublado e sem par na ANCINE), mas a verificação o descartou: é um documentário 
     brasileiro, exibido por 38 exibidores em 17 UFs, sem filme estrangeiro de título 
     relacionado e com só 3% de público legendado. Passa no limiar só por causa do 
     denominador de 2021 (2.013 espectadores num total nacional de 747.793; em 2020, o 
     ano da estreia, foram 0,07%). Passa no sinal "dublado" pelo registro do exibidor.
2. Caso não resolvido, abaixo do limiar: PANTERA NEGRA - EMICIDA (B1800085800000), 2018, 
   5.836 espectadores (0,025% do público nacional de 2018). Tem dublado alto (94%), 6% 
   legendado, nenhum par na ANCINE e público concentrado em fev–mar/2018, na estreia de 
   Pantera Negra (E1700512400000), em 3 exibidores. Não foi marcado porque está abaixo do 
   limiar de 0,1%; o efeito nas análises é desprezível.
3. A regra automática e a exceção manual são um piso: só pegam códigos trocados que 
   deixam rastro no título, na data, no áudio ou na falta de par na ANCINE. Obras abaixo 
   do limiar de materialidade não são verificadas.
4. Codistribuição na listagem ANCINE (16/11/2026): a listagem escreve codistribuições 
   como entradas próprias. Por exemplo, "Downtown/Paris" aparece separada de "Downtown" e 
   de "Paris". A análise principal da pergunta 6 com distribuidora mantém os nomes como 
   estão (`exportacao/p06_distribuidoras_2017_2023.csv`). A sensibilidade, que junta 
   "Downtown", "Paris" e "Downtown/Paris", está em 
   `exportacao/p06_distribuidoras_2017_2023_sens_downtown_paris.csv`. Outras variantes 
   (por exemplo, "Downtown/Paris/Riofilme") ficam separadas nas duas versões; pesam no 
   máximo 0,03% do público nacional do ano. Nas duas versões, as 5 maiores distribuidoras 
   ficam com 73% a 99% do público nacional (principal) ou 80% a 99,5% (sensibilidade), de 
   2017 a 2023. Muda a participação da maior distribuidora: em 2022, por exemplo, 32,6% na 
   principal e 61,4% na sensibilidade.
5. "Maior distribuidora" depende da codistribuição (16/11/2026): nenhum número de 
   participação da maior distribuidora (pergunta 6 com distribuidora) deve ser citado sem 
   a ressalva do item 4. Esse número muda muito entre a versão principal e a 
   sensibilidade "Downtown + Paris": 32,6% × 61,4% em 2022, 60,0% × 78,5% em 2019 e 
   17,7% × 22,2% em 2023. Já a participação das 5 maiores muda pouco e mantém a mesma 
   tendência. Na principal, ela fica em 84,7% a 99,3% de 2017 a 2022 e cai para 73,1% 
   em 2023. Na sensibilidade, fica em 86,2% a 99,5% e cai para 80,2% em 2023.
6. Animações fora da pergunta 4 (16/11/2026): GALINHA PINTADINHA, O FILME 
   (B2600281500000) tem 142.246 espectadores, mas estreou em 01/10/2026, depois do corte 
   da regra de lançamento (estreia até 30/09/2026, mantido), e não está em 
   `vw_final_lancamento`. Por isso fica fora da pergunta 4. Se estivesse dentro, seria o 
   3º lugar. Outros dois títulos foram conferidos e estão dentro do critério, mas com menos 
   público que o 5º lugar (42.090): CORDÉLICOS, A ORIGEM DO CABRA DA PESTE (B2500126400000, 
   estreia em 2026, 2.116 espectadores, não verificado por estar abaixo de 25 mil) e ALÉM 
   DA LENDA - FILME (B2000141100000, 2022, 3.033 espectadores, animação pelo gênero ANCINE).
7. Animação híbrida (16/11/2026): AUTHENTIC GAMES NO IMPÉRIO DESCONECTADO (2026, 69.999
   espectadores) mistura animação e ação real. Pela regra da decisão 10, conta como ação
   real. Se contasse como animação, entraria no top 5 da pergunta 4, em 4º lugar, e Eu e
   Meu Avô Nihonjin (42.090) sairia.
8. Classificação sem pesquisa individual (16/11/2026): MOTEL DESTINO, BANDIDA e DOIS É
   DEMAIS EM ORLANDO (nacionais de 2024–2026 com 25 a 96 mil espectadores) foram
   classificados como ação real pelo gênero conhecido, sem pesquisa individual.
