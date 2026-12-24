"""Cada caso aqui documenta uma decisao de filtro, nao um cenario hipotetico."""
from datetime import datetime, timedelta, timezone

import pytest

import filtro
from vaga import Vaga


def v(titulo, local="Remoto", empresa="Empresa", descricao="", dias=1):
    return Vaga(
        titulo=titulo, empresa=empresa, local=local, link=f"http://x/{titulo}",
        fonte="teste", descricao=descricao,
        publicada_em=datetime.now(timezone.utc) - timedelta(days=dias),
    )


# --------------------------------------------------- nivel 1: cargo forte
@pytest.mark.parametrize("titulo", [
    "Analista de Dados Junior",
    "Pessoa Engenheira de Dados Junior",
    "Analista de BI",
    "Marketing Operations Analyst",
    "Revenue Operations",
    "Data Engineer",
])
def test_cargo_forte_aprova_sozinho(titulo):
    vaga = v(titulo)
    assert filtro.avaliar(vaga)
    assert vaga.nivel_confianca == "alta"


# --------------------------------------------------- nivel 2: ambiguo + qualificador
def test_ambiguo_sem_qualificador_reprova():
    assert not filtro.avaliar(v("Business Analyst"))


def test_ambiguo_com_qualificador_aprova():
    vaga = v("Business Analyst de Dados")
    assert filtro.avaliar(vaga)
    assert vaga.nivel_confianca == "media"


def test_analista_puro_reprova():
    assert not filtro.avaliar(v("Analista Junior"))


# --------------------------------------------------- nivel 3: ferramenta + cargo
def test_ferramenta_sozinha_reprova():
    assert not filtro.avaliar(v("Power BI"))


def test_ferramenta_com_cargo_aprova():
    vaga = v("Desenvolvedor Python")
    assert filtro.avaliar(vaga)
    assert vaga.nivel_confianca == "media"


# --------------------------------------------------- bloqueios
@pytest.mark.parametrize("titulo", [
    "Analista de Dados Senior",
    "Coordenador de Dados",
    "Head of Data",
    "Tech Lead de Dados",
])
def test_senioridade_acima_do_alvo_bloqueia(titulo):
    assert not filtro.avaliar(v(titulo))


def test_anuncio_velho_bloqueia():
    assert not filtro.avaliar(v("Analista de Dados", dias=60))


def test_ruido_de_board_bloqueia():
    assert not filtro.avaliar(v("Vendedor de Dados Cadastrais"))


# --------------------------------------------------- localizacao
def test_local_fora_do_alvo_reprova():
    assert not filtro.avaliar(v("Analista de Dados", local="Sao Paulo, SP"))


def test_cidade_alvo_aprova():
    assert filtro.avaliar(v("Analista de Dados", local="Caxias do Sul, RS"))


def test_remoto_aprova():
    assert filtro.avaliar(v("Analista de Dados", local="100% remoto"))


# --------------------------------------------------- score
def test_junior_remoto_pontua_mais_que_sem_nivel_presencial():
    jr = v("Analista de Dados Junior", local="Remoto")
    outro = v("Analista de Dados", local="Caxias do Sul, RS")
    filtro.avaliar(jr)
    filtro.avaliar(outro)
    assert jr.score > outro.score


def test_pleno_nao_pontua_mais():
    """Pleno deixou de ser alvo: Junior/Pleno pontua como junior, nao como pleno."""
    import config
    assert "pleno" not in config.PESOS


def test_ferramentas_no_texto_somam_ate_tres():
    # cargo de confianca media, longe do teto, para medir so o efeito das ferramentas
    sem = v("Business Analyst de Dados")
    com = v("Business Analyst de Dados", descricao="SQL, Python, Airflow, dbt, Looker")
    filtro.avaliar(sem)
    filtro.avaliar(com)
    assert com.score - sem.score == 3


def test_score_nunca_passa_de_dez():
    vaga = v("Analista de Dados Junior", local="Remoto",
             descricao="SQL Python Airflow dbt Looker Databricks")
    filtro.avaliar(vaga)
    assert vaga.score <= 10


# --------------------------------------------------- identidade e dedup
def test_mesma_vaga_em_fontes_diferentes_tem_mesmo_id_de_conteudo():
    a = Vaga("Analista de Dados", "ACME", "Remoto", "http://a/1", "adzuna")
    b = Vaga("analista de dados", "acme", "Remoto", "http://b/2", "remotive")
    assert a.id_conteudo == b.id_conteudo
    assert a.id != b.id


def test_query_string_nao_cria_vaga_nova():
    a = Vaga("X", "ACME", "Remoto", "http://a/1", "adzuna")
    b = Vaga("X", "ACME", "Remoto", "http://a/1?utm_source=linkedin", "adzuna")
    assert a.id == b.id


# --------------------------------------------------- dedup dentro do ciclo
def test_dedup_no_mesmo_ciclo(tmp_path, monkeypatch):
    """Mesma vaga em duas fontes, antes de qualquer gravacao, conta uma vez."""
    import db as _db
    import main as _main
    import fontes as _fontes

    monkeypatch.setattr(_db, "CAMINHO", tmp_path / "t.db")
    # sem rede: o .env local tem credenciais reais de Telegram e Gemini
    monkeypatch.setattr(_main.notificador, "vaga_urgente", lambda vaga: True)
    monkeypatch.setattr(_main.notificador, "alerta", lambda texto: True)
    monkeypatch.setattr(_main.triagem, "triar", lambda vagas: (vagas, [], []))
    monkeypatch.setattr("time.sleep", lambda s: None)
    import auditoria as _auditoria
    monkeypatch.setattr(_auditoria, "PASTA", tmp_path / "saida")

    agora = datetime.now(timezone.utc)

    def falsa():
        return [
            Vaga("Analista de Dados Junior", "ACME", "Remoto", "http://a/1", "f1",
                 publicada_em=agora),
            Vaga("analista de dados junior", "acme", "Remoto", "http://b/9", "f2",
                 publicada_em=agora),
        ]

    monkeypatch.setattr(_main, "TODAS", {"falsa": falsa})
    con = _db.conectar()
    r = _main.rodar_ciclo(con)
    con.close()
    assert r["aprovadas"] == 2
    assert r["novas"] == 1


