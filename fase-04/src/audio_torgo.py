"""Detecção de alterações vocais (disartria) no TORGO.

Unidade: a fala (utterance). Cada fala foi gravada por até dois microfones com o mesmo índice
de arquivo (FC01_1_arrayMic_0066 = FC01_1_headMic_0066); usamos um só por fala: o arrayMic
se existir, senão o headMic.

Subcomandos:
  extrair   medidas acústicas por fala (paralelo, retomável) -> data/processed/torgo_medidas.parquet
  avaliar   classificadores LR e RF, LOSO por falante x KFold, por fala e por falante,
            importância por permutação e subconjuntos explicáveis -> outputs/audio/
Uso: poetry run python src/audio_torgo.py extrair [--workers 10]
     poetry run python src/audio_torgo.py avaliar
"""

import argparse
import io
import os
import time
import warnings
from concurrent.futures import ProcessPoolExecutor, as_completed

import librosa
import numpy as np
import pandas as pd
import parselmouth
import pyarrow.parquet as pq
from parselmouth.praat import call

from eda_style import RAIZ, RAW, md_tabela

R = RAW / "torgo" / "data"
PROC = RAIZ / "data" / "processed"
PARTES = PROC / "torgo_partes"
SAIDA = RAIZ / "outputs" / "audio"
SR = 16000
# Detecção de fala adaptativa ao ruído do microfone: o arrayMic tem só ~28 dB entre o ruído de
# fundo e o pico, então um limiar fixo relativo ao pico (30 dB) marcava o áudio inteiro como fala.
JANELA, PASSO = 400, 160   # 25 ms / 10 ms a 16 kHz
ACIMA_RUIDO_DB = 12        # fala = energia >= ruído de fundo (percentil 10) + 12 dB
MEDIANA_QUADROS = 5        # suavização de 50 ms (fecha buracos e remove estalos)
SEG_MIN_S = 0.06           # trechos de fala mais curtos que isso são descartados
PAUSA_MIN_S = 0.15         # silêncios internos menores que isso (oclusões de plosivas) não são pausa
F0_MIN, F0_MAX = 75, 500
LOTE = 150

RITMO = ["taxa_silabas_s", "prop_pausas", "pausa_media_s"]
F0 = ["f0_mediana_hz", "f0_var_st"]
INTENS = ["intensidade_db", "intensidade_var_db"]
VOZ = ["jitter_pct", "shimmer_pct", "hnr_db"]
DUR = ["dur_fala_s"]
MFCC = [f"mfcc{i}_{s}" for i in range(1, 14) for s in ("media", "desvio")]
ESCOLHA = {"frase": "ritmo + variação de F0", "palavra": "duração + variação de F0"}
GRUPO = {**{c: "ritmo" for c in RITMO}, **{c: "F0" for c in F0}, **{c: "intensidade" for c in INTENS},
         **{c: "qualidade vocal" for c in VOZ}, "dur_fala_s": "duração", **{c: "MFCC" for c in MFCC}}


# ---------------------------------------------------------------- metadados

def silabas(texto: str) -> int:
    """Contagem heurística de sílabas em inglês (grupos de vogais, 'e' final mudo)."""
    import re
    n = 0
    for w in re.findall(r"[a-z]+", texto.lower()):
        g = len(re.findall(r"[aeiouy]+", w))
        if w.endswith("e") and not w.endswith(("le", "ee")) and g > 1:
            g -= 1
        n += max(g, 1)
    return n


def carregar_meta() -> pd.DataFrame:
    """Uma linha por fala, com o microfone escolhido (arrayMic se houver, senão headMic)."""
    partes = []
    for f in sorted(R.glob("*.parquet")):
        t = pq.read_table(f, columns=["audio.path", "transcription", "severity", "gender"]).to_pandas()
        t["arquivo"], t["linha"] = f.name, np.arange(len(t))
        partes.append(t)
    df = pd.concat(partes, ignore_index=True)
    p = df.path.str.removesuffix(".wav").str.split("_", expand=True)
    df["falante"], df["sessao"], df["mic"], df["indice"] = p[0], p[1], p[2], p[3]
    df["ordem_mic"] = df.mic.map({"arrayMic": 0, "headMic": 1})
    falas = (df.sort_values("ordem_mic").drop_duplicates(["falante", "sessao", "indice"])
             .drop(columns="ordem_mic").reset_index(drop=True))
    falas["palavras"] = falas.transcription.str.split().str.len()
    falas["tipo"] = np.where(falas.palavras >= 2, "frase", "palavra")
    falas["silabas"] = falas.transcription.map(silabas)
    falas["disartria"] = (falas.severity != "typical").astype(int)
    falas["fala_id"] = falas.falante + "_" + falas.sessao + "_" + falas.indice
    return falas


