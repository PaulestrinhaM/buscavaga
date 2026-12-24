"""Configuracao do JobRadar: termos, filtros, pesos e fontes."""

# ---------------------------------------------------------------- filtro nivel 1
# Cargos e qualificadores casam por PALAVRA-CHAVE, nao por frase: "analista de crm"
# vira {analista, crm} e casa "Analista CRM Jr", "Analista de Marketing Pleno - CRM"
# ou "CRM - Analista", em qualquer ordem. PALAVRAS_IGNORADAS nao contam.
# Palavra inteira: "bi" nao casa dentro de "mobilidade".
# "*" no fim aceita variacao: "engenh*" casa engenheiro, engenheira, engenharia.
# Entre aspas vira frase exata, na ordem: '"analytics engineer"' nao casa
# "Software Engineer (Lake Analytics Platform)". Mesma sintaxe do FTS5 do SQLite.
PALAVRAS_IGNORADAS = [
    "de", "da", "do", "das", "dos", "em", "e", "a", "o", "as", "os", "para",
    "pessoa", "of", "and", "the", "in",
]

# Cargo inequivoco: aprova sozinho. Separado por trilha, porque a senioridade
# aceita muda: em dados vai ate pleno desde nov/2026 (junior e o alvo, pleno passa
# se a experiencia exigida couber, quem julga e a IA); em operacoes e integracao,
# junior ou pleno. Quando o titulo casa as duas trilhas, vence a de cargo com mais
# palavras-chave; empate fica em dados.
CARGOS_DADOS = [
    "analista de dado*", "engenh* de dados",
    "analista de bi", "analista de business intelligence", "business intelligence",
    '"analytics engineer"', "data analyst", "data engineer",
    "analista de analytics", "analista de inteligencia de mercado",
    "analista de informacoes", "analista de indicadores",
    "digital analytics",
    # BI e adjacentes (nov/2026): a ferramenta de BI se aprende rapido, a base ele tem
    "desenvolvedor* bi", "desenvolvedor* business intelligence", "bi developer",
    "analista de inteligencia comercial", "analista de inteligencia de negocio*",
    "analista de mis", "analista de reporting", "engenh* de analytics",
    # porta de entrada
    "assistente de dado*", "estagi* dado*", "trainee dado*", "trainee data",
]
CARGOS_OPERACOES = [
    "marketing operations", "marketing ops", "revenue operations", "revops",
    "sales operations", "sales ops", "growth operations", "growth ops",
    "crm operations", "analista de crm", "crm analyst", "especialista em crm",
    "analista de martech", "martech",
    "analista de integracao de sistemas", "analista de web analytics",
    "analista de performance digital",
    # vizinhos tecnicos (dez/2026): onde a experiencia dele e de pleno
    "analista de implantacao", "consultor de implantacao", "consultora de implantacao",
    "analista de implementacao", "analista de onboarding", "implantacao de sistemas",
    "marketing automation", "automacao de marketing", "analista de automacao de processos",
    "analista de rpa", "analista de tracking", "analista de mensuracao",
    "analista de integracao", "analista de integracoes",
]
CARGOS_FORTES = CARGOS_DADOS + CARGOS_OPERACOES

# ---------------------------------------------------------------- filtro nivel 2
# Cargo ambiguo: so aprova com qualificador de dados no mesmo titulo.
CARGOS_AMBIGUOS = [
    "analista", "business analyst", "consultor", "consultora",
    "analista de sistemas", "analista de negocios", "product analyst",
    "analista de suporte", "analista de produto",
]
QUALIFICADORES = [
    "dado*", "data", "bi", "analytics", "crm", "integrac*", "ops",
    "growth", "inteligencia de mercado", "martech", "midia*", "marketing digital",
    "implantac*", "api", "saas", "automac* de processos", "n8n",
]

# ---------------------------------------------------------------- filtro nivel 3
# Ferramenta: so aprova junto com palavra de cargo no titulo.
FERRAMENTAS = [
    # o que ele sustenta em entrevista
    "sql", "python", "pandas", "pyspark", "spark", "databricks", "looker",
    "looker studio", "n8n", "rd station", "pipedrive", "ploomes",
    "google tag manager", "gtm", "ga4", "google analytics", "etl",
    # adjacentes que aparecem nas mesmas vagas
    "power bi", "powerbi", "tableau", "metabase", "airflow", "dbt",
    "bigquery", "snowflake", "redshift", "hubspot", "salesforce", "make.com",
]
PALAVRAS_CARGO = [
    "analista", "engenheir", "desenvolvedor",
    "consultor", "estagi", "assistente", "tecnico",
]

