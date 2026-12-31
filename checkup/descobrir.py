"""Etapa 1: escolhe quais repositórios serão testados."""

from checkup.config import Config
from checkup.github import GitHub


def descobrir(github: GitHub, dono: str, config: Config) -> list[dict]:
    escolhidos = []
    for repo in github.repositorios(dono):
        if repo["private"] or repo["fork"] or repo["archived"] or repo["name"] in config.ignorar:
            continue
        if repo["language"] != "Python" or not repo["has_issues"]:
            continue
        if not github.tem_arquivo(repo["full_name"], "requirements.txt"):
            continue
        ajuste = config.ajuste(repo["name"])
        escolhidos.append(
            {
                "nome": repo["name"],
                "repositorio": repo["full_name"],
                "python": ajuste.python,
                "sistema": " ".join(ajuste.sistema),
            }
        )
    return escolhidos