# ---------------------------------------------------------------- medidas

def segmentos_fala(y: np.ndarray, sr: int = SR) -> np.ndarray:
    """Trechos de fala [início, fim) em amostras, por limiar adaptativo ao ruído de fundo."""
    from scipy.signal import medfilt
    db = librosa.amplitude_to_db(librosa.feature.rms(y=y, frame_length=JANELA, hop_length=PASSO,
                                                     center=True)[0], ref=1.0)
    if len(db) < MEDIANA_QUADROS:
        return np.empty((0, 2), int)
    fala = medfilt((db >= np.percentile(db, 10) + ACIMA_RUIDO_DB).astype(float), MEDIANA_QUADROS) > 0.5
    borda = np.diff(np.r_[0, fala.astype(int), 0])
    ini, fim = np.flatnonzero(borda == 1), np.flatnonzero(borda == -1)
    seg = np.c_[ini, fim] * PASSO
    seg = seg[(seg[:, 1] - seg[:, 0]) >= SEG_MIN_S * sr]
    return np.clip(seg, 0, len(y))


def medidas(wav: bytes, n_silabas: int) -> dict:
    y, sr = librosa.load(io.BytesIO(wav), sr=SR, mono=True)
    seg = segmentos_fala(y, sr)
    if not len(seg):
        return {"dur_fala_s": 0.0}
    yt = y[seg[0, 0]:seg[-1, 1]]
    dur = len(yt) / sr
    out = {"dur_fala_s": dur}
    if dur < 0.1:
        return out
    gaps = (seg[1:, 0] - seg[:-1, 1]) / sr
    pausas = gaps[gaps >= PAUSA_MIN_S]
    out.update(taxa_silabas_s=n_silabas / dur, prop_pausas=pausas.sum() / dur,
               pausa_media_s=pausas.mean() if len(pausas) else 0.0)

    snd = parselmouth.Sound(yt.astype(np.float64), sampling_frequency=sr)
    f0 = snd.to_pitch(time_step=0.01, pitch_floor=F0_MIN, pitch_ceiling=F0_MAX).selected_array["frequency"]
    f0 = f0[f0 > 0]
    if len(f0) >= 3:
        out.update(f0_mediana_hz=float(np.median(f0)),
                   f0_var_st=float(np.std(12 * np.log2(f0 / np.median(f0)))))
    inten = snd.to_intensity(minimum_pitch=F0_MIN).values.ravel()
    inten = inten[np.isfinite(inten)]
    if len(inten):
        out.update(intensidade_db=float(inten.mean()), intensidade_var_db=float(inten.std()))
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        pp = call(snd, "To PointProcess (periodic, cc)", F0_MIN, F0_MAX)
        jit = call(pp, "Get jitter (local)", 0, 0, 0.0001, 0.02, 1.3)
        shi = call([snd, pp], "Get shimmer (local)", 0, 0, 0.0001, 0.02, 1.3, 1.6)
        hnr = call(call(snd, "To Harmonicity (cc)", 0.01, F0_MIN, 0.1, 1.0), "Get mean", 0, 0)
    out.update(jitter_pct=100 * jit if np.isfinite(jit) else np.nan,
               shimmer_pct=100 * shi if np.isfinite(shi) else np.nan,
               hnr_db=hnr if np.isfinite(hnr) else np.nan)
    mf = librosa.feature.mfcc(y=yt, sr=sr, n_mfcc=13)
    for i in range(13):
        out[f"mfcc{i + 1}_media"] = float(mf[i].mean())
        out[f"mfcc{i + 1}_desvio"] = float(mf[i].std())
    return out


def _lote(itens: list[tuple[str, bytes, int]]) -> list[dict]:
    return [{"fala_id": fid, **medidas(wav, ns)} for fid, wav, ns in itens]


