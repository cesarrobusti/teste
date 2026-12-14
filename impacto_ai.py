# ============================================================
# IMPACTO AI — ANÁLISE INTERPRETATIVA COM IA (vários provedores)
#
# Assistente de IA integrado a este programa: gera um comentário
# interpretativo sobre os resultados da classificação. Cada
# pesquisador usa a PRÓPRIA chave de API, do provedor que preferir
# (Google Gemini, OpenAI, Anthropic, Perplexity, DeepSeek, Mistral,
# Groq ou qualquer serviço compatível com a API da OpenAI).
# O catálogo de provedores e os modelos padrão ficam em
# PROVEDORES_IA, no config.py.
#
# A chave nunca é salva em disco por este programa — ela vive
# apenas na sessão do navegador (st.session_state) enquanto o
# app está aberto, e é descartada ao fechar a aba.
#
# Gemini usa o SDK novo e unificado do Google, o pacote
# "google-genai" (import "from google import genai"). O pacote
# antigo "google-generativeai" foi descontinuado pelo Google —
# não use `import google.generativeai`, que é a versão legada.
#
# Os demais provedores são chamados por HTTP simples (pacote
# "requests"), sem SDKs adicionais.
#
# Não precisa rodar este arquivo diretamente.
# ============================================================

import re

import requests
import pandas as pd

from config import IA_MAX_TRECHOS_NO_PROMPT, PROVEDORES_IA, PROVEDOR_IA_PADRAO

TIMEOUT_SEGUNDOS = 120


class ErroIA(Exception):
    """Erro amigável para quando a chamada à IA não funciona
    (chave inválida, limite atingido, modelo indisponível, rede...)."""


# Nome antigo, mantido por compatibilidade.
ChaveGeminiInvalida = ErroIA


def listar_provedores():
    """Retorna {id_do_provedor: nome_para_exibir}, na ordem do config."""
    return {pid: cfg["nome"] for pid, cfg in PROVEDORES_IA.items()}


def configuracao_provedor(provedor):
    if provedor not in PROVEDORES_IA:
        raise ErroIA(f"Provedor de IA desconhecido: '{provedor}'.")
    return PROVEDORES_IA[provedor]


# ------------------------------------------------------------
# CHAMADAS A CADA TIPO DE PROVEDOR
# ------------------------------------------------------------
def _chamar_gemini(api_key, modelo, prompt):
    # Import tardio: o SDK só é necessário se o Gemini for usado.
    from google import genai

    client = genai.Client(api_key=api_key)
    resposta = client.models.generate_content(model=modelo, contents=prompt)
    return resposta.text


def _detalhe_do_erro(resposta):
    """Extrai a mensagem de erro do corpo da resposta HTTP, se houver."""
    try:
        corpo = resposta.json()
    except ValueError:
        return (resposta.text or "")[:200]
    erro = corpo.get("error", corpo) if isinstance(corpo, dict) else corpo
    if isinstance(erro, dict):
        erro = erro.get("message") or str(erro)
    return str(erro)[:200]


def _levantar_erro_http(cfg, modelo, resposta):
    status = resposta.status_code
    detalhe = _detalhe_do_erro(resposta)
    nome = cfg["nome"]

    if status == 401:
        raise ErroIA(f"Chave inválida para {nome}. Confira se copiou a chave completa.")
    if status == 403:
        raise ErroIA(
            f"Chave sem permissão no {nome} (ou acesso indisponível na sua região). {detalhe}"
        )
    if status == 404:
        raise ErroIA(
            f"Modelo '{modelo}' não encontrado no {nome}. Escolha outro modelo "
            "na lista da barra lateral (ou use 'Atualizar lista de modelos'). "
            f"Detalhe: {detalhe}"
        )
    if status == 413:
        raise ErroIA(
            f"O pedido é grande demais para o limite do {nome}. Tente outro "
            "provedor ou um modelo com limite maior."
        )
    if status == 429:
        raise ErroIA(
            f"Limite de uso ou saldo esgotado no {nome}. Verifique sua conta no "
            f"provedor, aguarde um pouco, ou escolha outro provedor de IA na barra lateral. {detalhe}"
        )
    if status == 400:
        raise ErroIA(f"O {nome} recusou o pedido (verifique o modelo): {detalhe}")
    if status >= 500:
        raise ErroIA(f"O {nome} está instável no momento (erro {status}). Tente novamente.")
    raise ErroIA(f"Erro {status} do {nome}: {detalhe}")


