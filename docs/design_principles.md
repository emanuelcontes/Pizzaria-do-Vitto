# Princípios de design do trabalho

Resumo de trabalho, com palavras próprias, dos princípios do livro *Storytelling com Dados: Um guia sobre visualização de dados para profissionais de negócios*, de Cole Nussbaumer Knaflic (Alta Books), lido capítulo a capítulo antes de fazer o relatório. Cada princípio indica o capítulo de onde vem e onde será aplicado no relatório (R), nos slides (S) e no dashboard (D).

Este arquivo é material de trabalho. A leitura completa do livro está na wiki (Etapa 6).

## 1. Contexto antes do gráfico (Capítulo 1)

- **Quem, o quê e como.** Antes de desenhar, definir quem é o público, o que ele precisa saber ou fazer e só então quais dados sustentam a mensagem.
  - Público deste trabalho: o Vitto, dono da pizzaria, que vai decidir o cardápio e a escala da equipe do próximo ano. Ele não é estatístico.
  - O quê: em quais sabores, tamanhos, dias e horários concentrar esforço, e o que esperar dos próximos meses.
  - Como: totais e médias calculados do arquivo de vendas, sempre com as ressalvas dos dados.
- **Análise explanatória, não exploratória.** Mostrar as "pérolas" encontradas, não todas as tabelas que foram abertas para achá-las. Tabelas completas ficam no dashboard ou no apêndice. (R, S)
- **A Grande Ideia em uma frase e a história de 3 minutos.** Escritas antes do relatório. O resumo executivo do relatório e o primeiro slide são essa frase. (R, S)
- **Mecanismo de comunicação.** O relatório é lido sem o autor por perto, então precisa de mais texto explicativo. Os slides são para apresentar e têm pouco texto. O dashboard é para consulta livre. (R, S, D)
- **Não esconder dados que contrariam a mensagem.** As limitações (dias sem registro, agosto/2026 incompleto) aparecem junto com os resultados, não só no fim. (R, S, D)

## 2. Escolher o visual adequado (Capítulo 2)

- **Um ou dois números: texto grande, sem gráfico.** Faturamento, pedidos e ticket médio aparecem como números em destaque. (R, S, D)
- **Categorias: barras horizontais ordenadas.** Sabores, categorias e tamanhos vão em barras horizontais, do maior para o menor, com os nomes à esquerda, legíveis sem girar o texto. (R, S, D)
- **Ordem natural quando existe.** Dias da semana (domingo a sábado), horas do dia, tamanhos (P, M, G, GG) e meses ficam na ordem natural, e não ordenados pelo valor. (Capítulos 2 e 9) (R, S, D)
- **Tempo: gráfico de linhas, com intervalos regulares.** A evolução mensal e a previsão usam linhas. (R, S, D)
- **Barras sempre começam no zero.** Começar o eixo acima do zero exagera as diferenças. (R, S, D)
- **Previsão com faixa de incerteza.** Mostrar a linha prevista junto com a faixa de valores possíveis, como no exemplo do livro que mostra média, mínimo e máximo. (R, S, D)
- **Evitar:** gráfico de pizza e de rosca, 3D e segundo eixo vertical. Quando duas medidas de unidades diferentes precisam aparecer juntas (por exemplo, faturamento e número de dias com registro), elas vão em gráficos separados, um em cima do outro, ou o segundo valor vira rótulo. (R, S, D)

## 3. Eliminar a saturação (Capítulo 3)

- **Cada elemento custa esforço ao leitor.** Tirar o que não ajuda a entender: borda do gráfico, fundo, linhas de grade fortes, marcadores em todos os pontos e legendas separadas. (R, S, D)
- **Passo a passo do livro aplicado a todos os gráficos:** sem borda; grade fina e clara, ou nenhuma; marcadores só onde importam; eixos limpos (meses abreviados na horizontal, sem casas decimais desnecessárias); rótulos escritos ao lado dos dados em vez de legenda; mesma cor para a série e para o rótulo dela. (R, S, D)
- **Princípios da Gestalt.** Proximidade e similaridade agrupam as informações sem precisar de caixas. O sombreado leve (delimitação) separa a parte prevista da parte real. (R, S, D)
- **Alinhamento e espaço em branco.** Títulos alinhados à esquerda e em cima. Nada de texto centralizado em bloco nem texto inclinado. Espaço vazio é aceitável e não deve ser preenchido com mais dados. (R, S, D)
- **Manter o que parece redundante, mas ajuda:** `R$` e separador de milhar junto aos números. (R, S, D)