def extrair(workers: int):
    PARTES.mkdir(parents=True, exist_ok=True)
    falas = carregar_meta()
    print(f"{len(falas):,} falas únicas; microfone: {falas.mic.value_counts().to_dict()}")
    t0, feitas = time.perf_counter(), 0
    with ProcessPoolExecutor(workers) as ex:
        for arq, g in falas.groupby("arquivo"):
            g = g.sort_values("linha")
            lotes = [g.iloc[i:i + LOTE] for i in range(0, len(g), LOTE)]
            pend = [(k, b) for k, b in enumerate(lotes)
                    if not (PARTES / f"{arq.removesuffix('.parquet')}_{k:03d}.parquet").exists()]
            feitas += sum(len(b) for k, b in enumerate(lotes)) - sum(len(b) for _, b in pend)
            if not pend:
                continue
            col = pq.read_table(R / arq, columns=["audio"]).column("audio")
            futuros = {}
            for k, b in pend:
                itens = [(r.fala_id, col[int(r.linha)].as_py()["bytes"], r.silabas) for r in b.itertuples()]
                futuros[ex.submit(_lote, itens)] = k
            del col
            for fu in as_completed(futuros):
                k = futuros[fu]
                res = pd.DataFrame(fu.result())
                res.to_parquet(PARTES / f"{arq.removesuffix('.parquet')}_{k:03d}.parquet", index=False)
                feitas += len(res)
                dt = time.perf_counter() - t0
                print(f"{arq} lote {k}: {feitas:,}/{len(falas):,} falas, {dt / 60:.1f} min", flush=True)
    med = pd.concat([pd.read_parquet(f) for f in sorted(PARTES.glob("*.parquet"))], ignore_index=True)
    base = falas.drop(columns=["linha", "arquivo"]).merge(med, on="fala_id", how="left", validate="1:1")
    base.to_parquet(PROC / "torgo_medidas.parquet", index=False)
    print(f"salvo: data/processed/torgo_medidas.parquet ({len(base):,} falas) "
          f"em {(time.perf_counter() - t0) / 60:.1f} min")


# ---------------------------------------------------------------- avaliação

def modelos():
    from sklearn.ensemble import RandomForestClassifier
    from sklearn.impute import SimpleImputer
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    return {
        "LR": make_pipeline(SimpleImputer(strategy="median"), StandardScaler(),
                            LogisticRegression(class_weight="balanced", max_iter=2000)),
        "RF": make_pipeline(SimpleImputer(strategy="median"),
                            RandomForestClassifier(300, class_weight="balanced", min_samples_leaf=2,
                                                   n_jobs=-1, random_state=0)),
    }


def oof(modelo, X, y, grupos, esquema):
    from sklearn.base import clone
    from sklearn.model_selection import LeaveOneGroupOut, StratifiedKFold
    cv = (LeaveOneGroupOut().split(X, y, grupos) if esquema == "LOSO"
          else StratifiedKFold(5, shuffle=True, random_state=0).split(X, y))
    p, dobras = np.full(len(y), np.nan), []
    for tr, te in cv:
        m = clone(modelo).fit(X[tr], y[tr])
        p[te] = m.predict_proba(X[te])[:, 1]
        dobras.append((te, m))
    return p, dobras


def metricas(y, p) -> dict:
    from sklearn.metrics import balanced_accuracy_score, recall_score, roc_auc_score
    prev = (p >= 0.5).astype(int)
    return {"n": len(y), "acurácia bal.": balanced_accuracy_score(y, prev),
            "AUC": roc_auc_score(y, p) if 0 < y.sum() < len(y) else np.nan,
            "recall disartria": recall_score(y, prev, zero_division=0)}


def por_falante(d: pd.DataFrame, p: np.ndarray) -> pd.DataFrame:
    """Agrega as falas de cada falante: média da probabilidade e voto da maioria."""
    t = d[["falante", "severity", "disartria"]].assign(p=p, voto=(p >= 0.5).astype(int))
    return t.groupby("falante").agg(severity=("severity", "first"), disartria=("disartria", "first"),
                                    n_falas=("p", "size"), p_media=("p", "mean"), frac_votos=("voto", "mean"))