# --------------------------------------------------- regiao em fonte internacional
def test_restrito_a_outro_pais_reprova():
    assert not filtro.avaliar(v("Data Analyst", local="USA Only"))
    assert not filtro.avaliar(v("Data Engineer", local="Europe Only"))


def test_worldwide_aprova():
    assert filtro.avaliar(v("Data Analyst", local="Worldwide"))


def test_brasil_em_fonte_internacional_aprova():
    assert filtro.avaliar(v("Data Engineer", local="Brazil"))


def test_latam_aprova():
    assert filtro.avaliar(v("Data Analyst", local="LATAM"))


# --------------------------------------------------- bloqueio por palavra inteira
def test_head_nao_casa_dentro_de_outra_palavra():
    """'head' bloqueia 'Head of Data', nao pode bloquear 'Headless CMS'."""
    assert filtro.avaliar(v("Analista de Dados Headless CMS"))
    assert not filtro.avaliar(v("Head of Data"))


def test_sr_isolado_bloqueia_mas_nao_dentro_de_palavra():
    assert not filtro.avaliar(v("Analista de Dados Sr"))
    assert filtro.avaliar(v("Analista de Dados Srisk"))


# --------------------------------------------------- remoto declarado so na descricao
def test_remoto_na_descricao_aprova_mesmo_com_cidade_no_local():
    vaga = v("Analista de Dados", local="Sao Paulo, SP",
             descricao="Vaga 100% remota, atuacao em home office")
    assert filtro.avaliar(vaga)


def test_cidade_sem_mencao_a_remoto_continua_reprovando():
    vaga = v("Analista de Dados", local="Sao Paulo, SP",
             descricao="Atuacao presencial no escritorio da Faria Lima")
    assert not filtro.avaliar(vaga)


# --------------------------------------------------- senioridade no corpo do anuncio
def test_senioridade_na_descricao_bloqueia():
    assert not filtro.avaliar(v("Analista de Dados", descricao="Vaga senior, time de dados"))
    assert not filtro.avaliar(v("Analista de Dados", descricao="Experiencia minima de 5 anos"))


def test_mencao_a_gerente_na_descricao_nao_bloqueia():
    """Reportar a um gerente nao torna a vaga senior."""
    assert filtro.avaliar(v("Analista de Dados", descricao="Reporta ao gerente de BI"))


# --------------------------------------------------- remoto exige expressao forte
def test_palavra_remoto_solta_na_descricao_nao_aprova():
    vaga = v("Analista de Dados", local="Curitiba, PR",
             descricao="O time remoto de outra area nao se aplica aqui")
    assert not filtro.avaliar(vaga)


def test_expressao_forte_de_remoto_aprova():
    vaga = v("Analista de Dados", local="Curitiba, PR", descricao="Vaga 100% remoto")
    assert filtro.avaliar(vaga)


def test_presencial_explicito_vence_mencao_a_remoto():
    vaga = v("Analista de Dados", local="Curitiba, PR",
             descricao="Trabalho remoto durante treinamento, depois presencial no escritorio")
    assert not filtro.avaliar(vaga)


# --------------------------------------------------- sem data
def test_sem_data_de_publicacao_bloqueia():
    vaga = Vaga("Analista de Dados", "X", "Remoto", "http://x/1", "t")
    assert not filtro.avaliar(vaga)
    assert "sem data" in vaga.motivo


# --------------------------------------------------- hibrido fora da regiao
def test_hibrido_em_outra_cidade_reprova():
    assert not filtro.avaliar(v("Analista de Dados - Hibrido", local="Sao Paulo, SP"))
    assert not filtro.avaliar(v("Analista de Dados", local="Hibrido - Sao Paulo"))


def test_hibrido_na_regiao_aprova():
    assert filtro.avaliar(v("Analista de Dados - Hibrido", local="Caxias do Sul, RS"))


# --------------------------------------------------- regiao: so Caxias e vizinhas
def test_hibrido_em_porto_alegre_aprova():
    """Desde 23/dez/2026, hibrido em Porto Alegre serve (presencial nao)."""
    assert filtro.avaliar(v("Analista de Dados Hibrido", local="Porto Alegre, RS"))
    # formato do campo de local da Gupy
    assert filtro.avaliar(v("Analista de Dados",
                            local="Porto Alegre, Rio Grande do Sul (hybrid)"))


def test_presencial_em_porto_alegre_reprova():
    assert not filtro.avaliar(v("Analista de Dados", local="Porto Alegre, RS - Presencial"))


def test_porto_alegre_sem_modalidade_fica_pendente_para_a_ia():
    assert filtro.avaliar(v("Analista de Dados", local="Porto Alegre, RS"))


def test_rs_fora_da_regiao_reprova():
    """Estar no RS nao basta: Novo Hamburgo e Sao Leopoldo tambem sairam."""
    assert not filtro.avaliar(v("Analista de Dados", local="Novo Hamburgo, RS"))
    assert not filtro.avaliar(v("Analista de Dados", local="Sao Leopoldo, Rio Grande do Sul"))


