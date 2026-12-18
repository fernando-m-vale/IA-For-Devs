"""Fusão multimodal por paciente (Etapa 5).

Estado por paciente, sempre consultável: nível atual + evidências ativas (modalidade, horário,
origem, validade) + medicamentos ativos + regras cruzadas que estão valendo.

Níveis: nenhum < observação < alerta < urgente. ALERTA NOVO só quando o nível SOBE para
"alerta" ou "urgente" (subir para "observação" muda o estado, mas não notifica ninguém).

Evidências por modalidade (validade em horas simuladas):
  - sinais vitais: estado "2 camadas" = alerta; 1 camada = observação (ajuste da Etapa 5).
                   Nível = o maior das últimas 2 h (histerese contra liga-desliga).
  - SpO2 alterada: NEWS2 de SpO2 = 3 (SpO2 <= 91%) ou z robusto de SpO2 acima do limiar (2 h).
  - prescrição:    "casa decimal" = alerta; "fora da faixa"/"mudança >=3x" = observação (24 h).
  - consulta:      nível da Etapa 3 + sintomas (CUIs não negados) do paciente (24 h).
  - vídeo/queda:   níveis da Etapa 2: um sensor ("verificar") = alerta; vídeo E acelerômetro = urgente (24 h).
  - fisioterapia:  >= metade das repetições avaliadas incorretas = observação (24 h).

Regras cruzadas:
  R1 sintoma cardíaco (palpitação/edema, áudio) + trastuzumabe/antraciclina ativos -> alerta
  R2 queda (vídeo/acelerômetro) + anticoagulante ativo -> urgente
  R3 dispneia (áudio) + SpO2 alterada (sinais vitais) -> um nível acima do maior dos dois
"""

import re
import time
from collections import deque
from dataclasses import asdict, dataclass, field

NIVEIS = ["nenhum", "observação", "alerta", "urgente"]
ORD = {n: i for i, n in enumerate(NIVEIS)}
VALIDADE_H = {"vitais": 2.0, "spo2": 2.0, "prescrição": 24.0, "consulta": 24.0, "queda": 24.0,
              "fisioterapia": 24.0}

# UMLS (mesmos CUIs das regras da Etapa 3, src/consultas.py)
DISPNEIA = "C0013404"
PALPITACAO = "C0030252"
EDEMA = {"C0013604", "C0239340", "C0038999"}

ANTICOAGULANTE = re.compile(r"heparin|enoxaparin|dalteparin|warfarin|apixaban|rivaroxaban|edoxaban|dabigatran|"
                            r"fondaparinux|argatroban|bivalirudin", re.I)
NAO_ANTICOAGULANTE = re.compile(r"flush|priming|crrt|iabp", re.I)   # lavagem de cateter / circuito
CARDIOTOXICO = re.compile(r"trastuzumab|doxorubicin|daunorubicin|epirubicin|idarubicin|mitoxantrone", re.I)


def classe_medicamento(drug: str) -> str | None:
    if ANTICOAGULANTE.search(drug) and not NAO_ANTICOAGULANTE.search(drug):
        return "anticoagulante"
    if CARDIOTOXICO.search(drug):
        return "cardiotóxico (trastuzumabe/antraciclina)"
    return None


@dataclass
class Evidencia:
    id: str
    modalidade: str
    tipo: str
    nivel: str
    desde: float        # h simuladas (primeira vez que apareceu)
    ate: float          # h simuladas (validade)
    origem: str
    resumo: str
    evento: str
    dados: dict = field(default_factory=dict)


@dataclass
class Paciente:
    nome: str
    nivel: str = "nenhum"
    t: float = 0.0
    evidencias: dict = field(default_factory=dict)
    medicamentos: dict = field(default_factory=dict)
    regras: list = field(default_factory=list)
    alertas: list = field(default_factory=list)
    hist_vitais: deque = field(default_factory=deque)
    niveis: list = field(default_factory=list)     # (t, nível) a cada mudança


