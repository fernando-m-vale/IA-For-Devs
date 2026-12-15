"""Etapa 2b (REHAB24-6): seleção do paciente sem mocap, medidas por repetição,
classificação correta/incorreta por exercício, explicação por z-score.

Entradas: data/processed/rehab24_pose.parquet (pessoa escolhida pelo mocap, usada só
para medir a concordância e como teto) e rehab24_deteccoes.parquet (todas as detecções
dos quadros com > 1 pessoa). Saídas: tabelas em outputs/video/, medidas, previsões e
explicações em data/processed/.

Uso: poetry run python src/classificar_repeticoes.py
"""

from __future__ import annotations

import sys
import time
import warnings

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from sklearn.base import clone  # noqa: E402
from sklearn.ensemble import RandomForestClassifier  # noqa: E402
from sklearn.impute import SimpleImputer  # noqa: E402
from sklearn.linear_model import LogisticRegression  # noqa: E402
from sklearn.metrics import balanced_accuracy_score, f1_score, recall_score, roc_auc_score  # noqa: E402
from sklearn.model_selection import LeaveOneGroupOut, StratifiedKFold  # noqa: E402
from sklearn.pipeline import make_pipeline  # noqa: E402
from sklearn.preprocessing import StandardScaler  # noqa: E402

import repeticoes as rp  # noqa: E402
from eda_style import RAIZ, SERIES, md_tabela  # noqa: E402

warnings.filterwarnings("ignore", category=UserWarning)
sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)

PROC = RAIZ / "data" / "processed"
REHAB = RAIZ / "data" / "raw" / "rehab24-6"
SAIDA = RAIZ / "outputs" / "video"
MAX_BAIXA_CONF = 0.25  # descarta a repetição se > 25% dos (quadro, articulação) tiverem conf < 0,3
MIN_QUADROS = 5
VEL_IMPLAUSIVEL = 600.0  # graus/s: acima disso, na reabilitação, é salto/troca de keypoint


def cols(prefixo: str = "") -> tuple[list[str], list[str]]:
    return ([f"{prefixo}{k}_x" for k in rp.CORPO], [f"{prefixo}{k}_y" for k in rp.CORPO])


# ----------------------------------------------------------------------------- 1. seleção

def selecao_regra(base: pd.DataFrame, det: pd.DataFrame) -> pd.DataFrame:
    """Devolve um quadro por linha com os 17 keypoints da pessoa escolhida pela regra,
    a escolha do mocap (pessoa_id) e a da regra (det_regra)."""
    kx = [f"{k}_x" for k in rp.KP]
    ky = [f"{k}_y" for k in rp.KP]
    kc = [f"{k}_c" for k in rp.KP]
    saida = []
    for v, b in base.groupby("video_id", sort=True):
        d = det[det.video_id == v]
        dets = {}
        for q, g in d.groupby("quadro"):
            g = g.sort_values("det")
            xy = np.stack([g[kx].values, g[ky].values], axis=-1)
            ckp = np.array([rp.caixa_kp(xy[i], g[kc].values[i]) for i in range(len(g))])
            dets[q] = (g[["x1", "y1", "x2", "y2"]].values, ckp, g)
        unica = {}
        for r in b[b.n_pessoas == 1].itertuples():
            xy = np.array([[getattr(r, f"{k}_x"), getattr(r, f"{k}_y")] for k in rp.KP])
            unica[r.quadro] = rp.caixa_kp(xy, np.array([getattr(r, f"{k}_c") for k in rp.KP]))
        faltam = set(b.quadro[b.n_pessoas > 1]) - set(dets)
        if faltam:
            raise RuntimeError(f"{v}: {len(faltam)} quadros com > 1 pessoa sem detecções salvas "
                               "(rode extrair_pose.py rehab-multi)")
        escolha = rp.selecionar_video(list(b.quadro), {q: x[:2] for q, x in dets.items()}, unica)
        b = b.copy()
        b["det_regra"] = b.quadro.map(escolha)
        multi = b.n_pessoas > 1
        for idx in b.index[multi]:
            q, j = b.at[idx, "quadro"], b.at[idx, "det_regra"]
            g = dets[q][2]
            linha = g[g.det == j].iloc[0]
            b.loc[idx, kx + ky + kc] = linha[kx + ky + kc].values
        saida.append(b)
    return pd.concat(saida, ignore_index=True)


