import json

import httpx
import pytest

from checkup.avisar import ResultadoInvalido, avisar, corpo, impressao, ler_resultado, tabela
from conftest import ROBO

REPO = {"nome": "bom", "repositorio": "ana/bom", "python": "3.12", "sistema": ""}


def resultado(situacao="falhou", **mudancas):
    return {"situacao": situacao, "etapa": "testar" if situacao == "falhou" else "", "commit": "a" * 40,
            "python": "3.12.4", "resumo": "ValueError: quebrou" if situacao == "falhou" else "",
            "log": "saída", "versoes": "httpx==1.0", "testes": True} | mudancas  # fmt: skip


@pytest.fixture
def semana(tmp_path, falso, github):
    """Roda a etapa como em uma execução semanal."""

    def rodar(dados, repo=REPO, simular=False, autor=ROBO):
        pasta = tmp_path / f"resultado-{repo['nome']}"
        pasta.mkdir(exist_ok=True)
        (pasta / "resultado.json").write_text(json.dumps(dados), encoding="utf-8")
        linhas, completo = avisar(github, [repo], tmp_path, autor, simular)
        return linhas[0]["acao"], completo

    return rodar


def test_ciclo_completo_de_um_projeto(falso, semana):
    assert semana(resultado("ok")) == ("nada", True)
    assert semana(resultado()) == ("abrir", True)
    assert semana(resultado(commit="b" * 40)) == ("nada", True)  # o mesmo erro não repete o aviso
    assert semana(resultado(resumo="KeyError: outro")) == ("atualizar", True)
    assert semana(resultado(resumo="KeyError: outro")) == ("nada", True)
    assert semana(resultado("ok")) == ("fechar", True)
    assert semana(resultado("ok")) == ("nada", True)

    assert len(falso.issues) == 1
    assert falso.issues[0]["state"] == "closed"
    assert "KeyError: outro" in falso.issues[0]["body"]
    assert len(falso.comentarios) == 2


def test_quebrar_de_novo_abre_outra_issue(falso, semana):
    for dados in (resultado(), resultado("ok"), resultado()):
        semana(dados)
    assert [i["state"] for i in falso.issues] == ["closed", "open"]


def test_inconclusivo_nao_mexe_na_issue_e_e_sinalizado(falso, semana):
    semana(resultado())
    antes = len(falso.escritas)
    assert semana(resultado("inconclusivo", commit="")) == ("nada", False)
    assert len(falso.escritas) == antes and falso.issues[0]["state"] == "open"


def test_simulacao_nao_escreve(falso, semana):
    assert semana(resultado(), simular=True, autor=None) == ("abrir", True)
    assert falso.escritas == []


def test_issue_de_outra_pessoa_com_a_mesma_marca_e_ignorada(falso, semana):
    copia = falso.nova_issue("ana/bom", corpo("ana/bom", resultado()), autor="visitante")
    pr = falso.nova_issue("ana/bom", corpo("ana/bom", resultado()), pull_request={})
    assert semana(resultado()) == ("abrir", True)
    semana(resultado("ok"))
    assert copia["state"] == pr["state"] == "open"
    assert falso.issues[2]["state"] == "closed"


def test_erro_em_um_projeto_nao_impede_os_outros(falso, github, tmp_path):
    outro = REPO | {"nome": "outro", "repositorio": "ana/outro"}
    for nome in ("bom", "outro"):
        (tmp_path / f"resultado-{nome}").mkdir()
        (tmp_path / f"resultado-{nome}" / "resultado.json").write_text(json.dumps(resultado()), encoding="utf-8")
    falso.falhas = [403]
    linhas, completo = avisar(github, [REPO, outro], tmp_path, ROBO, simular=False)
    assert [linha["acao"] for linha in linhas] == ["nada", "abrir"]
    assert not completo and "403" in linhas[0]["detalhe"]


def test_escrita_com_erro_nao_e_repetida(falso, github):
    # O GitHub pode ter criado a issue mesmo respondendo com erro.
    falso.falhas = [502]
    with pytest.raises(httpx.HTTPStatusError):
        github.criar_issue("ana/bom", "título", "corpo")
    assert len(falso.escritas) == 1


def test_resumo_vazio_nao_derruba_a_etapa(semana):
    assert semana(resultado(resumo="")) == ("abrir", True)


def test_impressao_ignora_o_que_muda_a_cada_semana():
    def de(resumo, etapa="instalar"):
        return impressao(resultado(resumo=resumo, etapa=etapa))

    assert de("ERROR: No version for x==1 (from versions: 1.1)") == de("ERROR: No version for x==1 (from versions: 1.1, 1.2)")
    assert de("Erro em 0x7f3a depois de 1.25s") == de("Erro em 0x9b1c depois de 3.5s")
    assert de("falta x==1") != de("falta x==2")
    assert de("igual") != de("igual", etapa="testar")


@pytest.mark.parametrize(
    "mudancas",
    [
        {"situacao": "ótimo"}, {"etapa": "../../x"}, {"etapa": "baixar"}, {"commit": "main"}, {"log": None},
        {"python": "3.12.4](https://mal.example)"}, {"log": "x" * 300_000},
    ],
)  # fmt: skip
def test_resultado_adulterado_e_recusado(tmp_path, mudancas):
    arquivo = tmp_path / "resultado.json"
    arquivo.write_text(json.dumps(resultado(**mudancas)), encoding="utf-8")
    with pytest.raises(ResultadoInvalido):
        ler_resultado(arquivo)


@pytest.mark.parametrize("conteudo", ["", "[]", "{", "[" * 100_000, "\xff"])
def test_arquivo_estranho_e_recusado(tmp_path, conteudo):
    arquivo = tmp_path / "resultado.json"
    arquivo.write_text(conteudo, encoding="latin-1")
    with pytest.raises(ResultadoInvalido):
        ler_resultado(arquivo)


def test_resultado_nao_escolhe_o_repositorio(falso, semana):
    semana(resultado(repositorio="ana/vitima", nome="vitima"))
    assert [i["repo"] for i in falso.issues] == ["ana/bom"]


def test_saida_do_projeto_nao_escapa_do_bloco():
    texto = corpo("ana/bom", resultado(log="```\n@alguem [clique](https://mal.example)\n````"))
    assert "\n`````text\n```\n@alguem" in texto


def test_corpo_cabe_no_limite_do_github():
    texto = corpo("ana/bom", resultado(resumo="`" * 3_500, log="`" * 6_000, versoes="`" * 10_000))
    assert len(texto) < 65_536


def test_tabela_nao_deixa_o_detalhe_quebrar_a_linha():
    linhas = [{"nome": "bom", "situacao": "falhou", "acao": "abrir", "detalhe": "a | b\n<img src=x> @alguem"}]
    ultima = tabela(linhas, simular=True).strip().splitlines()[-1]
    assert ultima.count("|") == 5 and "<" not in ultima and "@" not in ultima
