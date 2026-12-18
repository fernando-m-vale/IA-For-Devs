"""Escolha das estadias dos pacientes integrados (COMPOSIÇÕES) e gravação de
data/processed/pacientes_integrados.yaml.

Cada paciente integrado junta uma estadia REAL do MIMIC-IV Demo (sinais vitais + prescrições) com
gravações e vídeos de OUTRAS pessoas (consultas encenadas pelo autor, UR Fall, REHAB24-6). Não são
pacientes reais. As estadias são escolhidas por critérios objetivos, rodando cada candidata só com
os dados reais pelo simulador + fusão (sem consulta e sem vídeo):

  A deterioração respiratória: primeira hora h* >= 36 com sinais vitais em ALERTA (2 camadas) e SpO2
    alterada, sem SpO2 alterada nas 8 h anteriores e sem nenhum alerta da fusão antes de h*.
    Consulta 02 (dispneia) em h* - 4 h. Simulação até h* + 24 h (a estadia escolhida é longa).
  B cardiotoxicidade: estadia sem nenhum alerta da fusão com os dados reais (estável), >= 36 h.
    Trastuzumabe INSERIDO na hora 4; consulta 03 (fadiga, palpitação, edema) na hora 30.
  C queda: heparina (não flush) ou enoxaparina reais ativas; sem alerta da fusão antes da queda.
    fall-01 duas horas depois do início do anticoagulante (mínimo 6 h).
  D controle: outra estadia estável. Consulta 01 (lombalgia) na hora 12; fisioterapia PM_000
    (todas as repetições corretas) na hora 20.

Cada composição usa um paciente MIMIC (subject_id) diferente das outras.
Preferência: estadias de TESTE da separação da Etapa 4 (a Isolation Forest e as faixas de dose não
as viram); entre as que atendem, a mais curta (simulação mais rápida), desempate pelo stay_id.

Uso: poetry run python src/pacientes_integrados.py
"""

import sys

import pandas as pd
import yaml

import simulador as sm
from anomalias_vitais import separar
from eda_style import md_tabela
from fusao import Fusao, classe_medicamento

GRUPOS = ["teste", "validação"]


def rodar_real(stay: int) -> dict:
    """Simula a estadia só com dados reais e resume o que interessa para os critérios."""
    cfg = {"estadia": {"stay_id": stay}}
    sim = sm.Simulador("X", cfg)
    fus = Fusao()
    al, spo2, vit_alerta, rx_flag, anti = [], [], [], 0, []
    for e in sim.eventos():
        al += fus.processar(e)
        if e.modalidade == "sinais vitais":
            d = e.dados["deteccao"]
            if d["spo2_alterada"]:
                spo2.append(e.t)
            if d["nivel_vitais"] == "alerta":
                vit_alerta.append(e.t)
        elif e.modalidade == "prescrição" and e.tipo != "histórico (antes da UTI)":
            rx_flag += e.dados["deteccao"]["sinalizada"]
            if classe_medicamento(e.dados["drug"]) == "anticoagulante":
                anti.append((e.dados["t_ini"], e.dados["t_fim"], e.dados["drug"], e.dados["via"]))
    horas = max(e.t for e in sim.eventos_brutos if e.modalidade == "sinais vitais")
    return {"stay_id": stay, "subject_id": int(sim.estadia.subject_id), "hadm_id": int(sim.estadia.hadm_id),
            "horas": horas, "alertas": [(a["t"], a["nivel"]) for a in al], "spo2": spo2, "vit_alerta": vit_alerta,
            "rx_sinalizadas": rx_flag, "anticoagulantes": anti}


def criterio_a(r):
    for h in r["vit_alerta"]:
        if h >= 36 and h in r["spo2"] and not any(h - 8 <= s < h for s in r["spo2"]) \
                and not any(t < h for t, _ in r["alertas"]):
            return h
    return None