def concordancia(sel: pd.DataFrame) -> pd.DataFrame:
    sel = sel.assign(igual=sel.det_regra == sel.pessoa_id)
    rep = sel.groupby(["exercicio", "video_id", "repeticao"]).agg(
        todas=("igual", "all"), frac=("igual", "mean"), multi=("n_pessoas", lambda s: (s > 1).any()))

    def linha(g_q, g_r):
        m = g_q.n_pessoas > 1
        return {"quadros": len(g_q), "quadros com > 1 pessoa": int(m.sum()),
                "mesma pessoa, todos (%)": 100 * g_q.igual.mean(),
                "mesma pessoa, com > 1 pessoa (%)": 100 * g_q.igual[m].mean() if m.any() else np.nan,
                "repetições": len(g_r), "rep. 100% iguais (%)": 100 * g_r.todas.mean(),
                "rep. ≥ 90% iguais (%)": 100 * (g_r.frac >= 0.9).mean()}

    linhas = [{"exercício": f"Ex{e}", **linha(g, rep.loc[e])} for e, g in sel.groupby("exercicio")]
    linhas.append({"exercício": "**todos**", **linha(sel, rep)})
    return pd.DataFrame(linhas)


# ----------------------------------------------------------------------------- 2. medidas

def tabela_medidas(sel: pd.DataFrame, seg: pd.DataFrame, fonte: str) -> pd.DataFrame:
    """fonte = 'yolo' (keypoints da regra) ou 'mocap' (articulações equivalentes do mocap)."""
    pref = "mocap_" if fonte == "mocap" else ""
    cx, cy = cols(pref)
    linhas = []
    for (v, r), g in sel.groupby(["video_id", "repeticao"], sort=True):
        g = g.sort_values("quadro")
        xy = np.stack([g[cx].values, g[cy].values], axis=-1).astype(float)
        if fonte == "mocap":
            conf = np.where(np.isfinite(xy).all(-1), 1.0, 0.0)
        else:
            conf = g[[f"{k}_c" for k in rp.CORPO]].values.astype(float)
        baixa = float((conf < rp.CONF_MIN).mean())
        info = {"video_id": v, "repeticao": r, "quadros": len(g), "frac_baixa_conf": baixa}
        if len(g) < MIN_QUADROS or baixa > MAX_BAIXA_CONF:
            linhas.append({**info, "descartada": True})
            continue
        linhas.append({**info, "descartada": False, **rp.medidas(xy, conf)})
    m = pd.DataFrame(linhas)
    s = seg.rename(columns={"repetition_number": "repeticao"})[
        ["video_id", "repeticao", "exercise_id", "exercise_subtype", "person_id", "correctness", "lights_on",
         "mocap_erroneous"]]
    return m.merge(s, on=["video_id", "repeticao"], how="left")


# ----------------------------------------------------------------------------- 3. modelos

MODELOS = {
    "RF": make_pipeline(SimpleImputer(strategy="median"),
                        RandomForestClassifier(n_estimators=300, class_weight="balanced",
                                               min_samples_leaf=2, n_jobs=-1, random_state=0)),
    "LR": make_pipeline(SimpleImputer(strategy="median"), StandardScaler(),
                        LogisticRegression(class_weight="balanced", max_iter=5000)),
}


def oof(modelo, X: np.ndarray, y: np.ndarray, grupos: np.ndarray, esquema: str):
    """Probabilidade de INCORRETA fora da dobra, e as dobras usadas."""
    cv = (LeaveOneGroupOut().split(X, y, grupos) if esquema == "LOSO"
          else StratifiedKFold(5, shuffle=True, random_state=0).split(X, y))
    p = np.full(len(y), np.nan)
    dobras = []
    for tr, te in cv:
        m = clone(modelo).fit(X[tr], y[tr])
        p[te] = m.predict_proba(X[te])[:, list(m.classes_).index(0)]
        dobras.append((tr, te, m))
    return p, dobras


