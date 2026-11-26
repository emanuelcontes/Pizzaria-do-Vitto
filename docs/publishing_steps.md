# Passo a passo da publicação (Etapa 7)

Este guia leva o site do seu computador para a internet, em duas versões. Faça um passo de cada vez e avise o Claude no fim de cada um. **Nunca cole senha, código de verificação ou chave no chat.** Esses dados você digita só nas páginas oficiais do GitHub, da Vercel e do Google.

Resumo do caminho:

```
seu computador  --(push)-->  GitHub  ----->  GitHub Pages  (versão demonstrativa)
                                 |
                                 +-------->  Vercel        (versão final, chat com IA)
                                                ^
                                 chave do Google AI Studio, guardada só no painel da Vercel
```

## Antes de começar: sua conferência

A nota sobre o uso de IA, no site e no relatório, diz que você conferiu o trabalho. Antes do envio, abra o site no computador e confira, por amostragem:
- os números de controle do professor aparecem no relatório (ex.: faturamento R$ 4.089.300,25 e 21.350 pedidos);
- o menu leva a todas as páginas;
- nenhuma página mostra seu nome, foto, curso ou faculdade.

Depois diga ao Claude: "Conferi".

## Passo 1: criar o repositório no GitHub e enviar o código

1. Entre em github.com com a sua conta (ou crie uma, gratuita).
2. No canto superior direito, clique no **+** e em **New repository**.
3. Em **Repository name**, escreva um nome sem espaços (ex.: `pizzaria-vitto`).
4. Marque **Public** (o GitHub Pages gratuito exige repositório público).
5. **Não** marque "Add a README", nem ".gitignore", nem "license": o projeto já tem esses arquivos.
6. Clique em **Create repository**.
7. Diga ao Claude o seu **usuário** do GitHub e o **nome do repositório**. O Claude liga a pasta ao repositório e, com o seu ok, envia o código (push).
8. Na hora do envio, pode abrir uma janela do GitHub pedindo login. Faça o login **nessa janela**, não no chat.

Atenção: cada commit leva um nome e um e-mail de autor, e eles ficam públicos no GitHub. O Claude vai perguntar, antes do envio, qual nome e e-mail você quer que apareçam.

## Passo 2: ativar o GitHub Pages

1. No repositório, clique em **Settings** (a engrenagem, no menu de cima).
2. No menu da esquerda, clique em **Pages**.
3. Em **Build and deployment**, no campo **Source**, deixe **Deploy from a branch**.
4. Em **Branch**, escolha **main** e a pasta **/ (root)**. Clique em **Save**.
5. Espere de 1 a 3 minutos e atualize a página. Aparece o endereço `https://SEU-USUARIO.github.io/NOME-DO-REPOSITORIO/`.
6. Mande esse endereço ao Claude.

## Passo 3: publicar na Vercel

1. Entre em vercel.com e clique em **Sign Up**. Escolha o plano **Hobby** (gratuito) e **Continue with GitHub**. Autorize a Vercel na página do GitHub.
2. No painel da Vercel, clique em **Add New...** e em **Project**.
3. Na lista **Import Git Repository**, ache o repositório e clique em **Import**. Se ele não aparecer, clique em **Adjust GitHub App Permissions** e libere o repositório.
4. Na tela de configuração, **não mude nada**: **Framework Preset** fica **Other**, e não é preciso comando de build. Clique em **Deploy**.
5. Quando terminar, a Vercel mostra o endereço (algo como `https://nome-do-projeto.vercel.app`). Mande esse endereço ao Claude.

Nesse momento o site já funciona na Vercel, mas o chat ainda avisa que a IA não está configurada. Isso é esperado: falta a chave.

## Passo 4: criar a chave da IA e guardá-la na Vercel

1. Entre em aistudio.google.com com uma conta Google.
2. Clique em **Get API key** e depois em **Create API key**. Copie a chave, mas **não cole no chat**.
3. Volte ao painel da Vercel, abra o projeto e clique em **Settings** e depois em **Environment Variables**.
4. Em **Key**, escreva exatamente `GEMINI_API_KEY`. Em **Value**, cole a chave. Deixe marcados todos os ambientes e clique em **Save**.
5. Para a chave valer, publique de novo: vá em **Deployments**, clique nos três pontinhos do item mais recente e em **Redeploy**.
6. Avise o Claude: "Chave colocada e redeploy feito". O Claude testa o chat com perguntas cujos números ele confere nas tabelas de `outputs/`.

## Por que a chave nunca vai para o chat nem para o código

A chave funciona como uma senha da sua conta no Google AI Studio. Quem tiver a chave pode usar a sua cota gratuita. O repositório é público, então qualquer chave escrita num arquivo ficaria visível para todo mundo. No painel da Vercel ela fica guardada em segredo, e só a função `api/chat.js`, que roda no servidor, consegue lê-la.
