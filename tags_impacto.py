# ============================================================
# TAGS DE IMPACTO — LISTA COMPLETA, COM DEFINIÇÕES, POR BLOCO
#
# Esta é a lista de tags usada na tela de revisão do app (Passo ④
# "Revisar, corrigir e ensinar o modelo"): o seletor de tags e o
# "Dicionário de tags" consultável.
#
# PARA ADICIONAR, REMOVER OU RENOMEAR UMA TAG:
# Edite o dicionário TAGS_IMPACTO abaixo. Cada chave é o nome de um
# bloco/categoria, e o valor é outro dicionário {nome da tag:
# definição da tag}. Não precisa mexer em mais nenhum arquivo — o app
# lê esta lista automaticamente toda vez que é aberto.
#
# Formato final de cada tag no app: "Bloco: Nome da tag"
#
# ATENÇÃO: esta lista segue o "Dicionário de Tags" oficial do projeto
# (nomes dos blocos, das tags e definições, com a mesma grafia).
#
# O Excel de treino, o labels.txt e o modelo publicado no Hugging Face
# precisam usar EXATAMENTE estes mesmos nomes. Se divergirem, a tag
# prevista pelo modelo não é reconhecida no seletor do passo ④, e a
# correção salva no Google Sheets vira uma tag nova no próximo treino
# em vez de reforçar a existente.
# ============================================================

import unicodedata