@pytest.mark.parametrize("local", [
    "Caxias do Sul, RS", "Farroupilha, RS", "Bento Goncalves, RS",
    "Flores da Cunha, RS", "Sao Marcos, RS", "Garibaldi, RS",
])
def test_qualquer_modalidade_na_regiao_aprova(local):
    assert filtro.avaliar(v("Analista de Dados", local=f"{local} (on-site)"))
    assert filtro.avaliar(v("Analista de Dados Hibrido", local=local))


def test_remoto_em_qualquer_lugar_do_brasil_aprova():
    assert filtro.avaliar(v("Analista de Dados, 100% remoto", local="Sao Paulo, SP"))


def test_hibrido_no_local_vence_home_office_na_descricao():
    """'Auxilio home office' na descricao nao torna remota uma vaga hibrida."""
    vaga = v("Analista de Dados", local="Sao Paulo, Sao Paulo (hybrid)",
             descricao="Beneficios: auxilio home office, VR")
    assert not filtro.avaliar(vaga)


def test_hibrido_na_descricao_vence_remoto_na_descricao():
    vaga = v("Analista de Dados", local="Curitiba, PR",
             descricao="Trabalho remoto 3x por semana, modelo hibrido")
    assert not filtro.avaliar(vaga)


# --------------------------------------------------- pleno
# Desde nov/2026 pleno em dados passa pela regra: quem decide e a IA, pela
# experiencia que a vaga exige.
@pytest.mark.parametrize("titulo", [
    "Digital Analytics Pleno",
    "Analista de Dados Pl",
    "Data Analyst Mid-level",
    "Data Analyst Mid Level",
    "Analista de Dados Plena",
    "Analista de Dados II",
    "Mid Data Engineer",
])
def test_pleno_em_dados_passa_para_a_ia(titulo):
    vaga = v(titulo)
    assert filtro.avaliar(vaga), vaga.motivo
    assert vaga.trilha == "dados"


def test_pleno_pontua_menos_que_junior():
    jr, pl = v("Analista de Dados Junior"), v("Analista de Dados Pleno")
    assert filtro.avaliar(jr) and filtro.avaliar(pl)
    assert jr.score > pl.score


@pytest.mark.parametrize("titulo", [
    "Analista de Dados Junior/Pleno",
    "Analista de Dados Jr/Pl",
    "Analista de Dados Pleno ou Junior",
    "Analista de Dados Jr. / Pleno",
])
def test_pleno_junto_com_junior_passa(titulo):
    assert filtro.avaliar(v(titulo))


@pytest.mark.parametrize("titulo", [
    "Analista de Dados Especialista",
    "Data Analyst Specialist",
])
def test_especialista_em_dados_bloqueia(titulo):
    """Na trilha Jr > Pl > Sr > Especialista, especialista fica acima de senior."""
    vaga = v(titulo)
    assert not filtro.avaliar(vaga)
    assert "senioridade" in vaga.motivo


# --------------------------------------------------- senioridade por trilha
@pytest.mark.parametrize("titulo", [
    "Engenheiro de Dados Pleno",
    "Analista de BI Pl",
    "Analista de Dados e CRM Pleno",
    "Business Analyst de Dados Pleno",
])
def test_trilha_dados_aceita_pleno(titulo):
    assert filtro.avaliar(v(titulo))


@pytest.mark.parametrize("titulo", [
    "Engenheiro de Dados Senior",
    "Analista de BI III",
    "Data Engineer Lead",
])
def test_trilha_dados_segue_barrando_senior(titulo):
    assert not filtro.avaliar(v(titulo))


@pytest.mark.parametrize("titulo", [
    "Analista de CRM Pleno",
    "Marketing Operations Pleno",
    "Revenue Operations Analyst Mid-level",
    "Analista de Integracao de Sistemas Pl",
    "Especialista em CRM",
])
def test_trilha_operacoes_aceita_pleno(titulo):
    vaga = v(titulo)
    assert filtro.avaliar(vaga)
    assert vaga.trilha == "operacoes"


@pytest.mark.parametrize("titulo", [
    "Marketing Operations Senior",
    "Analista de CRM Sr",
    "Coordenador de Revenue Operations",
])
def test_trilha_operacoes_descarta_senior(titulo):
    assert not filtro.avaliar(v(titulo))


def test_junior_prevalece_nas_duas_trilhas():
    dados = v("Analista de Dados Junior/Pleno")
    ops = v("Analista de CRM Jr/Pl")
    assert filtro.avaliar(dados) and dados.trilha == "dados"
    assert filtro.avaliar(ops) and ops.trilha == "operacoes"


# --------------------------------------------------- machine learning fora do escopo
@pytest.mark.parametrize("titulo", [
    "Cientista de Dados Junior",
    "Data Scientist Jr",
    "Machine Learning Engineer",
    "ML Engineer Junior",
    "Engenheiro de Machine Learning",
    "Analista de Dados - Visao Computacional",
    "MLOps Engineer",
])
def test_cargo_de_ml_no_titulo_bloqueia(titulo):
    assert not filtro.avaliar(v(titulo))


def test_ml_na_descricao_de_analista_nao_bloqueia():
    """O corte e por cargo no titulo, nao por tema no corpo."""
    vaga = v("Analista de Dados Junior",
             descricao="Conhecimento em machine learning e diferencial. Deep learning e um plus.")
    assert filtro.avaliar(vaga)


def test_pl_sql_nao_e_pleno():
    assert filtro.avaliar(v("Analista de Dados PL/SQL"))


