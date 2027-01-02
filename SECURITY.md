# Security

_[Versão em português abaixo](#segurança)_

## Reporting a vulnerability

Use [GitHub's private vulnerability reporting](https://github.com/bruno-moura24/repo-checkup/security/advisories/new). Only you and the maintainer can see the report. Please do not open a public issue.

Describe how to reproduce the problem and what an attacker could do with it. You will get a first response within 14 days. Fixes go into the latest release, and the `v2` tag moves to it.

## What counts as a vulnerability

The `test` job runs the code of your projects and of the packages they install. That is expected, and it is why this job has no permissions. Please report anything that lets that code go further, for example:

- get a token or a permission that the `test` job should not have;
- make the `report` job write in another repository, or change an issue it did not open;
- run commands in the `discover` or `report` jobs through a repository name, the configuration or a test result.

## Before you use it

- Keep the three jobs separate, with the permissions shown in the [README](README.md#how-to-use-it).
- `@v2` follows new releases. To be sure that the code you run never changes, use the full commit SHA of a release.
- The issues and the run log show the end of the project's output. In a public repository, anyone can read them.
- On your computer, `testar` runs the project's code with your user's access. Use it only with projects that you trust.

---

# Segurança

## Como avisar sobre uma falha

Use o [aviso privado do GitHub](https://github.com/bruno-moura24/repo-checkup/security/advisories/new). Só você e quem mantém o projeto veem a conversa. Não abra uma issue pública.

Conte como reproduzir o problema e o que alguém conseguiria fazer com ele. A primeira resposta sai em até 14 dias. As correções entram na versão mais recente, e a tag `v2` passa a apontar para ela.

## O que é uma falha de segurança

A tarefa `test` roda o código dos seus projetos e dos pacotes que eles instalam. Isso é esperado, e por isso ela não tem nenhuma permissão. Avise se algo deixar esse código ir além, por exemplo:

- conseguir um token ou uma permissão que a tarefa `test` não deveria ter;
- fazer a tarefa `report` escrever em outro repositório ou mudar uma issue que ela não abriu;
- rodar comandos nas tarefas `discover` ou `report` usando o nome de um repositório, a configuração ou o resultado de um teste.

## O que saber antes de usar

- Mantenha as três tarefas separadas, com as permissões do [exemplo](examples/checkup.yml).
- `@v2` acompanha as versões novas. Para ter certeza de que o código executado nunca muda, use o SHA completo do commit de uma versão.
- As issues e o registro da execução mostram o final da saída do projeto. Em um repositório público, qualquer pessoa pode ler.
- No seu computador, o comando `testar` roda o código do projeto com o acesso do seu usuário. Use só com projetos em que você confia.
