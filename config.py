# ============================================================
# CONFIGURAÇÃO COMPARTILHADA
#
# Este arquivo é importado por todos os outros scripts do
# projeto, para que todos usem os mesmos caminhos e parâmetros.
#
# Ajuste os valores abaixo conforme seus arquivos.
# ============================================================

import os
from pathlib import Path

# ------------------------------------------------------------
# PASTA DE TRABALHO
#
# Detectada automaticamente como a pasta onde este arquivo
# (config.py) está salvo — NÃO é um caminho fixo. Funciona em
# qualquer computador e qualquer pasta, desde que todos os
# arquivos do projeto fiquem juntos na mesma pasta. Não precisa
# editar isto ao mover o projeto para outra máquina.
# ------------------------------------------------------------
DIR_TRABALHO = Path(__file__).resolve().parent
os.chdir(DIR_TRABALHO)

# ------------------------------------------------------------
# ARQUIVO COM AS QUOTATIONS JÁ CLASSIFICADAS
#
# Só é usado por treinar_modelo.py
# ------------------------------------------------------------
ARQUIVO_TREINO = "Artigo - Impact Tagging-quotations.xlsx"

# ------------------------------------------------------------
# QUOTATIONS REVISADAS (aprendizado ativo)
#
# Arquivo gerado automaticamente pelo app.py quando você revisa
# e corrige trechos na tela ("Revisar e corrigir"). Começa
# vazio/inexistente e vai crescendo com o uso.
#
# No próximo treino (treinar_modelo.py), estas correções são
# combinadas com ARQUIVO_TREINO automaticamente — não precisa
# copiar nada manualmente.
# ------------------------------------------------------------
ARQUIVO_REVISOES = "quotations_revisadas.xlsx"

# ------------------------------------------------------------
# NOVO RELATÓRIO
#
# Só é usado por analisar_relatorio.py.
# Basta trocar este arquivo quando quiser analisar outro.
# ------------------------------------------------------------
NOVO_RELATORIO = "Proposta_24009016_UNIVERSIDADE_FEDERAL_DE_CAMPINA_GRANDE_(UFCG).txt"

# ------------------------------------------------------------
# ARQUIVOS / DIRETÓRIOS
#
# Cada classificador salva em uma pasta separada, para você
# poder treinar e comparar os 3 sem que um sobrescreva o outro.
# ------------------------------------------------------------
DIR_MODELO = "cesarrobusti/teste"              # BERTimbau (repositório no Hugging Face)

# Versão do modelo no Hugging Face (hash de commit, tag ou branch).
# None = sempre a versão mais recente do repositório (comportamento
# atual). Para "congelar" o app numa versão específica do modelo —
# e evitar que um novo upload no HF altere o app em produção sem
# aviso —, coloque aqui o hash do commit. Ex.: "a1b2c3d..."
MODEL_REVISION = None
ARQUIVO_RESULTADO = "resultado_relatorio_159.xlsx"

# ------------------------------------------------------------
# CONFIGURAÇÕES DO SETFIT
# ------------------------------------------------------------
# Modelo base multilíngue (inclui português). Pequeno e rápido —
# bom ponto de partida. Alternativa maior/mais precisa (porém
# mais lenta): "sentence-transformers/paraphrase-multilingual-mpnet-base-v2"
SETFIT_MODEL_NAME = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
SETFIT_EPOCHS = 4
SETFIT_BATCH_SIZE = 16

# ------------------------------------------------------------
# MODELO EM PORTUGUÊS
#
# Só é usado por treinar_modelo.py (ponto de partida do
# treinamento). Depois de treinado, analisar_relatorio.py
# carrega o modelo já ajustado a partir de DIR_MODELO.
# ------------------------------------------------------------
MODEL_NAME = "neuralmind/bert-base-portuguese-cased"

# ------------------------------------------------------------
# CONFIGURAÇÕES DO BERT
# ------------------------------------------------------------
MAX_LENGTH = 256
# Com bases pequenas (poucas centenas de exemplos), o modelo
# precisa de mais passos de treino para sair do "chute
# uniforme". 4 épocas costuma ser pouco nesse cenário.
EPOCHS = 20
BATCH_SIZE = 8
LEARNING_RATE = 2e-5
SEED = 42

# ------------------------------------------------------------
# TAGS RARAS
#
# Tags com poucos exemplos são estatisticamente impossíveis de
# aprender (e de avaliar) de forma confiável. Tags com menos
# de MIN_TAG_COUNT exemplos são excluídas do treino.
#
# Ideal: acumular mais quotations classificadas para essas
# tags, ou fundi-las com uma tag mais ampla no Excel de treino.
# ------------------------------------------------------------
MIN_TAG_COUNT = 5

