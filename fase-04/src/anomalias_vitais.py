"""Anomalias em sinais vitais (MIMIC-IV Demo): NEWS2, z robusto do próprio paciente e
Isolation Forest, todos causais (src/anomalias.py).

1. Séries horárias por estadia de UTI: em cada hora, o último valor medido nela (sem olhar adiante).
2. Separação por PACIENTE: treino (Isolation Forest), validação (limiares) e teste.
3. Avaliação A: anomalias injetadas nas estadias de validação e teste (queda de SpO2, taquicardia,
   hipotensão, deriva lenta da PA, febre). Recall, falsos alarmes por paciente-dia e atraso.
4. Avaliação B (exploratória): alarmes em dados reais seguidos de início de vasopressor ou de
   antibiótico novo nas 6 h seguintes, contra a taxa basal.

Saídas: outputs/anomalias/ (tabelas e figuras). Uso: poetry run python src/anomalias_vitais.py
"""

import json
import sys
import time

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import anomalias as an
from eda_style import RAIZ, RAW, SERIES, TEXTO_2, md_tabela

R = RAW / "mimic-iv-demo"
SAIDA = RAIZ / "outputs" / "anomalias"
PROC = RAIZ / "data" / "processed"
ITENS = {"FC": [220045], "FR": [220210, 224690], "SpO2": [220277], "PAS": [220179, 220050],
         "PAD": [220180, 220051], "PAM": [220181, 220052], "Temp": [223761, 223762]}
PLAUSIVEL = {"FC": (20, 250), "FR": (3, 70), "SpO2": (50, 100), "PAS": (40, 260),
             "PAD": (15, 180), "PAM": (25, 200), "Temp": (30, 43)}
GCS = {220739: "olhos", 223900: "verbal", 223901: "motor"}
O2_DISP, O2_FLUXO, FIO2 = 226732, 223834, 223835
VASOPRESSORES = {221906: "norepinefrina", 221289: "epinefrina", 221749: "fenilefrina",
                 222315: "vasopressina", 221662: "dopamina"}
SEMENTE = 0
AQUEC_H = 36          # injeções só depois de 36 h (aquecimento do z robusto: janela de 24 h)
TIPOS = {
    # tipo: (duração em h, função(valores, horas desde o início) -> valores alterados)
    "queda de SpO2": (3, {"SpO2": lambda x, d: np.maximum(x - 10, 70)}),
    "taquicardia": (4, {"FC": lambda x, d: x + 40}),
    "hipotensão": (4, {"PAS": lambda x, d: x - 35, "PAM": lambda x, d: x - 25, "PAD": lambda x, d: x - 20}),
    "deriva lenta da PA": (24, {"PAS": lambda x, d: x - 1.5 * (d + 1), "PAM": lambda x, d: x - 1.0 * (d + 1),
                                "PAD": lambda x, d: x - 0.75 * (d + 1)}),
    "febre": (8, {"Temp": lambda x, d: x + 1.8}),
}
GRADE = {"news2_nivel": ["médio", "alto"], "z": [3.0, 4.0, 5.0, 6.0],
         "floresta_pct": [97.5, 99.0, 99.5, 99.9]}
FA_MAX_DIA = 1.0      # critério de escolha dos limiares na validação
CAMADAS = ["NEWS2", "z", "IF", "qualquer", "2 camadas"]


# ================================================================ dados