def metricas_falante(f: pd.DataFrame) -> dict:
    from sklearn.metrics import balanced_accuracy_score, recall_score, roc_auc_score
    y = f.disartria.values
    media = (f.p_media >= 0.5).astype(int)
    voto = (f.frac_votos > 0.5).astype(int)
    return {"falantes": len(f),
            "acertos (média)": f"{(media == y).sum()}/{len(y)}",
            "acurácia bal. (média)": balanced_accuracy_score(y, media),
            "acertos (voto)": f"{(voto == y).sum()}/{len(y)}",
            "acurácia bal. (voto)": balanced_accuracy_score(y, voto),
            "AUC (média)": roc_auc_score(y, f.p_media),
            "recall disartria (média)": recall_score(y, media)}


def importancia(dobras, X, y, nomes, grupos_cols: dict | None = None, repet: int = 3) -> pd.Series:
    """Queda da AUC (OOF agrupada, LOSO) ao embaralhar a medida (ou um grupo de medidas).

    O embaralhamento é feito no conjunto inteiro e cada modelo de dobra prevê as suas falas com
    os valores embaralhados. Embaralhar só dentro da dobra não serve aqui: cada dobra LOSO é um
    falante só, com rótulo constante, e permutar entre as falas dele preserva a distribuição do
    falante (a importância daria ~0 para tudo)."""
    from sklearn.metrics import roc_auc_score
    rng = np.random.default_rng(0)

    def auc(cols=None):
        p = np.full(len(y), np.nan)
        Xp = X
        if cols is not None:
            Xp = X.copy()
            Xp[:, cols] = X[rng.permutation(len(X))][:, cols]
        for te, m in dobras:
            p[te] = m.predict_proba(Xp[te])[:, 1]
        return roc_auc_score(y, p)

    base = auc()
    alvos = grupos_cols or {n: [j] for j, n in enumerate(nomes)}
    return pd.Series({n: base - np.mean([auc(c) for _ in range(repet)]) for n, c in alvos.items()})


def conjuntos(tipo: str) -> dict[str, list[str]]:
    """Medidas por tipo de fala. Em palavras isoladas não há ritmo (sem pausas internas, taxa
    dominada pela duração da palavra), então só a duração entra."""
    nao_mfcc = (RITMO if tipo == "frase" else []) + DUR + F0 + INTENS + VOZ
    base = (["taxa_silabas_s", "prop_pausas", "pausa_media_s", "f0_var_st"] if tipo == "frase"
            else ["dur_fala_s", "f0_var_st"])
    return {
        "completo (com MFCC)": nao_mfcc + MFCC,
        "sem MFCC (prosódia + voz)": nao_mfcc,
        ("ritmo + variação de F0" if tipo == "frase" else "duração + variação de F0"): base,
        ("ritmo + F0 var. + qualidade vocal" if tipo == "frase" else "duração + F0 var. + qualidade vocal"):
            base + VOZ,
        "só MFCC": MFCC,
    }


def figura_falantes(tab: pd.DataFrame, caminho):
    """tab: por_falante das frases, coluna 'modelo' (RF completo x LR subconjunto)."""
    import matplotlib.pyplot as plt
    from eda_style import SERIES, TEXTO_2
    ordem = {"typical": 0, "mild": 1, "moderate": 2, "moderate-severe": 3, "severe": 4}
    series = [("RF", "RF, 37 medidas (com MFCC)"), ("LR subconjunto", f"LR, {ESCOLHA['frase']} (4 medidas)")]
    t = tab.reset_index(drop=True)
    t["o"] = t.severity.map(ordem)
    falantes = t.drop_duplicates("falante").sort_values(["o", "falante"]).falante.tolist()
    fig, ax = plt.subplots(figsize=(8, 4.6))
    for k, (mo, rot) in enumerate(series):
        s = t[t.modelo == mo].set_index("falante").reindex(falantes)
        ax.scatter(s.p_media, np.arange(len(falantes)) + (k - 0.5) * 0.25, s=46, color=SERIES[k],
                   edgecolor="white", linewidth=2, label=rot, zorder=3)
    ax.axvline(0.5, color=TEXTO_2, linewidth=1, linestyle="--")
    sev = t.drop_duplicates("falante").set_index("falante").severity
    ax.set_yticks(range(len(falantes)), [f"{f} ({sev[f]})" for f in falantes], fontsize=8)
    ax.invert_yaxis()
    ax.set_xlim(0, 1)
    ax.set_xlabel("probabilidade média de disartria nas frases do falante (falante fora do treino)")
    ax.grid(axis="y", visible=False)
    ax.legend(loc="lower left", bbox_to_anchor=(0, 1.0), ncol=2)
    ax.set_title("Cada falante avaliado por um modelo que nunca ouviu sua voz", pad=24)
    fig.savefig(caminho)
    plt.close(fig)