def metricas(y: np.ndarray, p_inc: np.ndarray) -> dict:
    inc = (y == 0).astype(int)
    prev = (p_inc >= 0.5).astype(int)
    return {"n": len(y), "acurácia bal.": balanced_accuracy_score(inc, prev),
            "F1 incorreta": f1_score(inc, prev, zero_division=0),
            "recall incorreta": recall_score(inc, prev, zero_division=0),
            "AUC": roc_auc_score(inc, p_inc) if 0 < inc.sum() < len(inc) else np.nan}


def importancia(dobras, X: np.ndarray, y: np.ndarray, nomes: list[str], repet: int = 3) -> pd.Series:
    """Permutation importance na validação LOSO: queda da AUC (OOF agrupada) ao embaralhar
    cada medida só nas repetições de teste de cada dobra."""
    rng = np.random.default_rng(0)
    inc = (y == 0).astype(int)

    def auc_oof(j=None):
        p = np.full(len(y), np.nan)
        for _, te, m in dobras:
            Xt = X[te].copy()
            if j is not None:
                Xt[:, j] = rng.permutation(Xt[:, j])
            p[te] = m.predict_proba(Xt)[:, list(m.classes_).index(0)]
        return roc_auc_score(inc, p)

    base = auc_oof()
    return pd.Series({n: base - np.mean([auc_oof(j) for _ in range(repet)]) for j, n in enumerate(nomes)})


def avaliar(med: dict[str, pd.DataFrame]):
    """med['yolo'] e med['mocap']: mesmas repetições (já filtradas)."""
    feats = [c for c in med["yolo"].columns if c not in
             {"video_id", "repeticao", "quadros", "frac_baixa_conf", "descartada", "exercise_id",
              "exercise_subtype", "person_id", "correctness", "lights_on", "mocap_erroneous", "fonte"}]
    resultados, por_luz, prev, imp = [], [], [], {}
    for e in sorted(med["yolo"].exercise_id.unique()):
        dy = med["yolo"][med["yolo"].exercise_id == e]
        dm = med["mocap"].set_index(["video_id", "repeticao"]).loc[
            dy.set_index(["video_id", "repeticao"]).index].reset_index()
        y, g = dy.correctness.values, dy.person_id.values
        t0 = time.perf_counter()
        for nome_m, modelo in MODELOS.items():
            for fonte, d, esquema in [("YOLO", dy, "KFold"), ("YOLO", dy, "LOSO"), ("mocap", dm, "LOSO")]:
                X = d[feats].values.astype(float)
                p, dobras = oof(modelo, X, y, g, esquema)
                resultados.append({"exercício": f"Ex{e}", "modelo": nome_m, "fonte": fonte,
                                   "validação": esquema, "pessoas": len(set(g)), **metricas(y, p)})
                if nome_m == "RF" and fonte == "YOLO" and esquema == "LOSO":
                    for luz in (1, 0):
                        mk = dy.lights_on.values == luz
                        if mk.sum():
                            por_luz.append({"exercício": f"Ex{e}", "luz": "acesa" if luz else "apagada",
                                            **metricas(y[mk], p[mk])})
                    prev.append(dy[["video_id", "repeticao", "exercise_id", "person_id", "correctness",
                                    "lights_on"]].assign(p_incorreta=p))
                    imp[e] = importancia(dobras, X, y, feats)
        print(f"Ex{e}: {len(dy)} repetições, {len(set(g))} pessoas, {time.perf_counter() - t0:.0f} s")
    return pd.DataFrame(resultados), pd.DataFrame(por_luz), pd.concat(prev), imp, feats


# ----------------------------------------------------------------------------- 4. explicação