TAGS_IMPACTO = {
    "Métodos de Avaliação": {
        "Estudos de caso": (
            "Método qualitativo utilizado para capturar a complexidade, o contexto e as trajetórias não lineares do impacto, frequentemente documentando resultados inesperados e mecanismos de mudança."
        ),
        "Entrevistas com stakeholders": (
            "Técnica qualitativa que reúne percepções de pesquisadores, usuários finais, formuladores de políticas e beneficiários sobre como a pesquisa é compreendida, adaptada e utilizada."
        ),
        "Pesquisas e questionários": (
            "Abordagens quantitativas padronizadas para coletar dados sistemáticos de populações maiores, permitindo medição e comparação entre casos."
        ),
        "Análise de documentos": (
            "Método que permite a triangulação de evidências por meio de documentos políticos, relatórios organizacionais e cobertura da mídia para compreender o contexto e os processos."
        ),
        "Painéis de especialistas": (
            "Uso de conhecimento especializado e compreensão contextual para avaliar a significância e a validade dos impactos alegados, frequentemente empregando protocolos estruturados."
        ),
        "Análise bibliométrica": (
            "Técnica quantitativa que mede a influência acadêmica por meio de padrões de citação, produção de publicações e redes de colaboração."
        ),
        "Altmetria": (
            "Ferramentas quantitativas que rastreiam a disseminação não acadêmica e o engajamento com a pesquisa por meio de plataformas de mídia social e atenção online."
        ),
        "Métodos de avaliação econômica": (
            "Abordagens quantitativas que medem os retornos financeiros e o custo-efetividade dos investimentos em pesquisa (por exemplo, análise de custo-benefício, retorno sobre o investimento)."
        ),
        "Avaliação participativa": (
            "Abordagem de métodos mistos que engaja os stakeholders em todo o processo de avaliação, desde a definição de perguntas até a interpretação de resultados, garantindo perspectivas diversas."
        ),
        "Escalas de pontuação e sistemas de classificação": (
            "Abordagens quantitativas estruturadas que medem o impacto em critérios predeterminados, permitindo a comparação sistemática entre projetos ou instituições."
        ),
    },
    "Categorias de Impacto": {
        "Impacto Instrumental": (
            "Aplicação direta e tangível dos resultados da pesquisa para resolver problemas específicos ou informar decisões concretas (por exemplo, mudanças em políticas, diretrizes clínicas)."
        ),
        "Impacto Conceitual": (
            "Influência indireta que molda a compreensão, a conscientização, as atitudes, as percepções e os quadros por meio dos quais as questões são debatidas e percebidas."
        ),
        "Impacto de Construção de Capacidade": (
            "Aprimoramento de habilidades, competências e letramento em pesquisa entre indivíduos e organizações, melhorando sua capacidade de utilizar evidências."
        ),
        "Impacto de Construção de Parcerias": (
            "Construção de parcerias entre programas de pós-graduação e agentes do governo."
        ),
        "Impacto Intrauniversitário": (
            "Atividades de extensão realizadas por membros da universidade para outras universidades ou internamente."
        ),
        "Impacto comunicacional": (
            "Divulgação dos resultados da pesquisa ou contribuição dos docentes e discentes a veículos da mídia (entrevistas, colunas de jornal, podcasts, reportagens, etc)."
        ),
        "Impacto Simbólico": (
            "Uso estratégico da pesquisa para legitimar posições predeterminadas, justificar decisões ou servir como instrumento de persuasão e autoridade."
        ),
        "Impactos Relacionais/de Rede": (
            "Mudanças no número, na qualidade e na durabilidade dos relacionamentos, na confiança e na infraestrutura colaborativa entre pesquisadores e comunidades de stakeholders."
        ),
        "Impactos Culturais/Sistêmicos": (
            "Mudanças nas culturas organizacionais ou comunitárias em relação ao uso de pesquisa e evidências, incluindo mudanças em normas, valores e práticas em torno da troca de conhecimento."
        ),
        "Efeitos Não Intencionais": (
            "Consequências negativas, não intencionais ou prejudiciais da pesquisa que justificam uma avaliação sistemática juntamente com os impactos positivos."
        ),
    },
    "Áreas de Impacto": {
        "Produção Científica e de Conhecimento": (
            "Geração de novas teorias, metodologias e descobertas empíricas que avançam a compreensão disciplinar e a produção de conhecimento."
        ),
        "Econômica": (
            "Pesquisa que impulsiona ganhos de produtividade, competitividade empresarial, oportunidades de emprego e crescimento liderado pela inovação (por exemplo, patentes, spinouts)."
        ),
        "Ambiental": (
            "Pesquisa que informa políticas climáticas, estratégias de conservação, uso de recursos naturais e práticas de desenvolvimento sustentável."
        ),
        "Saúde e Bem-estar": (
            "Contribuições para avanços médicos, intervenções de saúde pública e melhorias na qualidade de atendimento e de vida."
        ),
        "Política e Governança": (
            "Evidências de pesquisa e interações que informam os processos de políticas públicas, moldando a tomada de decisões, a legislação e o debate público."
        ),
        "Social e Cultural": (
            "Efeitos no bem-estar individual e de grupos, na qualidade de vida, no discurso societal, na criatividade, na compreensão pública da ciência e na preservação do patrimônio cultural."
        ),
        "Tecnologia e Inovação": (
            "Inovações em produtos, processos e serviços, bem como expertise técnica derivada de atividades de pesquisa."
        ),
        "Organizacional": (
            "Aprimoramento da eficácia institucional, influenciando o planejamento estratégico, a organização do trabalho, a administração e a gestão de recursos humanos."
        ),
        "Educacional": (
            "Influência nos sistemas educacionais, incluindo currículos, ferramentas pedagógicas e processos de aprendizagem, moldando a dinâmica de ensino e aprendizagem."
        ),
    },
    "Engajamento de Stakeholders": {
        "Identificação e Seleção de Stakeholders": (
            "Determinação estratégica de quais atores (indivíduos, grupos ou organizações) a pesquisa visa influenciar diretamente para promover mudanças mais amplas."
        ),
        "Interação Linear": (
            "Modelo tradicional em que o conhecimento flui em uma direção, dos pesquisadores para partes externas, com os stakeholders atuando passivamente como informantes ou receptores."
        ),
        "Interação Cíclica": (
            "Relacionamento dinâmico e bidirecional com interações recorrentes e ciclos de feedback, permitindo que os stakeholders influenciem a definição da agenda e a produção de conhecimento."
        ),
        "Coprodução": (
            "Nível mais profundo de engajamento em que atores acadêmicos e não acadêmicos se tornam parceiros, envolvidos colaborativamente em todo o processo de pesquisa."
        ),
        "Estratégias de Alinhamento": (
            "Esforços deliberados para garantir que a pesquisa atenda às prioridades e necessidades dos stakeholders, como o codesign de perguntas ou a adaptação de metodologias aos contextos."
        ),
        "Capacidade e Prontidão dos Stakeholders": (
            "Avaliação de se as organizações-alvo possuem os recursos, estruturas, culturas e habilidades necessários para se engajar efetivamente e utilizar a pesquisa."
        ),
        "Priorização de Componentes de Avaliação": (
            "Participação dos stakeholders em decisões operacionais sobre a avaliação, determinando o que medir, selecionando indicadores e desenvolvendo trajetórias de impacto."
        ),
        "Coleta de evidências": (
            "Coleta sistemática de dados sobre os impactos da pesquisa incorporando as perspectivas dos stakeholders por meio de pesquisas, entrevistas, consultas e grupos focais."
        ),
        "Avaliação de impacto": (
            "Participação dos stakeholders no julgamento da importância e do valor dos impactos usando as evidências coletadas, garantindo diversas formas de valorizar as contribuições da pesquisa."
        ),
        "Validação e disseminação de resultados": (
            "Estágio final de verificação em que os stakeholders revisam, legitimam e ajudam a disseminar os resultados concluídos da avaliação, garantindo uma representação precisa."
        ),
    },
    "Nível de Influência Geográfica": {
        "Local": (
            "Efeitos diretos em comunidades imediatas, organizações ou locais de estudo específicos."
        ),
        "Regional": (
            "Impactos que se estendem por áreas geográficas mais amplas dentro de um país ou contextos regionais específicos."
        ),
        "Nacional": (
            "Impactos que afetam países inteiros, como mudanças em políticas nacionais ou mudanças societais em todo o país."
        ),
        "Internacional": (
            "Impactos que transcendem as fronteiras nacionais para influenciar comunidades globais, organizações internacionais ou políticas transfronteiriças."
        ),
        "Todos os níveis": (
            "Abordagem multinível que reconhece que o impacto da pesquisa frequentemente transcende as fronteiras geográficas iniciais e se expande em contextos locais a internacionais."
        ),
    },
}


