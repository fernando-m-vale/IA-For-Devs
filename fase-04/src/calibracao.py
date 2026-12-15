"""Experimento: calibração por paciente na classificação de repetições (REHAB24-6).

Para cada pessoa e exercício, as 3 primeiras repetições CORRETAS em ordem temporal
(vídeo, quadro inicial) simulam a 1ª sessão supervisionada e viram a referência do
paciente; elas saem do conjunto de teste. Medidas calibradas: para cada medida,
(x − mediana da calibração) / max(1,4826 × MAD da calibração, piso), com piso = 25% do
desvio-padrão da medida nas repetições de TREINO da dobra.

Variantes, todas com o mesmo conjunto de teste (sem as repetições de calibração) e
validação LOSO por pessoa, Random Forest balanceado:
  a) só medidas populacionais (as atuais)   b) só calibradas   c) ambas.
Pessoas com < 3 repetições corretas no exercício ficam fora do experimento naquele
exercício (não há como calibrá-las), nas três variantes.

Saídas: outputs/video/calibracao.md, data/processed/rehab24_previsoes_calibradas.parquet
e rehab24_calibracao_referencia.parquet (mediana/MAD da calibração por pessoa, para o
relatório automático).

Uso: poetry run python src/calibracao.py
"""

from __future__ import annotations

import sys

import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.model_selection import LeaveOneGroupOut

from classificar_repeticoes import MODELOS, PROC, REHAB, SAIDA, metricas
from eda_style import md_tabela

sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)

N_CALIB = 3
PREFIXOS = ("amp_", "min_", "max_", "vel_", "jerk_", "assim_", "alt_", "desc_", "duracao")


def carregar() -> tuple[pd.DataFrame, list[str]]:
    seg = pd.read_csv(REHAB / "Segmentation.csv", sep=";").rename(columns={"repetition_number": "repeticao"})
    med = pd.read_parquet(PROC / "rehab24_medidas.parquet")
    prev = pd.read_parquet(PROC / "rehab24_previsoes.parquet")[["video_id", "repeticao"]]
    y = med[med.fonte == "yolo"].merge(prev, on=["video_id", "repeticao"])  # mesmas repetições da 2.10
    y = y.drop(columns=["exercise_subtype"], errors="ignore").merge(
        seg[["video_id", "repeticao", "first_frame", "exercise_subtype"]], on=["video_id", "repeticao"])
    feats = [c for c in y.columns if c.startswith(PREFIXOS)]
    y = y.sort_values(["exercise_id", "person_id", "video_id", "first_frame"]).reset_index(drop=True)
    # calibração = 3 primeiras corretas da pessoa no exercício, em ordem temporal
    y["calib"] = False
    for _, g in y.groupby(["exercise_id", "person_id"]):
        corr = g.index[g.correctness == 1][:N_CALIB]
        if len(corr) == N_CALIB:
            y.loc[corr, "calib"] = True
    ok = y.groupby(["exercise_id", "person_id"]).calib.transform("sum") == N_CALIB
    return y[ok].reset_index(drop=True), feats, y[~ok].groupby("exercise_id").person_id.unique()


def referencia(g: pd.DataFrame, feats: list[str]) -> tuple[pd.Series, pd.Series]:
    c = g.loc[g.calib, feats]
    med = c.median()
    return med, 1.4826 * (c - med).abs().median()


def calibradas(d: pd.DataFrame, feats: list[str], piso: pd.Series) -> pd.DataFrame:
    """Medidas calibradas de todas as repetições de d, pessoa a pessoa."""
    out = pd.DataFrame(index=d.index, columns=[f"cal_{f}" for f in feats], dtype=float)
    for _, g in d.groupby("person_id"):
        med, mad = referencia(g, feats)
        den = np.maximum(mad, piso).clip(lower=1e-6)
        out.loc[g.index] = ((g[feats] - med) / den).values
    return out


def avaliar_exercicio(d: pd.DataFrame, feats: list[str]):
    """LOSO; devolve probabilidades fora da dobra por variante (só nas repetições de teste)."""
    y, grupos = d.correctness.values, d.person_id.values
    p = {v: np.full(len(d), np.nan) for v in ("a", "b", "c")}
    for tr, te in LeaveOneGroupOut().split(d, y, grupos):
        tr = tr[~d.calib.values[tr]]  # calibração das pessoas de treino também fica fora do treino
        te = te[~d.calib.values[te]]
        piso = 0.25 * d.iloc[tr][feats].std()
        cal = calibradas(d, feats, piso)
        X = {"a": d[feats].values, "b": cal.values, "c": np.hstack([d[feats].values, cal.values])}
        for v, Xv in X.items():
            m = clone(MODELOS["RF"]).fit(Xv[tr].astype(float), y[tr])
            p[v][te] = m.predict_proba(Xv[te].astype(float))[:, list(m.classes_).index(0)]
    return p