def explicacoes(med: pd.DataFrame, feats: list[str]) -> pd.DataFrame:
    """Referência = corretas de OUTRAS pessoas no mesmo exercício E mesmo lado (subtipo: braço/perna
    direito ou esquerdo); piso do desvio = 25% do desvio-padrão da medida no exercício inteiro."""
    linhas = []
    sub = med.exercise_subtype.fillna("-")
    for e, d_ex in med.groupby("exercise_id"):
        piso = 0.25 * d_ex[feats].std()
        for _, d in d_ex.groupby(sub.loc[d_ex.index]):
            Z = rp.zscores(d[feats], d.person_id, d.correctness, piso)
            for i, r in d.iterrows():
                top = rp.principais_desvios(Z.loc[i])
                artefato = [c for c in feats if c.startswith("vel_") and r[c] > VEL_IMPLAUSIVEL]
                for t in top:  # velocidade angular implausível: troca E/D ou salto do keypoint
                    junta = t["medida"].split("_", 1)[1] if t["medida"].startswith(("vel_", "amp_", "min_", "max_", "jerk_")) else ""
                    if any(a.split("_", 1)[1] == junta for a in artefato):
                        t["frase"] += " (provável artefato de keypoint)"
                        t["artefato"] = True
                linhas.append({"video_id": r.video_id, "repeticao": r.repeticao,
                               "desvio_max": max(abs(t["z"]) for t in top) if top else np.nan,
                               "desvios": top})
    return pd.DataFrame(linhas)


def secao_explicacao(med_y: pd.DataFrame, prev: pd.DataFrame, feats: list[str], imp_tab: pd.DataFrame) -> list[str]:
    exp = explicacoes(med_y, feats)
    exp.to_json(PROC / "rehab24_explicacoes.json", orient="records", force_ascii=False, indent=1)
    ex = exp.merge(prev, on=["video_id", "repeticao"]).sort_values("desvio_max", ascending=False)
    exemplos = [f"- {r.video_id} rep {r.repeticao} (Ex{r.exercise_id}, fisio: "
                f"{'correta' if r.correctness else 'incorreta'}, P(incorreta) = {r.p_incorreta:.2f}): "
                + "; ".join(d["frase"] for d in r.desvios) for r in ex.head(5).itertuples()]
    mx = exp.desvio_max
    return ["## 4. Explicação",
            "z-score robusto (mediana e MAD) de cada medida contra as repetições CORRETAS do mesmo exercício e do "
            "mesmo lado (subtipo braço/perna D ou E) feitas por OUTRAS pessoas; a própria pessoa fica fora da "
            "referência. Piso do desvio: 25% do desvio-padrão da medida no exercício (evita z gigantes em "
            "articulações que quase não se movem nas corretas). As 3 maiores |z| viram frases; acima de 10 "
            "desvios o texto diz \"mais de 10\".",
            f"Maior |z| por repetição: mediana {mx.median():.1f}, p90 {mx.quantile(0.9):.1f}; "
            f"{100 * (mx > 10).mean():.1f}% das repetições têm algum desvio acima de 10. Velocidade angular de "
            f"pico acima de {VEL_IMPLAUSIVEL:.0f}°/s é fisicamente implausível nestes exercícios (troca E/D ou "
            "salto do keypoint): o desvio dessa articulação é marcado como \"provável artefato de keypoint\" "
            f"({int(exp.desvios.map(lambda ds: any(d.get('artefato') for d in ds)).sum())} repetições).",
            "Repetições mais desviantes:", "\n".join(exemplos),
            "### Medidas mais importantes por exercício (permutation importance, queda da AUC na validação LOSO)",
            md_tabela(imp_tab, index=True)]


# ----------------------------------------------------------------------------- figura

