# repo-checkup

[![Testes](https://github.com/bruno-moura24/repo-checkup/actions/workflows/testes.yml/badge.svg)](https://github.com/bruno-moura24/repo-checkup/actions/workflows/testes.yml)

[English](README.md)

Descobre que um projeto parou de funcionar antes de quem visita o seu GitHub.

Toda semana, instala cada repositório Python em uma máquina limpa, importa as bibliotecas e roda os testes. Se algo quebrar, abre uma issue. Quando o projeto volta a funcionar, fecha a issue.

Um arquivo em um único repositório cuida de todos os seus projetos. Não precisa de fork, de GitHub App nem de token pessoal.

## Por que existe

Um projeto parado também quebra: as bibliotecas mudam, e quem clona meses depois encontra um erro. O autor não percebe, porque na máquina dele as versões antigas continuam instaladas.

Na primeira execução com os meus repositórios, um deles instalava sem nenhum erro e falhava ao abrir:

```text
ImportError: cannot import name 'HfFolder' from 'huggingface_hub'
```

O projeto fixava a versão do Gradio, mas não a do `huggingface_hub`, que veio junto e removeu essa função. O `pip install` não acusa isso. Por isso existe uma etapa só para importar as bibliotecas.

## Como usar

1. Escolha um repositório que você atualiza com frequência, como o do seu perfil. O GitHub desativa execuções agendadas em repositórios públicos depois de 60 dias sem atividade. As issues precisam estar ativadas nele.
2. Nesse repositório, crie o arquivo `.github/workflows/checkup.yml` com o conteúdo de [`examples/checkup.yml`](examples/checkup.yml).
3. Para receber tudo em português, acrescente `language: pt-BR` no `with` das três etapas.
4. Em **Actions → Checkup**, clique em **Run workflow** para ver o primeiro resultado sem esperar a segunda-feira.

Cada projeto quebrado recebe uma issue nesse repositório. O resumo da execução mostra uma linha por projeto.

### Opções

A etapa `discover` aceita uma configuração em TOML:

```yaml
        with:
          step: discover
          language: pt-BR
          config: |
            python = "3.12"            # versão padrão, a partir da 3.10
            ignorar = ["precisa-de-banco"]

            [repos.meu-projeto-de-audio]
            python = "3.11"
            sistema = ["libportaudio2"]  # pacotes do Ubuntu
```

## Como funciona

```mermaid
flowchart LR
    A["Descobrir<br/>lista os repositórios"] --> B["Testar<br/>uma máquina limpa por projeto"]
    B --> C["Avisar<br/>abre, atualiza ou fecha a issue"]
```

1. **Descobrir:** pela API do GitHub, escolhe os repositórios públicos em Python que têm `requirements.txt`. Forks e arquivados ficam de fora.
2. **Testar:** baixa, instala, importa cada dependência declarada e roda o `pytest`, se houver testes. Em caso de falha, repete tudo uma vez.
3. **Avisar:** compara o resultado com a issue aberta e decide o que fazer.

| Resultado | Sem issue aberta | Com issue aberta |
|---|---|---|
| Funcionou | nada | comenta e fecha |
| Falhou com o mesmo erro | abre | nada |
| Falhou com outro erro | abre | atualiza e comenta |
| Não deu para saber | nada, e a execução falha | nada, e a execução falha |

## Segurança

Instalar um pacote executa código de terceiros. Por isso cada etapa roda em uma tarefa separada:

| Tarefa | Roda código dos projetos? | Permissões |
|---|---|---|
| discover | não | nenhuma |
| test | **sim** | nenhuma, e sem acesso ao cache |
| report | não | `issues: write`, só neste repositório |

- **O resultado do teste não é confiável.** Ele vem da máquina que rodou o projeto, então tem formato e tamanho conferidos e nunca escolhe onde escrever.
- **Escritas não são repetidas.** Se a API falha ao criar uma issue, ela pode ter sido criada mesmo assim. A próxima execução confere antes de abrir outra.
- **Mantenha as três tarefas separadas.** Juntar tudo em uma só daria ao código testado acesso às suas issues.
- Para ter certeza de que o código executado nunca muda, troque `@v2` pelo SHA completo do commit de uma versão.

## Limites

- Só verifica projetos Python com `requirements.txt` na raiz, em repositórios públicos.
- Em projetos sem testes, confirma que as bibliotecas instalam e abrem, não que o programa funciona.
- Um teste que depende de banco de dados ou de outro serviço falha. Nesse caso, inclua o projeto em `ignorar`.
- Se faltar um pacote do Linux, o erro parece ser do projeto. Inclua o pacote em `sistema`.
- Se você ignorar, renomear ou apagar um projeto com issue aberta, feche essa issue por conta própria.
- Precisa das máquinas Ubuntu do GitHub (`ubuntu-latest`).

## Uma issue em cada projeto

A versão que roda nos meus repositórios abre a issue dentro do projeto quebrado. Isso exige um GitHub App, porque o token automático só alcança um repositório. Para usar assim:

1. Faça um fork e ative os workflows na aba **Actions**. Em forks, a execução agendada precisa ser ativada à parte, na página do workflow **Checkup**.
2. Ajuste o [`checkup.toml`](checkup.toml).
3. Em **Actions → Checkup**, clique em **Run workflow**. Sem o App configurado, ele só mostra o que faria.
4. Para receber as issues, siga [Como configurar o GitHub App](docs/github-app.md).

## No seu computador

```bash
pip install -r requirements-dev.txt
python -m pytest

python -m checkup descobrir --dono seu-usuario > repos.json
python -m checkup testar seu-usuario/seu-projeto
python -m checkup avisar --repos repos.json --simular
```

O comando `testar` executa o código do projeto na sua máquina. Use só com projetos em que você confia.

## Como contribuir

Dúvidas, ideias e correções são bem-vindas: veja o [CONTRIBUTING.md](CONTRIBUTING.md#como-contribuir). Para avisar sobre uma falha de segurança, siga o [SECURITY.md](SECURITY.md#segurança).

## Licença

[MIT](LICENSE)
