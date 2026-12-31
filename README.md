# repo-checkup

[![Testes](https://github.com/bruno-moura24/repo-checkup/actions/workflows/testes.yml/badge.svg)](https://github.com/bruno-moura24/repo-checkup/actions/workflows/testes.yml)

Descobre que um projeto parou de funcionar antes de quem visita o seu GitHub.

Toda semana, instala cada repositório Python em uma máquina limpa, importa as bibliotecas e roda os testes. Se algo quebrar, abre uma issue no próprio projeto. Quando ele volta a funcionar, fecha a issue.

## Por que existe

Um projeto parado também quebra: as bibliotecas mudam, e quem clona meses depois encontra um erro. O autor não percebe, porque na máquina dele as versões antigas continuam instaladas.

Na primeira execução com os meus repositórios, um deles instalava sem nenhum erro e falhava ao abrir:

```text
ImportError: cannot import name 'HfFolder' from 'huggingface_hub'
```

O projeto fixava a versão do Gradio, mas não a do `huggingface_hub`, que veio junto e removeu essa função. O `pip install` não acusa isso. Por isso existe uma etapa só para importar as bibliotecas.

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

## Decisões

- **Um aviso por problema.** Cada issue guarda uma impressão digital do erro, sem o que muda a cada execução, como tempos e listas de versões. O mesmo erro na semana seguinte não gera outro aviso.
- **O código testado não recebe credenciais.** Instalar um pacote executa código de terceiros. Essa etapa roda em uma máquina separada, sem a chave do App e com o token automático sem permissões.
- **O resultado do teste não é confiável.** Ele vem dessa mesma máquina, então tem formato e tamanho conferidos e nunca escolhe em qual repositório escrever.
- **Escritas não são repetidas.** Se a API falha ao criar uma issue, ela pode ter sido criada mesmo assim. A próxima execução confere antes de abrir outra.
- **As issues saem em nome de um GitHub App**, com permissão só para issues, e não em nome de uma pessoa.

## Como usar no seu GitHub

1. Faça um fork e ative os workflows na aba **Actions**. Em forks, a execução agendada precisa ser ativada à parte, na página do workflow **Checkup**.
2. Ajuste o [`checkup.toml`](checkup.toml): versão do Python, projetos ignorados e pacotes do sistema.
3. Em **Actions → Checkup**, clique em **Run workflow**. Sem o App configurado, ele só mostra o que faria.
4. Para receber as issues, siga [Como configurar o GitHub App](docs/github-app.md).

### No seu computador

```bash
pip install -r requirements-dev.txt
python -m pytest

python -m checkup descobrir --dono seu-usuario > repos.json
python -m checkup testar seu-usuario/seu-projeto
python -m checkup avisar --repos repos.json --simular
```

O comando `testar` executa o código do projeto na sua máquina. Use só com projetos em que você confia.

## Limites

- Só verifica projetos Python com `requirements.txt` na raiz.
- Em projetos sem testes, confirma que as bibliotecas instalam e abrem, não que o programa funciona.
- Um teste que depende de banco de dados ou de outro serviço falha. Nesse caso, inclua o projeto em `ignorar`.
- Se faltar um pacote do Linux, como `libGL.so.1`, o erro parece ser do projeto. Inclua o pacote em `sistema`.
- O GitHub desativa execuções agendadas em repositórios públicos depois de 60 dias sem atividade. É preciso reativar na aba **Actions**.

## Licença

[MIT](LICENSE)
