# ============================================================
# APP VISUAL — CLASSIFICADOR DE IMPACTO DE PESQUISA
#
# Interface para pesquisadores enviarem um relatório (.txt ou
# .docx) e obterem os tipos de impacto identificados pelo
# modelo já treinado (BERTimbau).
#
# NÃO EXIGE CONHECIMENTO DE PROGRAMAÇÃO PARA USAR — basta
# seguir os passos numerados na tela.
#
# COMO RODAR:
#
#   - Online: https://testeimpacto.streamlit.app/ (Streamlit
#     Community Cloud; o modelo é baixado do Hugging Face Hub,
#     repositório definido em DIR_MODELO no config.py).
#
#   - Local (opcional): instale as dependências e rode
#
#         python -m venv .venv
#         .venv\\Scripts\\activate        (Windows)
#         pip install -r requirements.txt
#         streamlit run app.py
#
#     ou use os atalhos "instalar.bat" (uma vez) e "iniciar_app.bat".
#
# Arquivos usados em tempo de execução (mesma pasta do app.py):
#   impacto_core.py, impacto_ai.py, tags_impacto.py, config.py,
#   labels.txt (ordem das saídas do modelo — NÃO reordenar),
#   frequencia_tags.csv e o Excel de quotations de referência
#   (ARQUIVO_TREINO, usado na Etapa 1 — TF-IDF).
# ============================================================

import io
from datetime import datetime

import pandas as pd
import streamlit as st
from streamlit_gsheets import GSheetsConnection
from config import (
    SIMILARITY_THRESHOLD,
    CLASSIFICATION_THRESHOLD,
    PROVEDORES_IA,
    PROVEDOR_IA_PADRAO,
    TEXTO_FINANCIAMENTO,
    IA_MAX_TRECHOS_NO_PROMPT,
)
import impacto_core as core
import impacto_ai
import tags_impacto
import dicionario_ui

st.set_page_config(
    page_title="Classificador de Impacto de Pesquisa",
    page_icon="📊",
    layout="wide",
)

# ------------------------------------------------------------
# CARREGAMENTO DO MODELO E DA REFERÊNCIA (uma vez, com cache)
# ------------------------------------------------------------
@st.cache_resource(show_spinner="Carregando modelo treinado...")
def get_modelo():
    tokenizer, model = core.carregar_modelo()
    tags = core.carregar_tags()
    return tokenizer, model, tags


@st.cache_data(show_spinner="Carregando quotations de referência...")
def get_referencia():
    return core.carregar_referencia()


# ------------------------------------------------------------
# CABEÇALHO
# ------------------------------------------------------------
st.title("📊 Classificador de Impacto de Pesquisa")
st.caption(
    "Envie um relatório para identificar automaticamente os trechos com "
    "evidências de impacto e suas respectivas tags. Não é necessário "
    "nenhum conhecimento técnico — basta seguir os passos abaixo."
)

tokenizer, model, todas_tags = get_modelo()
dados_referencia = get_referencia()

