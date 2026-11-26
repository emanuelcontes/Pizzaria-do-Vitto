# Prompts usados no trabalho

Registro dos prompts principais (os pedidos feitos à IA), em ordem. A maior parte das instruções detalhadas está no arquivo `CLAUDE.md`, que a IA lê no início de cada sessão. Os prompts abaixo são as mensagens enviadas no chat.

## Preparação

**Prompt inicial**
> Leia o CLAUDE.md e comece o trabalho.

A IA resumiu o plano e fez as perguntas que só o aluno sabe responder.

**Ajuste do aluno**
> Não precisa ter um "sobre mim". O site é pessoal, mas no sentido de cada aluno ter o seu.

**Prompt de execução** (com as respostas às perguntas)
> Leia o CLAUDE.md desta pasta (ele foi atualizado várias vezes) e faça o trabalho todo, seguindo as Etapas 1 a 8 em sequência. [...]
> Respostas às suas perguntas:
> 1. Identificação no site: só o título do trabalho, sem nome, curso, faculdade ou foto. O site não mostra dados pessoais de quem fez.
> 2. Estilo: o padrão (sóbrio, fundo claro e um tom de destaque).
> 3. GitHub: deixe um espaço para preencher depois. O usuário e o repositório só fazem falta na Etapa 7.
> 4. Formato do relatório para baixar: PDF.
> 5. Wiki: o livro do professor já está em source_books/. Siga os 5 prompts da Etapa 6, na ordem.
> [...] Antes do relatório, leia o livro e escreva docs/design_principles.md [...] Faça um commit local ao fim de cada etapa [...] Não envie para o GitHub sem o meu ok. [...]

## Etapa 1: Site

Instrução seguida (do `CLAUDE.md`, Etapa 1):
> Página inicial que apresenta o trabalho (título, resumo do que foi feito e nota sobre o uso de IA), com menu para as seções das entregas. Sem dados pessoais. Estilo sóbrio, fundo claro e um tom de destaque, funcionando bem no celular. Caminhos relativos.

## Etapa 2: Conferência dos dados

Instrução seguida (do `CLAUDE.md`, Etapa 2):
> Script que lê o CSV inteiro e confere os números de controle. Pronto quando: tudo bate, ou cada diferença está explicada (armadilha 3).

## Etapa 3: Relatório estatístico

Instrução seguida (do `CLAUDE.md`, Etapa 3), em resumo:
> Antes de começar, leia o livro `source_books/livroklein.pdf` (Storytelling com Dados), capítulo a capítulo, e escreva `docs/design_principles.md` [...]. Em seguida, faça scripts que geram os resultados em `outputs/` e depois o relatório (página no site e arquivo PDF para baixar). [...] Depois de pronto, use um subagente separado no papel de "gerente cético", que só lista (sem corrigir) [...].

**Prompt enviado ao subagente "gerente cético"** (trechos principais; o texto completo pedia a leitura do relatório, dos JSON de `outputs/`, do CLAUDE.md e dos princípios):
> Você é um "gerente cético" revisando um relatório estatístico de uma pizzaria fictícia (trabalho acadêmico). Seu papel é SÓ LISTAR problemas. NÃO edite, crie ou corrija nenhum arquivo. [...] Liste: 1. Afirmações sem evidência nos dados [...] 2. Conclusões de causa disfarçadas [...] 3. Itens do "pronto quando" da Etapa 3 e das "Perguntas de negócio" não cumpridos [...] 4. Opcional: desvios claros dos princípios de docs/design_principles.md. [...] Seja rigoroso mas justo: não aponte como problema algo que está correto e sustentado pelos JSON.

## Etapa 4: Slides

Instrução seguida (do `CLAUDE.md`, Etapa 4):
> Versão resumida do relatório, usando os mesmos números de `outputs/` e os princípios de `docs/design_principles.md` (o livro trata especialmente de apresentações: um recado por slide, pouco texto, foco no que importa). Página no site com os slides e arquivo para baixar.