def listar_tags_completas():
    """Retorna todas as tags no formato 'Bloco: Tag', agrupadas por
    bloco na ordem em que aparecem em TAGS_IMPACTO (para o seletor
    do app mostrar as opções organizadas por categoria)."""
    tags = []
    for bloco, tags_do_bloco in TAGS_IMPACTO.items():
        for tag in tags_do_bloco:
            tags.append(f"{bloco}: {tag}")
    return tags


def listar_tags_com_definicao():
    """Retorna [(bloco, tag, definição), ...] na ordem do dicionário
    (usado pelo "Dicionário de tags" da tela de revisão)."""
    return [
        (bloco, tag, definicao)
        for bloco, tags_do_bloco in TAGS_IMPACTO.items()
        for tag, definicao in tags_do_bloco.items()
    ]


def _sem_acento(texto):
    decomposto = unicodedata.normalize("NFD", str(texto))
    return "".join(c for c in decomposto if not unicodedata.combining(c)).casefold()


def buscar_tags(termo):
    """Como listar_tags_com_definicao(), mas só com as tags cujo nome ou
    definição contém o termo (sem diferenciar maiúsculas/minúsculas nem
    acentos). Termo vazio devolve todas."""
    termo = _sem_acento(termo).strip()
    return [
        (bloco, tag, definicao)
        for bloco, tag, definicao in listar_tags_com_definicao()
        if termo in _sem_acento(f"{tag} {definicao}")
    ]