with st.sidebar:
    st.header("ℹ️ Sobre")
    st.write(f"**Tags que o modelo reconhece:** {len(todas_tags)}")
    with st.expander("Ver lista de tags"):
        for tag in todas_tags:
            st.write("•", tag)

    st.divider()
    st.header("🧠 Impacto AI (análise interpretativa)")
    st.caption(
        "Opcional. Use sua própria chave de API, do provedor de IA que "
        "preferir, para gerar um comentário interpretativo automático sobre "
        "os resultados da classificação."
    )

    nomes_provedores = {pid: cfg["nome"] for pid, cfg in PROVEDORES_IA.items()}
    ids_provedores = list(nomes_provedores)

    provedor_ia = st.selectbox(
        "Provedor de IA",
        ids_provedores,
        index=ids_provedores.index(PROVEDOR_IA_PADRAO),
        format_func=lambda pid: nomes_provedores[pid],
        key="ia_provedor",
    )
    cfg_ia = PROVEDORES_IA[provedor_ia]

    with st.expander("❓ Como obter e usar sua chave"):
        passos = "\n".join(f"**{n}.** {t}\n" for n, t in enumerate(cfg_ia["passos"], 1))
        st.markdown(passos)
        if cfg_ia["url_chave"]:
            st.markdown(f"[🔑 Obter chave em {cfg_ia['url_chave'].split('/')[2]}]({cfg_ia['url_chave']})")
        st.markdown(
            """
**Importante:**
- A chave é **sua** — cada pesquisador usa a própria, sem custo para quem
  distribuiu este programa.
- Ela **não é salva** em nenhum arquivo por este programa — vale só
  enquanto esta aba do navegador estiver aberta.
- Custos e limites de uso dependem do plano da sua conta no provedor.
  Se aparecer erro de limite ou saldo, verifique sua conta ou escolha
  outro provedor acima.
- A lista de **Modelos** vem direto do provedor, com a sua chave — você
  não precisa saber o nome do modelo. Se um modelo parar de funcionar,
  escolha outro na lista ou use **Atualizar lista de modelos**.
            """
        )

    # As chaves/modelos ficam num dicionário próprio (por provedor), porque
    # o Streamlit descarta o estado de campos que deixam de ser exibidos
    # quando o usuário troca de provedor.
    ia_chaves = st.session_state.setdefault("ia_chaves", {})
    ia_modelos = st.session_state.setdefault("ia_modelos", {})
    ia_urls = st.session_state.setdefault("ia_urls", {})
    ia_listas = st.session_state.setdefault("ia_listas", {})

    k_chave, k_url = f"ia_chave_{provedor_ia}", f"ia_url_{provedor_ia}"
    k_modelo_lista, k_modelo_texto = f"ia_modelo_lista_{provedor_ia}", f"ia_modelo_texto_{provedor_ia}"
    st.session_state.setdefault(k_chave, ia_chaves.get(provedor_ia, ""))
    st.session_state.setdefault(k_url, ia_urls.get(provedor_ia, cfg_ia.get("base_url", "")))

    if cfg_ia.get("base_url_editavel"):
        st.text_input(
            "URL base da API",
            key=k_url,
            placeholder="https://.../v1",
            help="Endereço base do serviço compatível com a API da OpenAI (geralmente termina em /v1).",
        )
    st.text_input(
        f"Sua chave de API — {cfg_ia['nome']}",
        type="password",
        key=k_chave,
        placeholder="Cole sua chave aqui",
        help=(
            "A chave fica só nesta sessão do navegador — nunca é salva em "
            "disco por este programa. Feche a aba para descartá-la."
        ),
    )

    chave_ia = st.session_state[k_chave].strip()
    url_ia = st.session_state[k_url].strip()
    modelo_ia = ""

    if not chave_ia:
        ia_listas.pop(provedor_ia, None)
        st.caption("Cole a chave para ver os modelos disponíveis.")
    else:
        # Consulta ao provedor quais modelos esta chave pode usar. Também
        # confirma que a chave é válida. O resultado fica guardado na
        # sessão e só é consultado de novo se a chave/URL mudar ou se o
        # usuário pedir para atualizar.
        atualizar = st.button("🔄 Atualizar lista de modelos", key="ia_atualizar_lista", width="stretch")
        lista = ia_listas.get(provedor_ia)
        if atualizar or lista is None or lista["chave"] != chave_ia or lista["url"] != url_ia:
            lista = {"chave": chave_ia, "url": url_ia, "modelos": [], "erro": None, "manual": False}
            with st.spinner("Consultando os modelos disponíveis..."):
                try:
                    lista["modelos"] = impacto_ai.listar_modelos(
                        provedor_ia, chave_ia, base_url=url_ia
                    )
                except impacto_ai.ListaDeModelosIndisponivel as e:
                    lista["manual"], lista["erro"] = True, str(e)
                except impacto_ai.ErroIA as e:
                    lista["erro"] = str(e)
            ia_listas[provedor_ia] = lista

        if lista["modelos"]:
            opcoes = lista["modelos"]
            if st.session_state.get(k_modelo_lista) not in opcoes:
                anterior = ia_modelos.get(provedor_ia)
                st.session_state[k_modelo_lista] = anterior if anterior in opcoes else opcoes[0]
            st.selectbox(
                "Modelo",
                opcoes,
                key=k_modelo_lista,
                help=(
                    "Modelos de texto disponíveis para a sua chave, consultados "
                    "direto no provedor. O primeiro da lista é o sugerido; "
                    "você pode escolher qualquer outro."
                ),
            )
            st.caption(f"✅ Chave válida — {len(opcoes)} modelos disponíveis.")
            modelo_ia = st.session_state[k_modelo_lista]
        elif lista["manual"]:
            st.info(f"{lista['erro']} Digite o nome do modelo (veja a documentação do provedor).")
            st.session_state.setdefault(
                k_modelo_texto, ia_modelos.get(provedor_ia) or cfg_ia["modelo"]
            )
            st.text_input("Modelo", key=k_modelo_texto)
            modelo_ia = st.session_state[k_modelo_texto].strip()
        else:
            st.error(f"❌ {lista['erro']}")

    ia_chaves[provedor_ia] = st.session_state[k_chave]
    ia_modelos[provedor_ia] = modelo_ia
    ia_urls[provedor_ia] = url_ia

    st.divider()
    st.header("⚙️ Parâmetros avançados")
    st.caption(
        "Só mexa aqui se souber o que está fazendo. Os valores padrão "
        "funcionam bem na maioria dos casos."
    )
    similarity_threshold = st.slider(
        "Similaridade mínima (Etapa 1)",
        min_value=0.05,
        max_value=0.50,
        value=float(SIMILARITY_THRESHOLD),
        step=0.01,
        help=(
            "Trechos com similaridade abaixo deste valor, em relação às "
            "quotations humanas, não são considerados candidatos."
        ),
    )
    classification_threshold = st.slider(
        "Threshold de classificação (Etapa 2)",
        min_value=0.10,
        max_value=0.90,
        value=float(CLASSIFICATION_THRESHOLD),
        step=0.05,
        help="Probabilidade mínima para uma tag ser atribuída a um trecho.",
    )

    st.divider()
    st.markdown("**Financiamento**")
    st.caption(TEXTO_FINANCIAMENTO)