class Fusao:
    def __init__(self):
        self.pacientes: dict[str, Paciente] = {}

    # ------------------------------------------------------------ consulta do estado
    def estado(self, nome: str, t: float | None = None) -> dict:
        p = self.pacientes.setdefault(nome, Paciente(nome))
        if t is not None and t > p.t:
            self._expirar(p, t)
        return {"paciente": nome, "t": p.t, "nivel": p.nivel,
                "evidencias": [asdict(e) for e in sorted(p.evidencias.values(), key=lambda e: -ORD[e.nivel])],
                "medicamentos_ativos": [{k: v for k, v in m.items()} for m in p.medicamentos.values()
                                        if m["classe"]],
                "regras_ativas": p.regras, "alertas": len(p.alertas)}

    def _expirar(self, p: Paciente, t: float):
        for k in [k for k, e in p.evidencias.items() if e.ate < t]:
            del p.evidencias[k]
        for k in [k for k, m in p.medicamentos.items() if m["fim"] is not None and m["fim"] <= t]:
            del p.medicamentos[k]

    def _por(self, p: Paciente, ev, chave: str, modalidade: str, tipo: str, nivel: str, validade: float,
             resumo: str, dados=None):
        ant = p.evidencias.get(chave)
        p.evidencias[chave] = Evidencia(chave, modalidade, tipo, nivel, ant.desde if ant else ev.t,
                                        ev.t + validade, ev.origem, resumo, ev.id, dados or {})

    # ------------------------------------------------------------ eventos
    def processar(self, ev) -> list[dict]:
        p = self.pacientes.setdefault(ev.paciente, Paciente(ev.paciente))
        p.t = ev.t
        self._expirar(p, ev.t)
        getattr(self, "_" + {"sinais vitais": "vitais", "prescrição": "prescricao", "consulta": "consulta",
                             "vídeo": "video"}[ev.modalidade])(p, ev)
        p.regras = self._regras(p)
        candidatos = [(e.nivel, f"{e.modalidade}: {e.resumo}") for e in p.evidencias.values()]
        candidatos += [(r["nivel"], f"regra {r['regra']}: {r['motivo']}") for r in p.regras]
        nivel = max([n for n, _ in candidatos] + ["nenhum"], key=ORD.get)
        novos = []
        if ORD[nivel] > ORD[p.nivel] and ORD[nivel] >= ORD["alerta"]:
            motivos = [m for n, m in sorted(candidatos, key=lambda x: -ORD[x[0]]) if ORD[n] >= ORD["alerta"]]
            a = {"id": f"{ev.paciente}-alerta{len(p.alertas) + 1}", "paciente": ev.paciente, "t": ev.t,
                 "relogio": ev.relogio, "nivel": nivel, "nivel_anterior": p.nivel, "motivos": motivos,
                 "regras": [r["regra"] for r in p.regras if ORD[r["nivel"]] >= ORD["alerta"]],
                 "evento_gatilho": {"id": ev.id, "modalidade": ev.modalidade, "tipo": ev.tipo, "origem": ev.origem},
                 "evidencias": [asdict(e) for e in p.evidencias.values() if ORD[e.nivel] > 0],
                 "latencia_processamento_ms": round(1000 * (time.perf_counter() - ev.recebido_em), 2)
                 if ev.recebido_em else None}
            p.alertas.append(a)
            novos.append(a)
        if nivel != p.nivel:
            p.niveis.append((ev.t, nivel))
        p.nivel = nivel
        return novos

    def _vitais(self, p: Paciente, ev):
        d = ev.dados["deteccao"]
        p.hist_vitais.append((ev.t, d["nivel_vitais"]))
        while p.hist_vitais and p.hist_vitais[0][0] <= ev.t - VALIDADE_H["vitais"]:
            p.hist_vitais.popleft()
        nivel = max((n for _, n in p.hist_vitais), key=ORD.get)
        if d["nivel_vitais"] != "nenhum":
            est = d["estado"]
            camadas = [c for c, on in [("NEWS2", est["NEWS2"] > 0), ("z", est["z"]), ("IF", est["IF"])] if on]
            z = f", |z| {d['zmax']:.1f} em {d['sinal_z']}" if d["zmax"] is not None and est["z"] else ""
            resumo = (f"{len(camadas)} camada(s) em alarme ({', '.join(camadas)}); NEWS2 {d['news2']} "
                      f"({d['nivel']}){z}")
            self._por(p, ev, "vitais", "sinais vitais", "estado das camadas", nivel, VALIDADE_H["vitais"], resumo,
                      {"camadas": camadas, "news2": d["news2"]})
        elif "vitais" in p.evidencias:
            p.evidencias["vitais"].nivel = nivel
        if d["spo2_alterada"]:
            self._por(p, ev, "spo2", "sinais vitais", "SpO2 alterada", "observação", VALIDADE_H["spo2"],
                      f"SpO2 {d['spo2']:.0f}%", {"spo2": d["spo2"]})

    def _prescricao(self, p: Paciente, ev):
        d = ev.dados
        classe = classe_medicamento(d["drug"])
        if ev.tipo != "histórico (antes da UTI)":
            p.medicamentos[d["pharmacy_id"]] = {"drug": d["drug"], "dose": f"{d['dose']:g} {d['unidade']}",
                                                "via": d["via"], "inicio": d["t_ini"], "fim": d["t_fim"],
                                                "classe": classe, "inserida": d["inserida"], "evento": ev.id}
        det = d["deteccao"]
        if det["sinalizada"] and ev.tipo != "histórico (antes da UTI)":
            nivel = "alerta" if any(a["nível"] == "alto" for a in det["alertas"]) else "observação"
            self._por(p, ev, f"rx:{d['pharmacy_id']}", "prescrição", "dose", nivel, VALIDADE_H["prescrição"],
                      f"{d['drug']} {d['dose']:g} {d['unidade']} {d['via']}: "
                      + "; ".join(f"{a['regra']} ({a['motivo']})" for a in det["alertas"]))

    def _consulta(self, p: Paciente, ev):
        d = ev.dados
        al = d["alertas"]
        nivel = al["nível"] if al["nível"] in ORD else "nenhum"
        cuis = sorted({c["cui"] for c in d["conceitos"]})
        sint = sorted({c["texto"] for c in d["conceitos"] if c["categoria"] == "SymptomOrSign"})
        regras = "; ".join(f"{x['regra']}" for x in al["disparos"]) or "nenhuma regra da Etapa 3"
        resumo = f"{d['gravacao']}: nível {al['nível']} ({regras}); sintomas: {', '.join(sint) or '—'}"
        if al.get("reforço vocal"):
            resumo += "; voz alterada"
        por_cui = {}
        for c in d["conceitos"]:
            por_cui.setdefault(c["cui"], []).append(c["texto"])
        self._por(p, ev, "consulta", "consulta", "áudio", nivel, VALIDADE_H["consulta"], resumo,
                  {"cuis": cuis, "sintomas": sint, "textos_por_cui": por_cui})

    def _video(self, p: Paciente, ev):
        d = ev.dados
        if ev.tipo == "queda":
            nivel = "urgente" if d["nivel_etapa2"] == "urgente" else "alerta"
            self._por(p, ev, "queda", "vídeo", "queda", nivel, VALIDADE_H["queda"],
                      f"queda detectada por {' e '.join(d['sensores'])} ({d['video']}; nível da Etapa 2: "
                      f"{d['nivel_etapa2']})", {"sensores": d["sensores"]})
        else:
            inc = d["previstas_incorretas"]
            nivel = "observação" if d["avaliadas"] and inc / d["avaliadas"] >= 0.5 else "nenhum"
            self._por(p, ev, "fisioterapia", "vídeo", "fisioterapia", nivel, VALIDADE_H["fisioterapia"],
                      f"{d['video']}: {inc} de {d['avaliadas']} repetições avaliadas previstas incorretas")

    # ------------------------------------------------------------ regras cruzadas
    def _regras(self, p: Paciente) -> list[dict]:
        out = []
        ev = p.evidencias
        cons = ev.get("consulta")
        cuis = set(cons.dados.get("cuis", [])) if cons else set()
        meds = list(p.medicamentos.values())
        card = [m for m in meds if m["classe"] and m["classe"].startswith("cardiotóxico")]
        sint_card = cuis & ({PALPITACAO} | EDEMA)
        if sint_card and card:
            out.append({"regra": "R1 sintoma cardíaco + cardiotóxico", "nivel": "alerta",
                        "motivo": "sintoma cardíaco na consulta ("
                                  + ", ".join(sorted({t for c in sint_card for t in cons.dados["textos_por_cui"][c]}))
                                  + ") com "
                                  + ", ".join(m["drug"] + (" [inserido]" if m["inserida"] else "") for m in card)
                                  + " ativo"})
        anti = [m for m in meds if m["classe"] == "anticoagulante"]
        if "queda" in ev and anti:
            out.append({"regra": "R2 queda + anticoagulante", "nivel": "urgente",
                        "motivo": "queda com anticoagulante ativo (" + ", ".join(sorted({m["drug"] + " " + m["via"]
                                                                                       for m in anti}))
                                  + "): risco de sangramento"})
        if DISPNEIA in cuis and "spo2" in ev:
            base = max([cons.nivel, ev["vitais"].nivel if "vitais" in ev else "nenhum", "observação"], key=ORD.get)
            nivel = NIVEIS[min(ORD[base] + 1, ORD["urgente"])]
            out.append({"regra": "R3 dispneia + SpO2", "nivel": nivel,
                        "motivo": f"dispneia relatada na consulta e {ev['spo2'].resumo} nos sinais vitais "
                                  f"(sobe de {base} para {nivel})"})
        return out