def figura(res: pd.DataFrame):
    r = res[res.modelo == "RF"]
    combos = [("YOLO", "KFold", "YOLO, KFold aleatório (vaza pessoa)"),
              ("YOLO", "LOSO", "YOLO, deixando 1 pessoa de fora"),
              ("mocap", "LOSO", "mocap, deixando 1 pessoa de fora (teto)")]
    ex = sorted(r["exercício"].unique())
    x = np.arange(len(ex))
    fig, ax = plt.subplots(figsize=(8, 3.4))
    for i, (f, v, nome) in enumerate(combos):
        vals = [r[(r["exercício"] == e) & (r.fonte == f) & (r["validação"] == v)]["acurácia bal."].iloc[0]
                for e in ex]
        ax.bar(x + (i - 1) * 0.27, vals, width=0.25, color=SERIES[i], label=nome)
    ax.axhline(0.5, color="#9c9c9c", linestyle="--", linewidth=1)
    ax.annotate("acaso", xy=(1, 0.5), xycoords=("axes fraction", "data"), xytext=(0, 3),
                textcoords="offset points", ha="right", va="bottom", fontsize=8, color="#666666")
    ax.set_xticks(x, ex)
    ax.set_ylim(0, 1)
    ax.set_ylabel("acurácia balanceada")
    ax.set_title("Correta × incorreta por exercício (Random Forest)", pad=34)
    ax.legend(loc="lower left", bbox_to_anchor=(0, 1.0), ncol=2)
    fig.savefig(SAIDA / "classificacao_por_exercicio.png")
    plt.close(fig)


# ----------------------------------------------------------------------------- main

def so_explicacao():
    """Refaz só a seção 4 a partir das medidas e previsões já salvas (sem retreinar)."""
    seg = pd.read_csv(REHAB / "Segmentation.csv", sep=";").rename(columns={"repetition_number": "repeticao"})
    med = pd.read_parquet(PROC / "rehab24_medidas.parquet")
    prev = pd.read_parquet(PROC / "rehab24_previsoes.parquet")
    y = med[med.fonte == "yolo"].drop(columns=["exercise_subtype"], errors="ignore").merge(
        seg[["video_id", "repeticao", "exercise_subtype"]], on=["video_id", "repeticao"])
    y = y.merge(prev[["video_id", "repeticao"]], on=["video_id", "repeticao"])  # mesmas repetições avaliadas
    feats = [c for c in y.columns if c.startswith(("amp_", "min_", "max_", "vel_", "jerk_", "assim_", "alt_",
                                                     "desc_", "duracao"))]
    imp = pd.read_csv(SAIDA / "importancia_permutacao.csv", index_col=0)
    imp_tab = pd.DataFrame({c: [f"{k} ({v:.3f})" for k, v in imp[c].sort_values(ascending=False).head(5).items()]
                            for c in imp.columns})
    imp_tab.columns = [f"Ex{c}" for c in imp.columns]
    imp_tab.index = pd.Index([f"{i + 1}º" for i in range(5)], name="posição")
    texto = (SAIDA / "classificacao_repeticoes.md").read_text(encoding="utf-8")
    texto = texto[:texto.index("## 4. Explicação")] + "\n\n".join(secao_explicacao(y, prev, feats, imp_tab)) + "\n"
    (SAIDA / "classificacao_repeticoes.md").write_text(texto, encoding="utf-8")
    print(texto[texto.index("## 4. Explicação"):])