# --------------------------------------------------- vaga afirmativa exclusiva
@pytest.mark.parametrize("titulo,descricao", [
    ("Analista de Dados - Vaga exclusiva para pessoas negras", ""),
    ("Analista de Dados - Vaga afirmativa para Mulheres", ""),
    ("Analista de Dados - Exclusiva para PcD", ""),
    ("Analista de Dados - Vaga Exclusiva PcD", ""),
    ("Analista de Dados", "Esta vaga e somente para pessoas com deficiencia."),
    ("Analista de Dados", "Requisitos: exclusivo para pessoas com deficiencia e reabilitados INSS"),
    ("Analista de Dados", "Oportunidade destinada exclusivamente a pessoas trans e travestis"),
    ("Analista de Dados", "Vaga restrita a profissionais 50+"),
])
def test_afirmativa_exclusiva_bloqueia(titulo, descricao):
    vaga = v(titulo, descricao=descricao)
    assert not filtro.avaliar(vaga)
    assert "afirmativa" in vaga.motivo


@pytest.mark.parametrize("descricao", [
    "Vaga tambem aberta para PcD",
    "Esta vaga e elegivel para PcD",
    "Incentivamos candidaturas de pessoas negras",
    "Nossa empresa valoriza a diversidade",
    # texto padrao que aparece em muitos anuncios da Gupy
    "Todas as nossas vagas sao exclusivas ou nao para pessoas com deficiencia",
    # beneficio, nao restricao da vaga
    "Auxilio: exclusivos para colaboradores PcDs e reabilitados do INSS",
    "Subsidio apenas para aparelhos relacionados a deficiencia",
    "Afirmativa: para fomentar a diversidade, incentivamos a candidatura de mulheres",
    "Esta vaga nao e exclusiva para PcD",
    # preferencia nao e exclusividade: a vaga segue aberta a todos
    "Preferencialmente para pessoas negras ou pardas",
])
def test_mencao_a_grupo_sem_exclusividade_passa(descricao):
    assert filtro.avaliar(v("Analista de Dados", descricao=descricao))


# --------------------------------------------------- cargo por palavra-chave
@pytest.mark.parametrize("titulo,trilha", [
    # sem o "de", fora de ordem, com palavra no meio
    ("Analista CRM Jr", "operacoes"),
    ("Analista Marketing CRM Pl", "operacoes"),
    ("Analista de Marketing Pleno - CRM", "operacoes"),
    ("Sales / Revenue / CS Operations Expert", "operacoes"),
    # "(a)" nao quebra o cargo, "*" pega genero e variacao
    ("Engenheiro(a) de Dados", "dados"),
    ("Engenheira de Dados Jr", "dados"),
    ("Analista de Engenharia de Dados", "dados"),
    ("Engenharia de Dados (Databricks)", "dados"),
    ("Data & Analytics Analyst", "dados"),
])
def test_cargo_casa_por_palavra_chave(titulo, trilha):
    vaga = v(titulo)
    assert filtro.avaliar(vaga), vaga.motivo
    assert vaga.nivel_confianca == "alta"
    assert vaga.trilha == trilha


@pytest.mark.parametrize("titulo", [
    "Analista de Mobilidade",          # "bi" dentro de "mobilidade"
    "Analista Bilingue",
    "Consultor ABAP / Datasphere",     # "data" dentro de "datasphere"
    "Analista de ContentOps - UX Writer",
    "Analista DevOps",
])
def test_palavra_chave_nao_casa_dentro_de_outra_palavra(titulo):
    assert not filtro.avaliar(v(titulo))


def test_frase_entre_aspas_exige_ordem():
    """'"analytics engineer"' e frase exata: palavras soltas no titulo nao bastam."""
    assert not filtro.avaliar(v("Software Engineer (Lake Analytics Platform)"))
    assert filtro.avaliar(v("Analytics Engineer Jr"))


def test_cargo_mais_especifico_decide_a_trilha():
    """{analista, web, analytics} em operacoes vence {analista, analytics} em dados."""
    vaga = v("Analista de Web Analytics Pleno")
    assert filtro.avaliar(vaga)
    assert vaga.trilha == "operacoes"


def test_hibrida_no_feminino_tambem_e_hibrido():
    vaga = v("Engenheiro de Dados - hibrida em Joinville", local="Joinville, SC",
             descricao="Trabalho remoto parcial")
    assert not filtro.avaliar(vaga)


# --------------------------------------------------- registro do ciclo
def test_toda_vaga_coletada_aparece_uma_vez_no_registro(tmp_path, monkeypatch):
    """Nada some sem explicacao: cada vaga coletada tem uma etapa e um motivo."""
    import csv
    import auditoria
    import db as _db
    import main as _main

    monkeypatch.setattr(_db, "CAMINHO", tmp_path / "t.db")
    monkeypatch.setattr(auditoria, "PASTA", tmp_path / "saida")
    monkeypatch.setattr(_main.notificador, "vaga_urgente", lambda vaga: True)
    monkeypatch.setattr(_main.notificador, "alerta", lambda texto: True)
    monkeypatch.setattr("time.sleep", lambda s: None)

    def triar_falso(vagas):
        for x in vagas:
            if "Engenheiro" in x.titulo:
                x.motivo = "IA: exige AWS"
        return ([x for x in vagas if "Engenheiro" not in x.titulo],
                [x for x in vagas if "Engenheiro" in x.titulo], [])
    monkeypatch.setattr(_main.triagem, "triar", triar_falso)

    agora = datetime.now(timezone.utc)
    def falsa():
        return [
            Vaga("Analista de Dados Junior", "A", "Remoto", "http://a/1", "f", publicada_em=agora),
            Vaga("analista de dados junior", "a", "Remoto", "http://b/1", "f", publicada_em=agora),
            Vaga("Engenheiro de Dados", "B", "Remoto", "http://a/2", "f", publicada_em=agora),
            Vaga("Soldador", "C", "Remoto", "http://a/3", "f", publicada_em=agora),
        ]
    monkeypatch.setattr(_main, "TODAS", {"falsa": falsa})

    con = _db.conectar()
    _main.rodar_ciclo(con)
    con.close()

    with open(tmp_path / "saida" / "vagas-do-ciclo.csv", encoding="utf-8-sig") as arq:
        linhas = list(csv.DictReader(arq, delimiter=";"))
    etapas = sorted(l["etapa"] for l in linhas)
    assert etapas == sorted([auditoria.ENVIADA_NA_HORA, auditoria.REPETIDA,
                             auditoria.CORTADA_IA, auditoria.DESCARTADA_REGRA])
    cortada = next(l for l in linhas if l["etapa"] == auditoria.CORTADA_IA)
    assert cortada["motivo"] == "IA: exige AWS"