def vies_de_sessao(prev: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Testa se o ganho vem de proximidade temporal com a calibração (mesma sessão).
    1) acurácia nas repetições do MESMO vídeo da calibração × de OUTROS vídeos da pessoa;
    2) falso alarme nas corretas logo após a calibração × corretas mais tardias."""
    from sklearn.metrics import balanced_accuracy_score

    seg = pd.read_csv(REHAB / "Segmentation.csv", sep=";").rename(columns={"repetition_number": "repeticao"})
    p = prev.merge(seg[["video_id", "repeticao", "first_frame"]], on=["video_id", "repeticao"])
    p = p.sort_values(["exercise_id", "person_id", "video_id", "first_frame"])
    vids = p[p.calib].groupby(["exercise_id", "person_id"]).video_id.agg(set)
    p["mesmo_video"] = [v in vids.get((e, q), set()) for v, e, q in zip(p.video_id, p.exercise_id, p.person_id)]
    p["ordem"] = p.groupby(["exercise_id", "person_id"]).cumcount()
    p["inc_antes"] = p.groupby(["exercise_id", "person_id"]).correctness.transform(
        lambda c: (c == 0).cumsum().shift(fill_value=0))
    t = p[~p.calib]
    l1 = []
    for nome, d in [("mesmo vídeo da calibração (mesma sessão)", t[t.mesmo_video]),
                    ("outros vídeos da pessoa (outra sessão)", t[~t.mesmo_video])]:
        lin = {"repetições de teste": nome, "n": len(d), "incorretas": int((d.correctness == 0).sum())}
        for v, rot in [("p_a", "a)"), ("p_b", "b)"), ("p_c", "c)")]:
            lin[f"acurácia bal. {rot}"] = balanced_accuracy_score(d.correctness == 0, d[v] >= 0.5)
        l1.append(lin)
    c = t[t.correctness == 1].copy()
    c["grupo"] = np.where(c.inc_antes > 0, "corretas depois de incorretas",
                          np.where(c.ordem <= 5, "corretas logo após a calibração (posições 4–6)",
                                   "corretas posteriores, sem incorretas antes"))
    l2 = c.groupby("grupo").apply(lambda d: pd.Series({
        "n": len(d), **{f"falso alarme {rot}": (d[v] >= 0.5).mean() for v, rot in
                        [("p_a", "a)"), ("p_b", "b)"), ("p_c", "c)")]}}), include_groups=False).reset_index()
    return pd.DataFrame(l1), l2


def main():
    d_all, feats, excluidos = carregar()
    linhas, prevs = [], []
    for e, d in d_all.groupby("exercise_id"):
        d = d.reset_index(drop=True)
        p = avaliar_exercicio(d, feats)
        te = ~d.calib.values
        y = d.correctness.values[te]
        for v, nome in [("a", "a) populacionais"), ("b", "b) calibradas"), ("c", "c) ambas")]:
            m = metricas(y, p[v][te])
            linhas.append({"exercício": f"Ex{e}", "variante": nome, "pessoas": d.person_id.nunique(),
                           "teste (rep.)": int(te.sum()), "incorretas no teste": int((y == 0).sum()), **m})
        prevs.append(d[["video_id", "repeticao", "exercise_id", "person_id", "correctness", "lights_on", "calib"]]
                     .assign(p_a=p["a"], p_b=p["b"], p_c=p["c"]))
        print(f"Ex{e}: {d.person_id.nunique()} pessoas, {int(te.sum())} repetições de teste")
    res = pd.DataFrame(linhas)
    prev = pd.concat(prevs, ignore_index=True)
    prev.to_parquet(PROC / "rehab24_previsoes_calibradas.parquet", index=False)

    # referência de cada pessoa (para o relatório): mediana e MAD das 3 de calibração
    refs = []
    for (e, pid), g in d_all.groupby(["exercise_id", "person_id"]):
        med, mad = referencia(g, feats)
        refs.append(pd.concat([med.add_prefix("med_"), mad.add_prefix("mad_")]).to_frame().T.assign(
            exercise_id=e, person_id=pid))
    pd.concat(refs, ignore_index=True).to_parquet(PROC / "rehab24_calibracao_referencia.parquet", index=False)

    tab = res.pivot_table(index="exercício", columns="variante", values=["acurácia bal.", "recall incorreta"])
    tab.columns = [f"{m} {v}" for m, v in tab.columns]
    medias = res.groupby("variante")[["acurácia bal.", "recall incorreta", "F1 incorreta", "AUC"]].mean()

    pm = prev[prev.video_id == "PM_119"].sort_values("repeticao")
    pm_tab = pd.DataFrame({
        "rep": pm.repeticao, "fisioterapeuta": pm.correctness.map({1: "correta", 0: "incorreta"}),
        "uso": np.where(pm.calib, "calibração", "teste"),
        "P(inc) a) pop.": pm.p_a, "P(inc) b) calib.": pm.p_b, "P(inc) c) ambas": pm.p_c})
    acerto = lambda col: ((pm.loc[~pm.calib, col] >= 0.5) == (pm.loc[~pm.calib, "correctness"] == 0)).mean()  # noqa: E731

    sessao, posicao = vies_de_sessao(prev)
    melhor = medias["acurácia bal."].idxmax()
    adota = melhor != "a) populacionais"
    partes = [
        "# Calibração por paciente (REHAB24-6, LOSO por pessoa)",
        f"Calibração = as {N_CALIB} primeiras repetições CORRETAS da pessoa no exercício, em ordem temporal "
        "(simula a 1ª sessão supervisionada); saem do teste nas três variantes. Medidas calibradas = desvio "
        "robusto em relação à mediana da calibração ((x − mediana) / max(1,4826 × MAD, piso), piso = 25% do "
        "desvio-padrão da medida no treino da dobra). As repetições de calibração das pessoas de treino também "
        "ficam fora do treino. Random Forest balanceado, limiar 0,5.",
        "Fora do experimento (menos de 3 repetições corretas no exercício): " + "; ".join(
            f"Ex{e}: pessoas {', '.join(map(str, sorted(v)))}" for e, v in excluidos.items()) + ".",
        "Atenção ao protocolo do dataset: em quase todos os vídeos as corretas vêm antes das incorretas, "
        "então a calibração costuma ser as 3 primeiras repetições do vídeo e o teste fica com proporção maior "
        "de incorretas. Medidas calibradas podem captar também deriva ao longo da sessão (fadiga, aquecimento), "
        "não só a técnica.",
        "## Por exercício", md_tabela(tab, ".2f", index=True),
        "## Média dos 6 exercícios", md_tabela(medias, ".3f", index=True),
        "## Todas as métricas", md_tabela(res, ".2f"),
        "## Viés de sessão: de onde vem o ganho",
        "No dataset as corretas vêm antes das incorretas; medidas calibradas podem estar captando "
        "\"distância das primeiras repetições do vídeo\". Dois testes:",
        md_tabela(sessao, ".2f"), md_tabela(posicao, ".2f"),
        "Leitura: o ganho está nas repetições da MESMA sessão da calibração; em outros vídeos da pessoa "
        "(outra sessão; só quem tem mais de um vídeo no exercício, n pequeno) as calibradas não ajudam. Nas "
        "corretas, a queda do falso alarme se concentra logo após a calibração. Protocolo coerente com os "
        "dados: calibrar no início de CADA sessão (3 repetições supervisionadas), não uma vez para sempre.",
        "## PM_119 (pessoa 9, Ex3): antes e depois",
        md_tabela(pm_tab, ".2f"),
        f"Acerto nas repetições de teste do PM_119: a) {acerto('p_a'):.0%}, b) {acerto('p_b'):.0%}, "
        f"c) {acerto('p_c'):.0%}.",
        f"## Decisão\n\nMaior acurácia balanceada média: **{melhor}**. " + (
            "Adotada no relatório automático: previsão da variante escolhida e explicação comparando também "
            "com a calibração do paciente. Ver abaixo a ressalva de sessão: o ganho vem das repetições da mesma "
            "sessão da calibração, então o protocolo é calibrar no início de CADA sessão." if adota else
            "As medidas calibradas não melhoraram a média; o relatório continua com as populacionais."),
    ]
    (SAIDA / "calibracao.md").write_text("\n\n".join(partes) + "\n", encoding="utf-8")
    print("\n\n".join(partes))


if __name__ == "__main__":
    main()