## 4. Focar a atenção (Capítulo 4)

- **Cinza para o contexto e uma única cor de destaque.** Tudo começa em cinza, e só o ponto da mensagem recebe o azul (`#1f5f9e`). O azul foi escolhido porque não confunde quem tem daltonismo e imprime bem. (R, S, D)
- **Cor com o mesmo significado em todo o trabalho.** Azul é sempre "olhe aqui". Um tom de laranja escuro é sempre "atenção: dado incompleto ou limitação" (agosto/2026). Vermelho e verde não são usados juntos. (R, S, D)
- **Tamanho e posição.** O mais importante fica em cima e à esquerda (a leitura segue um "Z") e em tamanho maior. (R, S, D)
- **Teste do "para onde os olhos vão?".** Ao conferir cada gráfico, o primeiro ponto que chama a atenção deve ser o da mensagem. (R, S, D)

## 5. Pensar como um designer (Capítulo 5)

- **A forma segue a função.** Primeiro definir o que o leitor deve fazer com o gráfico, depois desenhar. (R, S, D)
- **Destacar pouco.** No máximo cerca de 10% do visual em destaque. Usar negrito em vez de itálico ou sublinhado. (R, S, D)
- **O texto é aliado.** Todo gráfico tem título e eixos identificados. O título diz a conclusão (título de ação), e não só o assunto. Por exemplo: "Especial da Casa é a mais vendida em quantidade", e não "Vendas por sabor". (R, S, D)
- **Linguagem simples.** Explicar termos como ticket médio, mediana, série temporal e margem de erro na primeira vez que aparecem. (R, S, D)
- **Estética importa.** Visual limpo, alinhado e com cores consistentes é lido com mais paciência. (R, S, D)

## 6. Aprender com modelos e casos (Capítulos 6 e 9)

- **Previsão separada do real.** O real aparece em linha cheia e a previsão em linha tracejada, mais fina, sobre um fundo levemente sombreado, com as palavras "real" e "previsão" escritas no gráfico (modelo visual 2 do Capítulo 6). (R, S, D)
- **Nota de rodapé discreta** para a fonte dos dados e as ressalvas, em letra menor e cinza. (R, S)
- **Evitar o "gráfico espaguete".** Não colocar 32 sabores em linhas no mesmo gráfico. Mostrar os primeiros e os últimos, ou destacar uma linha por vez. (D)
- **Mesma ordem e destaque diferente.** Quando o mesmo gráfico conta duas histórias (mais vendidos e menos vendidos), manter a ordem e mudar só o destaque. (R, S)

## 7. Contar uma história (Capítulos 7 e 8)

- **Começo, meio e fim.** Começo: o contexto e a decisão do Vitto. Meio: o que os dados mostram (cardápio, escala, sazonalidade, ticket e previsão). Fim: o que considerar, com as limitações. (R, S)
- **Começar pelo fim.** O leitor ocupado recebe a conclusão primeiro, no resumo executivo, e os detalhes depois. (R, S)
- **Lógica horizontal.** Lendo só os títulos das seções ou dos slides, a história completa aparece. (R, S)
- **Lógica vertical.** Tudo dentro de uma seção ou slide reforça o título dele. O que não reforça vai para o apêndice. (R, S)
- **Repetição: diga o que vai dizer, diga e diga o que disse.** O resumo executivo no início, as seções no meio e a recapitulação no fim. (R, S)
- **Conferir o título contra os dados.** No exemplo do Capítulo 8, a manchete original generalizava demais. Aqui, cada título de conclusão é conferido com os números de `outputs/` antes de ser publicado, e os títulos não afirmam causa. (R, S, D)
- **O público é o protagonista.** Escrever para o Vitto e as decisões dele, não para mostrar o trabalho feito. (R, S)

## 8. Processo (Capítulo 10)

- **Iterar e pedir opinião.** Aqui, o "gerente cético" (um segundo agente de IA) faz o papel da nova perspectiva sugerida pelo livro. (R)
- **Estratégia do optometrista.** Comparar duas versões de um gráfico que diferem em uma só coisa e ficar com a melhor. Ela é usada no exemplo "antes e depois" do guia do projeto. (R)
- **Reservar tempo para a comunicação.** É a única parte da análise que o público vê. (R, S, D)