# --------------------------------------------------- IA: cortada nao volta, falha adia
def _ciclo_com_ia(tmp_path, monkeypatch, triar, vagas, adiar=True):
    import auditoria
    import db as _db
    import main as _main

    monkeypatch.setattr(_db, "CAMINHO", tmp_path / "t.db")
    monkeypatch.setattr(auditoria, "PASTA", tmp_path / "saida")
    enviadas, alertas = [], []
    monkeypatch.setattr(_main.notificador, "vaga_urgente", lambda v: enviadas.append(v) or True)
    monkeypatch.setattr(_main.notificador, "alerta", lambda t: alertas.append(t) or True)
    monkeypatch.setattr(_main.triagem, "triar", triar)
    monkeypatch.setattr(_main.config, "ADIAR_SE_IA_FALHAR", adiar)
    monkeypatch.setattr("time.sleep", lambda s: None)
    monkeypatch.setattr(_main, "TODAS", {"falsa": lambda: [Vaga(*a, publicada_em=datetime.now(timezone.utc)) for a in vagas]})
    con = _db.conectar()
    _main.rodar_ciclo(con)
    gravadas = {r["titulo"]: r["notificada"] for r in con.execute("SELECT titulo, notificada FROM vagas")}
    con.close()
    return gravadas, enviadas, alertas


def test_vaga_cortada_pela_ia_nao_volta_no_ciclo_seguinte(tmp_path, monkeypatch):
    """Foi o bug de 2026-09-28: a cortada nao era gravada e voltava quando a IA caia."""
    vagas = [("Engenheiro de Dados", "Banco", "Remoto", "http://a/1", "f")]
    cortar = lambda vs: ([], vs, [])
    gravadas, _, _ = _ciclo_com_ia(tmp_path, monkeypatch, cortar, vagas)
    assert gravadas == {"Engenheiro de Dados": -1}

    # segundo ciclo com a IA fora do ar: a vaga ja e conhecida e nao e enviada
    falhar = lambda vs, lote=None: ([], [], vs)
    _, enviadas, _ = _ciclo_com_ia(tmp_path, monkeypatch, falhar, vagas)
    assert enviadas == []


def _standby(tmp_path):
    import db as _db
    con = _db.conectar()
    ids = [r["id"] for r in con.execute("SELECT id FROM standby")]
    tentativas = [r["tentativas"] for r in con.execute("SELECT tentativas FROM standby")]
    con.close()
    return ids, tentativas


def test_ia_fora_do_ar_manda_para_standby(tmp_path, monkeypatch):
    """Nem enviada, nem descartada: fica guardada para nova tentativa."""
    vagas = [("Analista de Dados Junior", "A", "Remoto", "http://a/1", "f")]
    falhar = lambda vs, lote=None: ([], [], vs)
    gravadas, enviadas, _ = _ciclo_com_ia(tmp_path, monkeypatch, falhar, vagas)
    assert enviadas == []
    assert gravadas == {}
    assert len(_standby(tmp_path)[0]) == 1


def test_vaga_em_standby_nao_entra_de_novo_no_ciclo_seguinte(tmp_path, monkeypatch):
    vagas = [("Analista de Dados Junior", "A", "Remoto", "http://a/1", "f")]
    falhar = lambda vs, lote=None: ([], [], vs)
    _ciclo_com_ia(tmp_path, monkeypatch, falhar, vagas)
    vistas = []
    registrar = lambda vs, lote=None: (vistas.extend(vs), (vs, [], []))[1]
    _ciclo_com_ia(tmp_path, monkeypatch, registrar, vagas)
    assert vistas == []                  # ja estava no stand-by: o ciclo nao repete
    assert len(_standby(tmp_path)[0]) == 1


def test_standby_aprovado_pela_ia_e_enviado_e_sai_da_fila(tmp_path, monkeypatch):
    import db as _db
    import main as _main
    vagas = [("Analista de Dados Junior", "A", "Remoto", "http://a/1", "f")]
    falhar = lambda vs, lote=None: ([], [], vs)
    _, _, _ = _ciclo_com_ia(tmp_path, monkeypatch, falhar, vagas)

    def aprovar(vs, lote=None):
        for x in vs:
            x.score = 9
        return vs, [], []
    enviadas = []
    monkeypatch.setattr(_main.triagem, "triar", aprovar)
    monkeypatch.setattr(_main.notificador, "vaga_urgente", lambda v: enviadas.append(v) or True)
    con = _db.conectar()
    r = _main.processar_standby(con)
    con.close()
    assert r["aprovadas"] == 1 and r["restantes"] == 0
    assert [v.titulo for v in enviadas] == ["Analista de Dados Junior"]