# ---------------------------------------------------------------- bloqueios
# Senioridade acima do alvo em qualquer trilha: descarta.
BLOQUEIO_SENIORIDADE = [
    "senior", "sr", "snr", "coordenador", "coordenadora", "gerente",
    "head", "tech lead", "team lead", "principal", "staff", "diretor",
    "director", "supervisor", "manager", "lider", "leader", "iii", "iv",
    "lead", "coordinator", "vp", "vice president", "chief", "architect",
    "arquiteto", "arquiteta",
]
# So na trilha de dados, e so se o titulo nao aceitar junior. Pleno saiu daqui em
# nov/2026: passa pela regra e a IA decide pela experiencia exigida. Especialista
# fica porque na trilha Jr > Pl > Sr > Especialista esta acima de senior; em
# operacoes "Especialista em CRM" e nome de cargo, nao nivel.
BLOQUEIO_PLENO = [
    "especialista", "specialist",
]
# Expressoes que contem "pl" como palavra mas nao falam de nivel.
EXCECOES_PLENO = ["pl/sql", "pl sql", "pl-sql"]
TERMOS_JUNIOR = ["junior", "jr", "trainee", "estagiario", "estagiaria", "estagio"]

# Vaga afirmativa exclusiva: o candidato nao e elegivel.
# Descarta so quando o grupo vem logo apos a palavra de exclusividade, separado
# apenas por CONECTIVOS_AFIRMATIVA. Isso mantem "exclusivas ou nao para PcD",
# "beneficios exclusivos para colaboradores PcDs" e "incentivamos candidaturas".
TERMOS_EXCLUSIVIDADE = [
    "exclusiva", "exclusivas", "exclusivo", "exclusivos", "exclusivamente",
    "somente", "apenas", "unicamente", "restrita", "restritas", "restrito",
    "afirmativa", "afirmativas",
]
CONECTIVOS_AFIRMATIVA = [
    "para", "a", "as", "ao", "aos", "de", "com", "e", "pessoa", "pessoas",
    "candidata", "candidatas", "candidato", "candidatos", "profissional",
    "profissionais", "publico",
]
GRUPOS_AFIRMATIVOS = [
    "negra", "negras", "negro", "negros", "preta", "pretas", "parda", "pardas",
    "mulher", "mulheres", "pcd", "pcds", "deficiencia", "deficiencias", "deficientes",
    "trans", "transgenero", "transgeneros", "travestis", "50+", "50 anos", "60+",
    "indigena", "indigenas", "lgbt", "lgbtqia+", "lgbtqiapn+",
]
# "nao e exclusiva para PcD" nao e exclusiva.
NEGACOES_AFIRMATIVA = ["nao", "nem"]
# No TITULO a convencao e outra: "Analista CRM Jr - PcD" ou "Vaga Afirmativa" ja
# indica vaga exclusiva, sem a palavra "exclusiva". Vale so para o titulo.
GRUPOS_NO_TITULO = [
    "pcd", "pcds", "pessoa com deficiencia", "pessoas com deficiencia",
    "afirmativa", "afirmativas",
]
RESSALVAS_TITULO = ["tambem", "inclusive", "aberta", "elegivel", "nao exclusiva"]
# Busca ampla (23/dez/2026): ele aceita qualquer area em que preencha os requisitos.
# Vendas, atendimento, administrativo, RH, recepcao e ciencia de dados junior sairam
# do bloqueio. Fica aqui so o que exige formacao, registro ou oficio que ele nao tem,
# e dev puro.
BLOQUEIO_RUIDO = [
    "auxiliar de limpeza", "motorista",
    "servente", "ajudante de limpeza", "agente de limpeza", "zelador", "zeladora", "enfermeir", "professor",
    "soldador", "torneiro", "operador de maquina",
    # oficio e chao de fabrica: a busca por cidade da Gupy traz centenas e cada um
    # gastaria cota da IA na busca ampla
    "mecanico", "mecanica de", "repositor", "repositora", "montador", "montadora",
    "auxiliar de producao", "operador de producao", "operador de empilhadeira",
    "pedreiro", "cozinheir", "padeir", "acougueir", "costureir", "pintor industrial",
    # na serra gaucha "automacao" e quase sempre industrial, nao de processos
    "automacao industrial", "clp", "pcp", "manutencao", "eletricista",
    "seguranca do trabalho", "contabil", "fiscal", "juridico",
    # dev puro nao e o alvo
    "front-end", "frontend", "mobile", "ios", "android", "unity", "qa",
    "machine learning engineer", "ml engineer", "engenheiro de machine learning",
    "engenheira de machine learning",
    "deep learning", "visao computacional", "computer vision", "nlp engineer", "mlops",
]

