import json

import httpx
import pytest

from checkup.github import GitHub
from checkup.textos import usar

ROBO = "repo-checkup[bot]"


class GitHubFalso:
    """Responde como a API do GitHub e guarda as issues na memória."""

    def __init__(self):
        self.repos, self.arquivos, self.issues, self.comentarios, self.pedidos = [], set(), [], [], []
        self.falhas = []  # respostas de erro (ou exceções) devolvidas antes de voltar ao normal

    def __call__(self, pedido: httpx.Request) -> httpx.Response:
        caminho, partes = pedido.url.path, pedido.url.path.strip("/").split("/")
        self.pedidos.append((pedido.method, caminho))
        if self.falhas:
            falha = self.falhas.pop(0)
            if isinstance(falha, Exception):
                raise falha
            return httpx.Response(falha)
        dados = json.loads(pedido.content) if pedido.content else {}
        if partes[0] == "users":
            return self._pagina(pedido, self.repos)
        repo, resto = "/".join(partes[1:3]), partes[3:]
        if resto[0] == "contents":
            return httpx.Response(200 if (repo, resto[1]) in self.arquivos else 404, json={})
        if pedido.method == "GET":
            return self._pagina(pedido, [i for i in self.issues if i["repo"] == repo and i["state"] == "open"])
        if pedido.method == "POST" and len(resto) == 1:
            return httpx.Response(201, json=self.nova_issue(repo, dados["body"], titulo=dados["title"]))
        if pedido.method == "POST":
            self.comentarios.append((int(resto[1]), dados["body"]))
            return httpx.Response(201, json={})
        issue = next(i for i in self.issues if i["number"] == int(resto[1]))
        issue.update(dados)
        return httpx.Response(200, json=issue)

    def _pagina(self, pedido, itens):
        pagina, quantos = int(pedido.url.params["page"]), int(pedido.url.params["per_page"])
        return httpx.Response(200, json=itens[(pagina - 1) * quantos : pagina * quantos])

    def nova_issue(self, repo, corpo, autor=ROBO, titulo="", **extra):
        issue = {"number": len(self.issues) + 1, "repo": repo, "title": titulo, "body": corpo,
                 "state": "open", "user": {"login": autor}, **extra}  # fmt: skip
        self.issues.append(issue)
        return issue

    @property
    def escritas(self):
        return [p for p in self.pedidos if p[0] != "GET"]


@pytest.fixture(autouse=True)
def portugues():
    usar("pt-BR")


@pytest.fixture
def falso():
    return GitHubFalso()


@pytest.fixture
def github(falso):
    return GitHub("token", transport=httpx.MockTransport(falso), espera=0)