# ------------------------------------------------------------
# PASSO 1 — ENTRADA DO(S) RELATÓRIO(S)
# ------------------------------------------------------------
st.subheader("① Envie o(s) relatório(s)")

modo = st.radio(
    "Como você quer enviar o texto?",
    ["📎 Enviar arquivo(s) (.txt ou .docx)", "📋 Colar texto diretamente"],
    horizontal=True,
    label_visibility="collapsed",
)

documentos = []  # lista de {"nome": ..., "texto": ...}

if modo.startswith("📎"):
    arquivos = st.file_uploader(
        "Selecione um ou mais arquivos de relatório",
        type=["txt", "docx", "doc"],
        accept_multiple_files=True,
        help="Formatos aceitos: .txt e .docx. Arquivos .doc antigos precisam ser convertidos para .docx no Word primeiro. Você pode selecionar vários arquivos de uma vez.",
    )

    if arquivos:
        for arquivo in arquivos:
            try:
                texto_extraido = core.extrair_texto(arquivo.name, arquivo.read())
                nome_doc = arquivo.name.rsplit(".", 1)[0]

                if not texto_extraido.strip():
                    st.warning(f"⚠️ '{arquivo.name}' parece estar vazio — ignorado.")
                    continue

                documentos.append({"nome": nome_doc, "texto": texto_extraido})
            except ValueError as e:
                st.error(f"❌ '{arquivo.name}': {e}")

        if documentos:
            st.success(
                f"✅ {len(documentos)} arquivo(s) carregado(s): "
                + ", ".join(d["nome"] for d in documentos)
            )