def _chamar_chat_completions(cfg, base_url, api_key, modelo, prompt):
    if not base_url or not base_url.strip():
        raise ErroIA("Informe a URL base da API do serviço.")
    url = base_url.strip().rstrip("/") + "/chat/completions"
    resposta = requests.post(
        url,
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        json={"model": modelo, "messages": [{"role": "user", "content": prompt}]},
        timeout=TIMEOUT_SEGUNDOS,
    )
    if not resposta.ok:
        _levantar_erro_http(cfg, modelo, resposta)
    try:
        return resposta.json()["choices"][0]["message"]["content"]
    except (ValueError, KeyError, IndexError, TypeError):
        raise ErroIA(f"Resposta inesperada do {cfg['nome']}.")


def _texto_do_formato_responses(corpo):
    """Extrai o texto final de uma resposta no formato 'Responses':
    output[] -> item type 'message' -> content[] -> item 'output_text'."""
    if not isinstance(corpo, dict):
        raise KeyError("corpo")
    if corpo.get("error"):
        erro = corpo["error"]
        raise ErroIA(
            str(erro.get("message") if isinstance(erro, dict) else erro)[:200]
        )
    partes = []
    for item in corpo["output"]:
        if item.get("type") != "message":
            continue
        for conteudo in item.get("content", []):
            if conteudo.get("type") == "output_text":
                partes.append(conteudo.get("text", ""))
    return "".join(partes)


def _chamar_responses(cfg, base_url, api_key, modelo, prompt):
    url = base_url.strip().rstrip("/") + "/responses"
    resposta = requests.post(
        url,
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        json={"model": modelo, "input": prompt},
        timeout=TIMEOUT_SEGUNDOS,
    )
    if not resposta.ok:
        _levantar_erro_http(cfg, modelo, resposta)
    try:
        return _texto_do_formato_responses(resposta.json())
    except (ValueError, KeyError, TypeError, AttributeError):
        raise ErroIA(f"Resposta inesperada do {cfg['nome']}.")


def _chamar_anthropic(cfg, api_key, modelo, prompt):
    resposta = requests.post(
        "https://api.anthropic.com/v1/messages",
        headers={
            "x-api-key": api_key,
            "anthropic-version": "2023-06-01",
            "content-type": "application/json",
        },
        json={
            "model": modelo,
            "max_tokens": 4096,
            "messages": [{"role": "user", "content": prompt}],
        },
        timeout=TIMEOUT_SEGUNDOS,
    )
    if not resposta.ok:
        _levantar_erro_http(cfg, modelo, resposta)
    try:
        blocos = resposta.json()["content"]
        return "".join(b.get("text", "") for b in blocos if b.get("type") == "text")
    except (ValueError, KeyError, TypeError, AttributeError):
        raise ErroIA(f"Resposta inesperada do {cfg['nome']}.")


