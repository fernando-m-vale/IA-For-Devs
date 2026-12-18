"""Pipeline de áudio das consultas encenadas (Etapa 3b).

Gravações em data/raw/consultas/ (voz do autor, fora do git); roteiros e gabarito em
reports/roteiros_consultas.md. Para cada gravação:

1. .m4a -> WAV 16 kHz mono; Azure Speech to Text pt-BR com timestamps por palavra.
2. Uma pessoa leu os dois papéis (sem separação de falantes): a transcrição é alinhada ao
   roteiro (alinhamento de sequência por palavras normalizadas) para recortar os turnos do
   médico (M) e do paciente (P). WER contra o roteiro, com números e pontuação normalizados.
3. Text Analytics for Health nos turnos do paciente (e, para negação e itens ditos pelo
   médico, em pares pergunta-resposta), com precisão e recall contra o gabarito.
4. Sentimento por turno do paciente e geral.
5. Medidas acústicas só nos trechos do paciente: as 4 do modelo do TORGO (taxa de fala,
   proporção de pausas, duração média das pausas, variação de F0), comparadas com a
   referência do próprio autor e passadas pelo modelo do TORGO (demonstração).
6. Alertas por regra sobre conceitos UMLS (não strings), com nível e motivo.
7. Relatório por consulta (JSON + Markdown) em outputs/consultas/<gravação>/.

Uso: poetry run python src/consultas.py [--refazer-stt]
"""

import argparse
import json
import re
import sys
import unicodedata
from dataclasses import dataclass, field

import numpy as np
import pandas as pd
import soundfile as sf

from eda_style import RAIZ, md_tabela

ROTEIROS = RAIZ / "reports" / "roteiros_consultas.md"
SAIDA = RAIZ / "outputs" / "consultas"
GRAVACOES = ["consulta_01_controle", "consulta_02_dispneia", "consulta_02_dispneia_normal",
             "consulta_03_fadiga", "consulta_03_fadiga_normal", "consulta_04_dor_toracica"]
PRINCIPAIS = ["consulta_01_controle", "consulta_02_dispneia", "consulta_03_fadiga", "consulta_04_dor_toracica"]
TICK = 1e-7  # unidade de tempo do Azure Speech (100 ns)

# ================================================================ texto

UNIDADES = {"zero": 0, "um": 1, "uma": 1, "dois": 2, "duas": 2, "três": 3, "quatro": 4, "cinco": 5,
            "seis": 6, "sete": 7, "oito": 8, "nove": 9, "dez": 10, "onze": 11, "doze": 12, "treze": 13,
            "catorze": 14, "quatorze": 14, "quinze": 15, "dezesseis": 16, "dezessete": 17, "dezoito": 18,
            "dezenove": 19, "vinte": 20, "trinta": 30, "quarenta": 40, "cinquenta": 50, "sessenta": 60,
            "setenta": 70, "oitenta": 80, "noventa": 90, "cem": 100, "cento": 100, "duzentos": 200,
            "duzentas": 200, "trezentos": 300, "trezentas": 300, "quatrocentos": 400, "quatrocentas": 400,
            "quinhentos": 500, "quinhentas": 500, "seiscentos": 600, "seiscentas": 600, "setecentos": 700,
            "setecentas": 700, "oitocentos": 800, "oitocentas": 800, "novecentos": 900, "novecentas": 900}


def tokens(texto: str) -> list[str]:
    """Minúsculas, sem pontuação (hífen separa), sem anotações entre colchetes."""
    texto = re.sub(r"\[[^\]]*\]", " ", texto.lower())
    texto = re.sub(r"(?<=\d)[.,](?=\d)", "§", texto)          # preserva 38,5 e 1.000
    texto = re.sub(r"[^\w§]+", " ", texto).replace("§", ",")
    return texto.split()


def numeros(toks: list[str]) -> list[str]:
    """Números por extenso -> algarismos ("oitocentos e cinquenta" -> "850"; "três" -> "3")."""
    out, i = [], 0
    while i < len(toks):
        if toks[i] not in UNIDADES and toks[i] != "mil":
            out.append(toks[i])
            i += 1
            continue
        total, atual = 0, 0
        while i < len(toks):
            t = toks[i]
            if t == "mil":
                total += max(atual, 1) * 1000
                atual = 0
            elif t in UNIDADES:
                atual += UNIDADES[t]
            elif t == "e" and i + 1 < len(toks) and (toks[i + 1] in UNIDADES or toks[i + 1] == "mil"):
                pass
            else:
                break
            i += 1
        out.append(str(total + atual))
    return out


def normalizar(texto: str) -> list[str]:
    return numeros(tokens(texto))


