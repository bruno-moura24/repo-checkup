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
from checkup.textos import t

# Só vale no fim do corpo: o que vem antes inclui a saída do projeto testado.
# As issues abertas pela versão 1 não têm o nome do projeto.
MARCA = re.compile(r"<!-- repo-checkup:(?:(?P<nome>[\w.-]+):)?(?P<impressao>[0-9a-f]{16}) -->\s*\Z")
TAMANHO_MAXIMO = 200_000


class ResultadoInvalido(ValueError):
    pass


def ler_resultado(caminho: Path) -> dict:
    if not caminho.is_file():
        raise ResultadoInvalido(t("sem_resultado"))
    if caminho.stat().st_size > TAMANHO_MAXIMO:
        raise ResultadoInvalido(t("resultado_grande"))
    try:
        dados = json.loads(caminho.read_text(encoding="utf-8"))
    except (ValueError, RecursionError) as erro:
        raise ResultadoInvalido(t("resultado_json")) from erro
    if not isinstance(dados, dict):
        raise ResultadoInvalido("o resultado está fora do formato")

    limites = {"resumo": 3_500, "log": 6_000, "versoes": 10_000}
    textos = ("situacao", "etapa", "commit", "python", *limites)
    if not all(isinstance(dados.get(campo), str) for campo in textos):
        raise ResultadoInvalido("o resultado está fora do formato")
    if dados["situacao"] not in ("ok", "falhou", "inconclusivo"):
        raise ResultadoInvalido(t("resultado_formato"))
    etapas = {"ok": ("",), "inconclusivo": ETAPAS[:1], "falhou": ETAPAS[1:]}
    if dados["etapa"] not in etapas[dados["situacao"]]:
        raise ResultadoInvalido(t("resultado_formato"))
    if dados["situacao"] != "inconclusivo" and not re.fullmatch(r"[0-9a-f]{40}", dados["commit"]):
        raise ResultadoInvalido(t("resultado_formato"))
    if not re.fullmatch(r"3\.\d{1,2}\.\d{1,2}", dados["python"]):
        raise ResultadoInvalido(t("resultado_formato"))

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
    return "nada" if marca and marca["impressao"] == impressao(resultado) else "atualizar"


def _bloco(texto: str) -> str:
    """Bloco de código que o próprio texto não consegue fechar."""
    maior = max((len(crases) for crases in re.findall(r"`+", texto)), default=0)
    cerca = "`" * max(3, maior + 1)
    return f"{cerca}text\n{texto}\n{cerca}"


def corpo(repositorio: str, resultado: dict, central: bool = False) -> str:
    """O aviso central fica em outro repositório, então precisa dizer de qual projeto fala."""
    commit, nome = resultado["commit"], repositorio.split("/")[-1]
    projeto = f"[{nome}](https://github.com/{repositorio})" if central else t("este_projeto")
    return "\n\n".join(
        [
            t("abertura", projeto=projeto, etapa=t(f"etapa_{resultado['etapa']}")),
            _bloco(resultado["resumo"]),
            f"- Python: {resultado['python']}\n"
            f"- Commit: [`{commit[:7]}`](https://github.com/{repositorio}/commit/{commit})",
            f"<details><summary>{t('final_da_saida')}</summary>\n\n{_bloco(resultado['log'])}\n\n</details>",
            f"<details><summary>{t('versoes_instaladas')}</summary>\n\n"
            f"{_bloco(resultado['versoes'] or t('nenhuma'))}\n\n</details>",
            t("fecha_sozinha"),
            f"<!-- repo-checkup:{nome}:{impressao(resultado)} -->",
        ]
    )


def achar_issue(github: GitHub, onde: str, nome: str, autor: str | None, central: bool) -> dict | None:
    """Só vale a issue aberta pela própria ferramenta: qualquer pessoa pode copiar a marca."""
    nomes = (nome,) if central else (nome, None)
    for issue in github.issues_abertas(onde):
        marca = MARCA.search(issue["body"] or "")
        if marca and marca["nome"] in nomes and autor in (None, issue["user"]["login"]):
            return issue
    return None


def aplicar(
    github: GitHub, repositorio: str, resultado: dict, issue: dict | None, acao: str, destino: str | None
) -> None:
    onde, central = destino or repositorio, destino is not None
    # A issue muda antes do comentário: se o comentário falhar, ele não se repete na semana seguinte.
    if acao == "abrir":
        titulo = t("titulo_central", nome=repositorio.split("/")[-1]) if central else t("titulo")
        github.criar_issue(onde, titulo, corpo(repositorio, resultado, central))
    elif acao == "atualizar":
        github.atualizar_issue(onde, issue["number"], body=corpo(repositorio, resultado, central))
        github.comentar(onde, issue["number"], t("erro_mudou"))
    elif acao == "fechar":
        github.atualizar_issue(onde, issue["number"], state="closed", state_reason="completed")
        github.comentar(onde, issue["number"], t("voltou", commit=resultado["commit"]))


def avisar(
    github: GitHub, repos: list[dict], pasta: Path, autor: str | None, simular: bool, destino: str | None = None
) -> tuple[list[dict], bool]:
    """Devolve uma linha por projeto e se tudo pôde ser verificado.

    Com destino, todas as issues ficam nesse repositório. Sem ele, cada uma fica no próprio projeto.
    """
    linhas, completo = [], True
    for repo in repos:
        linha = {"nome": repo["name"], "situacao": "inconclusivo", "acao": "nada", "detalhe": ""}
        linhas.append(linha)
        try:
            resultado = ler_resultado(pasta / f"resultado-{repo['name']}" / "resultado.json")
            linha["situacao"] = resultado["situacao"]
            if resultado["situacao"] == "ok":
                linha["detalhe"] = "" if resultado["testes"] else t("sem_testes")
            else:
                primeira = resultado["resumo"].strip().partition("\n")[0]
                linha["detalhe"] = f"{t('etapa_' + resultado['etapa'])}: {primeira}"
            issue = achar_issue(github, destino or repo["repository"], repo["name"], autor, destino is not None)
            acao = decidir(resultado, issue)
            if not simular:
                aplicar(github, repo["repository"], resultado, issue, acao, destino)
            linha["acao"] = acao
        except ResultadoInvalido as erro:
            linha["detalhe"] = str(erro)
        except httpx.HTTPStatusError as erro:
            completo = False
            chave = "erro_api_central" if destino else "erro_api"
            linha["detalhe"] = t(chave, codigo=erro.response.status_code, destino=destino)
        except httpx.HTTPError as erro:
            completo = False
            linha["detalhe"] = t("sem_resposta", erro=type(erro).__name__)
        completo = completo and linha["situacao"] != "inconclusivo"
    return linhas, completo


def tabela(linhas: list[dict], simular: bool) -> str:
    def celula(texto: str) -> str:
        return re.sub(r"[|`<>\[\]@\n]", " ", texto)[:200]

    titulo = "## repo-checkup" + (t("simulacao") if simular else "")
    corpo_tabela = [
        f"| {celula(l['nome'])} | {t('situacao_' + l['situacao'])} | {t('acao_' + l['acao'])} | {celula(l['detalhe'])} |"
        for l in linhas
    ]
    return "\n".join([titulo, "", t("cabecalho"), "|---|---|---|---|", *corpo_tabela, ""])