# ------------------------------------------------------------
# PESO DAS CLASSES POSITIVAS NA FUNÇÃO DE PERDA
#
# Em problemas multi-label muito esparsos (poucas tags
# positivas por exemplo, entre muitas tags possíveis), o
# modelo tende a "chutar" probabilidade baixa para tudo,
# porque isso já minimiza bem o erro médio.
#
# Aplicamos pos_weight (peso maior para exemplos positivos,
# proporcional à raridade de cada tag) para forçar o modelo a
# se arriscar mais nas tags positivas. POS_WEIGHT_CAP limita o
# valor máximo do peso, para tags extremamente raras não
# desestabilizarem o treino.
# ------------------------------------------------------------
POS_WEIGHT_CAP = 15.0

# ------------------------------------------------------------
# ANÁLISE INTERPRETATIVA COM IA (Impacto AI)
#
# Cada pesquisador usa a PRÓPRIA chave de API, do provedor que
# escolher na barra lateral (veja PROVEDORES_IA mais abaixo). A chave
# nunca é salva em disco — fica só na sessão do navegador enquanto
# o app está aberto.
#
# GEMINI_MODEL_NAME: modelo padrão do provedor Google Gemini. A
# Google descontinua modelos com frequência — se este parar de
# funcionar, veja o nome do modelo recomendado na mensagem de erro
# (costuma indicar o substituto) ou confira
# https://ai.google.dev/gemini-api/docs/models
# ------------------------------------------------------------
GEMINI_MODEL_NAME = "gemini-3.5-flash-lite"

# Quantos trechos de maior confiança são enviados no prompt
# para a IA gerar o comentário interpretativo (mantém o prompt
# enxuto e barato).
IA_MAX_TRECHOS_NO_PROMPT = 30

# ------------------------------------------------------------
# PROVEDORES DE IA DISPONÍVEIS NO "IMPACTO AI"
#
# O pesquisador escolhe o provedor na barra lateral e usa a PRÓPRIA
# chave de API (nunca salva em disco). Custos e limites de uso são
# responsabilidade de cada usuário, conforme o plano da sua conta.
#
# Campos de cada provedor:
#   nome        texto exibido no seletor
#   tipo        formato da API:
#                 "gemini"           SDK google-genai
#                 "anthropic"        API Messages da Anthropic
#                 "responses"        formato "Responses" da OpenAI
#                                    (POST {base_url}/responses)
#                 "chat_completions" formato "Chat Completions" da OpenAI
#                                    (POST {base_url}/chat/completions),
#                                    aceito por muitos serviços
#   base_url    endereço base da API (tipos "responses" e
#               "chat_completions")
#   modelo      modelo preferido. O app consulta a própria API do
#               provedor (com a chave do usuário) e mostra a lista de
#               modelos realmente disponíveis; se este estiver na lista,
#               ele já vem selecionado. Se o provedor não oferecer a
#               lista, o usuário digita o nome do modelo manualmente.
#   preferencias  palavras-chave (em ordem de prioridade) usadas para
#               sugerir um modelo quando o "modelo" acima não está mais
#               disponível (nomes de modelo mudam com frequência).
#               O modelo sugerido vem no topo da lista; o usuário pode
#               escolher qualquer outro.
#   url_chave   página onde gerar a chave
#   passos      passos para obter a chave (lista de textos)
#
# Para adicionar outro serviço que use um desses formatos, basta
# copiar um bloco abaixo e trocar nome, base_url e modelo.
# ------------------------------------------------------------
PROVEDORES_IA = {
    "gemini": {
        "nome": "Google Gemini",
        "tipo": "gemini",
        "modelo": GEMINI_MODEL_NAME,
        "preferencias": ["flash-lite", "flash"],
        "url_chave": "https://aistudio.google.com/apikey",
        "passos": [
            "Acesse aistudio.google.com/apikey e entre com uma conta Google.",
            "Clique em **Create API key**.",
            "Copie a chave (começa com `AIza...`).",
        ],
    },
    "openai": {
        "nome": "OpenAI (GPT)",
        "tipo": "responses",
        "base_url": "https://api.openai.com/v1",
        "modelo": "gpt-5.4-mini",
        "preferencias": ["mini"],
        "url_chave": "https://platform.openai.com/api-keys",
        "passos": [
            "Acesse platform.openai.com e entre na sua conta (a API exige saldo/crédito).",
            "Em **API keys**, clique em **Create new secret key**.",
            "Copie a chave (começa com `sk-...`).",
        ],
    },
    "anthropic": {
        "nome": "Anthropic (Claude)",
        "tipo": "anthropic",
        "modelo": "claude-haiku-5-5",
        "preferencias": ["haiku", "sonnet"],
        "url_chave": "https://console.anthropic.com/settings/keys",
        "passos": [
            "Acesse console.anthropic.com e entre na sua conta (a API exige saldo/crédito).",
            "Em **API Keys**, clique em **Create Key**.",
            "Copie a chave (começa com `sk-ant-...`).",
        ],
    },
    "perplexity": {
        "nome": "Perplexity",
        "tipo": "responses",
        "base_url": "https://api.perplexity.ai/v1",
        "modelo": "openai/gpt-6-luna",
        "preferencias": ["sonar", "luna"],
        "url_chave": "https://docs.perplexity.ai/",
        "passos": [
            "Acesse perplexity.ai, abra **Settings → API** e adicione crédito à conta.",
            "Na aba **API Keys**, gere uma chave.",
            "Copie a chave (começa com `pplx-...`). Na API atual da Perplexity o "
            "modelo é informado como `provedor/modelo` (ex.: `perplexity/sonar`, "
            "`openai/gpt-6-luna`) — veja a lista na documentação.",
        ],
    },
    "deepseek": {
        "nome": "DeepSeek",
        "tipo": "chat_completions",
        "base_url": "https://api.deepseek.com",
        "modelo": "deepseek-flash",
        "preferencias": ["flash", "chat"],
        "url_chave": "https://platform.deepseek.com/api_keys",
        "passos": [
            "Acesse platform.deepseek.com e entre na sua conta.",
            "Em **API keys**, crie uma chave.",
            "Copie a chave (começa com `sk-...`).",
        ],
    },
    "mistral": {
        "nome": "Mistral AI",
        "tipo": "chat_completions",
        "base_url": "https://api.mistral.ai/v1",
        "modelo": "mistral-small-latest",
        "preferencias": ["small", "medium"],
        "url_chave": "https://console.mistral.ai/api-keys",
        "passos": [
            "Acesse console.mistral.ai e entre na sua conta.",
            "Em **API Keys**, crie uma chave.",
            "Copie a chave.",
        ],
    },
    "groq": {
        "nome": "Groq",
        "tipo": "chat_completions",
        "base_url": "https://api.groq.com/openai/v1",
        "modelo": "openai/gpt-oss-120b",
        "preferencias": ["gpt-oss-120b", "gpt-oss-20b"],
        "url_chave": "https://console.groq.com/keys",
        "passos": [
            "Acesse console.groq.com e entre na sua conta.",
            "Em **API Keys**, clique em **Create API Key**.",
            "Copie a chave (começa com `gsk_...`).",
        ],
    },
    "personalizado": {
        "nome": "Outro serviço (compatível com OpenAI)",
        "tipo": "chat_completions",
        "base_url": "",
        "base_url_editavel": True,
        "modelo": "",
        "preferencias": [],
        "url_chave": "",
        "passos": [
            "Consulte a documentação do serviço (ex.: xAI Grok, "
            "servidor próprio) para obter a **URL base** da API "
            "(geralmente termina em `/v1`), o **nome do modelo** e a chave.",
        ],
    },
}