def main():
    if "--so-explicacao" in sys.argv:
        return so_explicacao()
    SAIDA.mkdir(parents=True, exist_ok=True)
    seg = pd.read_csv(REHAB / "Segmentation.csv", sep=";")
    base = pd.read_parquet(PROC / "rehab24_pose.parquet")
    t0 = time.perf_counter()
    if "--provisorio" in sys.argv:  # só para desenvolvimento: seleção do mocap no lugar da regra
        sel = base.assign(det_regra=base.pessoa_id)
    else:
        sel = selecao_regra(base, pd.read_parquet(PROC / "rehab24_deteccoes.parquet"))
    sel.to_parquet(PROC / "rehab24_pose_regra.parquet", index=False)
    conc = concordancia(sel)
    print(f"seleção pela regra: {time.perf_counter() - t0:.0f} s")
    partes = ["# Repetições do REHAB24-6: seleção, classificação e explicação",
              "## 1. Seleção do paciente sem mocap",
              "Regra: maior caixa mais central (área relativa × (1 − distância ao centro), normalizada "
              "pela melhor do quadro) + IoU com a caixa da pessoa escolhida no quadro anterior (até 10 "
              "quadros de distância). Concordância com a escolha feita pelo mocap:",
              md_tabela(conc)]

    med = {f: tabela_medidas(sel, seg, f) for f in ("yolo", "mocap")}
    y_ok = med["yolo"][~med["yolo"].descartada]
    m_ok = med["mocap"][~med["mocap"].descartada]
    chaves = set(zip(y_ok.video_id, y_ok.repeticao)) & set(zip(m_ok.video_id, m_ok.repeticao))
    filtro = lambda d: d[np.array([k in chaves for k in zip(d.video_id, d.repeticao)]) & (d.mocap_erroneous == 0).values]  # noqa: E731
    med_f = {f: filtro(d).reset_index(drop=True) for f, d in med.items()}
    pd.concat([d.assign(fonte=f) for f, d in med.items()]).to_parquet(PROC / "rehab24_medidas.parquet", index=False)
    desc = med["yolo"].groupby("exercise_id").agg(total=("descartada", "size"), descartadas=("descartada", "sum"))
    desc["mocap errôneo"] = med["yolo"].groupby("exercise_id").mocap_erroneous.sum()
    desc["usadas"] = med_f["yolo"].groupby("exercise_id").size()
    partes += ["## 2. Medidas por repetição",
               f"{len([c for c in med_f['yolo'].columns if c.startswith(('amp_', 'min_', 'max_', 'vel_', 'jerk_', 'assim_', 'alt_', 'desc_', 'duracao'))])} "
               "medidas iguais para todos os exercícios: por ângulo (ombro, cotovelo, quadril, joelho e "
               "inclinação do tronco, lados E/D) amplitude, mínimo, máximo, velocidade de pico e jerk "
               "adimensional (log10); assimetria E/D da amplitude de cada ângulo; altura máxima de cada "
               "punho acima do ombro e descida do quadril (em troncos); duração. Keypoints com conf < 0,3 "
               "interpolados, Savitzky-Golay (7 quadros, grau 2).",
               f"Descarte: repetição com > {MAX_BAIXA_CONF:.0%} dos pares (quadro, articulação) com conf < 0,3 "
               f"ou < {MIN_QUADROS} quadros. Repetições com mocap errôneo saem de todas as comparações.",
               md_tabela(desc.reset_index().rename(columns={"exercise_id": "exercício"})),
               f"Fração de keypoints com conf < 0,3 por repetição: mediana "
               f"{med['yolo'].frac_baixa_conf.median():.1%}, máximo {med['yolo'].frac_baixa_conf.max():.1%}; "
               "por isso nenhuma repetição foi descartada por confiança."]

    res, luz, prev, imp, feats = avaliar(med_f)
    res.to_csv(SAIDA / "classificacao_metricas.csv", index=False)
    prev.to_parquet(PROC / "rehab24_previsoes.parquet", index=False)
    figura(res)
    piv = res[res.modelo == "RF"].pivot_table(index="exercício", columns=["fonte", "validação"],
                                               values=["acurácia bal.", "AUC"])
    piv.columns = [f"{m} {f} {v}" for m, f, v in piv.columns]
    partes += ["## 3. Classificação (correta × incorreta), por exercício",
               "Probabilidades fora da dobra, agrupadas; limiar 0,5; classe positiva = incorreta.",
               "### Random Forest: KFold aleatório × LOSO (por pessoa) × teto com mocap", md_tabela(piv, ".2f", index=True),
               "### Todas as combinações", md_tabela(res, ".2f"),
               "### Por luz (RF, YOLO, LOSO)", md_tabela(luz, ".2f")]

    imp_tab = pd.DataFrame({f"Ex{e}": [f"{k} ({v:.3f})" for k, v in s.sort_values(ascending=False).head(5).items()]
                            for e, s in imp.items()})
    imp_tab.index = pd.Index([f"{i + 1}º" for i in range(5)], name="posição")
    pd.DataFrame(imp).to_csv(SAIDA / "importancia_permutacao.csv")
    partes += secao_explicacao(med_f["yolo"], prev, feats, imp_tab)
    (SAIDA / "classificacao_repeticoes.md").write_text("\n\n".join(partes) + "\n", encoding="utf-8")
    print("\n\n".join(partes))


if __name__ == "__main__":
    main()
