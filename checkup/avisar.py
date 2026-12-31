"""Etapa 3: abre, atualiza ou fecha a issue de cada projeto.

O resultado vem de uma máquina que executou código de terceiros, então é
tratado como dado não confiável: tem formato conferido, tamanho limitado e
nunca decide em qual repositório escrever.
"""

import hashlib
import json
import re
from pathlib import Path

import httpx

from checkup.github import GitHub
from checkup.testar import ETAPAS

TITULO = "O projeto não funciona em uma instalação nova"
MARCA = re.compile(r"<!-- repo-checkup:([0-9a-f]{16}) -->")
TAMANHO_MAXIMO = 200_000
NOMES = {
    "instalar": "instalar as dependências",
    "importar": "importar as bibliotecas instaladas",
    "testar": "rodar os testes",
}


class ResultadoInvalido(ValueError):
    pass


def ler_resultado(caminho: Path) -> dict:
    if not caminho.is_file():
        raise ResultadoInvalido("o teste não deixou resultado")
    if caminho.stat().st_size > TAMANHO_MAXIMO:
        raise ResultadoInvalido("o resultado é grande demais")
    try:
        dados = json.loads(caminho.read_text(encoding="utf-8"))
    except (ValueError, RecursionError) as erro:
        raise ResultadoInvalido("o resultado não é um JSON válido") from erro
    if not isinstance(dados, dict):
        raise ResultadoInvalido("o resultado está fora do formato")

    limites = {"resumo": 3_500, "log": 6_000, "versoes": 10_000}
    textos = ("situacao", "etapa", "commit", "python", *limites)
    if not all(isinstance(dados.get(campo), str) for campo in textos):
        raise ResultadoInvalido("o resultado está fora do formato")
    if dados["situacao"] not in ("ok", "falhou", "inconclusivo"):
        raise ResultadoInvalido("situação desconhecida")
    if dados["situacao"] == "falhou" and dados["etapa"] not in ETAPAS[1:]:
        raise ResultadoInvalido("etapa desconhecida")
    if dados["situacao"] != "inconclusivo" and not re.fullmatch(r"[0-9a-f]{40}", dados["commit"]):
        raise ResultadoInvalido("commit inválido")
    if not re.fullmatch(r"3\.\d{1,2}\.\d{1,2}", dados["python"]):
        raise ResultadoInvalido("versão do Python inválida")

    limpo = {campo: dados[campo] for campo in textos}
    limpo.update({campo: dados[campo][-limite:] for campo, limite in limites.items()})
    limpo["testes"] = dados.get("testes") is True
    return limpo


def impressao(resultado: dict) -> str:
    """Identifica o erro sem o que muda a cada execução, para não repetir o aviso."""
    texto = resultado["resumo"].lower()
    texto = re.sub(r"\([^)]*\)", "", texto)  # o pip lista todas as versões publicadas
    texto = re.sub(r"0x[0-9a-f]+", "", texto)
    texto = re.sub(r"\d+(\.\d+)?\s?(s|ms|seconds)\b", "", texto)
    return hashlib.sha256(f"{resultado['etapa']}\n{' '.join(texto.split())}".encode()).hexdigest()[:16]


def decidir(resultado: dict, issue: dict | None) -> str:
    if resultado["situacao"] == "inconclusivo":
        return "nada"
    if resultado["situacao"] == "ok":
        return "fechar" if issue else "nada"
    if not issue:
        return "abrir"
    marca = MARCA.search(issue["body"] or "")
    return "nada" if marca and marca[1] == impressao(resultado) else "atualizar"


def _bloco(texto: str) -> str:
    """Bloco de código que o próprio texto não consegue fechar."""
    maior = max((len(crases) for crases in re.findall(r"`+", texto)), default=0)
    cerca = "`" * max(3, maior + 1)
    return f"{cerca}text\n{texto}\n{cerca}"