# ---------------------------------------------------------------- localizacao
# Regra: remoto em qualquer lugar do Brasil, qualquer modalidade em CIDADES_REGIAO, ou
# hibrido em CIDADES_HIBRIDO (Porto Alegre, desde 23/dez/2026). Presencial fora da
# regiao e descartado.
TERMOS_REMOTO = ["remoto", "remote", "home office", "anywhere", "100% remoto"]
TERMOS_HIBRIDO = ["hibrido", "hibrida", "hybrid", "semipresencial", "semi-presencial"]
# Fontes internacionais usam o campo de local para a RESTRICAO geografica
# ("USA Only", "Europe"). So interessa o que alcanca o Brasil.
# Expressoes que realmente indicam trabalho remoto no corpo do anuncio.
# "remoto" solto nao serve: aparece em "nao e remoto", "remoto nao disponivel".
# Vaga de fonte que nao informa modalidade de forma confiavel leva
# extras["modalidade_a_confirmar"]: o filtro deixa passar pendente e a IA decide lendo o
# anuncio. LinkedIn: a busca publica IGNORA o filtro f_WT (presencial, remoto e hibrido
# devolvem as mesmas vagas, medido em 2026-11-15), entao toda vaga dele e a confirmar.
# Google: work_from_home ja veio verdadeiro para vaga hibrida.
# A marca abaixo e do formato antigo (ate 15/11), mantida so para limpar o local.
MARCA_REMOTO_A_CONFIRMAR = "marcou remoto, a confirmar"

# "home office" sozinho saiu em nov/2026: aparece em "auxilio home office", beneficio
# de vaga hibrida, e fazia vaga hibrida passar por remota.
SINAIS_REMOTO_DESCRICAO = [
    "100% remoto", "100% remota", "totalmente remoto", "totalmente remota",
    "trabalho remoto", "vaga remota", "modelo remoto", "modalidade remota",
    "modalidade: remoto", "modelo de trabalho: remoto", "regime remoto",
    "100% home office", "home office integral", "anywhere office", "remote work",
    "fully remote", "100% remote", "remote-first", "remote first",
]
# Se o anuncio disser isso, e presencial, mesmo que cite remoto em outro ponto.
SINAIS_PRESENCIAL = [
    "presencial", "no escritorio", "atuacao no local", "on-site", "onsite",
]
# Senioridade declarada no corpo do anuncio, nao no titulo.
SENIORIDADE_DESCRICAO = [
    "vaga senior", "nivel senior", "perfil senior", "senioridade: senior",
    "5+ anos", "mais de 5 anos", "experiencia minima de 5 anos",
    "experiencia minima de 6 anos", "no minimo 5 anos", "acima de 5 anos",
]

REGIOES_ACEITAS = [
    "worldwide", "anywhere", "global", "brazil", "brasil", "latam",
    "latin america", "south america", "americas", "emea/latam",
]
# Caxias do Sul e vizinhas: aqui presencial, hibrido e remoto servem.
CIDADES_REGIAO = [
    "caxias do sul", "farroupilha", "bento goncalves", "flores da cunha",
    "sao marcos", "garibaldi",
]
# Fora da regiao, aqui vale hibrido (nao presencial).
CIDADES_HIBRIDO = ["porto alegre"]

# ---------------------------------------------------------------- score
PESOS = {
    "cargo_forte": 4,
    "cargo_ambiguo_qualificado": 3,
    "ferramenta_com_cargo": 2,
    "ferramenta_no_texto": 1,     # ate 3 pontos
    "junior": 2,
    "remoto": 2,
    "cidade_alvo": 1,
}
SCORE_MINIMO_NOTIFICAR = 5      # abaixo disso entra so no resumo
SCORE_ALTA_RELEVANCIA = 8       # notifica na hora