def test_standby_com_ia_ainda_fora_continua_esperando(tmp_path, monkeypatch):
    import db as _db
    import main as _main
    vagas = [("Analista de Dados Junior", "A", "Remoto", "http://a/1", "f")]
    falhar = lambda vs, lote=None: ([], [], vs)
    _ciclo_com_ia(tmp_path, monkeypatch, falhar, vagas)
    con = _db.conectar()
    _main.processar_standby(con)
    _main.processar_standby(con)
    con.close()
    ids, tentativas = _standby(tmp_path)
    assert len(ids) == 1 and tentativas == [2]


def test_standby_ha_mais_de_tres_dias_sai_da_fila_e_avisa(tmp_path, monkeypatch):
    """Anuncio recente, mas a IA nao conseguiu avaliar em 3 dias: vai para o usuario."""
    import db as _db
    import main as _main
    from vaga import Vaga
    monkeypatch.setattr(_db, "CAMINHO", tmp_path / "t.db")
    monkeypatch.setattr(_main.triagem, "triar", lambda vs, lote=None: ([], [], vs))
    alertas = []
    monkeypatch.setattr(_main.notificador, "alerta", lambda t: alertas.append(t) or True)
    con = _db.conectar()
    vaga = Vaga("Analista de Dados", "A", "Remoto", "http://a/8", "f",
                publicada_em=datetime.now(timezone.utc) - timedelta(days=1))
    _db.standby_guardar(con, vaga)
    quatro_dias = (datetime.now(timezone.utc) - timedelta(days=4)).isoformat()
    con.execute("UPDATE standby SET entrou_em = ?", (quatro_dias,))
    r = _main.processar_standby(con)
    con.close()
    assert r["expiradas"] == 1 and r["restantes"] == 0
    assert "http://a/8" in alertas[0] and "3 dias" in alertas[0]


def test_standby_recente_continua_esperando(tmp_path, monkeypatch):
    import db as _db
    import main as _main
    from vaga import Vaga
    monkeypatch.setattr(_db, "CAMINHO", tmp_path / "t.db")
    monkeypatch.setattr(_main.triagem, "triar", lambda vs, lote=None: ([], [], vs))
    monkeypatch.setattr(_main.notificador, "alerta", lambda t: True)
    con = _db.conectar()
    _db.standby_guardar(con, Vaga("Analista de Dados", "A", "Remoto", "http://a/7", "f",
                                  publicada_em=datetime.now(timezone.utc)))
    r = _main.processar_standby(con)
    con.close()
    assert r["expiradas"] == 0 and r["restantes"] == 1


# --------------------------------------------------- turnos de coleta
def _utc(texto):
    return datetime.fromisoformat(texto).replace(tzinfo=timezone.utc)


@pytest.mark.parametrize("agora,inicio", [
    ("2026-09-29T10:17", "2026-09-29T10:00"),   # 07h17 BRT: turno das 07h
    ("2026-09-29T14:59", "2026-09-29T10:00"),   # 11h59 BRT: ainda o das 07h
    ("2026-09-29T15:17", "2026-09-29T15:00"),   # 12h17 BRT: turno das 12h
    ("2026-09-29T23:17", "2026-09-29T21:00"),   # 20h17 BRT: turno das 18h
    ("2026-09-29T08:17", "2026-09-28T21:00"),   # 05h17 BRT: madrugada, turno das 18h de ontem
])
def test_inicio_do_turno(agora, inicio):
    import main as _main
    assert _main.inicio_do_turno(_utc(agora)) == _utc(inicio)


def test_disparo_descartado_pelo_github_e_coberto_pelo_seguinte(tmp_path, monkeypatch):
    """Caso de 2026-09-29: o disparo das 07h nao veio; o das 07h48 tem de rodar a coleta."""
    import db as _db
    import main as _main
    monkeypatch.setattr(_db, "CAMINHO", tmp_path / "t.db")
    con = _db.conectar()
    con.execute("INSERT INTO ciclos (rodado_em, fonte) VALUES (?, 'gupy')",
                ("2026-09-29T03:49:00+00:00",))       # ultima coleta: 00h49 BRT
    assert _main.ciclo_pendente(con, _utc("2026-09-29T10:48"))
    con.execute("INSERT INTO ciclos (rodado_em, fonte) VALUES (?, 'gupy')",
                ("2026-09-29T10:48:30+00:00",))       # coleta do turno feita
    assert not _main.ciclo_pendente(con, _utc("2026-09-29T11:17"))
    assert _main.ciclo_pendente(con, _utc("2026-09-29T15:17"))   # turno das 12h
    con.close()


def test_standby_expirado_sai_da_fila_e_avisa(tmp_path, monkeypatch):
    import db as _db
    import main as _main
    from vaga import Vaga
    monkeypatch.setattr(_db, "CAMINHO", tmp_path / "t.db")
    alertas = []
    monkeypatch.setattr(_main.notificador, "alerta", lambda t: alertas.append(t) or True)
    con = _db.conectar()
    velha = Vaga("Analista de Dados", "A", "Remoto", "http://a/9", "f",
                 publicada_em=datetime.now(timezone.utc) - timedelta(days=30))
    _db.standby_guardar(con, velha)
    r = _main.processar_standby(con)
    con.close()
    assert r["expiradas"] == 1 and r["restantes"] == 0
    assert "http://a/9" in alertas[0]


# --------------------------------------------------- grupo no titulo
@pytest.mark.parametrize("titulo", [
    "Analista CRM JR - PcD",
    "Analista de Dados I - PcD",
    "Analista de Dados (PCD)",
    "Analista de BI | Vaga Afirmativa",
    "Analista de Dados Jr - Pessoas com Deficiencia",
])
def test_grupo_no_titulo_indica_vaga_exclusiva(titulo):
    vaga = v(titulo)
    assert not filtro.avaliar(vaga)
    assert "afirmativa" in vaga.motivo


