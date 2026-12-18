import consultas as c


def test_numeros_por_extenso_viram_algarismos():
    assert c.normalizar("oitocentos e cinquenta miligramas") == ["850", "miligramas"]
    assert c.normalizar("trinta e oito e meio") == ["38", "e", "meio"]
    assert c.normalizar("Há três dias") == c.normalizar("há 3 dias")
    assert c.normalizar("duas vezes ao dia") == ["2", "vezes", "ao", "dia"]
    assert c.normalizar("mil e duzentos") == ["1200"]


def test_tokens_sem_pontuacao_nem_anotacao():
    assert c.tokens("Doutor, [respira] estou com falta-de-ar.") == ["doutor", "estou", "com", "falta", "de", "ar"]
    assert c.tokens("febre de 38,5.") == ["febre", "de", "38,5"]


def test_wer():
    ref = c.normalizar("tomei dipirona quinhentos miligramas")
    assert c.wer(ref, c.normalizar("Tomei dipirona, 500 miligramas."))["WER"] == 0
    w = c.wer(ref, c.normalizar("tomei pirona 500 miligramas hoje"))
    assert (w["substituições"], w["inserções"], w["remoções"]) == (1, 1, 0) and w["WER"] == 0.5


def test_turnos_por_alinhamento():
    ref = ["bom", "dia", "estou", "com", "dor"]
    turno = [0, 0, 1, 1, 1]
    hip = ["bom", "dia", "doutor", "estou", "com", "dor"]  # "doutor" inserido
    assert c.turno_de_cada(turno, hip, ref) == [0, 0, 0, 1, 1, 1]


def test_silabas_pt():
    assert c.silabas_pt(["falta", "de", "ar"]) == 4
    assert c.silabas_pt(["coração"]) == 3
    assert c.silabas_pt(["38"]) == 0


def test_gabarito_casa_sem_acento_e_com_numero():
    it = c.Item("dose", "850 mg", ["850"])
    assert c.bate(it, "oitocentos e cinquenta miligramas")
    assert c.bate(c.Item("exame", "x", ["saturacao"]), "Saturação")


def _doc(ents, rels=()):
    base = {"subcategoria": None, "normalizado": None, "offset": 0, "tamanho": 0, "confianca": 1, "assercao": None,
            "fontes": []}
    out = []
    for e in ents:
        d = dict(base, **e)
        if "cui" in e:
            d["fontes"] = [{"fonte": "UMLS", "id": e["cui"]}]
        out.append(d)
    return {"texto": "doc", "entidades": out,
            "relacoes": [{"tipo": "BodySiteOfCondition",
                          "papeis": [{"nome": "Condition", "entidade": a}, {"nome": "BodyStructure", "entidade": b}]}
                         for a, b in rels]}


DOR_PEITO = [{"texto": "dor", "categoria": "SymptomOrSign", "cui": c.DOR},
             {"texto": "peito", "categoria": "BodyStructure", "cui": c.PEITO}]


def test_dor_toracica_com_irradiacao_e_urgente():
    d = _doc(DOR_PEITO + [{"texto": "braço", "categoria": "BodyStructure", "cui": "C0446516"}], rels=[(0, 1)])
    k = c.conceitos(d)
    assert c.alertas(k, k, None)["nível"] == "urgente"


def test_dor_no_peito_negada_nao_alerta():
    ents = [dict(DOR_PEITO[0], assercao={"certeza": "negative", "condicionalidade": None, "associacao": None}),
            DOR_PEITO[1], {"texto": "braço", "categoria": "BodyStructure", "cui": "C0446516"}]
    k = c.conceitos(_doc(ents, rels=[(0, 1)]))
    assert c.alertas(k, k, None)["nível"] == "nenhum"


def test_dor_sem_local_peito_nao_e_toracica():
    k = c.conceitos(_doc([{"texto": "dor", "categoria": "SymptomOrSign", "cui": c.DOR},
                          {"texto": "suando frio", "categoria": "SymptomOrSign"}]))
    assert c.alertas(k, k, None)["nível"] == "nenhum"


def test_dispneia_e_febre_alerta():
    k = c.conceitos(_doc([{"texto": "falta de ar", "categoria": "SymptomOrSign", "cui": c.DISPNEIA},
                          {"texto": "febre", "categoria": "SymptomOrSign", "cui": c.FEBRE}]))
    assert c.alertas(k, k, None)["nível"] == "alerta"


def test_cardiotoxicidade_exige_trastuzumabe_em_uso():
    pac = c.conceitos(_doc([{"texto": "coração", "categoria": "BodyStructure", "cui": c.CORACAO},
                            {"texto": "meio acelerado", "categoria": "SymptomOrSign"}], rels=[(1, 0)]))
    assert pac[1]["cui"] == "C0030252" and pac[1]["origem"].startswith("complemento")
    med = c.conceitos(_doc([{"texto": "trastuzumabe", "categoria": "MedicationName", "cui": c.TRASTUZUMABE}]))
    assert c.alertas(pac, pac + med, None)["nível"] == "alerta"
    assert c.alertas(pac, pac, None)["nível"] == "nenhum"


def test_sinal_vocal_sozinho_vira_observacao():
    vocal = {"alterado": True, "motivos": ["taxa de fala 30% menor", "pausa média 0.5 vs 0.2"]}
    al = c.alertas([], [], vocal)
    assert al["nível"] == "observação" and "taxa de fala" in al["reforço vocal"]


def test_comparar_limiares():
    ref = {"taxa_silabas_s": 5.0, "prop_pausas": 0.05, "pausa_media_s": 0.25, "f0_var_st": 3.0,
           "f0_mediana_hz": 120.0, "intensidade_db": 55.0}
    igual = c.comparar(ref, ref)
    assert not igual["alterado"] and igual["medidas"]["intensidade_db"]["diferença_dB"] == 0
    lento = dict(ref, taxa_silabas_s=3.5, prop_pausas=0.20)
    r = c.comparar(lento, ref)
    assert r["alterado"] and len(r["motivos"]) == 2
    so_taxa = dict(ref, taxa_silabas_s=6.5)
    assert not c.comparar(so_taxa, ref)["alterado"]


def test_roteiros():
    r = c.ler_roteiros()
    assert sorted(r) == [1, 2, 3, 4]
    assert len(r[1]) == 8 and r[1][0][0] == "M"
    assert all("[" not in t for _, t in r[2])
