"""Exploração do MIMIC-IV Demo: sinais vitais (icu/chartevents) e prescrições (hosp).

Saídas: outputs/eda/mimic_*.png, outputs/eda/mimic_tabelas.md,
        outputs/eda/mimic_estadias.csv (métricas por estadia e sinal vital).
Uso: poetry run python src/eda_mimic.py
"""

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from eda_style import CRITICO, EDA, RAW, SERIES, TEXTO_2, escrever_md, md_tabela, salvar

R = RAW / "mimic-iv-demo"

# Sinal vital -> itemids (não invasiva + invasiva somadas para PA; °F e °C para temperatura)
VITAIS = {
    "FC": [220045],
    "FR": [220210, 224690],
    "SpO2": [220277],
    "PAS": [220179, 220050],
    "PAD": [220180, 220051],
    "PAM": [220181, 220052],
    "Temp": [223761, 223762],
}
UNIDADE = {"FC": "bpm", "FR": "irpm", "SpO2": "%", "PAS": "mmHg", "PAD": "mmHg", "PAM": "mmHg", "Temp": "°C"}
# Faixas fisiologicamente plausíveis (fora disso = artefato/erro de digitação)
PLAUSIVEL = {"FC": (20, 250), "FR": (3, 70), "SpO2": (50, 100), "PAS": (40, 260),
             "PAD": (15, 180), "PAM": (25, 200), "Temp": (30, 43)}
# Faixas de alerta usuais em adultos (só para contar "eventos" por estadia)
ALERTA = {"FC": (50, 120), "FR": (8, 28), "SpO2": (90, 101), "PAS": (90, 180), "Temp": (35, 38.5)}
LACUNA_H = 2.0


def carregar_vitais() -> pd.DataFrame:
    item_para_vital = {i: v for v, ids in VITAIS.items() for i in ids}
    ce = pd.read_csv(R / "icu/chartevents.csv.gz",
                     usecols=["subject_id", "stay_id", "charttime", "itemid", "valuenum"],
                     parse_dates=["charttime"])
    ce = ce[ce.itemid.isin(item_para_vital)].dropna(subset=["valuenum"]).copy()
    ce["vital"] = ce.itemid.map(item_para_vital)
    f = ce.itemid == 223761
    ce.loc[f, "valuenum"] = (ce.loc[f, "valuenum"] - 32) * 5 / 9  # °F -> °C
    return ce


def metricas_por_estadia(ce: pd.DataFrame, stays: pd.DataFrame) -> pd.DataFrame:
    linhas = []
    for (stay, vital), g in ce.groupby(["stay_id", "vital"]):
        t = np.sort(g.charttime.unique())
        dt_h = np.diff(t).astype("timedelta64[s]").astype(float) / 3600
        linhas.append({
            "stay_id": stay, "vital": vital, "n": len(t),
            "intervalo_mediano_min": np.median(dt_h) * 60 if len(dt_h) else np.nan,
            "pct_lacunas_2h": 100 * np.mean(dt_h > LACUNA_H) if len(dt_h) else np.nan,
            "maior_lacuna_h": dt_h.max() if len(dt_h) else np.nan,
        })
    m = pd.DataFrame(linhas).merge(stays[["stay_id", "subject_id", "first_careunit", "los"]], on="stay_id")
    m["duracao_h"] = m.los * 24
    return m