# Provedor selecionado por padrão na barra lateral.
PROVEDOR_IA_PADRAO = "gemini"

# ------------------------------------------------------------
# TEXTO DE FINANCIAMENTO
#
# Exibido no final da barra lateral do app.
# ------------------------------------------------------------
TEXTO_FINANCIAMENTO = (
    "Classificador desenvolvido no âmbito da Bolsa de Treinamento Técnico FAPESP nº 2025/11431-0, vinculada ao projeto de Auxílio à Pesquisa Regular FAPESP nº 2024/01491-2."
)

# ------------------------------------------------------------
# CONFIGURAÇÕES DA ETAPA 1 (localização de candidatos)
# ------------------------------------------------------------
# Tamanho aproximado dos trechos analisados.
# O código tenta preservar parágrafos.
# Se os parágrafos forem muito grandes, eles serão quebrados.
MAX_CHARS_CHUNK = 1200

# ------------------------------------------------------------
# Similaridade mínima para considerar um trecho candidato.
#
# 0.10 = bastante inclusivo
# 0.20 = intermediário
# 0.30 = mais restritivo
#
# Recomendo começar com 0.15.
# ------------------------------------------------------------
SIMILARITY_THRESHOLD = 0.15

# ------------------------------------------------------------
# THRESHOLD DO BERT
#
# Uma tag será retornada quando sua probabilidade for >= 0.50.
# ------------------------------------------------------------
CLASSIFICATION_THRESHOLD = 0.50

# ------------------------------------------------------------
# CONFIANÇA PARA REVISÃO HUMANA
#
# Se a maior probabilidade de qualquer tag for inferior a
# este valor, o trecho será marcado para revisão.
# ------------------------------------------------------------
REVIEW_THRESHOLD = 0.70