def _chamar_provedor(provedor, api_key, modelo, prompt, base_url=None):
    """Envia o prompt ao provedor escolhido e devolve o texto gerado.
    Levanta ErroIA com mensagem amigável em qualquer falha."""
    cfg = configuracao_provedor(provedor)

    if not api_key or not api_key.strip():
        raise ErroIA("Nenhuma chave foi informada.")
    api_key = api_key.strip()

    modelo = (modelo or cfg.get("modelo") or "").strip()
    if not modelo:
        raise ErroIA("Informe o nome do modelo.")

    try:
        if cfg["tipo"] == "gemini":
            texto = _chamar_gemini(api_key, modelo, prompt)
        elif cfg["tipo"] == "anthropic":
            texto = _chamar_anthropic(cfg, api_key, modelo, prompt)
        elif cfg["tipo"] == "responses":
            texto = _chamar_responses(
                cfg, base_url or cfg.get("base_url", ""), api_key, modelo, prompt
            )
        elif cfg["tipo"] == "chat_completions":
            texto = _chamar_chat_completions(
                cfg, base_url or cfg.get("base_url", ""), api_key, modelo, prompt
            )
        else:
            raise ErroIA(f"Tipo de API desconhecido no config.py: '{cfg['tipo']}'.")
    except ErroIA:
        raise
    except requests.exceptions.Timeout:
        raise ErroIA(f"O {cfg['nome']} demorou demais para responder. Tente novamente.")
    except requests.exceptions.RequestException:
        raise ErroIA(f"Não foi possível conectar ao {cfg['nome']}. Verifique a conexão.")
    except Exception as e:
        raise ErroIA(_mensagem_amigavel(e, modelo))

    if not texto or not str(texto).strip():
        raise ErroIA(f"O {cfg['nome']} devolveu uma resposta vazia. Tente novamente.")
    return str(texto)


class ListaDeModelosIndisponivel(ErroIA):
    """O serviço não oferece (ou não aceita) a consulta à lista de modelos.
    Não é um erro de chave: o usuário pode digitar o modelo manualmente."""


# Trechos de nome que indicam modelos que NÃO geram texto de chat
# (áudio, imagem, embeddings, moderação...), removidos da lista.
_FORA_DA_LISTA = (
    "embed", "whisper", "tts", "transcri", "speech", "audio", "orpheus",
    "moderation", "guard", "safeguard", "image", "imagen", "dall-e",
    "realtime", "rerank", "veo", "lyria",
)


# Versões "congeladas" de um modelo (terminam em data), ex.: gpt-x-2026-05-01.
# Ficam depois do nome estável (gpt-x) na lista.
_VERSAO_COM_DATA = re.compile(r"(\d{4}-\d{2}-\d{2}|-\d{8}|-\d{4})$")


def _ordenar_modelos(provedor, ids):
    """Remove modelos que não geram texto e ordena: primeiro o modelo
    preferido do config (se existir), depois os que casam com as
    palavras-chave de 'preferencias', depois o restante. Em cada grupo,
    nomes estáveis vêm antes de versões com data."""
    cfg = configuracao_provedor(provedor)
    ids = sorted(
        {i for i in ids if i and not any(t in i.lower() for t in _FORA_DA_LISTA)},
        reverse=True,
    )
    preferencias = [p.lower() for p in cfg.get("preferencias", [])]
    preferido = cfg.get("modelo", "")

    def prioridade(modelo):
        com_data = bool(_VERSAO_COM_DATA.search(modelo))
        if modelo == preferido:
            return (-1, com_data)
        for n, palavra in enumerate(preferencias):
            if palavra in modelo.lower():
                return (n, com_data)
        return (len(preferencias), com_data)

    return sorted(ids, key=prioridade)  # estável: mantém a ordem decrescente