def carregar() -> tuple[pd.DataFrame, pd.DataFrame]:
    """(medidas por estadia/hora/sinal, estadias). Hora h = medidas em (h-1, h] desde a entrada."""
    stays = pd.read_csv(R / "icu/icustays.csv.gz", parse_dates=["intime", "outtime"])
    ids = {i: v for v, l in ITENS.items() for i in l}
    usar = set(ids) | set(GCS) | {O2_DISP, O2_FLUXO, FIO2}
    ce = pd.read_csv(R / "icu/chartevents.csv.gz", usecols=["stay_id", "charttime", "itemid", "value", "valuenum"],
                     parse_dates=["charttime"])
    ce = ce[ce.itemid.isin(usar)].merge(stays[["stay_id", "intime"]], on="stay_id")
    ce["hora"] = np.ceil((ce.charttime - ce.intime).dt.total_seconds() / 3600).astype(int).clip(lower=1)
    ce = ce.sort_values(["stay_id", "charttime"])

    v = ce[ce.itemid.isin(ids)].dropna(subset=["valuenum"]).copy()
    v["sinal"] = v.itemid.map(ids)
    f = v.itemid == 223761
    v.loc[f, "valuenum"] = (v.loc[f, "valuenum"] - 32) * 5 / 9
    lo = v.sinal.map(lambda s: PLAUSIVEL[s][0])
    hi = v.sinal.map(lambda s: PLAUSIVEL[s][1])
    n0 = len(v)
    v = v[(v.valuenum >= lo) & (v.valuenum <= hi)]
    print(f"vitais: {n0 - len(v)} de {n0} medidas implausíveis descartadas")
    v = v.groupby(["stay_id", "hora", "sinal"]).valuenum.last().reset_index()

    g = ce[ce.itemid.isin(GCS)].dropna(subset=["valuenum"])
    g = g.pivot_table(index=["stay_id", "charttime", "hora"], columns="itemid", values="valuenum").dropna()
    g["alerta"] = (g[220739] >= 4) & (g[223900] >= 5) & (g[223901] >= 6)
    g = g.reset_index().groupby(["stay_id", "hora"]).alerta.last().reset_index()
    g = g.assign(sinal="alerta", valuenum=g.alerta.astype(float)).drop(columns="alerta")

    o = ce[ce.itemid.isin([O2_DISP, O2_FLUXO, FIO2])].copy()
    o["o2"] = np.where(o.itemid == O2_DISP, ~o.value.fillna("None").isin(["None", "Room Air", "Room air"]),
                       np.where(o.itemid == O2_FLUXO, o.valuenum.fillna(0) > 0, o.valuenum.fillna(21) > 21))
    o = o.groupby(["stay_id", "hora"]).o2.max().reset_index()
    o = o.assign(sinal="o2", valuenum=o.o2.astype(float)).drop(columns="o2")
    med = pd.concat([v, g, o], ignore_index=True)
    return med, stays


def horas_por_estadia(med: pd.DataFrame) -> dict[int, dict[int, dict]]:
    """{stay: {hora: {sinal: valor}}} com as horas de 1 até a última medida."""
    out = {}
    for stay, g in med.groupby("stay_id"):
        d = {}
        for h, s, x in zip(g.hora, g.sinal, g.valuenum):
            d.setdefault(int(h), {})[s] = bool(x) if s in ("alerta", "o2") else float(x)
        out[int(stay)] = {h: d.get(h, {}) for h in range(1, max(d) + 1)}
    return out