@pytest.mark.parametrize("titulo", [
    "Analista de Dados Jr (vaga tambem para PcD)",
    "Analista de Dados - aberta a PcD",
])
def test_grupo_no_titulo_com_ressalva_passa(titulo):
    assert filtro.avaliar(v(titulo))


# --------------------------------------------------- senioridade que escapava
@pytest.mark.parametrize("titulo", [
    "Data Analytics Lead",
    "Lead Analyst - Process Analytics",
    "Digital Marketing Coordinator",
    "VP of Revenue Operations",
    "Data Architect",
    "Arquiteto de Dados",
    "Analista de Dados III",
])
def test_senioridade_em_ingles_e_nivel_ii_bloqueiam(titulo):
    assert not filtro.avaliar(v(titulo))


# --------------------------------------------------- repescagem pela IA
def test_titulo_vago_sem_bloqueio_vira_repescagem():
    vaga = v("Operacoes de Marketing", local="Remoto",
             descricao="Integracao do CRM e dashboards de funil.")
    assert not filtro.avaliar(vaga)
    assert vaga.repescagem


@pytest.mark.parametrize("titulo,local", [
    ("Operacoes de Marketing Senior", "Remoto"),       # senioridade e rigida
    ("Operacoes de Marketing", "Sao Paulo, SP (hybrid)"),  # local e rigido
    ("Mecanico de Manutencao", "Remoto"),              # oficio e rigido
])
def test_bloqueio_rigido_nao_vai_para_repescagem(titulo, local):
    vaga = v(titulo, local=local)
    assert not filtro.avaliar(vaga)
    assert not vaga.repescagem


def test_repescagem_so_e_enviada_com_aval_da_ia(tmp_path, monkeypatch):
    import main as _main
    monkeypatch.setattr(_main.config, "USAR_IA", True)
    monkeypatch.setattr(_main.config, "REPESCAGEM", True)
    vagas = [("Operacoes de Marketing - Automacao", "A", "Remoto", "http://a/1", "f")]

    vistas = []
    def aprovar(vs):
        vistas.extend(vs)
        for x in vs:
            x.score = 9
        return vs, [], []
    _, enviadas, _ = _ciclo_com_ia(tmp_path, monkeypatch, aprovar, vagas)
    assert [x.titulo for x in vistas] == ["Operacoes de Marketing - Automacao"]
    assert [x.titulo for x in enviadas] == ["Operacoes de Marketing - Automacao"]


def test_repescagem_sem_veredito_nunca_sai_pela_regra(tmp_path, monkeypatch):
    import main as _main
    monkeypatch.setattr(_main.config, "USAR_IA", True)
    monkeypatch.setattr(_main.config, "REPESCAGEM", True)
    vagas = [("Operacoes de Marketing", "A", "Remoto", "http://a/1", "f")]
    falhar = lambda vs: ([], [], vs)
    gravadas, enviadas, _ = _ciclo_com_ia(tmp_path, monkeypatch, falhar, vagas, adiar=False)
    assert enviadas == [] and gravadas == {}


# --------------------------------------------------- BI e porta de entrada (nov/2026)
@pytest.mark.parametrize("titulo", [
    "Desenvolvedor BI", "Desenvolvedora de BI Jr", "BI Developer",
    "Analista de Inteligencia Comercial", "Analista de Inteligencia de Negocios",
    "Analista de MIS", "Analista de Reporting", "Engenheiro de Analytics",
    "Assistente de Dados", "Estagiario de Dados", "Estagio em Dados", "Trainee de Dados",
])
def test_cargos_de_bi_e_entrada_aprovam(titulo):
    vaga = v(titulo)
    assert filtro.avaliar(vaga), vaga.motivo
    assert vaga.nivel_confianca == "alta"


# --------------------------------------------------- piso salarial
def test_salario_declarado_abaixo_do_piso_bloqueia():
    vaga = v("Analista de Dados Junior")
    vaga.salario_max = 2500
    assert not filtro.avaliar(vaga)
    assert "piso" in vaga.motivo


def test_salario_no_piso_ou_sem_salario_passa():
    vaga = v("Analista de Dados Junior")
    vaga.salario_max = 4000
    assert filtro.avaliar(vaga)
    assert filtro.avaliar(v("Analista de Dados Junior"))


# --------------------------------------------------- repescagem so em fonte BR
def test_fonte_gringa_nao_vai_para_repescagem():
    vaga = v("Operacoes de Marketing", local="Remoto")
    vaga.fonte = "remoteok"
    assert not filtro.avaliar(vaga)
    assert not vaga.repescagem


# --------------------------------------------------- nov/2026: descricao manda no local
def test_local_remoto_da_fonte_cai_com_hibrido_na_descricao():
    vaga = v("Analista de Dados", local="São Paulo, SP (LinkedIn marcou remoto, a confirmar)",
             descricao="Sobre a vaga... Modelo de trabalho: híbrido, 3x na semana em Alphaville.")
    assert not filtro.avaliar(vaga)


def test_auxilio_home_office_nao_torna_vaga_remota():
    vaga = v("Analista de Dados", local="São Paulo, SP",
             descricao="Beneficios: VR, plano de saude, auxilio home office.")
    assert not filtro.avaliar(vaga)


def test_encontros_presenciais_nao_derrubam_vaga_remota():
    vaga = v("Analista de Dados", local="São Paulo, SP",
             descricao="Vaga 100% remota, com encontros presenciais a cada trimestre.")
    assert filtro.avaliar(vaga)


