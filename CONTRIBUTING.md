# Contributing

_[Versão em português abaixo](#como-contribuir)_

Questions, suggestions and fixes are welcome, in English or Portuguese.

## Bugs and ideas

Open an [issue](https://github.com/bruno-moura24/repo-checkup/issues/new/choose). For a security problem, follow [SECURITY.md](SECURITY.md) instead.

If repo-checkup says that your project is broken and you disagree, read [Limits](README.md#limits) first. A missing Linux package, for example, looks like an error in the project.

## Code changes

1. For a large change, open an issue first, so we can agree on the approach.
2. Fork the repository, create a branch and change one thing at a time.
3. With Python 3.11 or newer, install the dependencies and run the tests:

   ```bash
   pip install -r requirements-dev.txt
   python -m pytest
   ```

4. Open a pull request against `main` and explain why the change is needed.

The tests don't need a token and don't touch any repository on GitHub. They also run automatically on pull requests.

To try a change to the action itself, push it to your fork and replace `bruno-moura24/repo-checkup@v2` with `your-user/repo-checkup@your-branch` in the three jobs of your workflow.

## What a change needs

- **Tests:** a new feature comes with a test, and a fix comes with a test that failed before it.
- **Both languages:** every message people read is in [`checkup/textos.py`](checkup/textos.py), in English and Portuguese. If usage changes, `README.md` and `README.pt-BR.md` change too.
- **Separate jobs:** the `test` job runs other people's code. It must not receive a token, permissions or cache access, and `report` must keep checking everything that comes from it.
- **Only the standard library in `testar.py` and `textos.py`:** they run in the `test` job, where the tool's dependencies are not installed. They also have to work on Python 3.10.

Names and comments in the code are in Portuguese. If you don't speak it, write yours in English.

---

# Como contribuir

Dúvidas, sugestões e correções são bem-vindas, em português ou em inglês.

## Problemas e ideias

Abra uma [issue](https://github.com/bruno-moura24/repo-checkup/issues/new/choose). Os formulários estão em inglês, mas você pode responder em português. Para uma falha de segurança, siga o [SECURITY.md](SECURITY.md).

Se o repo-checkup diz que o seu projeto quebrou e você discorda, leia antes os [Limites](README.pt-BR.md#limites). Um pacote do Linux que falta, por exemplo, parece um erro do projeto.

## Mudanças no código

1. Para uma mudança grande, abra uma issue antes, para combinarmos o caminho.
2. Faça um fork, crie um branch e mude uma coisa por vez.
3. Com o Python 3.11 ou mais novo, instale as dependências e rode os testes:

   ```bash
   pip install -r requirements-dev.txt
   python -m pytest
   ```

4. Abra um pull request para a `main` e explique o motivo da mudança.

Os testes não precisam de token e não mexem em nenhum repositório do GitHub. Eles também rodam sozinhos nos pull requests.

Para experimentar uma mudança na própria action, envie para o seu fork e troque `bruno-moura24/repo-checkup@v2` por `seu-usuario/repo-checkup@seu-branch` nas três tarefas do seu workflow.

## O que uma mudança precisa ter

- **Testes:** função nova vem com teste, e correção vem com um teste que falhava antes dela.
- **Os dois idiomas:** toda mensagem que a pessoa lê fica em [`checkup/textos.py`](checkup/textos.py), em inglês e em português. Se o uso mudou, o `README.md` e o `README.pt-BR.md` mudam junto.
- **Tarefas separadas:** a tarefa `test` roda código de terceiros. Ela não pode receber token, permissões nem acesso ao cache, e a `report` precisa continuar conferindo tudo o que vem dela.
- **Só a biblioteca padrão em `testar.py` e `textos.py`:** eles rodam na tarefa `test`, onde as dependências da ferramenta não são instaladas. Também precisam funcionar no Python 3.10.