def listar_modelos(provedor, api_key, base_url=None):
    """Consulta a API do provedor e devolve os modelos de texto disponíveis
    para a chave informada, com o mais indicado primeiro.

    Serve também para confirmar que a chave é válida. Levanta
    ListaDeModelosIndisponivel se o serviço não oferece a lista, e ErroIA
    nos demais problemas (chave inválida, rede, etc.).
    """
    cfg = configuracao_provedor(provedor)
    if not api_key or not api_key.strip():
        raise ErroIA("Nenhuma chave foi informada.")
    api_key = api_key.strip()

    try:
        if cfg["tipo"] == "gemini":
            from google import genai

            client = genai.Client(api_key=api_key)
            ids = [
                m.name.removeprefix("models/")
                for m in client.models.list()
                if "generateContent" in (getattr(m, "supported_actions", None) or [])
            ]
        else:
            if cfg["tipo"] == "anthropic":
                url = "https://api.anthropic.com/v1/models?limit=1000"
                headers = {"x-api-key": api_key, "anthropic-version": "2023-06-01"}
            else:
                base = (base_url or cfg.get("base_url", "")).strip()
                if not base:
                    raise ErroIA("Informe a URL base da API do serviço.")
                url = base.rstrip("/") + "/models"
                headers = {"Authorization": f"Bearer {api_key}"}

            resposta = requests.get(url, headers=headers, timeout=TIMEOUT_SEGUNDOS)
            if resposta.status_code in (404, 405):
                raise ListaDeModelosIndisponivel(
                    f"O {cfg['nome']} não informa a lista de modelos."
                )
            if not resposta.ok:
                _levantar_erro_http(cfg, "", resposta)
            try:
                ids = [m["id"] for m in resposta.json()["data"]]
            except (ValueError, KeyError, TypeError):
                raise ListaDeModelosIndisponivel(
                    f"Resposta inesperada do {cfg['nome']} ao listar modelos."
                )
    except ErroIA:
        raise
    except requests.exceptions.Timeout:
        raise ErroIA(f"O {cfg['nome']} demorou demais para responder. Tente novamente.")
    except requests.exceptions.RequestException:
        raise ErroIA(f"Não foi possível conectar ao {cfg['nome']}. Verifique a conexão.")
    except Exception as e:
        raise ErroIA(_mensagem_amigavel(e, ""))

    modelos = _ordenar_modelos(provedor, ids)
    if not modelos:
        raise ListaDeModelosIndisponivel(
            f"Nenhum modelo de texto disponível para esta chave no {cfg['nome']}."
        )
    return modelos


def _mensagem_amigavel(erro, modelo=""):
    """Traduz exceções do SDK do Gemini em mensagens amigáveis."""
    texto = str(erro).lower()

    if "api_key" in texto or "api key" in texto or "invalid" in texto or "unauthenticated" in texto:
        return (
            "Chave inválida. Confira se você copiou a chave completa de "
            "aistudio.google.com."
        )
    if "quota" in texto or "429" in texto or "resource_exhausted" in texto:
        return (
            "Limite de uso atingido para esta chave. Tente novamente "
            "mais tarde, verifique sua conta, ou escolha outro provedor de IA "
            "na barra lateral."
        )
    if "permission" in texto or "403" in texto:
        return "Chave sem permissão para este modelo. Verifique em aistudio.google.com."
    if "404" in texto or "not found" in texto or "no longer available" in texto:
        return (
            f"O modelo '{modelo}' não está mais disponível segundo o Google. "
            "Escolha outro modelo na lista da barra lateral (ou use "
            "'Atualizar lista de modelos')."
        )

    return f"Não foi possível completar a chamada: {erro}"


