"""As poucas chamadas da API do GitHub que a ferramenta usa."""

import time
from collections.abc import Iterator

import httpx

TENTATIVAS_LEITURA = 3


class GitHub:
    def __init__(self, token: str | None = None, transport: httpx.BaseTransport | None = None, espera: float = 2):
        cabecalhos = {"Accept": "application/vnd.github+json", "User-Agent": "repo-checkup"}
        if token:
            cabecalhos["Authorization"] = f"Bearer {token}"
        self._http = httpx.Client(
            base_url="https://api.github.com", headers=cabecalhos, timeout=30, transport=transport
        )
        self._espera = espera

    def _ler(self, caminho: str, **parametros) -> httpx.Response:
        """Só a leitura é repetida: repetir uma escrita poderia abrir duas issues."""
        for tentativa in range(1, TENTATIVAS_LEITURA + 1):
            try:
                resposta = self._http.get(caminho, params=parametros)
                if resposta.status_code < 500:
                    return resposta
            except httpx.TransportError:
                if tentativa == TENTATIVAS_LEITURA:
                    raise
            if tentativa < TENTATIVAS_LEITURA:
                time.sleep(self._espera * tentativa)
        return resposta

    def _paginas(self, caminho: str, **parametros) -> Iterator[dict]:
        pagina = 1
        while True:
            resposta = self._ler(caminho, per_page=100, page=pagina, **parametros)
            resposta.raise_for_status()
            itens = resposta.json()
            yield from itens
            if len(itens) < 100:
                return
            pagina += 1

    def repositorios(self, dono: str) -> Iterator[dict]:
        return self._paginas(f"/users/{dono}/repos", type="owner", sort="full_name")

    def tem_arquivo(self, repo: str, caminho: str) -> bool:
        resposta = self._ler(f"/repos/{repo}/contents/{caminho}")
        if resposta.status_code == 404:
            return False
        resposta.raise_for_status()
        return True

    def issues_abertas(self, repo: str) -> Iterator[dict]:
        # A API devolve pull requests na mesma lista.
        return (i for i in self._paginas(f"/repos/{repo}/issues", state="open") if "pull_request" not in i)

    def _escrever(self, metodo: str, caminho: str, dados: dict) -> dict:
        resposta = self._http.request(metodo, caminho, json=dados)
        resposta.raise_for_status()
        return resposta.json()

    def criar_issue(self, repo: str, titulo: str, corpo: str) -> dict:
        return self._escrever("POST", f"/repos/{repo}/issues", {"title": titulo, "body": corpo})

    def atualizar_issue(self, repo: str, numero: int, **dados) -> dict:
        return self._escrever("PATCH", f"/repos/{repo}/issues/{numero}", dados)

    def comentar(self, repo: str, numero: int, texto: str) -> dict:
        return self._escrever("POST", f"/repos/{repo}/issues/{numero}/comments", {"body": texto})