def criterio_c(r):
    for ini, fim, drug, via in sorted(r["anticoagulantes"]):
        h = max(6.0, round(max(ini, 0) + 2))
        if (fim is None or fim > h + 1) and h < r["horas"] - 6 and not any(t < h + 1 for t, _ in r["alertas"]):
            return h, f"{drug} {via}"
    return None


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    horas, stays = sm.vitais_mimic()
    grupo = separar(stays)
    cand = [s for g in GRUPOS for s in sorted(horas) if grupo.get(s) == g]
    res = []
    for s in cand:
        r = rodar_real(s)
        r["grupo"] = grupo[s]
        r["A_h"] = criterio_a(r)
        c = criterio_c(r)
        r["C_h"], r["C_anticoag"] = (c if c else (None, None))
        r["estavel"] = not r["alertas"] and r["horas"] >= 36
        res.append(r)
        print(f"{s} ({grupo[s]}): {r['horas']:.0f} h, {len(r['alertas'])} alertas reais, "
              f"{r['rx_sinalizadas']} rx sinalizadas, A={r['A_h']}, C={r['C_h']}, estável={r['estavel']}", flush=True)
    df = pd.DataFrame(res)
    df["ordem_grupo"] = df.grupo.map({g: i for i, g in enumerate(GRUPOS)})
    df = df.sort_values(["ordem_grupo", "horas", "stay_id"])

    usados = set()      # pacientes MIMIC (subject_id) distintos entre as composições (Etapa 5b)

    def pega(mask):
        d = df[mask & ~df.subject_id.isin(usados)]
        if not len(d):
            raise SystemExit("nenhuma estadia atende ao critério com paciente MIMIC ainda não usado")
        usados.add(int(d.iloc[0].subject_id))
        return d.iloc[0]

    a = pega(df.A_h.notna())
    c = pega(df.C_h.notna())
    b = pega(df.estavel)
    d = pega(df.estavel)

    def est(r):
        return {"stay_id": int(r.stay_id), "subject_id": int(r.subject_id), "hadm_id": int(r.hadm_id),
                "grupo_etapa4": r.grupo, "horas": float(r.horas)}

    ha, hc = float(a.A_h), float(c.C_h)
    cfg = {
        "aviso": "COMPOSIÇÕES para demonstração: cada paciente junta uma estadia real do MIMIC-IV Demo com "
                 "gravações encenadas pelo autor e vídeos de outras pessoas (UR Fall, REHAB24-6). Não são "
                 "pacientes reais nem casos clínicos.",
        "pacientes": {
            "A": {"nome": "A — deterioração respiratória", "composicao": True, "estadia": est(a),
                  "criterio": f"primeira hora (>= 36) com sinais vitais em alerta (2 camadas) e SpO2 alterada: "
                              f"h* = {ha:g}; sem SpO2 alterada nas 8 h anteriores e sem alerta antes de h*",
                  "ate_h": ha + 24,
                  "nota_janela": f"estadia de {a.horas:g} h; simulada até h* + 24 h. Depois disso ela tem "
                                 f"{sum(t > ha + 24 for t, _ in a.alertas)} alertas reais (fora da demonstração)",
                  "consultas": [{"gravacao": "consulta_02_dispneia", "hora": ha - 4}],
                  "videos": [], "prescricoes_inseridas": [],
                  "gabarito": {"alertas": [
                      {"nivel": "alerta", "regra": "consulta (dispneia + febre)", "de_h": ha - 4, "ate_h": ha - 3.9,
                       "evento_referencia": "fim da consulta 02", "ref_h": None},
                      {"nivel": "urgente", "regra": "R3 dispneia + SpO2", "de_h": ha, "ate_h": ha + 1,
                       "evento_referencia": "primeira hora com SpO2 alterada (dado real)", "ref_h": ha}]}},
            "B": {"nome": "B — cardiotoxicidade", "composicao": True, "estadia": est(b),
                  "criterio": "estadia estável: nenhum alerta da fusão com os dados reais (sinais vitais e "
                              "prescrições), >= 36 h",
                  "consultas": [{"gravacao": "consulta_03_fadiga", "hora": 30.0}],
                  "videos": [],
                  "prescricoes_inseridas": [{"hora": 4.0, "drug": "Trastuzumab", "dose": 420, "unidade": "mg",
                                             "via": "IV", "duracao_h": 504,
                                             "nota": "INSERIDA: dose de manutenção a cada 21 dias (6 mg/kg, 70 kg)"}],
                  "gabarito": {"alertas": [
                      {"nivel": "alerta", "regra": "R1 sintoma cardíaco + cardiotóxico", "de_h": 30.0, "ate_h": 30.1,
                       "evento_referencia": "fim da consulta 03", "ref_h": None}]}},
            "C": {"nome": "C — queda em uso de anticoagulante", "composicao": True, "estadia": est(c),
                  "criterio": f"anticoagulante real ativo ({c.C_anticoag}); queda 2 h após o início (mínimo "
                              f"6 h): hora {hc:g}; sem alerta da fusão antes da queda",
                  "consultas": [], "prescricoes_inseridas": [],
                  "videos": [{"tipo": "queda", "fonte": "fall-01", "hora": hc}],
                  "gabarito": {"alertas": [
                      {"nivel": "urgente", "regra": "R2 queda + anticoagulante", "de_h": hc, "ate_h": hc + 0.1,
                       "evento_referencia": "início da queda no vídeo (rótulo 'caindo')", "ref_h": None}]}},
            "D": {"nome": "D — controle", "composicao": True, "estadia": est(d),
                  "criterio": "outra estadia estável (mesmo critério de B), de outro paciente MIMIC",
                  "consultas": [{"gravacao": "consulta_01_controle", "hora": 12.0}],
                  "videos": [{"tipo": "fisioterapia", "fonte": "PM_000", "hora": 20.0}],
                  "prescricoes_inseridas": [],
                  "gabarito": {"alertas": []}},
        },
    }
    sm.CONFIG.write_text("# Gerado por src/pacientes_integrados.py (escolha das estadias e gabarito).\n" + yaml.safe_dump(cfg, allow_unicode=True, sort_keys=False, width=110), encoding="utf-8")

    tab = df.assign(alertas_reais=df.alertas.map(len), primeiro_alerta=df.alertas.map(
        lambda a: f"{a[0][0]:g} h ({a[0][1]})" if a else "—"), horas_alerta_vitais=df.vit_alerta.map(len),
        horas_spo2=df.spo2.map(len), anticoag=df.anticoagulantes.map(lambda x: len(x)))
    cols = ["stay_id", "grupo", "horas", "alertas_reais", "primeiro_alerta", "horas_alerta_vitais", "horas_spo2",
            "rx_sinalizadas", "anticoag", "A_h", "C_h", "estavel"]
    escolha = pd.DataFrame([{"paciente": k, "stay_id": v["estadia"]["stay_id"], "grupo": v["estadia"]["grupo_etapa4"],
                             "horas": v["estadia"]["horas"], "critério": v["criterio"]}
                            for k, v in cfg["pacientes"].items()])
    partes = [
        "# Escolha das estadias dos pacientes integrados",
        "Gerado por `src/pacientes_integrados.py`.",
        cfg["aviso"],
        "Cada estadia candidata (teste, depois validação) foi simulada só com os dados reais pelo simulador e "
        "pela fusão; `alertas_reais` = alertas (nível alerta ou urgente) que a fusão gera sem consulta e sem "
        "vídeo. Entre as que atendem ao critério, a mais curta.",
        "## Escolhidas", md_tabela(escolha),
        f"## Candidatas ({len(tab)})",
        f"Estáveis (nenhum alerta real, >= 36 h): {int(tab.estavel.sum())}; atendem A: {int(tab.A_h.notna().sum())}; "
        f"atendem C: {int(tab.C_h.notna().sum())}.",
        md_tabela(tab[cols], floatfmt=".0f"),
    ]
    sm.SAIDA.mkdir(parents=True, exist_ok=True)
    (sm.SAIDA / "escolha_estadias.md").write_text("\n\n".join(partes) + "\n", encoding="utf-8")
    print(escolha.to_string(index=False))


if __name__ == "__main__":
    main()