# ---------------------------------------------------------------- fontes
# Termos enviados as APIs de busca.
TERMOS_BUSCA = [
    "analista de dados",
    "engenheiro de dados",
    "analista de BI",
    "analytics",
    "marketing operations",
    "revenue operations",
    "analista de CRM",
    "analista de integracao",
    "analista de implantacao",
    "web analytics",
]
PAIS_ADZUNA = "br"
# Repescagem (IA lendo vaga de titulo nao reconhecido) so para fonte brasileira: nas
# gringas ela so trazia ruido (engenheiro de software, medico, advogado) e gastava cota.
# Job boards (Greenhouse/Lever/Ashby) trazem o catalogo inteiro da empresa (a Stone
# tem ~350 vagas): sem repescagem, so entra titulo que ja bate com cargo do perfil. Em
# 13/11 eles mandaram 151 vagas de vendas e atendimento de uma vez para a IA.
FONTES_SEM_REPESCAGEM = ["himalayas", "jobicy", "remotive", "remoteok",
                         "greenhouse", "lever", "ashby"]
# Repescagem so para quem cita algo de dados no anuncio: a busca por cidade da Gupy
# traz mecanico, repositor e operador de prensa, e cada um gastava cota da IA.
SINAIS_REPESCAGEM = [
    "dados", "data", "sql", "python", "power bi", "looker", "tableau", "dashboard",
    "indicador", "kpi", "analytics", "bi", "business intelligence", "etl", "crm",
    "integracao", "automacao", "api", "banco de dados", "relatorios gerenciais",
]
# Himalayas e em ingles: termos proprios, 20 vagas por termo, uma chamada cada.
TERMOS_BUSCA_EN = [
    "data analyst", "data engineer", "business intelligence", "analytics",
    "crm", "marketing operations", "revenue operations", "marketing automation",
]
PAGINAS_ADZUNA = 2      # 50 vagas por pagina, por termo: 16 chamadas por ciclo no maximo
PAGINAS_GUPY = 3        # 100 vagas por pagina, por termo de busca (so remotas)
# Gupy busca por palavra no titulo: termo curto pega mais ("dados" acha analista,
# engenheiro, assistente e estagiario de dados de uma vez).
TERMOS_GUPY = [
    "dados", "data", "BI", "business intelligence", "analytics",
    "CRM", "integracao", "marketing operations", "revenue operations",
    # vizinhos tecnicos (dez/2026)
    "implantacao", "onboarding", "web analytics", "automacao de marketing", "martech",
    # busca ampla (23/dez/2026)
    "analista", "assistente", "marketing", "comunicacao", "customer success",
    "suporte", "atendimento", "administrativo",
]
# Cidades da regiao buscadas sem termo: presencial e hibrido valem, e o filtro de
# titulo decide depois. Caxias publica centenas por semana, por isso mais paginas.
CIDADES_GUPY = ["Caxias do Sul", "Farroupilha", "Bento Gonçalves", "Flores da Cunha",
                "Garibaldi", "São Marcos"]
PAGINAS_GUPY_CIDADE = 8

# Empresas com job board publico (Greenhouse / Lever / Ashby). Lista conferida em
# 2026-11-12 contra os endpoints publicos: so entra quem respondeu com vagas e tem
# operacao no Brasil. A maioria e SP hibrido; o filtro de local separa as remotas.
BOARDS = [
    ("greenhouse", "stone"), ("greenhouse", "quintoandar"), ("greenhouse", "vtex"),
    ("greenhouse", "gympass"), ("greenhouse", "rdstation"), ("greenhouse", "inter"),
    ("greenhouse", "c6bank"), ("greenhouse", "xpinc"), ("greenhouse", "btgpactual"),
    ("greenhouse", "wildlifestudios"), ("greenhouse", "ebanx"),
    ("lever", "neon"), ("lever", "swile"),
    ("ashby", "nubank"),
]

# LinkedIn (visitante, sem login): poucas buscas, porque ele limita rapido.
TERMOS_LINKEDIN = [
    "analista de dados", "engenheiro de dados", "analista de BI",
    "business intelligence", "analytics engineer", "analista de CRM",
    "analista de implantação",
    # busca ampla (23/dez/2026)
    "analista de marketing", "customer success", "analista de suporte",
    "assistente administrativo", "analista de comunicação",
]
TERMOS_LINKEDIN_REGIAO = ["dados", "BI", "CRM", "sistemas",
                          "analista", "assistente", "marketing", "administrativo"]
LINKEDIN_CIDADE = "Caxias do Sul, Rio Grande do Sul, Brasil"   # raio de 25 km
LINKEDIN_HORAS = 48          # so vaga publicada nas ultimas 48 h: o radar roda 3x/dia
PAGINAS_LINKEDIN = 2         # ~10 vagas por pagina
LINKEDIN_DETALHES = 40       # descricoes por ciclo, so de vaga nova que passou na regra
ADZUNA_DETALHES = 40         # idem para a Adzuna (a API so entrega 500 caracteres)