else:
    texto_colado = st.text_area(
        "Cole aqui o texto do relatório",
        height=250,
        placeholder="Cole o texto do relatório aqui...",
    )
    if texto_colado.strip():
        documentos.append({"nome": "texto_colado", "texto": texto_colado})

# ------------------------------------------------------------
# PASSO 2 — ANÁLISE
# ------------------------------------------------------------
st.subheader("② Analisar")

analisar = st.button(
    "🔍 Analisar relatório(s)",
    type="primary",
    disabled=(len(documentos) == 0),
    width="stretch",
)

if len(documentos) == 0:
    st.caption("Envie um ou mais arquivos, ou cole um texto no passo ① para habilitar este botão.")

if analisar and documentos:
    progress_bar = st.progress(0.0, text="Iniciando análise...")

    resultados_por_documento = []
    total_documentos = len(documentos)

    for i_doc, doc in enumerate(documentos):
        nome_doc = doc["nome"]
        texto_relatorio = doc["texto"]

        def atualizar_progresso(fracao, nome_doc=nome_doc, i_doc=i_doc):
            fracao_global = (i_doc + fracao) / total_documentos
            progress_bar.progress(
                fracao_global,
                text=f"[{nome_doc}] Classificando trechos... {int(fracao * 100)}%",
            )

        progress_bar.progress(
            i_doc / total_documentos, text=f"[{nome_doc}] Localizando trechos candidatos..."
        )

        paragrafos, trechos = core.dividir_em_trechos(texto_relatorio)

        if len(trechos) == 0:
            st.warning(f"⚠️ '{nome_doc}': não foi possível identificar trechos analisáveis.")
            continue

        candidatos = core.selecionar_candidatos(
            trechos, dados_referencia, threshold=similarity_threshold
        )

        if len(candidatos) == 0:
            st.warning(
                f"⚠️ '{nome_doc}': nenhum trecho ultrapassou o threshold de "
                f"similaridade ({similarity_threshold})."
            )
            continue

        classificacoes = core.classificar_trechos(
            candidatos["trecho"].tolist(),
            tokenizer,
            model,
            todas_tags,
            threshold=classification_threshold,
            progress_callback=atualizar_progresso,
        )

        resultado_doc = pd.concat(
            [
                candidatos.reset_index(drop=True),
                classificacoes.drop(columns=["trecho"]),
            ],
            axis=1,
        )
        resultado_doc.insert(0, "arquivo", nome_doc)

        resultados_por_documento.append(resultado_doc)

    progress_bar.empty()

    if not resultados_por_documento:
        st.warning("Nenhum trecho classificado em nenhum dos documentos enviados.")
    else:
        resultados_finais = pd.concat(resultados_por_documento, ignore_index=True)
        resultados_finais = resultados_finais.sort_values(
            "confianca", ascending=False
        ).reset_index(drop=True)

        st.session_state["resultados_finais"] = resultados_finais
        # Uma nova análise invalida o comentário de IA gerado antes.
        st.session_state.pop("ia_comentario", None)
        st.session_state["nome_relatorio"] = (
            documentos[0]["nome"]
            if len(documentos) == 1
            else f"{len(documentos)}_relatorios"
        )
        st.session_state["nomes_documentos"] = [d["nome"] for d in documentos]

        n_docs_com_resultado = resultados_finais["arquivo"].nunique()
        st.success(
            f"✅ Análise concluída: {n_docs_com_resultado} de {total_documentos} "
            f"arquivo(s) com trechos classificados, "
            f"{len(resultados_finais)} trechos no total."
        )