def separar(stays: pd.DataFrame) -> dict[int, str]:
    pac = np.array(sorted(stays.subject_id.unique()))
    rng = np.random.default_rng(SEMENTE)
    rng.shuffle(pac)
    n = len(pac)
    grupo = {p: ("treino" if i < n // 2 else "validação" if i < 3 * n // 4 else "teste") for i, p in enumerate(pac)}
    return {int(s): grupo[p] for s, p in zip(stays.stay_id, stays.subject_id)}


# ================================================================ execução incremental

def bruto(horas: dict[int, dict], floresta) -> pd.DataFrame:
    """Roda o MonitorVitais hora a hora e guarda as pontuações brutas (nível NEWS2, |z| máximo,
    pontuação da Isolation Forest). A floresta não tem estado, então pontuar o lote de vetores
    vigentes de uma vez dá o mesmo resultado que pontuar hora a hora (ver tests/test_anomalias.py)."""
    mon = an.MonitorVitais(an.Limiares(news2_nivel="médio", z=np.inf, floresta=None), None)
    linhas, X = [], []
    for h in sorted(horas):
        r = mon.atualizar(float(h), horas[h])
        X.append([np.nan if mon._vigente(float(h), k) is None else mon._vigente(float(h), k) for k in an.VITAIS])
        linhas.append({"hora": h, "news2": r["news2"], "nivel": an.NIVEL_ORD[r["nivel"]], "zmax": r["zmax"],
                       "sinal_z": r["sinal_z"]})
    out = pd.DataFrame(linhas)
    out["floresta"] = floresta.pontuar(np.array(X, dtype=float)) if floresta is not None else np.nan
    return out


def vigentes(horas: dict[int, dict]) -> np.ndarray:
    """Vetores (último valor válido) usados pela Isolation Forest, hora a hora."""
    mon = an.MonitorVitais(an.Limiares(), None)
    X = []
    for h in sorted(horas):
        mon.atualizar(float(h), horas[h])
        X.append([np.nan if mon._vigente(float(h), k) is None else mon._vigente(float(h), k) for k in an.VITAIS])
    return np.array(X, dtype=float)


def alarmes(b: pd.DataFrame, lim: an.Limiares) -> pd.DataFrame:
    """Mesmas regras do MonitorVitais (estado + borda de subida), aplicadas às pontuações brutas."""
    est_n = np.where(b.nivel >= an.NIVEL_ORD[lim.news2_nivel], b.nivel, 0)
    est_z = (b.zmax.fillna(0) >= lim.z).values
    est_f = (b.floresta.fillna(-np.inf) >= lim.floresta).values if lim.floresta is not None else np.zeros(len(b), bool)
    dois = ((est_n > 0).astype(int) + est_z + est_f) >= 2

    def borda(e):
        e = np.asarray(e)
        ant = np.r_[0, e[:-1]]
        return e > ant

    out = pd.DataFrame({"hora": b.hora.values, "NEWS2": borda(est_n), "z": borda(est_z), "IF": borda(est_f),
                        "2 camadas": borda(dois)})
    out["qualquer"] = out.NEWS2 | out.z | out.IF
    return out


# ================================================================ injeção

def injetar(horas: dict[int, dict], tipo: str, t0: int) -> dict[int, dict]:
    dur, mud = TIPOS[tipo]
    novo = {h: dict(m) for h, m in horas.items()}
    for h in range(t0, t0 + dur):
        for s, fn in mud.items():
            if h in novo and s in novo[h]:
                novo[h][s] = float(fn(np.array(novo[h][s]), h - t0))
    return novo


def sorteios(horas_estadias: dict, estadias: list[int], rng) -> list[dict]:
    """Uma injeção de cada tipo por estadia, em hora sorteada depois do aquecimento, com pelo menos
    uma medida do sinal afetado na janela."""
    out = []
    for s in estadias:
        hs = horas_estadias[s]
        H = max(hs)
        for tipo, (dur, mud) in TIPOS.items():
            cand = [t for t in range(AQUEC_H, H - dur - 1)
                    if any(sig in hs.get(h, {}) for h in range(t, t + dur) for sig in mud)]
            if cand:
                out.append({"stay_id": s, "tipo": tipo, "t0": int(rng.choice(cand)), "dur": dur})
    return out


# ================================================================ avaliação A

def metricas(brutos_orig: dict, brutos_inj: dict, injs: list[dict], lim: an.Limiares) -> tuple[pd.DataFrame, pd.DataFrame]:
    al_orig = {s: alarmes(b, lim) for s, b in brutos_orig.items()}
    det = []
    for i, inj in enumerate(injs):
        a = alarmes(brutos_inj[i], lim)
        o = al_orig[inj["stay_id"]]
        jan = (a.hora >= inj["t0"]) & (a.hora <= inj["t0"] + inj["dur"])
        for c in CAMADAS:
            ev = a.hora[jan & a[c]]
            acaso = bool((o[c] & jan).any())
            det.append({"tipo": inj["tipo"], "camada": c, "detectou": len(ev) > 0,
                        "atraso_h": float(ev.min() - inj["t0"]) if len(ev) else np.nan, "acaso": acaso})
    det = pd.DataFrame(det)
    fa = []
    for s, a in al_orig.items():
        dias = (a.hora.max() - 1) / 24
        for c in CAMADAS:
            fa.append({"stay_id": s, "camada": c, "alarmes": int(a[c].iloc[1:].sum()), "dias": dias})
    fa = pd.DataFrame(fa)
    return det, fa


def resumo(det: pd.DataFrame, fa: pd.DataFrame) -> pd.DataFrame:
    f = fa.groupby("camada").agg(alarmes=("alarmes", "sum"), dias=("dias", "sum"))
    f["falsos alarmes / paciente-dia"] = f.alarmes / f.dias
    r = det.groupby("camada").agg(recall=("detectou", "mean"), acaso=("acaso", "mean"),
                                  atraso_mediano_h=("atraso_h", "median"))
    out = r.join(f[["falsos alarmes / paciente-dia"]]).reindex(CAMADAS)
    return out


def escolher(val_brutos_o, val_brutos_i, val_inj, cortes_if) -> tuple[an.Limiares, pd.DataFrame]:
    """Por camada: maior recall com <= FA_MAX_DIA falsos alarmes/paciente-dia na validação
    (se nenhum valor atende, o de menor taxa)."""
    linhas = []
    for camada, valores in [("NEWS2", GRADE["news2_nivel"]), ("z", GRADE["z"]), ("IF", GRADE["floresta_pct"])]:
        for v in valores:
            lim = an.Limiares(news2_nivel=v if camada == "NEWS2" else "alto",
                              z=v if camada == "z" else np.inf,
                              floresta=cortes_if[v] if camada == "IF" else np.inf)
            det, fa = metricas(val_brutos_o, val_brutos_i, val_inj, lim)
            rr = resumo(det, fa).loc[camada]
            linhas.append({"camada": camada, "limiar": v, "recall": rr.recall,
                           "falsos alarmes / paciente-dia": rr["falsos alarmes / paciente-dia"],
                           "atraso_mediano_h": rr.atraso_mediano_h})
    g = pd.DataFrame(linhas)
    esc = {}
    for camada, gg in g.groupby("camada"):
        ok = gg[gg["falsos alarmes / paciente-dia"] <= FA_MAX_DIA]
        esc[camada] = (ok.sort_values(["recall", "falsos alarmes / paciente-dia"], ascending=[False, True]).iloc[0]
                       if len(ok) else gg.sort_values("falsos alarmes / paciente-dia").iloc[0]).limiar
    g["escolhido"] = [esc[c] == v for c, v in zip(g.camada, g.limiar)]
    return an.Limiares(news2_nivel=esc["NEWS2"], z=float(esc["z"]), floresta=cortes_if[esc["IF"]]), g


# ================================================================ avaliação B

def desfechos(stays: pd.DataFrame) -> dict[int, dict[str, list[int]]]:
    """Horas de início de vasopressor (sem vasopressor nas 6 h anteriores) e de antibiótico IV novo."""
    ie = pd.read_csv(R / "icu/inputevents.csv.gz", usecols=["stay_id", "starttime", "endtime", "itemid",
                                                            "ordercategoryname"], parse_dates=["starttime", "endtime"])
    ie = ie.merge(stays[["stay_id", "intime"]], on="stay_id")
    ie["hora"] = np.ceil((ie.starttime - ie.intime).dt.total_seconds() / 3600).astype(int).clip(lower=1)
    out = {int(s): {"vasopressor": [], "antibiótico": []} for s in stays.stay_id}
    vp = ie[ie.itemid.isin(VASOPRESSORES)].sort_values("starttime")
    for s, g in vp.groupby("stay_id"):
        fim_ant = None
        for ini, fim, h in zip(g.starttime, g.endtime, g.hora):
            if fim_ant is None or ini - fim_ant > pd.Timedelta(hours=6):
                out[int(s)]["vasopressor"].append(int(h))
            fim_ant = fim if fim_ant is None else max(fim_ant, fim)
    ab = ie[ie.ordercategoryname.fillna("").str.startswith("08-Antibiotics")]
    ab = ab.sort_values("starttime").drop_duplicates(["stay_id", "itemid"])
    for s, g in ab.groupby("stay_id"):
        out[int(s)]["antibiótico"] = sorted(set(int(h) for h in g.hora))
    return out


def avaliacao_b(brutos: dict, lim: an.Limiares, eventos: dict, camadas_estadias: dict) -> pd.DataFrame:
    linhas = []
    for c in CAMADAS:
        for desf in ["vasopressor", "antibiótico", "qualquer um"]:
            n_al = n_al_seg = n_h = n_h_seg = 0
            pac = 0
            for s in camadas_estadias[c]:
                a = alarmes(brutos[s], lim)
                ev = (eventos[s]["vasopressor"] + eventos[s]["antibiótico"] if desf == "qualquer um"
                      else eventos[s][desf])
                ev = np.array(ev)
                seg = np.array([bool(((ev > h) & (ev <= h + 6)).any()) for h in a.hora])
                al = a[c].values.copy()
                al[0] = False
                n_al += al.sum()
                n_al_seg += (al & seg).sum()
                n_h += len(a) - 1
                n_h_seg += seg[1:].sum()
                pac += 1
            p_al = n_al_seg / n_al if n_al else np.nan
            p_b = n_h_seg / n_h
            linhas.append({"camada": c, "desfecho": desf, "estadias": pac, "alarmes": int(n_al),
                           "seguidos em 6 h": int(n_al_seg), "% após alarme": 100 * p_al,
                           "% basal (todas as horas)": 100 * p_b, "razão": p_al / p_b if p_b else np.nan})
    return pd.DataFrame(linhas)


# ================================================================ figuras

def figura(horas, b, a, titulo, caminho, janela=None, eventos=None, sinais=("FC", "PAS", "SpO2", "Temp")):
    from matplotlib.lines import Line2D
    fig, axs = plt.subplots(len(sinais) + 1, 1, figsize=(9, 1.45 * len(sinais) + 1.6), sharex=True,
                            gridspec_kw={"height_ratios": [1] * len(sinais) + [0.8]})
    nomes = {"FC": "FC (bpm)", "PAS": "PAS (mmHg)", "SpO2": "SpO2 (%)", "Temp": "Temp (°C)", "FR": "FR (irpm)"}
    for ax, s in zip(axs, sinais):
        hs = [h for h in sorted(horas) if s in horas[h]]
        ax.plot(hs, [horas[h][s] for h in hs], color=SERIES[0], linewidth=1.6, marker="o", markersize=2.5)
        ax.set_ylabel(nomes[s], fontsize=8)
        if janela:
            ax.axvspan(janela[0] - 0.5, janela[1] - 0.5, color="#e6e6e6", zorder=0)
        if eventos:
            for h in eventos:
                ax.axvline(h, color=TEXTO_2, linewidth=1, linestyle="--")
    ax = axs[-1]
    camadas = ["NEWS2", "z", "IF"]
    for k, c in enumerate(camadas):
        hs = a.hora[a[c]]
        ax.scatter(hs, [k] * len(hs), marker="v", s=46, color=SERIES[k + 1], edgecolor="white", linewidth=1.5, zorder=3)
    ax.set_yticks(range(3), ["NEWS2", "z robusto", "Isol. Forest"], fontsize=8)
    ax.set_ylim(-0.6, 2.6)
    ax.invert_yaxis()
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("horas desde a entrada na UTI")
    if janela:
        ax.axvspan(janela[0] - 0.5, janela[1] - 0.5, color="#e6e6e6", zorder=0)
    leg = [Line2D([], [], marker="v", linestyle="", color=SERIES[k + 1], label=f"alarme {c}")
           for k, c in enumerate(["NEWS2", "z robusto", "Isolation Forest"])]
    if janela:
        from matplotlib.patches import Patch
        leg.append(Patch(color="#e6e6e6", label="anomalia injetada"))
    if eventos:
        leg.append(Line2D([], [], color=TEXTO_2, linestyle="--", label="início de vasopressor/antibiótico"))
    axs[0].legend(handles=leg, loc="lower left", bbox_to_anchor=(0, 1.02), ncol=len(leg), fontsize=7.5)
    fig.suptitle(titulo, x=0.01, y=1.0, ha="left", fontsize=11, fontweight="bold")
    fig.tight_layout()
    fig.savefig(caminho)
    plt.close(fig)


# ================================================================ main

def main():
    sys.stdout.reconfigure(encoding="utf-8")
    SAIDA.mkdir(parents=True, exist_ok=True)
    t0 = time.perf_counter()
    med, stays = carregar()
    horas = horas_por_estadia(med)
    grupo = separar(stays)
    grupo = {s: g for s, g in grupo.items() if s in horas}
    por_grupo = {g: [s for s, gg in grupo.items() if gg == g] for g in ["treino", "validação", "teste"]}
    pac = stays.set_index("stay_id").subject_id
    print({g: f"{len(v)} estadias / {pac.loc[v].nunique()} pacientes" for g, v in por_grupo.items()})

    # cobertura dos componentes do NEWS2
    cob = {}
    for s in horas:
        mon = an.MonitorVitais(an.Limiares(), None)
        for h in sorted(horas[s]):
            r = mon.atualizar(float(h), horas[s][h])
            for k in ["FR", "SpO2", "O2", "PAS", "FC", "consciência", "Temp"]:
                cob.setdefault(k, []).append(k not in r["ausentes"])
            cob.setdefault("não alerta", []).append(r["componentes"].get("consciência") == 3)
            cob.setdefault("O2 suplementar", []).append(r["componentes"].get("O2") == 2)
    cobertura = pd.Series({k: 100 * np.mean(v) for k, v in cob.items()}).round(1)
    print("cobertura (% das horas):", cobertura.to_dict())

    # Isolation Forest: treino
    Xtr = np.vstack([vigentes(horas[s]) for s in por_grupo["treino"]])
    floresta = an.FlorestaIsolamento().treinar(Xtr)
    sc_tr = floresta.pontuar(Xtr)
    cortes_if = {p: float(np.percentile(sc_tr, p)) for p in GRADE["floresta_pct"]}
    print(f"Isolation Forest: {len(Xtr):,} horas de treino; {(time.perf_counter() - t0):.0f} s")

    rng = np.random.default_rng(SEMENTE)
    res = {}
    for g in ["validação", "teste"]:
        est = por_grupo[g]
        injs = sorteios(horas, est, rng)
        b_o = {s: bruto(horas[s], floresta) for s in est}
        b_i = [bruto(injetar(horas[i["stay_id"]], i["tipo"], i["t0"]), floresta) for i in injs]
        res[g] = (b_o, b_i, injs)
        print(f"{g}: {len(est)} estadias, {len(injs)} injeções; {(time.perf_counter() - t0):.0f} s", flush=True)

    lim, grade = escolher(*res["validação"], cortes_if)
    pct_if = next(p for p, v in cortes_if.items() if v == lim.floresta)
    print(f"limiares escolhidos: NEWS2 >= {lim.news2_nivel}, |z| >= {lim.z}, IF >= p{pct_if}")

    b_o, b_i, injs = res["teste"]
    det, fa = metricas(b_o, b_i, injs, lim)
    tab = resumo(det, fa)
    por_tipo = det.pivot_table(index="tipo", columns="camada", values="detectou", aggfunc="mean")[CAMADAS]
    atraso_tipo = det.pivot_table(index="tipo", columns="camada", values="atraso_h", aggfunc="median")[CAMADAS]
    n_tipo = det[det.camada == "NEWS2"].groupby("tipo").size()
    print(tab.round(3))
    print(por_tipo.round(2))

    # avaliação B: NEWS2 e z em todas as estadias; IF (e combinações) só fora do treino
    ev = desfechos(stays)
    todas = {s: bruto(horas[s], floresta) for s in horas}
    fora_treino = por_grupo["validação"] + por_grupo["teste"]
    camadas_est = {"NEWS2": list(horas), "z": list(horas), "IF": fora_treino, "qualquer": fora_treino,
                   "2 camadas": fora_treino}
    tab_b = avaliacao_b(todas, lim, ev, camadas_est)
    n_ev = {k: sum(len(v[k]) for v in ev.values()) for k in ["vasopressor", "antibiótico"]}
    print(tab_b.round(2))

    # figuras: duas injeções do teste e um caso real
    exemplos = []
    for tipo in ["hipotensão", "deriva lenta da PA"]:
        cand = [(i, x) for i, x in enumerate(injs) if x["tipo"] == tipo]
        i, x = cand[0]
        hs_inj = injetar(horas[x["stay_id"]], tipo, x["t0"])
        a = alarmes(b_i[i], lim)
        nome = f"exemplo_{'hipotensao' if tipo == 'hipotensão' else 'deriva_pa'}.png"
        figura(hs_inj, b_i[i], a, f"Estadia {x['stay_id']} (teste) com {tipo} injetada na hora {x['t0']}",
               SAIDA / nome, janela=(x["t0"], x["t0"] + x["dur"]))
        exemplos.append(nome)
    # caso real: estadia fora do treino com alarme seguido de vasopressor
    melhor = None
    for s in fora_treino:
        a = alarmes(todas[s], lim)
        vps = ev[s]["vasopressor"]
        hit = [h for h in a.hora[a.qualquer] if any(h < v <= h + 6 for v in vps)]
        if hit and 24 <= max(horas[s]) <= 24 * 6:
            melhor = s
            break
    if melhor:
        a = alarmes(todas[melhor], lim)
        figura(horas[melhor], todas[melhor], a, f"Estadia {melhor} (dados reais): alarmes e início de tratamento",
               SAIDA / "exemplo_real.png", eventos=ev[melhor]["vasopressor"] + ev[melhor]["antibiótico"])
        exemplos.append("exemplo_real.png")

    # tabelas
    grade.to_csv(SAIDA / "vitais_grade_validacao.csv", index=False)
    det.to_csv(SAIDA / "vitais_deteccoes_teste.csv", index=False)
    tab.to_csv(SAIDA / "vitais_por_camada.csv")
    tab_b.to_csv(SAIDA / "vitais_avaliacao_b.csv", index=False)
    json.dump({"news2_nivel": lim.news2_nivel, "z": lim.z, "floresta": lim.floresta, "floresta_pct": pct_if},
              open(SAIDA / "vitais_limiares.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    import joblib
    PROC.mkdir(parents=True, exist_ok=True)
    joblib.dump(floresta, PROC / "mimic_floresta.joblib")

    partes = [
        "# Anomalias em sinais vitais (MIMIC-IV Demo)",
        f"Gerado por `src/anomalias_vitais.py`. Séries horárias por estadia de UTI; detectores causais e "
        f"incrementais (`src/anomalias.py`). Separação por paciente: "
        + ", ".join(f"{g} {len(v)} estadias ({pac.loc[v].nunique()} pacientes)" for g, v in por_grupo.items()) + ".",
        "## Cobertura dos componentes do NEWS2 (% das horas com valor vigente)",
        md_tabela(cobertura.to_frame("% das horas"), floatfmt=".1f", index=True),
        "## Limiares escolhidos na validação",
        f"Critério: maior recall médio com ≤ {FA_MAX_DIA:g} falso alarme por paciente-dia na validação. "
        f"Escolhidos: NEWS2 a partir do nível **{lim.news2_nivel}**, |z| ≥ **{lim.z:g}**, Isolation Forest ≥ "
        f"percentil **{pct_if:g}** das horas de treino.",
        md_tabela(grade, floatfmt=".3f"),
        "## Avaliação A — teste (anomalias injetadas)",
        f"{len(injs)} injeções em {len(por_grupo['teste'])} estadias de teste (uma de cada tipo por estadia, "
        f"depois de {AQUEC_H} h). Detecção = alarme (borda de subida) entre o início e o fim da anomalia. "
        "`acaso` = fração das mesmas janelas com alarme na estadia SEM injeção. Falsos alarmes = todos os "
        "alarmes nas estadias de teste sem injeção, por paciente-dia (limite superior: inclui eventos reais).",
        md_tabela(tab, floatfmt=".2f", index=True),
        "### Recall por tipo de anomalia",
        md_tabela(por_tipo.assign(n=n_tipo), floatfmt=".2f", index=True),
        "### Atraso mediano (h) por tipo",
        md_tabela(atraso_tipo, floatfmt=".1f", index=True),
        "## Avaliação B — exploratória (dados reais)",
        f"Início de vasopressor (sem vasopressor nas 6 h anteriores) ou antibiótico IV novo (`inputevents`) "
        f"nas 6 h seguintes a um alarme, contra a fração de todas as horas seguidas de um início. "
        f"Total de inícios: {n_ev['vasopressor']} de vasopressor e {n_ev['antibiótico']} de antibiótico. "
        "Amostra pequena; sem ajuste para gravidade de base.",
        md_tabela(tab_b, floatfmt=".2f"),
        "## Figuras",
        *[f"![{e}]({e})" for e in exemplos],
    ]
    (SAIDA / "sinais_vitais.md").write_text("\n\n".join(partes) + "\n", encoding="utf-8")
    print(f"pronto em {(time.perf_counter() - t0) / 60:.1f} min")


if __name__ == "__main__":
    main()