def test_busca_ampla_repesca_sem_sinal_de_dados_mas_bloqueia_oficio():
    mecanico = v("Mecanico Automotivo", local="Caxias do Sul, RS",
                 descricao="Manutencao de veiculos e diagnostico de motor.")
    pricing = v("Analista de Pricing", local="Caxias do Sul, RS",
                descricao="Montar dashboards de preco em Power BI e SQL.")
    adm = v("Assistente Administrativo", local="Caxias do Sul, RS",
            descricao="Rotinas de escritorio e atendimento a clientes.")
    assert not filtro.avaliar(mecanico) and not mecanico.repescagem
    assert not filtro.avaliar(pricing) and pricing.repescagem
    assert not filtro.avaliar(adm) and adm.repescagem


# --------------------------------------------------- nov/2026: "a confirmar" nao e remoto
def test_marca_a_confirmar_cai_com_presencial_na_descricao():
    vaga = v("Analista Pleno em Power BI (Ribeirão Preto, SP)",
             local="Qualquer lugar (Google marcou remoto, a confirmar)",
             descricao="Atuacao presencial na unidade de Ribeirao Preto.")
    assert not filtro.avaliar(vaga)


def test_marca_a_confirmar_sem_prova_fica_para_a_ia():
    """Sem hibrido/presencial escrito, segue para a IA, que tem de confirmar remoto."""
    vaga = v("Analista Pleno em Power BI (Ribeirão Preto, SP)",
             local="Qualquer lugar (Google marcou remoto, a confirmar)",
             descricao="Construir dashboards em Power BI para a area comercial.")
    assert filtro.avaliar(vaga)
    from triagem import aplicar_veredito
    assert not aplicar_veredito(vaga, {"vale": True, "area": "bi",
                                       "modalidade": "presencial", "nota": 7})[0]


def test_marca_a_confirmar_sem_descricao_fica_pendente():
    vaga = v("Analista de BI", local="São Paulo, SP (LinkedIn marcou remoto, a confirmar)")
    assert filtro.avaliar(vaga)


@pytest.mark.parametrize("titulo", ["Servente de Limpeza", "Ajudante de Limpeza",
                                    "Operador de Producao"])
def test_limpeza_e_oficio_bloqueados_no_titulo(titulo):
    vaga = v(titulo, local="Caxias do Sul, RS")
    assert not filtro.avaliar(vaga) and not vaga.repescagem


@pytest.mark.parametrize("titulo", [
    "Consultor de Vendas - Caxias do Sul", "Assistente de Vendas",
    "Analista de Pré-Vendas BDR - SMB", "SDR Junior", "Executivo de Contas",
])
def test_vendas_vai_para_a_ia_na_busca_ampla(titulo):
    vaga = v(titulo, local="Caxias do Sul, RS")
    assert not filtro.avaliar(vaga) and vaga.repescagem


@pytest.mark.parametrize("titulo", [
    "Analista de Dados de Vendas", "Analista de BI - Performance Comercial",
])
def test_dados_de_vendas_segue_passando(titulo):
    assert filtro.avaliar(v(titulo, local="Remoto"))


# --------------------------------------------------- nov/2026: stand-by que ninguem tentava
def test_standby_expirado_de_repescagem_sai_calado_e_fica_gravado(tmp_path, monkeypatch):
    import db as _db
    import main as _main
    from vaga import Vaga
    monkeypatch.setattr(_db, "CAMINHO", tmp_path / "t.db")
    monkeypatch.setattr(_main.triagem, "triar", lambda vs, lote=None: ([], [], vs))
    alertas = []
    monkeypatch.setattr(_main.notificador, "alerta", lambda t: alertas.append(t) or True)
    con = _db.conectar()
    vaga = Vaga("Agente Stone - Executivo de Contas", "stone", "Remoto", "http://a/9", "f",
                publicada_em=datetime.now(timezone.utc) - timedelta(days=1), repescagem=True)
    _db.standby_guardar(con, vaga)
    quatro_dias = (datetime.now(timezone.utc) - timedelta(days=4)).isoformat()
    con.execute("UPDATE standby SET entrou_em = ?", (quatro_dias,))
    r = _main.processar_standby(con)
    gravada = con.execute("SELECT notificada FROM vagas WHERE link = 'http://a/9'").fetchone()
    con.close()
    assert r["expiradas"] == 1 and alertas == []
    assert gravada is not None and gravada["notificada"] == _db.CORTADA_IA


def test_job_board_nao_vai_para_repescagem():
    vaga = v("Analista de Operacoes", local="Remoto", descricao="Indicadores, dados e CRM.")
    vaga.fonte = "greenhouse:stone"
    assert not filtro.avaliar(vaga) and not vaga.repescagem


def test_coleta_tenta_o_standby_no_fim(tmp_path, monkeypatch):
    import db as _db
    import main as _main
    monkeypatch.setattr(_db, "CAMINHO", tmp_path / "t.db")
    chamadas = []
    monkeypatch.setattr(_main, "ciclo_pendente", lambda con: True)
    monkeypatch.setattr(_main, "lembrar_perfil", lambda: False)
    monkeypatch.setattr(_main, "rodar_ciclo", lambda con: {"coletadas": 0, "aprovadas": 0,
                                                            "novas": 0, "urgentes": 0})
    monkeypatch.setattr(_main, "enviar_resumo", lambda con: None)
    monkeypatch.setattr(_main.db, "standby_total", lambda con: 3)
    monkeypatch.setattr(_main, "processar_standby", lambda con: chamadas.append(1))
    con = _db.conectar()
    _main.rodar_agendado(con)
    con.close()
    assert chamadas == [1]