# ------------------------------------------------------------
# PASSO 3 — RESULTADOS
# ------------------------------------------------------------
if "resultados_finais" in st.session_state:
    st.subheader("③ Resultados")

    resultados_finais = st.session_state["resultados_finais"]
    nomes_documentos = st.session_state.get("nomes_documentos", [])

    col1, col2, col3 = st.columns(3)
    col1.metric("Trechos classificados", len(resultados_finais))
    col2.metric(
        "Para revisão humana",
        int(resultados_finais["revisar"].sum()) if len(resultados_finais) else 0,
    )
    col3.metric(
        "Confiança média",
        f"{resultados_finais['confianca'].mean():.0%}" if len(resultados_finais) else "—",
    )

    if len(nomes_documentos) > 1:
        arquivos_disponiveis = ["Todos"] + sorted(resultados_finais["arquivo"].unique().tolist())
        filtro_arquivo = st.selectbox("Filtrar por arquivo", arquivos_disponiveis)
    else:
        filtro_arquivo = "Todos"

    apenas_com_tag = st.checkbox(
        "Mostrar apenas trechos com alguma tag prevista", value=True
    )

    tabela_exibicao = resultados_finais[
        ["arquivo", "trecho", "similaridade", "tags_preditas", "confianca", "numero_tags", "revisar"]
    ]
    if filtro_arquivo != "Todos":
        tabela_exibicao = tabela_exibicao[tabela_exibicao["arquivo"] == filtro_arquivo]
    if apenas_com_tag:
        tabela_exibicao = tabela_exibicao[tabela_exibicao["tags_preditas"].notna()]

    st.dataframe(tabela_exibicao, width="stretch", height=450)

    # ----------------------------------------------------------
    # DOWNLOAD DOS RESULTADOS — EXCEL E CSV
    # ----------------------------------------------------------
    st.markdown("**⬇️ Baixar resultados**")

    frequencia_tags = core.carregar_frequencia_tags()
    carimbo = datetime.now().strftime("%Y%m%d_%H%M")
    nome_base = st.session_state.get("nome_relatorio", "relatorio")

    col_xlsx, col_csv = st.columns(2)

    with col_xlsx:
        buffer_xlsx = io.BytesIO()
        with pd.ExcelWriter(buffer_xlsx, engine="openpyxl") as writer:
            resultados_finais.to_excel(writer, sheet_name="resultados", index=False)
            frequencia_tags.to_excel(writer, sheet_name="frequencia_tags", index=False)
        buffer_xlsx.seek(0)

        st.download_button(
            "📊 Baixar Excel (.xlsx) — recomendado",
            data=buffer_xlsx,
            file_name=f"resultado_{nome_base}_{carimbo}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            width="stretch",
        )
        st.caption("Contém duas abas: resultados e frequência das tags.")

    with col_csv:
        buffer_csv = resultados_finais.to_csv(index=False).encode("utf-8-sig")

        st.download_button(
            "📄 Baixar CSV (.csv)",
            data=buffer_csv,
            file_name=f"resultado_{nome_base}_{carimbo}.csv",
            mime="text/csv",
            width="stretch",
        )
        st.caption("Apenas a tabela de resultados (sem a aba de frequência).")

    # ----------------------------------------------------------
    # PASSO ④ — REVISAR, CORRIGIR E ENSINAR O MODELO
    #
    # Aprendizado ativo: você corrige os trechos que o modelo
    # classificou errado ou com baixa confiança, e essas
    # correções ficam salvas para entrar no próximo treino
    # no Google Sheets.
    # ----------------------------------------------------------
    st.divider()
    st.subheader("④ Revisar, corrigir e ensinar o modelo (opcional)")
    st.caption(
        "Corrija as tags dos trechos abaixo quando o modelo errar ou tiver "
        "pouca confiança. As correções ficam guardadas e entram automaticamente "
        "no próximo treino do modelo — ele aprende com seus ajustes."
    )

    # Dicionário de tags: fechado por padrão para não poluir a tela.
    with st.expander("📖 Dicionário de tags (definição de cada tag)"):
        dicionario_ui.mostrar_dicionario()

    st.warning(
        "🔒 **Atenção:** ao clicar em *Salvar correções*, os trechos marcados "
        "e as tags corrigidas são gravados em uma planilha do Google Sheets "
        "do projeto e poderão ser usados em treinamentos futuros do modelo. "
        "Marque **Incluir no próximo treino** apenas em trechos que possam "
        "ser armazenados (sem dados pessoais ou informações confidenciais)."
    )

    apenas_revisao = st.checkbox(
        "Mostrar apenas trechos marcados para revisão (confiança baixa)",
        value=True,
        key="apenas_revisao_checkbox",
    )

    base_revisao = resultados_finais.copy()
    if apenas_revisao:
        base_revisao = base_revisao[base_revisao["revisar"]]

    if len(base_revisao) == 0:
        st.info("Nenhum trecho para revisar com o filtro atual.")
    else:
        tags_disponiveis = tags_impacto.listar_tags_completas()

        st.caption(
            "Coluna **Tag prevista pelo modelo**: o que o modelo identificou. "
            "Coluna **Tags corrigidas**: clique para selecionar a(s) tag(s) certas "
            "na lista (digite para buscar), ou digite uma tag nova e pressione Enter "
            "se ela não estiver na lista. Marque **Incluir no próximo treino** "
            "apenas nas linhas que você já revisou."
        )

        def _parse_tags(texto):
            if pd.isna(texto):
                return []
            return [t.strip() for t in str(texto).split("|") if t.strip()]

        tabela_revisao = base_revisao[["arquivo", "trecho", "tags_preditas", "confianca"]].copy()
        tabela_revisao = tabela_revisao.rename(
            columns={"tags_preditas": "tag_prevista_pelo_modelo"}
        )
        tabela_revisao["tags_corrigidas"] = tabela_revisao["tag_prevista_pelo_modelo"].apply(
            lambda texto: [t for t in _parse_tags(texto) if t in tags_disponiveis]
        )
        tabela_revisao["incluir_no_treino"] = False

        tabela_editada = st.data_editor(
            tabela_revisao,
            width="stretch",
            height=450,
            num_rows="fixed",
            disabled=["arquivo", "trecho", "tag_prevista_pelo_modelo", "confianca"],
            column_order=[
                "arquivo",
                "trecho",
                "tag_prevista_pelo_modelo",
                "tags_corrigidas",
                "confianca",
                "incluir_no_treino",
            ],
            column_config={
                "arquivo": st.column_config.TextColumn("Arquivo", width="small"),
                "trecho": st.column_config.TextColumn("Trecho", width="large"),
                "tag_prevista_pelo_modelo": st.column_config.TextColumn(
                    "Tag prevista pelo modelo", width="medium"
                ),
                "tags_corrigidas": st.column_config.MultiselectColumn(
                    "Tags corrigidas",
                    options=tags_disponiveis,
                    accept_new_options=True,
                    width="large",
                ),
                "confianca": st.column_config.NumberColumn(
                    "Confiança", format="%.2f"
                ),
                "incluir_no_treino": st.column_config.CheckboxColumn(
                    "Incluir no próximo treino"
                ),
            },
            key="editor_revisao",
        )

        if st.button("💾 Salvar correções para o próximo treino", type="primary"):
            selecionadas = tabela_editada[tabela_editada["incluir_no_treino"]]

            linhas_para_salvar = []
            agora = datetime.now().strftime("%Y-%m-%d %H:%M")

            for _, linha in selecionadas.iterrows():
                tags = linha["tags_corrigidas"]
                if isinstance(tags, list) and tags:
                    tags_formatadas = " | ".join(tags)
                    # Usando exatamente os nomes das colunas da sua planilha:
                    linhas_para_salvar.append({
                        "quotation": linha["trecho"],
                        "codes": tags_formatadas,
                        "data_revisao": agora
                    })

            if linhas_para_salvar:
                with st.spinner("Salvando revisões no Google Sheets..."):
                    try:
                        conn = st.connection("gsheets", type=GSheetsConnection)

                        # Tenta ler a aba Sheet1
                        try:
                            dados_antigos = conn.read(worksheet="Sheet1", ttl=0)
                            if dados_antigos is None or dados_antigos.empty:
                                dados_antigos = pd.DataFrame(columns=["quotation", "codes", "data_revisao"])
                            else:
                                # Remove eventuais linhas em branco lidas da planilha
                                dados_antigos = dados_antigos.dropna(how="all")
                        except Exception:
                            dados_antigos = pd.DataFrame(columns=["quotation", "codes", "data_revisao"])

                        novos_dados = pd.DataFrame(linhas_para_salvar)
                        dados_totais = pd.concat([dados_antigos, novos_dados], ignore_index=True)

                        # Atualiza explicitamente a aba Sheet1
                        conn.update(worksheet="Sheet1", data=dados_totais)
                        st.success(f"✅ {len(linhas_para_salvar)} trecho(s) salvo(s) com sucesso no Google Sheets!")
                    except Exception as e:
                        import traceback
                        st.error(f"Erro ao salvar na planilha: {str(e)}")
                        st.code(traceback.format_exc())
            else:
                st.warning("Nenhum trecho com tags selecionadas foi marcado para incluir — nada foi salvo.")

    # ----------------------------------------------------------
    # PASSO ⑤ — IMPACTO AI: ANÁLISE INTERPRETATIVA COM IA
    #
    # Cada pesquisador usa a própria chave de API, do provedor de IA
    # escolhido na barra lateral (Gemini, OpenAI, Anthropic,
    # Perplexity, DeepSeek...; ver PROVEDORES_IA em
    # config.py), para gerar um comentário interpretativo sobre os
    # resultados já classificados. Nenhum custo para quem hospeda o
    # programa — cada usuário usa a própria chave.
    # ----------------------------------------------------------
    st.divider()
    st.subheader("⑤ Comentário interpretativo com IA (opcional)")
    st.caption(
        "Gera um comentário automático sobre os padrões de impacto "
        "identificados neste relatório, usando o provedor de IA escolhido "
        "na barra lateral. Requer sua própria chave de API — veja a "
        "barra lateral."
    )

    st.warning(
        "🔒 **Atenção:** ao gerar o comentário, os trechos classificados com "
        f"maior confiança (até {IA_MAX_TRECHOS_NO_PROMPT}), as tags atribuídas "
        "e o nome do relatório são enviados ao provedor de IA escolhido "
        "na barra lateral, que os processa conforme os termos dele. Não use "
        "este recurso com relatórios confidenciais ou com dados pessoais "
        "sem autorização."
    )

    if not chave_ia:
        st.info(
            "🔑 Escolha um provedor e cole sua chave de API na barra lateral "
            "para habilitar este recurso."
        )
    else:
        if st.button("🧠 Gerar comentário interpretativo", type="primary"):
            with st.spinner(f"Consultando o Impacto AI ({cfg_ia['nome']})..."):
                try:
                    comentario = impacto_ai.gerar_comentario(
                        chave_ia,
                        resultados_finais,
                        frequencia_tags,
                        st.session_state.get("nome_relatorio", "relatório"),
                        provedor=provedor_ia,
                        modelo=modelo_ia,
                        base_url=url_ia,
                    )
                    st.session_state["ia_comentario"] = comentario
                    st.session_state["ia_comentario_origem"] = (
                        f"{cfg_ia['nome']} — modelo {modelo_ia or cfg_ia['modelo']}"
                    )
                except impacto_ai.ErroIA as e:
                    st.error(f"❌ {e}")

        if st.session_state.get("ia_comentario"):
            st.markdown("**Comentário gerado:**")
            st.info(st.session_state["ia_comentario"])
            st.caption(
                f"Gerado por {st.session_state.get('ia_comentario_origem', 'IA')}. "
                "⚠️ Este comentário é gerado automaticamente por IA a partir dos "
                "resultados do classificador. Não substitui a revisão humana, "
                "especialmente dos trechos marcados para revisão no passo ④."
            )