# Vagas.com: termo com filtro 100% home office, e cidade da regiao sem termo.
TERMOS_VAGASCOM = ["dados", "analista de dados", "engenheiro de dados", "BI",
                   "business intelligence", "CRM"]
CIDADES_VAGASCOM = ["Caxias do Sul RS", "Farroupilha RS", "Bento Goncalves RS"]

# Solides: so por cidade (a busca por texto dela e solta demais).
CIDADES_SOLIDES = ["caxias-do-sul-rs", "farroupilha-rs", "bento-goncalves-rs"]
PAGINAS_SOLIDES = 4          # 14 vagas por pagina

# Google Jobs via SerpApi: (busca, local). Uma rodada por dia, cota de 250/mes:
# no maximo 8 buscas. Na busca ampla, duas trocaram de lugar com as novas.
TERMOS_GOOGLE = [
    ("analista de dados remoto", "Brazil"),
    ("engenheiro de dados remoto", "Brazil"),
    ("analista de BI remoto", "Brazil"),
    ("analista de CRM remoto", "Brazil"),
    ("analista de dados", "Caxias do Sul, State of Rio Grande do Sul, Brazil"),
    ("analista de BI", "Caxias do Sul, State of Rio Grande do Sul, Brazil"),
    ("analista hibrido", "Porto Alegre, State of Rio Grande do Sul, Brazil"),
    ("assistente administrativo", "Caxias do Sul, State of Rio Grande do Sul, Brazil"),
]

# Turnos de coleta, em hora de Brasilia (UTC-3, sem horario de verao). O GitHub dispara
# o workflow de hora em hora; cada disparo roda a coleta se a do turno atual ainda nao
# rodou, e o stand-by se ja rodou. Disparo que o GitHub atrasa ou descarta e coberto
# pelo seguinte. Nao passar de 3 turnos: a Adzuna gratuita tem limite mensal.
HORARIOS_CICLO = [7, 12, 18]
FUSO_BRASILIA = -3

DIAS_MAX_ANUNCIO = 10   # descarta anuncio mais velho que isso
# Piso de remuneracao mensal, CLT ou PJ. So corta salario DECLARADO pela vaga: a
# estimativa da Adzuna (salary_is_predicted) nao conta. A IA aplica o mesmo piso
# ao que estiver escrito na descricao.
PISO_SALARIAL = 3000   # era 4000 ate 23/dez/2026
EXIGIR_DATA = True      # sem data de publicacao, descarta: quase sempre e anuncio antigo


# ---------------------------------------------------------------- triagem por IA
USAR_IA = True                     # liga a segunda triagem por LLM
MODELO_IA = "gemini-flash-latest"    # apelido do Flash atual: nao quebra quando o Google aposenta versao
MODELO_IA_RESERVA = "gemini-flash-lite-latest"  # usado se o principal estiver sobrecarregado
# Se a IA nao responder, a vaga vai para o stand-by (tabela standby do banco) em vez
# de ir so pela regra: sem isso, uma queda do Gemini manda de uma vez tudo o que a IA
# teria cortado. O stand-by e tentado de novo a cada hora (python main.py --standby).
ADIAR_SE_IA_FALHAR = True
STANDBY_POR_RODADA = 60              # vagas do stand-by avaliadas por tentativa
STANDBY_DIAS_MAX = 3                 # sem avaliacao nesse prazo, vai para o Telegram olhar na mao
STANDBY_LOTE = 20                    # lote menor que o normal: prompt curto falha menos
# Repescagem: vaga cujo titulo nao bate com nenhum cargo, mas que passou em todos os
# bloqueios rigidos (senioridade, local, data, afirmativa, area), vai para a IA ler a
# descricao. Pega titulo vago que esconde o trabalho dele. Teto por ciclo para nao
# sobrecarregar a cota; o excedente fica para o ciclo seguinte.
REPESCAGEM = True
# Busca ampla: a repescagem deixa de exigir sinal de dados no anuncio. Todo titulo que
# passa nos bloqueios rigidos e no local vai para a IA, que julga pelos requisitos.
BUSCA_AMPLA = True
MAX_REPESCAGEM = 150                 # acima disso, a repescagem vai para o stand-by
DESCRICAO_IA = 6000                  # caracteres da descricao por vaga (era 1200: a modalidade
                                     # costuma estar no fim do anuncio e ficava de fora)
MAX_VAGAS_IA = 15                    # vagas por chamada: lote grande com descricao longa
                                     # faz o modelo ler por cima