def corpo(repositorio: str, resultado: dict) -> str:
    commit = resultado["commit"]
    return "\n\n".join(
        [
            f"Instalei este projeto do zero e ele falhou ao **{NOMES[resultado['etapa']]}**. "
            "Tentei duas vezes antes de avisar.",
            _bloco(resultado["resumo"]),
            f"- Python: {resultado['python']}\n"
            f"- Commit: [`{commit[:7]}`](https://github.com/{repositorio}/commit/{commit})",
            f"<details><summary>Final da saída</summary>\n\n{_bloco(resultado['log'])}\n\n</details>",
            f"<details><summary>Versões instaladas</summary>\n\n{_bloco(resultado['versoes'] or 'Nenhuma')}\n\n</details>",
            "Esta issue fecha sozinha quando o projeto voltar a funcionar.",
            f"<!-- repo-checkup:{impressao(resultado)} -->",
        ]
    )


def achar_issue(github: GitHub, repositorio: str, autor: str | None) -> dict | None:
    """Só vale a issue aberta pela própria ferramenta: qualquer pessoa pode copiar a marca."""
    for issue in github.issues_abertas(repositorio):
        if MARCA.search(issue["body"] or "") and autor in (None, issue["user"]["login"]):
            return issue
    return None


def aplicar(github: GitHub, repositorio: str, resultado: dict, issue: dict | None, acao: str) -> None:
    # A issue muda antes do comentário: se o comentário falhar, ele não se repete na semana seguinte.
    if acao == "abrir":
        github.criar_issue(repositorio, TITULO, corpo(repositorio, resultado))
    elif acao == "atualizar":
        github.atualizar_issue(repositorio, issue["number"], body=corpo(repositorio, resultado))
        github.comentar(repositorio, issue["number"], "O erro mudou. Atualizei a descrição com o novo.")
    elif acao == "fechar":
        github.atualizar_issue(repositorio, issue["number"], state="closed", state_reason="completed")
        github.comentar(
            repositorio,
            issue["number"],
            f"O projeto voltou a funcionar em uma instalação nova, no commit {resultado['commit']}.",
        )


def avisar(github: GitHub, repos: list[dict], pasta: Path, autor: str | None, simular: bool) -> tuple[list[dict], bool]:
    """Devolve uma linha por projeto e se tudo pôde ser verificado."""
    linhas, completo = [], True
    for repo in repos:
        linha = {"nome": repo["nome"], "situacao": "inconclusivo", "acao": "nada", "detalhe": ""}
        linhas.append(linha)
        try:
            resultado = ler_resultado(pasta / f"resultado-{repo['nome']}" / "resultado.json")
            linha["situacao"] = resultado["situacao"]
            if resultado["situacao"] == "ok":
                linha["detalhe"] = "" if resultado["testes"] else "sem testes: só instalação e importação"
            else:
                primeira = resultado["resumo"].strip().partition("\n")[0]
                linha["detalhe"] = f"{resultado['etapa']}: {primeira}"
            issue = achar_issue(github, repo["repositorio"], autor)
            acao = decidir(resultado, issue)
            if not simular:
                aplicar(github, repo["repositorio"], resultado, issue, acao)
            linha["acao"] = acao
        except ResultadoInvalido as erro:
            linha["detalhe"] = str(erro)
        except httpx.HTTPStatusError as erro:
            completo = False
            linha["detalhe"] = (
                f"a API do GitHub respondeu {erro.response.status_code}; o App está instalado neste repositório?"
            )
        except httpx.HTTPError as erro:
            completo = False
            linha["detalhe"] = f"sem resposta da API do GitHub ({type(erro).__name__})"
        completo = completo and linha["situacao"] != "inconclusivo"
    return linhas, completo


def tabela(linhas: list[dict], simular: bool) -> str:
    def celula(texto: str) -> str:
        return re.sub(r"[|`<>\[\]@\n]", " ", texto)[:200]

    titulo = "## repo-checkup" + (" (simulação: nenhuma issue foi alterada)" if simular else "")
    corpo_tabela = [f"| {celula(l['nome'])} | {l['situacao']} | {l['acao']} | {celula(l['detalhe'])} |" for l in linhas]
    return "\n".join([titulo, "", "| Projeto | Situação | Issue | Detalhe |", "|---|---|---|---|", *corpo_tabela, ""])