def sem_acento(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", s.lower()) if unicodedata.category(c) != "Mn")


def silabas_pt(palavras: list[str]) -> int:
    """Heurística de grupos vocálicos em português (ditongos contam 1; hiatos ficam subcontados)."""
    n = 0
    for w in palavras:
        g = len(re.findall(r"[aeiouyáéíóúâêôãõàü]+", w.lower()))
        n += max(g, 1) if re.search(r"[a-záéíóúâêôãõàü]", w.lower()) else 0
    return n


# ================================================================ alinhamento

def alinhar(ref: list[str], hip: list[str]) -> list[tuple[int | None, int | None]]:
    """Alinhamento de Levenshtein (custo 1 para substituição, inserção e remoção).
    Devolve pares (i_ref, j_hip); None marca remoção (hip=None) ou inserção (ref=None)."""
    n, m = len(ref), len(hip)
    d = np.zeros((n + 1, m + 1), dtype=np.int32)
    d[:, 0], d[0, :] = np.arange(n + 1), np.arange(m + 1)
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            d[i, j] = min(d[i - 1, j] + 1, d[i, j - 1] + 1, d[i - 1, j - 1] + (ref[i - 1] != hip[j - 1]))
    pares, i, j = [], n, m
    while i > 0 or j > 0:
        if i > 0 and j > 0 and d[i, j] == d[i - 1, j - 1] + (ref[i - 1] != hip[j - 1]):
            pares.append((i - 1, j - 1))
            i, j = i - 1, j - 1
        elif i > 0 and d[i, j] == d[i - 1, j] + 1:
            pares.append((i - 1, None))
            i -= 1
        else:
            pares.append((None, j - 1))
            j -= 1
    return pares[::-1]


def wer(ref: list[str], hip: list[str]) -> dict:
    pares = alinhar(ref, hip)
    s = sum(1 for i, j in pares if i is not None and j is not None and ref[i] != hip[j])
    dl = sum(1 for i, j in pares if j is None)
    ins = sum(1 for i, j in pares if i is None)
    return {"palavras_roteiro": len(ref), "substituições": s, "remoções": dl, "inserções": ins,
            "WER": (s + dl + ins) / max(len(ref), 1)}


def turno_de_cada(ref_turnos: list[int], hip: list[str], ref: list[str]) -> list[int]:
    """Turno do roteiro de cada token da hipótese (inserções herdam o turno do token anterior)."""
    out = [None] * len(hip)
    ultimo = ref_turnos[0] if ref_turnos else 0
    for i, j in alinhar(ref, hip):
        if i is not None:
            ultimo = ref_turnos[i]
        if j is not None:
            out[j] = ultimo
    return out


# ================================================================ roteiros e gabarito

def ler_roteiros() -> dict[int, list[tuple[str, str]]]:
    """{nº da consulta: [(papel, texto), ...]} a partir de reports/roteiros_consultas.md."""
    txt = ROTEIROS.read_text(encoding="utf-8")
    out, atual = {}, None
    for linha in txt.splitlines():
        m = re.match(r"## Consulta (\d+)", linha)
        if m:
            atual = int(m.group(1))
            out[atual] = []
            continue
        m = re.match(r">\s*\*\*([MP]):\*\*\s*(.+)", linha)
        if m and atual is not None:
            out[atual].append((m.group(1), re.sub(r"\s+", " ", re.sub(r"\[[^\]]*\]", "", m.group(2))).strip()))
    return out


@dataclass
class Item:
    tipo: str            # sintoma | medicamento | dose | exame | diagnóstico/antecedente
    nome: str
    sinonimos: list[str]
    quem: str = "P"      # quem diz no roteiro: P (paciente) ou M (médico)
    negado: bool = False
    acrescentado: bool = False  # não estava na lista do gabarito do roteiro


@dataclass
class Gabarito:
    sentimento_ok: set[str]
    sentimento_txt: str
    alerta: str
    itens: list[Item] = field(default_factory=list)


I = Item
GABARITO = {
    1: Gabarito({"neutral", "positive"}, "neutro ou levemente positivo", "nenhum", [
        I("sintoma", "dor lombar", ["dor", "lombar"]),
        I("medicamento", "dipirona", ["dipirona"]),
        I("dose", "500 mg", ["500"]),
        I("dose", "2× ao dia", ["2 vezes", "duas vezes"]),
        I("sintoma", "irradiação para a perna", ["desce", "perna"], "M", True),
        I("sintoma", "formigamento", ["formigamento"], "M", True),
        I("sintoma", "fraqueza", ["fraqueza"], "M", True),
        I("sintoma", "febre", ["febre"], "M", True),
        I("sintoma", "perda de peso", ["perda de peso"], "M", True),
        I("sintoma", "alteração urinária", ["urin"], "M", True),
        I("diagnóstico/antecedente", "distensão muscular", ["distensao"], "M", acrescentado=True),
    ]),
    2: Gabarito({"negative"}, "negativo (medo)", "alerta", [
        I("sintoma", "dispneia", ["falta de ar", "dispneia"]),
        I("sintoma", "tosse seca", ["tosse"]),
        I("sintoma", "aperto torácico à inspiração", ["aperto"]),
        I("sintoma", "febre 38,5 °C", ["febre"]),
        I("sintoma", "dor no peito (negada)", ["dor"], negado=True),
        I("medicamento", "losartana", ["losartana"]),
        I("medicamento", "salbutamol", ["salbutamol"]),
        I("dose", "50 mg", ["50"]),
        I("diagnóstico/antecedente", "hipertensão (\"pressão\")", ["pressao", "hipertens"], acrescentado=True),
        I("exame", "saturação", ["saturacao"], "M", acrescentado=True),
        I("exame", "raio-x do tórax", ["raio"], "M", acrescentado=True),
    ]),
    3: Gabarito({"negative"}, "negativo", "alerta", [
        I("sintoma", "fadiga", ["cansad", "cansaco", "fadiga", "energia"]),
        I("sintoma", "náusea", ["enjoo", "nausea"]),
        I("sintoma", "perda de peso (3 kg)", ["perdi", "peso", "quilo"]),
        I("sintoma", "palpitação noturna", ["acelerado", "palpita"]),
        I("sintoma", "edema de membros inferiores", ["inchad", "edema", "inchaco"]),
        I("medicamento", "ondansetrona", ["ondansetrona"]),
        I("dose", "8 mg", ["8"]),
        I("dose", "se necessário", ["quando"]),
        I("medicamento", "trastuzumabe", ["trastuzumab"], "M"),
        I("exame", "ecocardiograma", ["ecocardiograma"], "M"),
        I("diagnóstico/antecedente", "quimioterapia", ["quimioterapia"], "M", acrescentado=True),
    ]),
    4: Gabarito({"negative"}, "muito negativo (medo e ansiedade)", "urgente", [
        I("sintoma", "dor torácica em pressão", ["dor", "pressao", "peso em cima"]),
        I("sintoma", "irradiação (braço esquerdo, mandíbula)", ["braco", "queixo", "mandibula"]),
        I("sintoma", "sudorese fria", ["suando", "suor", "sudorese"]),
        I("sintoma", "dispneia", ["falta de ar", "dispneia"]),
        I("sintoma", "náusea", ["enjoo", "nausea"]),
        I("diagnóstico/antecedente", "diabetes", ["diabetes"]),
        I("diagnóstico/antecedente", "infarto (pai)", ["infarto"]),
        I("medicamento", "metformina", ["metformina"]),
        I("dose", "850 mg", ["850"]),
        I("dose", "2× ao dia", ["2 vezes", "duas vezes"]),
        I("medicamento", "AAS", ["aas"]),
        I("dose", "100 mg", ["100"]),
        I("exame", "eletrocardiograma", ["eletrocardiograma"], "M"),
    ]),
}
# Variante: lista de frases do Azure Speech com um formulário genérico de medicamentos. Inclui os
# 7 medicamentos dos roteiros entre 40 nomes comuns, o que torna a variante otimista: na prática,
# viria do formulário do serviço ou da prescrição do paciente (como os registros da Fase 3).
FORMULARIO = ["dipirona", "paracetamol", "ibuprofeno", "losartana", "enalapril", "captopril", "anlodipino",
              "hidroclorotiazida", "furosemida", "espironolactona", "metformina", "glibenclamida", "insulina",
              "sinvastatina", "atorvastatina", "AAS", "clopidogrel", "varfarina", "omeprazol", "pantoprazol",
              "ondansetrona", "metoclopramida", "salbutamol", "budesonida", "prednisona", "dexametasona",
              "amoxicilina", "azitromicina", "ceftriaxona", "levotiroxina", "sertralina", "fluoxetina",
              "clonazepam", "trastuzumabe", "pertuzumabe", "doxorrubicina", "paclitaxel", "tamoxifeno",
              "morfina", "tramadol"]
CATEGORIAS = {"SymptomOrSign", "Diagnosis", "MedicationName", "Dosage", "Frequency", "ExaminationName"}


def bate(item: Item, texto: str) -> bool:
    t = " ".join(numeros(tokens(sem_acento(texto))))
    return any(sem_acento(" ".join(numeros(tokens(s)))) in t for s in item.sinonimos)


def avaliar_entidades(ents: list[dict], itens: list[Item]) -> dict:
    """Precisão: entidades das categorias clínicas que batem com algum item do gabarito.
    Recall: itens do gabarito encontrados (por qualquer entidade, de qualquer categoria)."""
    clin = [e for e in ents if e["categoria"] in CATEGORIAS]
    vp = [e for e in clin if any(bate(it, e["texto"]) for it in itens)]
    achados = [it for it in itens if any(bate(it, e["texto"]) for e in ents)]
    return {"entidades": len(clin), "corretas": len(vp), "itens": len(itens), "achados": len(achados),
            "precisão": len(vp) / len(clin) if clin else np.nan,
            "recall": len(achados) / len(itens) if itens else np.nan,
            "faltaram": [it.nome for it in itens if it not in achados],
            "sobraram": sorted({e["texto"] for e in clin if e not in vp})}


# ================================================================ conceitos e alertas

# UMLS (CUI) usados nas regras
DOR, DOR_TORACICA, PEITO = "C0030193", "C0008031", "C0817096"
BRACO = {"C0446516", "C1140618", "C0003792"}
MANDIBULA = {"C0022359", "C0008113", "C0230028"}
SUDORESE = {"C0038990", "C0700590"}
DISPNEIA, FEBRE = "C0013404", "C0015967"
PALPITACAO = "C0030252"
EDEMA = {"C0013604", "C0239340", "C0038999"}
TRASTUZUMABE = "C0728747"

# Complemento local: só para entidades que o TA4H DETECTOU mas não normalizou (expressões
# coloquiais). Não procura nada no texto livre.
CORACAO = "C0018787"
COMPLEMENTO = [
    (r"su(ando|or)|sudorese", "C0038990", "Sweating"),
    (r"cora[cç][aã]o.*(acelerad|dispar)|batedeira|palpita", "C0030252", "Palpitations"),
    (r"inchad|incha[cç]o", "C0038999", "Swelling"),
    (r"queixo", "C0008113", "Chin"),
    (r"cansa[cç]o|cansad", "C0015672", "Fatigue"),
]


def conceitos(doc: dict) -> list[dict]:
    """Entidades com CUI (do TA4H ou do complemento), certeza e local do corpo relacionado."""
    ents = doc["entidades"]
    sitio = {}
    for r in doc["relacoes"]:
        if r["tipo"] == "BodySiteOfCondition":
            p = {x["nome"]: x["entidade"] for x in r["papeis"]}
            if p.get("Condition") is not None and p.get("BodyStructure") is not None:
                sitio.setdefault(p["Condition"], []).append(p["BodyStructure"])
    out = []
    for k, e in enumerate(ents):
        cui = next((f["id"] for f in e["fontes"] if f["fonte"] == "UMLS"), None)
        origem = "TA4H"
        sitios = []
        for b in sitio.get(k, []):
            sitios += [f["id"] for f in ents[b]["fontes"] if f["fonte"] == "UMLS"]
        if cui is None:
            for padrao, c, _ in COMPLEMENTO:
                if re.search(padrao, e["texto"].lower()):
                    cui, origem = c, "complemento"
                    break
        if cui is None and CORACAO in sitios and re.search(r"acelerad|dispar", e["texto"].lower()):
            cui, origem = "C0030252", "complemento (local: coração)"
        a = e["assercao"] or {}
        out.append({"texto": e["texto"], "categoria": e["categoria"], "cui": cui, "origem": origem,
                    "normalizado": e["normalizado"], "negado": a.get("certeza") in ("negative", "negativePossible"),
                    "condicional": a.get("condicionalidade") is not None, "sitios": sitios, "doc": doc["texto"]})
    return out


def alertas(conc_paciente: list[dict], conc_consulta: list[dict], vocal: dict | None) -> dict:
    """Regras sobre CUIs. Sintomas: só turnos do paciente, sem os negados. Medicamentos em uso:
    qualquer turno (o médico pode citar o medicamento que o paciente confirma usar)."""
    sint = [c for c in conc_paciente if not c["negado"] and c["cui"]]
    meds = {c["cui"] for c in conc_consulta if c["categoria"] == "MedicationName" and not c["negado"]}
    tem = lambda cuis: [c for c in sint if c["cui"] in (cuis if isinstance(cuis, set) else {cuis})]  # noqa: E731
    disparos = []

    dor_tor = [c for c in sint if c["cui"] == DOR_TORACICA or (c["cui"] == DOR and PEITO in c["sitios"])]
    if dor_tor:
        doc_dor = {c["doc"] for c in dor_tor}
        irrad = [c for c in conc_paciente if c["doc"] in doc_dor and c["cui"] in BRACO | MANDIBULA]
        suor = tem(SUDORESE)
        if irrad or suor:
            motivos = ["dor torácica (" + ", ".join(sorted({c["texto"] for c in dor_tor})) + " + local: peito)"]
            if irrad:
                motivos.append("irradiação: " + ", ".join(sorted({c["texto"] for c in irrad})))
            if suor:
                motivos.append("sudorese: " + ", ".join(sorted({c["texto"] for c in suor})))
            disparos.append({"nível": "urgente", "regra": "dor torácica com irradiação ou sudorese",
                             "motivo": "; ".join(motivos)})
    if tem(DISPNEIA) and tem(FEBRE):
        disparos.append({"nível": "alerta", "regra": "dispneia + febre",
                         "motivo": f"dispneia ({tem(DISPNEIA)[0]['texto']}) e febre ({tem(FEBRE)[0]['texto']}) "
                                   "relatadas pelo paciente"})
    card = tem(PALPITACAO) + tem(EDEMA)
    if card and TRASTUZUMABE in meds:
        disparos.append({"nível": "alerta", "regra": "possível cardiotoxicidade (Fase 3)",
                         "motivo": ", ".join(sorted({c["texto"] for c in card})) + " em uso de trastuzumabe"})
    nivel = "urgente" if any(d["nível"] == "urgente" for d in disparos) else (
        "alerta" if disparos else "nenhum")
    reforco = None
    if vocal and vocal.get("alterado"):
        reforco = "sinal vocal alterado vs. referência: " + "; ".join(vocal["motivos"])
        if nivel == "nenhum":
            nivel = "observação"
    return {"nível": nivel, "disparos": disparos, "reforço vocal": reforco}


# ================================================================ acústica

LIMIARES = {"taxa_silabas_s": ("rel", 0.15), "prop_pausas": ("abs", 0.05),
            "pausa_media_s": ("abs", 0.10), "f0_var_st": ("rel", 0.20)}
NOMES = {"taxa_silabas_s": "taxa de fala", "prop_pausas": "proporção de pausas",
         "pausa_media_s": "pausa média", "f0_var_st": "variação de F0",
         "f0_mediana_hz": "F0 mediana (Hz, extra)", "intensidade_db": "intensidade (dB, extra)"}
MIN_ALTERADAS = 2


def medidas_paciente(y: np.ndarray, janelas: list[tuple[float, float]], palavras: list[list[str]], sr: int) -> dict:
    """Mede só dentro das janelas dos turnos do paciente. Fala/pausa pelo mesmo detector do
    TORGO, com o ruído de fundo estimado na gravação inteira."""
    import librosa
    import parselmouth
    from audio_torgo import PAUSA_MIN_S, segmentos_fala
    seg = segmentos_fala(y, sr)
    por_turno, f0s, ints = [], [], []
    for (t0, t1), pal in zip(janelas, palavras):
        a, b = int(t0 * sr), int(t1 * sr)
        s = np.clip(seg, a, b)
        s = s[s[:, 1] - s[:, 0] > 0]
        if not len(s):
            continue
        dur = (s[-1, 1] - s[0, 0]) / sr
        gaps = (s[1:, 0] - s[:-1, 1]) / sr
        pausas = gaps[gaps >= PAUSA_MIN_S]
        yt = y[s[0, 0]:s[-1, 1]].astype(np.float64)
        snd = parselmouth.Sound(yt, sampling_frequency=sr)
        f0 = snd.to_pitch(time_step=0.01, pitch_floor=75, pitch_ceiling=500).selected_array["frequency"]
        f0 = f0[f0 > 0]
        it = snd.to_intensity(minimum_pitch=75).values.ravel()
        f0s.append(f0)
        ints.append(it[np.isfinite(it)])
        n_sil = silabas_pt(pal)
        por_turno.append({"inicio_s": t0, "fim_s": t1, "dur_fala_s": dur, "silabas": n_sil,
                          "taxa_silabas_s": n_sil / dur, "prop_pausas": pausas.sum() / dur,
                          "pausa_media_s": pausas.mean() if len(pausas) else 0.0, "n_pausas": len(pausas),
                          "soma_pausas_s": pausas.sum(),
                          "f0_var_st": float(np.std(12 * np.log2(f0 / np.median(f0)))) if len(f0) > 2 else np.nan})
    t = pd.DataFrame(por_turno)
    f0 = np.concatenate(f0s)
    todas_pausas = t.soma_pausas_s.sum()
    geral = {"turnos": len(t), "dur_fala_s": t.dur_fala_s.sum(),
             "taxa_silabas_s": t.silabas.sum() / t.dur_fala_s.sum(),
             "prop_pausas": todas_pausas / t.dur_fala_s.sum(),
             "pausa_media_s": todas_pausas / t.n_pausas.sum() if t.n_pausas.sum() else 0.0,
             "f0_var_st": float(np.std(12 * np.log2(f0 / np.median(f0)))),
             "f0_mediana_hz": float(np.median(f0)), "intensidade_db": float(np.concatenate(ints).mean())}
    _ = librosa  # librosa usado indiretamente pelo detector
    return {"geral": geral, "por_turno": t}


def comparar(med: dict, ref: dict) -> dict:
    """Diferença em relação à referência do próprio autor e decisão de 'alterado'."""
    linhas, motivos = {}, []
    for k, (tipo, lim) in LIMIARES.items():
        x, r = med[k], ref[k]
        pct = 100 * (x - r) / r if r else np.nan
        fora = abs(x - r) / abs(r) >= lim if (tipo == "rel" and r) else abs(x - r) >= lim
        linhas[k] = {"valor": x, "referência": r, "diferença_%": pct, "fora_do_limiar": bool(fora)}
        if fora:
            sinal = "maior" if x > r else "menor"
            det = (f"{abs(pct):.0f}% {sinal}" if np.isfinite(pct) and tipo == "rel"
                   else f"{x:.2f} vs {r:.2f}")
            motivos.append(f"{NOMES[k]} {det}")
    linhas["f0_mediana_hz"] = {"valor": med["f0_mediana_hz"], "referência": ref["f0_mediana_hz"],
                               "diferença_%": 100 * (med["f0_mediana_hz"] - ref["f0_mediana_hz"]) / ref["f0_mediana_hz"],
                               "fora_do_limiar": None}
    # intensidade: diferença em dB (porcentagem de dB não tem sentido); depende da distância ao microfone
    linhas["intensidade_db"] = {"valor": med["intensidade_db"], "referência": ref["intensidade_db"],
                                "diferença_dB": med["intensidade_db"] - ref["intensidade_db"], "fora_do_limiar": None}
    return {"medidas": linhas, "alterado": len(motivos) >= MIN_ALTERADAS, "motivos": motivos}


def modelo_torgo():
    """LR com as 4 medidas, treinada em todas as frases do TORGO (inglês)."""
    from audio_torgo import ESCOLHA, PROC, conjuntos, modelos
    d = pd.read_parquet(PROC / "torgo_medidas.parquet")
    d = d[(d.dur_fala_s >= 0.1) & (d.tipo == "frase")]
    cols = conjuntos("frase")[ESCOLHA["frase"]]
    return modelos()["LR"].fit(d[cols].values, d.disartria.values), cols


# ================================================================ pipeline

def palavras_stt(frases: list[dict]) -> list[dict]:
    """Palavras léxicas com tempo (s); números por extenso viram algarismos (mantendo o tempo)."""
    out = []
    for f in frases:
        for w in f["NBest"][0].get("Words", []):
            out.append({"lex": w["Word"].lower(), "ini": w["Offset"] * TICK,
                        "fim": (w["Offset"] + w["Duration"]) * TICK})
    # agrupa números por extenso
    lex = [w["lex"] for w in out]
    res, i = [], 0
    while i < len(out):
        j = i
        if lex[i] in UNIDADES or lex[i] == "mil":
            j = i + 1
            while j < len(out) and (lex[j] in UNIDADES or lex[j] == "mil" or (
                    lex[j] == "e" and j + 1 < len(out) and (lex[j + 1] in UNIDADES or lex[j + 1] == "mil"))):
                j += 1
            grupo = out[i:j]
            res.append({"norm": numeros([g["lex"] for g in grupo])[0], "lex": [g["lex"] for g in grupo],
                        "ini": grupo[0]["ini"], "fim": grupo[-1]["fim"]})
            i = j
            continue
        for t in tokens(out[i]["lex"]):
            res.append({"norm": t, "lex": [t], "ini": out[i]["ini"], "fim": out[i]["fim"]})
        i += 1
    return res


def texto_display(frases: list[dict]) -> list[str]:
    """Tokens do texto de exibição (com pontuação e algarismos), na ordem."""
    return [t for f in frases for t in f["NBest"][0].get("Display", "").split()]


def norm_display(tok: str) -> str:
    n = normalizar(tok)
    return n[0] if n else ""


def turnos_da_gravacao(roteiro: list[tuple[str, str]], frases: list[dict]) -> tuple[list[dict], dict]:
    ref, ref_turno = [], []
    for k, (_, txt) in enumerate(roteiro):
        for t in normalizar(txt):
            ref.append(t)
            ref_turno.append(k)
    pal = palavras_stt(frases)
    hip = [p["norm"] for p in pal]
    t_pal = turno_de_cada(ref_turno, hip, ref)
    disp = texto_display(frases)
    disp_norm = [norm_display(t) for t in disp]
    t_disp = turno_de_cada(ref_turno, disp_norm, ref)
    turnos = []
    for k, (papel, txt) in enumerate(roteiro):
        ps = [p for p, t in zip(pal, t_pal) if t == k]
        turnos.append({"turno": k + 1, "papel": papel, "roteiro": txt,
                       "transcricao": " ".join(d for d, t in zip(disp, t_disp) if t == k),
                       "inicio_s": ps[0]["ini"] if ps else None, "fim_s": ps[-1]["fim"] if ps else None,
                       "palavras_lex": [x for p in ps for x in p["lex"]],
                       "wer": wer(normalizar(txt), [p["norm"] for p in ps])["WER"]})
    return turnos, wer(ref, hip)


def processar(nome: str, roteiros: dict, refazer: bool, lista: list[str] | None = None) -> dict:
    import consultas_azure as az
    n = int(re.search(r"consulta_(\d+)", nome).group(1))
    frases = az.transcrever(nome, refazer=refazer, lista=lista)
    turnos, w = turnos_da_gravacao(roteiros[n], frases)
    pac = [t for t in turnos if t["papel"] == "P"]
    # TA4H: turnos do paciente; pares pergunta(M) + resposta(P) para negação e itens do médico
    ta_p = az.saude([t["transcricao"] for t in pac])
    pares = []
    for i, t in enumerate(turnos):
        if t["papel"] == "M":
            prox = turnos[i + 1]["transcricao"] if i + 1 < len(turnos) and turnos[i + 1]["papel"] == "P" else ""
            pares.append((t["transcricao"] + " " + prox).strip())
        elif i == 0 or turnos[i - 1]["papel"] != "M":
            pares.append(t["transcricao"])
    ta_c = az.saude(pares)
    sent_t = az.sentimento([t["transcricao"] for t in pac])
    sent_g = az.sentimento([" ".join(t["transcricao"] for t in pac)])[0]
    y, sr = sf.read(az.converter(nome))
    acus = medidas_paciente(y, [(t["inicio_s"], t["fim_s"]) for t in pac], [t["palavras_lex"] for t in pac], sr)
    return {"nome": nome, "consulta": n, "turnos": turnos, "wer": w, "ta4h_paciente": ta_p,
            "ta4h_pares": ta_c, "sentimento_turnos": sent_t, "sentimento_geral": sent_g, "acustica": acus,
            "duracao_s": len(y) / sr}


def referencia(nome: str, res: dict) -> tuple[str, dict] | tuple[None, None]:
    """Par _normal quando existe; senão a média das outras gravações normais do autor."""
    if nome.endswith("_normal"):
        return None, None
    par = nome + "_normal"
    if par in res:
        return f"{par} (mesmo texto, voz normal)", res[par]["acustica"]["geral"]
    normais = [k for k in ["consulta_01_controle", "consulta_02_dispneia_normal", "consulta_03_fadiga_normal"]
               if k != nome and k in res]
    g = pd.DataFrame([res[k]["acustica"]["geral"] for k in normais])
    num = {c: float(g[c].mean()) for c in g.columns}
    return "média de " + ", ".join(normais) + " (outro texto, voz normal)", num


def f(x, nd=2):
    return "—" if x is None or (isinstance(x, float) and not np.isfinite(x)) else f"{x:.{nd}f}"


def relatorio(nome: str, r: dict, gab: Gabarito, aval_p: dict, aval_c: dict, neg: list[dict],
              ref_nome: str | None, comp: dict | None, torgo: dict, alerta: dict) -> tuple[dict, str]:
    pac = [t for t in r["turnos"] if t["papel"] == "P"]
    sg = r["sentimento_geral"]
    js = {
        "gravacao": nome, "consulta": r["consulta"], "duracao_s": round(r["duracao_s"], 1),
        "aviso": "Consulta encenada: o autor leu os dois papéis a partir de um roteiro. Demonstração do "
                 "pipeline, sem valor clínico.",
        "transcricao": [{k: t[k] for k in ["turno", "papel", "inicio_s", "fim_s", "transcricao", "roteiro", "wer"]}
                        for t in r["turnos"]],
        "wer": r["wer"],
        "entidades_paciente": [c for d in r["ta4h_paciente"] for c in d["entidades"]],
        "avaliacao_entidades": {"turnos do paciente": aval_p, "consulta inteira (pares M+P)": aval_c},
        "negacao": neg,
        "sentimento": {"geral": sg, "por_turno": r["sentimento_turnos"], "esperado": gab.sentimento_txt,
                       "confere": sg["sentimento"] in gab.sentimento_ok},
        "medidas_vocais": {"paciente": r["acustica"]["geral"],
                           "por_turno": r["acustica"]["por_turno"].to_dict(orient="records"),
                           "referencia": ref_nome, "comparacao": comp, "modelo_torgo": torgo},
        "alertas": alerta, "alerta_esperado": gab.alerta,
        "alerta_confere": alerta["nível"] == gab.alerta or (gab.alerta == "nenhum" and alerta["nível"] == "observação"),
    }
    md = [f"# Relatório da consulta — `{nome}`", "",
          f"> {js['aviso']}", "",
          f"**Alerta: {alerta['nível'].upper()}** (esperado no gabarito: {gab.alerta})", ""]
    for d in alerta["disparos"]:
        md.append(f"- **{d['nível']}** — {d['regra']}: {d['motivo']}")
    if alerta["reforço vocal"]:
        md.append(f"- reforço: {alerta['reforço vocal']}")
    if not alerta["disparos"] and not alerta["reforço vocal"]:
        md.append("- nenhuma regra disparou")
    md += ["", f"## Transcrição por turno (WER da gravação: {r['wer']['WER']:.1%})", "",
           "| # | papel | início (s) | transcrição (Azure STT) | WER do turno |", "|---|---|---|---|---|"]
    for t in r["turnos"]:
        md.append(f"| {t['turno']} | {'médico' if t['papel'] == 'M' else 'paciente'} | {f(t['inicio_s'], 1)} | "
                  f"{t['transcricao']} | {t['wer']:.0%} |")
    md += ["", "## Entidades (Text Analytics for Health, turnos do paciente)", "",
           "| texto | categoria | conceito normalizado (UMLS) | asserção |", "|---|---|---|---|"]
    for d in r["ta4h_paciente"]:
        for e in d["entidades"]:
            cui = next((x["id"] for x in e["fontes"] if x["fonte"] == "UMLS"), "")
            a = e["assercao"] or {}
            ass = ", ".join(str(v) for v in a.values() if v) or ""
            md.append(f"| {e['texto']} | {e['categoria']} | {e['normalizado'] or ''} {cui} | {ass} |")
    md += ["", "### Comparação com o gabarito", "",
           "| escopo | entidades clínicas | corretas | precisão | itens | achados | recall |",
           "|---|---|---|---|---|---|---|"]
    for esc, a in js["avaliacao_entidades"].items():
        md.append(f"| {esc} | {a['entidades']} | {a['corretas']} | {f(a['precisão'])} | {a['itens']} | "
                  f"{a['achados']} | {f(a['recall'])} |")
    for esc, a in js["avaliacao_entidades"].items():
        md.append(f"\n- {esc} — faltaram: {', '.join(a['faltaram']) or 'nada'}; "
                  f"sobraram: {', '.join(a['sobraram']) or 'nada'}")
    if neg:
        md += ["", "### Negação", "", "| sintoma negado no roteiro | entidade encontrada | marcada como negada? |",
               "|---|---|---|"]
        for x in neg:
            md.append(f"| {x['item']} | {x['entidade'] or '—'} | {x['negado']} |")
    md += ["", f"## Sentimento (esperado: {gab.sentimento_txt})", "",
           f"Geral (turnos do paciente juntos): **{sg['sentimento']}** (pos {sg['positivo']:.2f}, neu "
           f"{sg['neutro']:.2f}, neg {sg['negativo']:.2f}) — {'confere' if js['sentimento']['confere'] else 'NÃO confere'}",
           "", "| turno do paciente | sentimento | pos | neu | neg |", "|---|---|---|---|---|"]
    for t, s in zip(pac, r["sentimento_turnos"]):
        md.append(f"| {t['turno']} | {s['sentimento']} | {s['positivo']:.2f} | {s['neutro']:.2f} | {s['negativo']:.2f} |")
    g = r["acustica"]["geral"]
    md += ["", "## Medidas vocais (só trechos do paciente)", "",
           f"{g['turnos']} turnos, {g['dur_fala_s']:.1f} s de fala. Referência: {ref_nome or '— (esta gravação é referência)'}.",
           ""]
    if comp:
        md += ["| medida | paciente | referência | diferença | fora do limiar |", "|---|---|---|---|---|"]
        for k, v in comp["medidas"].items():
            dif = (f"{v['diferença_dB']:+.1f} dB" if "diferença_dB" in v else f"{v['diferença_%']:+.0f}%")
            md.append(f"| {NOMES.get(k, k)} | {f(v['valor'])} | {f(v['referência'])} | {dif} | "
                      f"{'' if v['fora_do_limiar'] is None else ('sim' if v['fora_do_limiar'] else 'não')} |")
        md.append(f"\nSinal vocal **{'alterado' if comp['alterado'] else 'sem alteração'}** "
                  f"(regra: ≥ {MIN_ALTERADAS} das 4 medidas fora do limiar).")
    else:
        md += ["| medida | valor |", "|---|---|"] + [f"| {NOMES.get(k, k)} | {f(g[k])} |" for k in
                                                     ["taxa_silabas_s", "prop_pausas", "pausa_media_s", "f0_var_st",
                                                      "f0_mediana_hz", "intensidade_db"]]
    md += ["", f"Modelo do TORGO (demonstração; treinado em inglês, sílabas contadas por heurística): "
               f"P(disartria) média nos turnos = {torgo['p_media']:.2f} (turnos: "
               f"{', '.join(f'{p:.2f}' for p in torgo['p_turnos'])})."]
    return js, "\n".join(md) + "\n"


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--refazer-stt", action="store_true")
    ap.add_argument("--lista-medicamentos", action="store_true",
                    help="variante: lista de frases com o formulário de medicamentos no Speech to Text")
    args = ap.parse_args()
    lista = FORMULARIO if args.lista_medicamentos else None
    saida = SAIDA / "variante_lista_medicamentos" if lista else SAIDA
    import consultas_azure as az
    roteiros = ler_roteiros()
    res = {}
    for nome in GRAVACOES:
        try:
            res[nome] = processar(nome, roteiros, args.refazer_stt, lista)
        except az.ErroAzure as e:
            print(f"[ERRO] {e}")
            raise SystemExit(1)
        print(f"{nome}: WER {res[nome]['wer']['WER']:.1%}", flush=True)

    lr, cols = modelo_torgo()
    resumo_wer, resumo_ent, resumo_sent, resumo_voz, resumo_al, resumo_neg = [], [], [], [], [], []
    for nome, r in res.items():
        gab = GABARITO[r["consulta"]]
        itens_p = [it for it in gab.itens if it.quem == "P"]
        ents_p = [e for d in r["ta4h_paciente"] for e in d["entidades"]]
        ents_c = [e for d in r["ta4h_pares"] for e in d["entidades"]]
        aval_p, aval_c = avaliar_entidades(ents_p, itens_p), avaliar_entidades(ents_c, gab.itens)
        neg = []
        for it in [i for i in gab.itens if i.negado]:
            fonte = ents_p if it.quem == "P" else ents_c
            e = next((e for e in fonte if bate(it, e["texto"]) and e["categoria"] in CATEGORIAS), None)
            neg.append({"item": it.nome, "entidade": e["texto"] if e else None,
                        "negado": "—" if e is None else ("sim" if (e["assercao"] or {}).get("certeza") in
                                                         ("negative", "negativePossible") else "não")})
        ref_nome, ref = referencia(nome, res)
        comp = comparar(r["acustica"]["geral"], ref) if ref else None
        pt = r["acustica"]["por_turno"]
        p = lr.predict_proba(pt[cols].values)[:, 1]
        torgo = {"p_media": float(p.mean()), "p_turnos": [float(x) for x in p]}
        conc_p = [c for d in r["ta4h_paciente"] for c in conceitos(d)]
        conc_c = [c for d in r["ta4h_pares"] for c in conceitos(d)] + conc_p
        al = alertas(conc_p, conc_c, comp)
        js, md = relatorio(nome, r, gab, aval_p, aval_c, neg, ref_nome, comp, torgo, al)
        js["conceitos_paciente"] = [{k: c[k] for k in ["texto", "categoria", "cui", "origem", "negado", "sitios"]}
                                    for c in conc_p]
        dst = saida / nome
        dst.mkdir(parents=True, exist_ok=True)
        (dst / "relatorio.json").write_text(json.dumps(js, ensure_ascii=False, indent=1, default=float),
                                            encoding="utf-8")
        (dst / "relatorio.md").write_text(md, encoding="utf-8")

        resumo_wer.append({"gravação": nome, "duração (s)": r["duracao_s"], **r["wer"],
                           "WER paciente": wer([t for x in r["turnos"] if x["papel"] == "P" for t in normalizar(x["roteiro"])],
                                               [t for x in r["turnos"] if x["papel"] == "P" for t in normalizar(" ".join(x["palavras_lex"]))])["WER"]})
        for esc, a in [("paciente", aval_p), ("consulta inteira", aval_c)]:
            resumo_ent.append({"gravação": nome, "escopo": esc, "entidades": a["entidades"], "corretas": a["corretas"],
                               "precisão": a["precisão"], "itens": a["itens"], "achados": a["achados"],
                               "recall": a["recall"], "faltaram": "; ".join(a["faltaram"])})
        sg = r["sentimento_geral"]
        resumo_sent.append({"gravação": nome, "esperado": gab.sentimento_txt, "geral": sg["sentimento"],
                            "neg": sg["negativo"], "neu": sg["neutro"], "pos": sg["positivo"],
                            "por turno": " ".join(s["sentimento"][:3] for s in r["sentimento_turnos"]),
                            "confere": "sim" if js["sentimento"]["confere"] else "não"})
        g = r["acustica"]["geral"]
        resumo_voz.append({"gravação": nome, **{k: g[k] for k in ["taxa_silabas_s", "prop_pausas", "pausa_media_s",
                                                                  "f0_var_st", "f0_mediana_hz", "intensidade_db"]},
                           "P(disartria) TORGO": torgo["p_media"],
                           "alterado vs ref.": "—" if comp is None else ("sim" if comp["alterado"] else "não"),
                           "fora do limiar": "" if comp is None else "; ".join(comp["motivos"])})
        resumo_al.append({"gravação": nome, "esperado": gab.alerta, "nível": al["nível"],
                          "regras": " | ".join(f"{d['regra']}: {d['motivo']}" for d in al["disparos"]) or "—",
                          "reforço vocal": al["reforço vocal"] or "—",
                          "confere": "sim" if js["alerta_confere"] else "não"})
        for x in neg:
            resumo_neg.append({"gravação": nome, **x})

    pares = []
    for alt, nor in [("consulta_02_dispneia", "consulta_02_dispneia_normal"),
                     ("consulta_03_fadiga", "consulta_03_fadiga_normal")]:
        c = comparar(res[alt]["acustica"]["geral"], res[nor]["acustica"]["geral"])
        for k, v in c["medidas"].items():
            pares.append({"par": alt, "medida": NOMES.get(k, k), "alterada": v["valor"], "normal": v["referência"],
                          "diferença": (f"{v['diferença_dB']:+.1f} dB" if "diferença_dB" in v
                                        else f"{v['diferença_%']:+.0f}%")})
    tabs = {k: pd.DataFrame(v) for k, v in [("wer", resumo_wer), ("entidades", resumo_ent),
                                            ("sentimento", resumo_sent), ("voz", resumo_voz),
                                            ("alertas", resumo_al), ("negacao", resumo_neg), ("pares", pares)]}
    for k, t in tabs.items():
        t.to_csv(saida / f"resumo_{k}.csv", index=False)
    partes = [
        "# Consultas encenadas: resumo do pipeline de áudio",
        "Gerado por `src/consultas.py`. O autor leu os dois papéis dos roteiros de "
        "`reports/roteiros_consultas.md`; as gravações ficam fora do git. Demonstração, sem valor clínico.",
        "## Transcrição (Azure Speech to Text pt-BR) — WER contra o roteiro",
        "Números por extenso convertidos para algarismos nos dois lados; pontuação e maiúsculas ignoradas.",
        md_tabela(tabs["wer"], floatfmt=".3f"),
        "## Entidades (Text Analytics for Health) contra o gabarito",
        "Escopo `paciente`: só turnos do paciente e itens ditos por ele. Escopo `consulta inteira`: pares "
        "pergunta do médico + resposta do paciente, todos os itens (inclusive os acrescentados ao gabarito, "
        "marcados no código). Precisão sobre entidades das categorias sintoma, diagnóstico, medicamento, "
        "dose, frequência e exame.",
        md_tabela(tabs["entidades"], floatfmt=".2f"),
        "### Negação",
        md_tabela(tabs["negacao"]),
        "## Sentimento (turnos do paciente)",
        md_tabela(tabs["sentimento"], floatfmt=".2f"),
        "## Medidas vocais do paciente",
        md_tabela(tabs["voz"], floatfmt=".2f"),
        "### Pares (mesmo texto, voz alterada × normal)",
        md_tabela(tabs["pares"], floatfmt=".2f"),
        "## Alertas",
        md_tabela(tabs["alertas"]),
    ]
    if lista:
        partes.insert(2, "**Variante:** Speech to Text com lista de frases (phrase list) de "
                         f"{len(lista)} medicamentos comuns, que inclui os 7 dos roteiros (otimista).")
    (saida / "resumo.md").write_text("\n\n".join(partes) + "\n", encoding="utf-8")
    with pd.option_context("display.width", 250, "display.max_columns", 30, "display.max_colwidth", 120):
        for k, t in tabs.items():
            print(f"\n== {k}")
            print(t.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
