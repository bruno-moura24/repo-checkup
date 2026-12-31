# Como configurar o GitHub App

Sem o App, o `repo-checkup` testa os projetos e mostra o resultado na página da execução, mas não abre issues. Com ele, as issues são abertas pela ferramenta, com permissão só para isso.

## 1. Criar o App

Abra [github.com/settings/apps/new](https://github.com/settings/apps/new) e preencha:

| Campo | Valor |
|---|---|
| GitHub App name | Um nome livre no GitHub, como `repo-checkup-seu-usuario` |
| Homepage URL | O endereço deste repositório |
| Webhook → Active | Desmarcado |
| Repository permissions → Issues | Read and write |
| Where can this GitHub App be installed? | Only on this account |

O GitHub acrescenta sozinho a permissão de leitura de metadados. Nenhuma outra é necessária.

## 2. Guardar as credenciais

Na página do App:

1. Copie o **Client ID**.
2. Em **Private keys**, clique em **Generate a private key**. O navegador baixa um arquivo `.pem`.

No seu repositório `repo-checkup`, em **Settings → Secrets and variables → Actions**:

| Aba | Nome | Valor |
|---|---|---|
| Variables | `APP_CLIENT_ID` | O Client ID |
| Secrets | `APP_PRIVATE_KEY` | Todo o conteúdo do arquivo `.pem` |

Depois disso, apague o arquivo `.pem` do computador. Se precisar de outra chave, gere uma nova na página do App. Nunca coloque esse arquivo no repositório.

## 3. Instalar nos repositórios

Na página do App, abra **Install App**, escolha a sua conta e selecione os repositórios que podem receber issues.

Um repositório testado em que o App não está instalado aparece no resumo com o erro da API, e a execução termina como falha.

## 4. Conferir

Em **Actions → Checkup**, clique em **Run workflow**. O resumo da execução mostra uma linha por projeto. Quando o App está ativo, o título não traz mais a palavra "simulação".

Na primeira execução, cada projeto quebrado recebe uma issue.
