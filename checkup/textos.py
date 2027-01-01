"""Textos que a pessoa lê nas issues e na execução, em cada idioma.

Só usa a biblioteca padrão: a etapa de teste também passa por aqui.
"""

TEXTOS = {
    "pt-BR": {
        "titulo": "O projeto não funciona em uma instalação nova",
        "titulo_central": "{nome} não funciona em uma instalação nova",
        "este_projeto": "este projeto",
        "abertura": "Instalei {projeto} do zero e ele falhou ao **{etapa}**. Tentei duas vezes antes de avisar.",
        "etapa_baixar": "baixar o projeto",
        "etapa_instalar": "instalar as dependências",
        "etapa_importar": "importar as bibliotecas instaladas",
        "etapa_testar": "rodar os testes",
        "final_da_saida": "Final da saída",
        "versoes_instaladas": "Versões instaladas",
        "nenhuma": "Nenhuma",
        "fecha_sozinha": "Esta issue fecha sozinha quando o projeto voltar a funcionar.",
        "erro_mudou": "O erro mudou. Atualizei a descrição com o novo.",
        "voltou": "O projeto voltou a funcionar em uma instalação nova, no commit {commit}.",
        "sem_resultado": "o teste não deixou resultado",
        "resultado_grande": "o resultado é grande demais",
        "resultado_json": "o resultado não é um JSON válido",
        "resultado_formato": "o resultado está fora do formato",
        "sem_testes": "sem testes: só instalação e importação",
        "erro_api": "a API do GitHub respondeu {codigo}; o App está instalado neste repositório?",
        "erro_api_central": "a API do GitHub respondeu {codigo}; a tarefa tem a permissão issues: write "
        "e as issues estão ativadas em {destino}?",
        "sem_resposta": "sem resposta da API do GitHub ({erro})",
        "simulacao": " (simulação: nenhuma issue foi alterada)",
        "cabecalho": "| Projeto | Situação | Issue | Detalhe |",
        "situacao_ok": "ok",
        "situacao_falhou": "falhou",
        "situacao_inconclusivo": "inconclusivo",
        "acao_nada": "nada",
        "acao_abrir": "abrir",
        "acao_atualizar": "atualizar",
        "acao_fechar": "fechar",
        "tempo_esgotado": "Tempo esgotado depois de {minutos} minutos.",
        "sem_saida": "Sem saída",
        "config_ilegivel": "A configuração não é um TOML válido: {erro}",
        "config_desconhecida": "Opção desconhecida em {onde}: {opcoes}",
        "config_python": 'Versão do Python inválida: {valor}. Use texto, a partir de "3.10".',
        "config_lista": "{campo} precisa ser uma lista de textos.",
        "config_tabela": "{campo} precisa ser uma tabela.",
        "config_pacote": "Nome de pacote inválido: {valor}",
        "projetos_demais": "{total} projetos: o GitHub aceita até {maximo} por execução. Ignore alguns na configuração.",
    },
    "en": {
        "titulo": "This project does not work in a clean install",
        "titulo_central": "{nome} does not work in a clean install",
        "este_projeto": "this project",
        "abertura": "A clean install of {projeto} failed at this step: **{etapa}**. "
        "It was tried twice before this report.",
        "etapa_baixar": "download the project",
        "etapa_instalar": "install the dependencies",
        "etapa_importar": "import the installed libraries",
        "etapa_testar": "run the tests",
        "final_da_saida": "End of the output",
        "versoes_instaladas": "Installed versions",
        "nenhuma": "None",
        "fecha_sozinha": "This issue closes by itself when the project works again.",
        "erro_mudou": "The error changed. The description now shows the new one.",
        "voltou": "The project works again in a clean install, at commit {commit}.",
        "sem_resultado": "the test left no result",
        "resultado_grande": "the result is too large",
        "resultado_json": "the result is not valid JSON",
        "resultado_formato": "the result has an unexpected format",
        "sem_testes": "no tests: only install and import",
        "erro_api": "the GitHub API answered {codigo}; is the App installed in this repository?",
        "erro_api_central": "the GitHub API answered {codigo}; does the job have the issues: write permission, "
        "and are issues enabled in {destino}?",
        "sem_resposta": "no answer from the GitHub API ({erro})",
        "simulacao": " (dry run: no issue was changed)",
        "cabecalho": "| Project | Status | Issue | Details |",
        "situacao_ok": "ok",
        "situacao_falhou": "failed",
        "situacao_inconclusivo": "inconclusive",
        "acao_nada": "no change",
        "acao_abrir": "open",
        "acao_atualizar": "update",
        "acao_fechar": "close",
        "tempo_esgotado": "Timed out after {minutos} minutes.",
        "sem_saida": "No output",
        "config_ilegivel": "The config is not valid TOML: {erro}",
        "config_desconhecida": "Unknown option in {onde}: {opcoes}",
        "config_python": 'Invalid Python version: {valor}. Use text, "3.10" or newer.',
        "config_lista": "{campo} must be a list of strings.",
        "config_tabela": "{campo} must be a table.",
        "config_pacote": "Invalid package name: {valor}",
        "projetos_demais": "{total} projects: GitHub accepts up to {maximo} per run. Ignore some in the config.",
    },
}

_atual = TEXTOS["pt-BR"]


def usar(idioma: str) -> None:
    global _atual
    if idioma not in TEXTOS:
        raise ValueError(f"language: {idioma!r} (use {' / '.join(TEXTOS)})")
    _atual = TEXTOS[idioma]


def t(chave: str, **valores: object) -> str:
    return _atual[chave].format(**valores)