def cobertura_horaria(ce: pd.DataFrame, stays: pd.DataFrame, vital: str = "FC") -> pd.Series:
    """Fração das horas da estadia com ao menos uma medição do sinal."""
    s = stays.set_index("stay_id")
    g = ce[ce.vital == vital]
    hora = ((g.charttime - g.stay_id.map(s.intime)).dt.total_seconds() // 3600)
    horas_com = hora.groupby(g.stay_id).nunique()
    total = np.ceil(s.los * 24).clip(lower=1)
    return (horas_com / total).reindex(s.index).fillna(0).clip(upper=1)


def eventos_alerta(ce: pd.DataFrame) -> pd.Series:
    n = pd.Series(0, index=pd.Index(ce.stay_id.unique(), name="stay_id"))
    for v, (lo, hi) in ALERTA.items():
        g = ce[ce.vital == v]
        fora = g[(g.valuenum < lo) | (g.valuenum >= hi)]
        n = n.add(fora.groupby("stay_id").size(), fill_value=0)
    return n.astype(int)


def secao_vitais(ce, stays, partes):
    m = metricas_por_estadia(ce, stays)
    m.to_csv(EDA / "mimic_estadias.csv", index=False)

    itens = []
    d_items = pd.read_csv(R / "icu/d_items.csv.gz").set_index("itemid")
    for v, ids in VITAIS.items():
        for i in ids:
            itens.append({"sinal": v, "itemid": i, "rótulo": d_items.loc[i, "label"],
                          "medições": int((ce.itemid == i).sum())})
    partes += ["## MIMIC-IV Demo: sinais vitais", "### itemids usados (icu/d_items)",
               md_tabela(pd.DataFrame(itens))]

    n_stays = stays.stay_id.nunique()
    resumo = []
    for v in VITAIS:
        g = m[m.vital == v]
        x = ce[ce.vital == v].valuenum
        lo, hi = PLAUSIVEL[v]
        resumo.append({
            "sinal": v, "estadias com dado": f"{len(g)}/{n_stays}",
            "medições (total)": int(g.n.sum()), "medições/estadia (mediana)": g.n.median(),
            "intervalo mediano (min)": g.intervalo_mediano_min.median(),
            "% intervalos > 2 h (mediana)": g.pct_lacunas_2h.median(),
            "valores implausíveis": int(((x < lo) | (x > hi)).sum()),
        })
    partes += ["### Medições por sinal vital (resumo das estadias de UTI)",
               f"{n_stays} estadias de UTI, {stays.subject_id.nunique()} pacientes; duração mediana "
               f"{stays.los.median() * 24:.0f} h (IQR {stays.los.quantile(.25) * 24:.0f}–"
               f"{stays.los.quantile(.75) * 24:.0f} h, máx. {stays.los.max():.1f} dias).",
               md_tabela(pd.DataFrame(resumo))]

    # Figura: % de estadias por faixa de intervalo mediano (barras 100% empilhadas,
    # rampa sequencial de azul porque as faixas são ordenadas)
    faixas = [(0, 59.5, "< 60 min"), (59.5, 60.5, "60 min (horário)"),
              (60.5, 180, "61–180 min"), (180, np.inf, "> 180 min")]
    rampa = ["#84b9f3", "#338ced", "#1b64be", "#0e3d7e"]
    ordem = list(VITAIS)
    fig, ax = plt.subplots(figsize=(7.5, 3.4))
    esquerda = np.zeros(len(ordem))
    for (lo, hi, rot), cor in zip(faixas, rampa):
        pct = np.array([100 * m[m.vital == v].intervalo_mediano_min.dropna().between(lo, hi, inclusive="left").mean()
                        for v in ordem])
        ax.barh(ordem, pct, left=esquerda, color=cor, height=0.65, label=rot, edgecolor="white", linewidth=2)
        for y, (x0, w) in enumerate(zip(esquerda, pct)):
            if w >= 8:
                ax.text(x0 + w / 2, y, f"{w:.0f}%", ha="center", va="center", fontsize=8,
                        color="white")
        esquerda += pct
    ax.invert_yaxis()
    ax.set_xlim(0, 100)
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("% das estadias de UTI")
    ax.legend(ncol=4, loc="lower left", bbox_to_anchor=(0, 1.0), handlelength=1)
    ax.set_title("Intervalo mediano entre medições, por estadia (140 estadias)", pad=24)
    salvar(fig, "mimic_intervalos_vitais.png")
    return m


def secao_candidatas(ce, stays, m, partes):
    cob = cobertura_horaria(ce, stays, "FC")
    eventos = eventos_alerta(ce)
    largo = m.pivot_table(index="stay_id", columns="vital", values="n", fill_value=0)
    lac = m.pivot_table(index="stay_id", columns="vital", values="pct_lacunas_2h")
    base = stays.set_index("stay_id")
    cand = pd.DataFrame({
        "subject_id": base.subject_id, "unidade": base.first_careunit,
        "duração (dias)": base.los, "cobertura FC/h (%)": 100 * cob,
        "sinais presentes": (largo[list(VITAIS)] > 0).sum(axis=1).reindex(base.index).fillna(0).astype(int),
        "medições FC": largo["FC"].reindex(base.index).fillna(0).astype(int),
        "% lacunas >2h FC": lac["FC"].reindex(base.index),
        "% lacunas >2h PAS": lac["PAS"].reindex(base.index),
        "eventos fora da faixa": eventos.reindex(base.index).fillna(0).astype(int),
    })
    boas = cand[(cand["sinais presentes"] == len(VITAIS)) & (cand["cobertura FC/h (%)"] >= 90)]
    top = boas.sort_values("duração (dias)", ascending=False).head(10)
    partes += [
        "### Candidatas ao simulador de tempo real",
        f"Critério: os 7 sinais presentes e FC registrada em ≥ 90% das horas da estadia. "
        f"{len(boas)} de {len(cand)} estadias atendem; as 10 mais longas:",
        md_tabela(top.reset_index().round(1)),
        "“Eventos fora da faixa”: medições com FC < 50 ou ≥ 120, FR < 8 ou ≥ 28, SpO2 < 90, "
        "PAS < 90 ou ≥ 180, Temp < 35 ou ≥ 38,5 °C (faixas usuais de adulto, só para indicar "
        "quanto material de alerta cada estadia oferece).",
    ]
    top.to_csv(EDA / "mimic_candidatas_simulador.csv")

    # Figura: sinais da candidata mais longa (pequenos múltiplos, um eixo por medida)
    stay = top.index[0]
    g = ce[ce.stay_id == stay]
    t0 = stays.set_index("stay_id").loc[stay, "intime"]
    sinais = ["FC", "PAS", "SpO2", "FR", "Temp"]
    fig, axs = plt.subplots(len(sinais), 1, figsize=(8, 7.5), sharex=True)
    for ax, v in zip(axs, sinais):
        s = g[g.vital == v].sort_values("charttime")
        h = (s.charttime - t0).dt.total_seconds() / 3600
        ax.plot(h, s.valuenum, color=SERIES[0], linewidth=1.2)
        if v in ALERTA:
            lo, hi = ALERTA[v]
            fora = (s.valuenum < lo) | (s.valuenum >= hi)
            ax.scatter(h[fora], s.valuenum[fora], s=12, color=CRITICO, zorder=3, label="fora da faixa")
        ax.set_ylabel(f"{v} ({UNIDADE[v]})")
    axs[0].legend(loc="upper right")
    axs[-1].set_xlabel("horas desde a admissão na UTI")
    axs[0].set_title(f"Estadia {stay}: {top.loc[stay, 'duração (dias)']:.1f} dias de sinais vitais")
    salvar(fig, "mimic_candidata_sinais.png")


def secao_prescricoes(partes):
    p = pd.read_csv(R / "hosp/prescriptions.csv.gz", parse_dates=["starttime", "stoptime"])
    p["droga"] = p.drug.str.strip().str.lower()
    por_pac = p.groupby("subject_id").size()
    por_int = p.groupby("hadm_id").size()
    partes += ["## MIMIC-IV Demo: prescrições (hosp/prescriptions)",
               f"{len(p):,} prescrições, {p.subject_id.nunique()} pacientes, {p.hadm_id.nunique()} internações, "
               f"{p.droga.nunique()} medicamentos distintos. "
               f"Por paciente: mediana {por_pac.median():.0f} (IQR {por_pac.quantile(.25):.0f}–"
               f"{por_pac.quantile(.75):.0f}, máx. {por_pac.max()}). "
               f"Por internação: mediana {por_int.median():.0f}, máx. {por_int.max()}. "
               f"{p.dose_val_rx.isna().sum()} linhas sem dose e "
               f"{p.dose_val_rx.astype(str).str.fullmatch(r'[\d.]+-[\d.]+').sum()} com dose em faixa "
               f"(ex.: “1-2”, “5-10”, típicas de uso “se necessário”); estas ficam fora da análise de "
               f"mudança de dose abaixo."]

    # Mudanças de dose: mesma internação + mesmo medicamento + mesma via, em ordem de início
    q = p.dropna(subset=["dose_val_rx", "starttime"]).copy()
    q["dose"] = pd.to_numeric(q.dose_val_rx.astype(str).str.replace(",", ""), errors="coerce")
    q["freq"] = q.doses_per_24_hrs.fillna(1)
    q["dose_dia"] = q.dose * q.freq
    q = q.dropna(subset=["dose"]).sort_values("starttime")
    chave = ["hadm_id", "droga", "route", "dose_unit_rx"]
    q["mudou"] = q.groupby(chave).dose_dia.diff().fillna(0).ne(0)
    q["sentido"] = np.sign(q.groupby(chave).dose_dia.diff())
    cursos = q.groupby(chave).agg(ordens=("dose", "size"), mudancas=("mudou", "sum"),
                                  aumentos=("sentido", lambda s: (s > 0).sum()),
                                  reducoes=("sentido", lambda s: (s < 0).sum()))
    multi = cursos[cursos.ordens >= 2]
    partes += [
        "### Mudanças de dose ao longo da internação",
        f"Agrupando por internação + medicamento + via + unidade e comparando a dose diária "
        f"(`dose_val_rx` × `doses_per_24_hrs`) entre prescrições consecutivas: "
        f"{len(cursos):,} cursos de tratamento, {len(multi):,} com ≥ 2 prescrições; destes, "
        f"{(multi.mudancas > 0).mean():.0%} têm ao menos uma mudança de dose "
        f"({int(multi.aumentos.sum())} aumentos, {int(multi.reducoes.sum())} reduções; "
        f"{(multi.mudancas > 0).groupby(level='hadm_id').any().mean():.0%} das internações com algum curso alterado).",
    ]
    top_mud = (multi.groupby(level="droga").agg(cursos=("ordens", "size"),
                                                cursos_com_mudanca=("mudancas", lambda s: (s > 0).sum()),
                                                mudancas=("mudancas", "sum"))
               .sort_values("mudancas", ascending=False).head(10))
    partes += ["Medicamentos com mais mudanças de dose:", md_tabela(top_mud.reset_index())]

    freq = (p.groupby("droga").agg(prescrições=("droga", "size"), pacientes=("subject_id", "nunique"))
            .sort_values("prescrições", ascending=False).head(15))
    partes += ["### Medicamentos mais frequentes", md_tabela(freq.reset_index())]

    fig, ax = plt.subplots(figsize=(7, 4.6))
    f = freq.iloc[::-1]
    ax.barh(f.index, f.prescrições, color=SERIES[0], height=0.7)
    for y, v in enumerate(f.prescrições):
        ax.text(v + 8, y, f"{v}", va="center", fontsize=8, color=TEXTO_2)
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("prescrições")
    ax.set_title("15 medicamentos mais prescritos (100 pacientes)")
    salvar(fig, "mimic_top_medicamentos.png")

    e = pd.read_csv(R / "hosp/emar.csv.gz", usecols=["subject_id", "event_txt"])
    ev = e.event_txt.value_counts().head(8)
    partes += ["### Administrações (hosp/emar)",
               f"{len(e):,} registros de administração em {e.subject_id.nunique()} pacientes. "
               "Eventos mais comuns:",
               md_tabela(ev.rename_axis("evento").rename("registros").reset_index()),
               "“Not Given” e “Hold Dose” indicam dose prescrita e não administrada: sinal possível "
               "para “alteração inesperada no tratamento”."]


def main():
    stays = pd.read_csv(R / "icu/icustays.csv.gz", parse_dates=["intime", "outtime"])
    ce = carregar_vitais()
    partes = []
    m = secao_vitais(ce, stays, partes)
    secao_candidatas(ce, stays, m, partes)
    secao_prescricoes(partes)
    escrever_md("mimic_tabelas.md", partes)


if __name__ == "__main__":
    main()