def figura_importancia(imp: pd.DataFrame, caminho):
    import matplotlib.pyplot as plt
    from eda_style import SERIES
    tipos = ["palavra", "frase"]
    fig, axs = plt.subplots(1, 2, figsize=(9, 3.2), sharex=True)
    for ax, tp in zip(axs, tipos):
        s = imp[tp].dropna().sort_values()
        ax.barh(s.index, s.values, color=SERIES[tipos.index(tp)], height=0.6, edgecolor="white", linewidth=2)
        ax.set_title(f"{tp}s", fontsize=10)
        ax.grid(axis="y", visible=False)
        ax.tick_params(axis="y", labelsize=8)
    axs[0].set_xlabel("queda da AUC ao embaralhar o grupo (RF, LOSO)")
    axs[1].set_xlabel("queda da AUC ao embaralhar o grupo (RF, LOSO)")
    fig.suptitle("Importância por grupo de medidas", x=0.01, ha="left", fontsize=11, fontweight="bold")
    fig.tight_layout()
    fig.savefig(caminho)
    plt.close(fig)


def avaliar():
    SAIDA.mkdir(parents=True, exist_ok=True)
    d = pd.read_parquet(PROC / "torgo_medidas.parquet")
    n0 = len(d)
    d = d[d.dur_fala_s >= 0.1].reset_index(drop=True)
    print(f"{n0 - len(d)} falas sem fala detectada descartadas")
    t0 = time.perf_counter()
    linhas, linhas_f, prev, imp_ind, imp_grp, subs = [], [], [], {}, {}, []
    for tipo in ["palavra", "frase"]:
        dt = d[d.tipo == tipo].reset_index(drop=True)
        y, g = dt.disartria.values, dt.falante.values
        cj = conjuntos(tipo)
        feats = cj["completo (com MFCC)"]
        X = dt[feats].values
        for nome, mod in modelos().items():
            for esq in ["KFold", "LOSO"]:
                p, dobras = oof(mod, X, y, g, esq)
                linhas.append({"tipo": tipo, "modelo": nome, "validação": esq, **metricas(y, p)})
                f = por_falante(dt, p)
                linhas_f.append({"tipo": tipo, "modelo": nome, "validação": esq, **metricas_falante(f)})
                if esq == "LOSO":
                    prev.append(dt[["fala_id", "falante", "severity", "tipo", "mic"]].assign(modelo=nome, p=p))
                if esq == "LOSO" and nome == "RF":
                    gcols = {}
                    for j, c in enumerate(feats):
                        gcols.setdefault(GRUPO[c], []).append(j)
                    imp_grp[tipo] = importancia(dobras, X, y, feats, gcols)
                    imp_ind[tipo] = importancia(dobras, X, y, feats)
                print(f"{tipo} {nome} {esq}: {(time.perf_counter() - t0) / 60:.1f} min", flush=True)
        # subconjuntos (LOSO), por fala e por falante
        for sub, cols in cj.items():
            for nome, mod in modelos().items():
                p, _ = oof(mod, dt[cols].values, y, g, "LOSO")
                mf = metricas_falante(por_falante(dt, p))
                if nome == "LR" and sub == ESCOLHA[tipo]:
                    prev.append(dt[["fala_id", "falante", "severity", "tipo", "mic"]]
                                .assign(modelo="LR subconjunto", p=p))
                subs.append({"tipo": tipo, "conjunto": sub, "nº medidas": len(cols), "modelo": nome,
                             **{k: v for k, v in metricas(y, p).items() if k != "n"},
                             "falantes: acertos": mf["acertos (média)"], "falantes: AUC": mf["AUC (média)"]})
        print(f"{tipo} subconjuntos: {(time.perf_counter() - t0) / 60:.1f} min", flush=True)

    res, res_f, sub = pd.DataFrame(linhas), pd.DataFrame(linhas_f), pd.DataFrame(subs)
    prev = pd.concat(prev, ignore_index=True)
    prev.to_parquet(PROC / "torgo_previsoes.parquet", index=False)
    imp_g = pd.DataFrame(imp_grp)
    imp_i = pd.DataFrame(imp_ind)
    imp_i.to_csv(SAIDA / "importancia_permutacao.csv")
    res.to_csv(SAIDA / "metricas_por_fala.csv", index=False)
    res_f.to_csv(SAIDA / "metricas_por_falante.csv", index=False)
    sub.to_csv(SAIDA / "subconjuntos.csv", index=False)

    prev["disartria"] = (prev.severity != "typical").astype(int)
    tab_fal = pd.concat({(tp, mo): por_falante(g, g.p.values) for (tp, mo), g in prev.groupby(["tipo", "modelo"])},
                        names=["tipo", "modelo"]).reset_index()
    largo = tab_fal.pivot_table(index=["falante", "severity"], columns=["tipo", "modelo"], values="p_media")
    largo.columns = [f"{t} {m}" for t, m in largo.columns]
    sexo = d.groupby("falante").gender.first()
    largo = largo.reset_index()
    largo.insert(2, "sexo", largo.falante.map(sexo))
    ordem = {"typical": 0, "mild": 1, "moderate": 2, "moderate-severe": 3, "severe": 4}
    largo = largo.sort_values(["severity", "falante"], key=lambda c: c.map(ordem) if c.name == "severity" else c)
    figura_falantes(tab_fal[tab_fal.tipo == "frase"], SAIDA / "torgo_falantes.png")
    figura_importancia(imp_g, SAIDA / "torgo_importancia.png")

    # descrição das medidas por classe (frases, mediana)
    desc_cols = RITMO + DUR + F0 + INTENS + VOZ
    desc = d.groupby(["tipo", "severity"])[desc_cols].median().round(3)
    mic = pd.crosstab(d.falante, d.mic)
    rel = [
        "# Áudio: detecção de disartria no TORGO",
        f"Gerado por `src/audio_torgo.py`. {len(d):,} falas (uma por fala: `arrayMic` se houver, senão "
        f"`headMic`), {d.falante.nunique()} falantes ({d.groupby('falante').disartria.first().sum()} com "
        f"disartria). Palavras isoladas: {(d.tipo == 'palavra').sum():,}; frases (≥ 2 palavras): "
        f"{(d.tipo == 'frase').sum():,}. Classe positiva = disartria; limiar 0,5.",
        "## Por fala",
        md_tabela(res, floatfmt=".3f"),
        "## Por falante (média das probabilidades das falas; voto = maioria das falas)",
        md_tabela(res_f, floatfmt=".3f"),
        "## Subconjuntos de medidas (LOSO)",
        md_tabela(sub, floatfmt=".3f"),
        "## Importância por permutação (RF, LOSO; queda da AUC por fala)",
        "Por grupo de medidas (embaralha o grupo inteiro de uma vez):",
        md_tabela(imp_g.round(3), floatfmt=".3f", index=True),
        "10 medidas individuais mais importantes:",
        *[f"- {tp}: " + ", ".join(f"{k} ({v:.3f})" for k, v in imp_i[tp].dropna().nlargest(10).items())
          for tp in ["palavra", "frase"]],
        "## Por falante: probabilidade média de disartria (LOSO; falante nunca visto no treino)",
        f"`LR subconjunto` = regressão logística com {ESCOLHA['frase']} (frases) ou {ESCOLHA['palavra']} "
        "(palavras).",
        md_tabela(largo, floatfmt=".2f"),
        "## Medianas das medidas por classe",
        md_tabela(desc, floatfmt=".3f", index=True),
        "## Microfone usado por falante",
        md_tabela(mic, index=True),
    ]
    (SAIDA / "deteccao_disartria.md").write_text("\n\n".join(rel) + "\n", encoding="utf-8")
    print(f"relatório: outputs/audio/deteccao_disartria.md ({(time.perf_counter() - t0) / 60:.1f} min)")
    with pd.option_context("display.width", 200, "display.max_columns", 20):
        print(res.round(3).to_string(index=False))
        print(res_f.round(3).to_string(index=False))
        print(sub.round(3).to_string(index=False))
        print(imp_g.round(3))
        print(largo.round(2).to_string(index=False))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="cmd", required=True)
    e = sp.add_parser("extrair")
    e.add_argument("--workers", type=int, default=max(1, (os.cpu_count() or 2) - 2))
    sp.add_parser("avaliar")
    a = ap.parse_args()
    extrair(a.workers) if a.cmd == "extrair" else avaliar()