def _montar_prompt(resultados_finais, frequencia_tags, nome_relatorio):
    """Monta um prompt detalhado com o resumo estruturado da análise —
    não o relatório inteiro — para manter o custo e a chance de
    alucinação baixos.

    ==========================================================
    ONDE EDITAR O PROMPT (para ajustar o comentário gerado):
    A string `prompt`, logo abaixo, é o texto enviado à IA. Edite
    livremente as instruções finais (a partir de "Com base nas
    informações acima...") para pedir outro formato, tom, nível
    de detalhe, ou focar em outros aspectos.
    ==========================================================
    """
    # Só os trechos com tag prevista, ordenados por confiança,
    # limitados a IA_MAX_TRECHOS_NO_PROMPT.
    trechos_com_tag = resultados_finais[resultados_finais["tags_preditas"].notna()]
    trechos_com_tag = trechos_com_tag.sort_values("confianca", ascending=False)
    trechos_com_tag = trechos_com_tag.head(IA_MAX_TRECHOS_NO_PROMPT)

    linhas_trechos = []
    for _, linha in trechos_com_tag.iterrows():
        linhas_trechos.append(
            f"- Trecho: \"{linha['trecho'][:400]}\"\n"
            f"  Tags: {linha['tags_preditas']} (confiança: {linha['confianca']:.0%})"
        )
    bloco_trechos = "\n".join(linhas_trechos) if linhas_trechos else "(nenhum trecho classificado)"

    # --------------------------------------------------------
    # Frequência das tags NESTE relatório (não na base de treino
    # geral) — é isso que torna o comentário específico ao
    # relatório analisado, em vez de genérico.
    # --------------------------------------------------------
    tags_do_relatorio = []
    for tags_texto in resultados_finais["tags_preditas"].dropna():
        tags_do_relatorio.extend(t.strip() for t in str(tags_texto).split("|") if t.strip())

    if tags_do_relatorio:
        contagem = pd.Series(tags_do_relatorio).value_counts()
        bloco_tags_relatorio = "\n".join(f"- {tag}: {n} trecho(s)" for tag, n in contagem.items())
    else:
        bloco_tags_relatorio = "(nenhuma tag identificada neste relatório)"

    # Tags que o modelo conhece mas que NÃO apareceram neste
    # relatório — usadas para apontar lacunas.
    todas_tags_conhecidas = set(frequencia_tags["tag"].tolist())
    tags_ausentes = sorted(todas_tags_conhecidas - set(tags_do_relatorio))
    bloco_tags_ausentes = "\n".join(f"- {tag}" for tag in tags_ausentes) if tags_ausentes else "(nenhuma — todas as tags apareceram)"

    n_total = len(resultados_finais)
    n_revisar = int(resultados_finais["revisar"].sum()) if len(resultados_finais) else 0

    prompt = f"""Você é um assistente de pesquisa especializado em avaliação de impacto \
científico, ajudando a interpretar os resultados de um classificador automático \
(modelo BERTimbau treinado por um pesquisador) que identifica trechos de relatórios \
com evidências de impacto de pesquisa e atribui tags a cada trecho.

Relatório analisado: {nome_relatorio}
Total de trechos classificados: {n_total}
Trechos marcados para revisão humana (baixa confiança): {n_revisar}

Distribuição das tags identificadas NESTE relatório (quantos trechos de cada tipo):
{bloco_tags_relatorio}

Tags que o modelo conhece mas que NÃO apareceram neste relatório (possíveis lacunas):
{bloco_tags_ausentes}

Trechos deste relatório com maior confiança de classificação (evidência textual):
{bloco_trechos}

Com base nas informações acima, escreva um comentário interpretativo completo e \
detalhado (organize em seções com subtítulos, em português), cobrindo:

1. **Visão geral**: um resumo dos tipos de impacto predominantes neste relatório \
específico, citando os números da distribuição acima (não fale em termos vagos — \
use as quantidades reais).

2. **Impactos em destaque**: para as 2-3 tags mais frequentes neste relatório, \
comente o que os trechos de maior confiança sugerem sobre COMO esse impacto está \
sendo gerado nesta pesquisa específica (baseando-se no conteúdo dos trechos citados).

3. **Lacunas identificadas**: liste os tipos de impacto pouco ou nada representados \
neste relatório (use a lista de tags ausentes acima). Para CADA lacuna relevante, \
sugira 2-3 exemplos PRÁTICOS e CONCRETOS de atividades, ações ou evidências que o \
pesquisador poderia buscar ou documentar para gerar esse tipo de impacto — baseado \
no seu conhecimento geral sobre avaliação de impacto de pesquisa (não invente fatos \
sobre este relatório específico; deixe claro quando a sugestão é uma recomendação \
geral, não uma constatação sobre o relatório).

4. **Observação final**: mencione, de forma clara, que esta é uma interpretação \
automática que não substitui a revisão humana, especialmente dos trechos marcados \
para revisão.

Seja específico e evite frases genéricas que serviriam para qualquer relatório — \
ancore cada afirmação nos números e trechos fornecidos acima."""

    return prompt


def gerar_comentario(
    api_key,
    resultados_finais,
    frequencia_tags,
    nome_relatorio,
    provedor=PROVEDOR_IA_PADRAO,
    modelo=None,
    base_url=None,
):
    """Gera o comentário interpretativo com o provedor de IA escolhido.

    Retorna o texto gerado (string). Levanta ErroIA em caso de erro de
    autenticação/cota/rede/modelo indisponível.
    """
    configuracao_provedor(provedor)  # valida o provedor antes de montar o prompt
    prompt = _montar_prompt(resultados_finais, frequencia_tags, nome_relatorio)
    return _chamar_provedor(provedor, api_key, modelo, prompt, base_url)
