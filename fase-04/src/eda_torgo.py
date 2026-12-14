"""Exploração do TORGO (espelho HF abnerh/TORGO-database).

1) Inventário: nº de áudios, horas e duração por severidade e por falante.
2) Medidas acústicas numa amostra estratificada (N por classe de severidade, só
   microfone de cabeça, preferindo frases de >= 3 palavras):
   taxa de fala (sílabas/s), proporção de pausas, F0 média e desvio, jitter, shimmer.

Saídas: outputs/eda/torgo_*.png, outputs/eda/torgo_tabelas.md, outputs/eda/torgo_acustica_amostra.csv
Uso: poetry run python src/eda_torgo.py [--n 50]
"""

import argparse
import io
import re
import time
import warnings

import librosa
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import parselmouth
import pyarrow.parquet as pq
from parselmouth.praat import call

from eda_style import EDA, RAW, TEXTO_2, escrever_md, md_tabela, salvar

R = RAW / "torgo" / "data"
CLASSES = ["typical", "mild", "moderate", "moderate-severe", "severe"]
# severidade é ordinal: cinza neutro para controles + rampa sequencial de azul
COR = {"typical": "#9c9c9c", "mild": "#84b9f3", "moderate": "#338ced",
       "moderate-severe": "#1b64be", "severe": "#0e3d7e"}
SR = 16000
TOP_DB = 30          # limiar de silêncio relativo ao pico (dB)
PAUSA_MIN_S = 0.10   # trechos de silêncio internos menores que isso não contam como pausa


def carregar_meta() -> pd.DataFrame:
    partes = []
    for f in sorted(R.glob("*.parquet")):
        t = pq.read_table(f, columns=["audio.path", "transcription", "duration", "severity",
                                      "speech_status", "gender"]).to_pandas()
        t["arquivo"] = f.name
        t["linha"] = np.arange(len(t))
        partes.append(t)
    df = pd.concat(partes, ignore_index=True)
    p = df.path.str.removesuffix(".wav").str.split("_", expand=True)
    df["falante"], df["sessao"], df["mic"] = p[0], p[1], p[2]
    df["palavras"] = df.transcription.str.split().str.len()
    return df


def silabas(texto: str) -> int:
    """Contagem heurística de sílabas em inglês (grupos de vogais, 'e' final mudo)."""
    n = 0
    for w in re.findall(r"[a-z]+", texto.lower()):
        g = len(re.findall(r"[aeiouy]+", w))
        if w.endswith("e") and not w.endswith(("le", "ee")) and g > 1:
            g -= 1
        n += max(g, 1)
    return n


def medidas(wav_bytes: bytes, texto: str) -> dict:
    y, sr = librosa.load(io.BytesIO(wav_bytes), sr=SR, mono=True)
    yt, _ = librosa.effects.trim(y, top_db=TOP_DB)
    dur_fala = len(yt) / sr
    inter = librosa.effects.split(yt, top_db=TOP_DB)
    gaps = (inter[1:, 0] - inter[:-1, 1]) / sr if len(inter) > 1 else np.array([])
    pausa = gaps[gaps >= PAUSA_MIN_S].sum()

    snd = parselmouth.Sound(yt.astype(np.float64), sampling_frequency=sr)
    f0 = snd.to_pitch(time_step=0.01, pitch_floor=75, pitch_ceiling=500).selected_array["frequency"]
    f0 = f0[f0 > 0]
    pp = call(snd, "To PointProcess (periodic, cc)", 75, 500)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        jitter = call(pp, "Get jitter (local)", 0, 0, 0.0001, 0.02, 1.3)
        shimmer = call([snd, pp], "Get shimmer (local)", 0, 0, 0.0001, 0.02, 1.3, 1.6)
    return {
        "dur_fala_s": dur_fala,
        "taxa_silabas_s": silabas(texto) / dur_fala if dur_fala > 0 else np.nan,
        "prop_pausas": pausa / dur_fala if dur_fala > 0 else np.nan,
        "f0_media_hz": f0.mean() if len(f0) else np.nan,
        "f0_desvio_hz": f0.std() if len(f0) > 1 else np.nan,
        "f0_desvio_st": np.std(12 * np.log2(f0 / np.median(f0))) if len(f0) > 1 else np.nan,
        "voz_frac": len(f0) * 0.01 / dur_fala if dur_fala > 0 else np.nan,
        "jitter_pct": 100 * jitter if np.isfinite(jitter) else np.nan,
        "shimmer_pct": 100 * shimmer if np.isfinite(shimmer) else np.nan,
    }


def amostrar(df: pd.DataFrame, n: int, seed: int = 42) -> pd.DataFrame:
    """N por classe, só headMic, frases (>= 3 palavras) primeiro, repartido entre falantes."""
    rng = np.random.default_rng(seed)
    base = df[(df.mic == "headMic") & (df.palavras >= 3)]
    out = []
    for c in CLASSES:
        g = base[base.severity == c]
        falantes = g.falante.unique()
        por_falante = int(np.ceil(n / len(falantes)))
        escolhidos = pd.concat([x.sample(min(len(x), por_falante), random_state=int(rng.integers(1e9)))
                                for _, x in g.groupby("falante")])
        out.append(escolhidos.sample(min(n, len(escolhidos)), random_state=seed))
    return pd.concat(out)


def ler_audios(amostra: pd.DataFrame) -> dict:
    audios = {}
    for arq, g in amostra.groupby("arquivo"):
        t = pq.read_table(R / arq, columns=["audio"])
        for i in g.linha:
            audios[(arq, i)] = t.column("audio")[int(i)].as_py()["bytes"]
    return audios


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=50)
    args = ap.parse_args()

    df = carregar_meta()
    head = df[df.mic == "headMic"]
    partes = ["## TORGO (palavras curtas e frases restritas, inglês)",
              f"{len(df):,} áudios, {df.duration.sum() / 3600:.1f} h gravadas, {df.falante.nunique()} falantes. "
              f"{df.duplicated(['falante', 'sessao', 'transcription'], keep=False).mean():.0%} das falas aparecem "
              f"nos dois microfones (`arrayMic` e `headMic`), então as horas brutas quase dobram a fala real; "
              f"só `headMic`: {len(head):,} áudios, {head.duration.sum() / 3600:.1f} h."]

    por_sev = df.groupby("severity").agg(
        falantes=("falante", "nunique"), áudios=("path", "size"),
        horas=("duration", lambda x: x.sum() / 3600),
        áudios_headMic=("mic", lambda m: (m == "headMic").sum()),
        horas_headMic=("duration", lambda x: x[df.loc[x.index, "mic"] == "headMic"].sum() / 3600),
        duração_mediana_s=("duration", "median"), duração_p90_s=("duration", lambda x: x.quantile(.9)),
        frases_3plus_headMic=("palavras", lambda p: ((p >= 3) & (df.loc[p.index, "mic"] == "headMic")).sum()),
    ).reindex(CLASSES)
    partes += ["### Por severidade (nível do falante, Frenchay Dysarthria Assessment)",
               md_tabela(por_sev, floatfmt=".2f", index=True)]

    por_fal = df.groupby("falante").agg(
        severidade=("severity", "first"), sexo=("gender", "first"), áudios=("path", "size"),
        horas=("duration", lambda x: x.sum() / 3600),
        áudios_headMic=("mic", lambda m: (m == "headMic").sum()),
        duração_mediana_s=("duration", "median"),
    )
    por_fal["ordem"] = por_fal.severidade.map({c: i for i, c in enumerate(CLASSES)})
    por_fal = por_fal.sort_values(["ordem", "falante"]).drop(columns="ordem")
    partes += ["### Por falante", md_tabela(por_fal, floatfmt=".2f", index=True)]

    # Figura: horas por falante, cor = severidade
    fig, ax = plt.subplots(figsize=(8, 3.6))
    x = np.arange(len(por_fal))
    ax.bar(x, por_fal.horas, color=[COR[s] for s in por_fal.severidade], width=0.7,
           edgecolor="white", linewidth=2)
    ax.set_xticks(x, por_fal.index, rotation=0, fontsize=8)
    ax.grid(axis="x", visible=False)
    ax.set_ylabel("horas (os dois microfones)")
    from matplotlib.patches import Patch
    ax.legend(handles=[Patch(color=COR[c], label=c) for c in CLASSES],
              ncol=5, loc="lower left", bbox_to_anchor=(0, 1.0), handlelength=1)
    ax.set_title("Horas de áudio por falante, por severidade da disartria", pad=22)
    salvar(fig, "torgo_horas_por_falante.png")

    # Figura: distribuição de duração por classe
    fig, ax = plt.subplots(figsize=(7.5, 3.2))
    dados = [df[df.severity == c].duration for c in CLASSES]
    bp = ax.boxplot(dados, orientation="horizontal", tick_labels=CLASSES, widths=0.55, patch_artist=True,
                    showfliers=False, medianprops=dict(color="white", linewidth=2),
                    whiskerprops=dict(color=TEXTO_2), capprops=dict(color=TEXTO_2))
    for b, c in zip(bp["boxes"], CLASSES):
        b.set(facecolor=COR[c], edgecolor=COR[c])
    ax.invert_yaxis()
    ax.set_xlabel("duração do áudio (s); caixas = quartis, hastes = 1,5 IQR, sem outliers")
    ax.set_title("Duração dos áudios por severidade")
    salvar(fig, "torgo_duracao.png")

    # Medidas acústicas na amostra
    amostra = amostrar(df, args.n)
    t0 = time.perf_counter()
    audios = ler_audios(amostra)
    linhas = []
    for r in amostra.itertuples():
        m = medidas(audios[(r.arquivo, r.linha)], r.transcription)
        linhas.append({"falante": r.falante, "severity": r.severity, "sexo": r.gender,
                       "texto": r.transcription, **m})
    ac = pd.DataFrame(linhas)
    ac.to_csv(EDA / "torgo_acustica_amostra.csv", index=False)
    print(f"medidas acústicas: {len(ac)} áudios em {time.perf_counter() - t0:.0f} s")

    cols = ["taxa_silabas_s", "prop_pausas", "f0_media_hz", "f0_desvio_hz", "f0_desvio_st",
            "jitter_pct", "shimmer_pct"]
    medias = ac.groupby("severity").agg(
        n=("falante", "size"), falantes=("falante", "nunique"),
        **{c: (c, "mean") for c in cols}).reindex(CLASSES)
    partes += [
        f"### Medidas acústicas: média por classe (amostra de até {args.n} áudios por classe)",
        "Só `headMic`, frases de ≥ 3 palavras, repartidas entre os falantes da classe. Silêncio inicial "
        f"e final removido (limiar {TOP_DB} dB abaixo do pico). Taxa de fala = sílabas estimadas da "
        f"transcrição ÷ duração da fala; pausas = silêncios internos ≥ {PAUSA_MIN_S * 1000:.0f} ms ÷ duração; "
        "F0 pelo Praat (75–500 Hz); jitter e shimmer locais (Praat, valores padrão).",
        md_tabela(medias, floatfmt=".2f", index=True),
        "Cuidado: F0 média depende do sexo (a composição por sexo muda entre as classes) e a classe "
        "“moderate” e a “moderate-severe” têm um único falante cada; as médias descrevem falantes, "
        "não a severidade em geral.",
    ]
    sexo = pd.crosstab(ac.severity, ac.sexo).reindex(CLASSES)
    partes += ["Composição por sexo da amostra:", md_tabela(sexo, index=True)]

    # Figura: pequenos múltiplos, uma medida por painel (sem eixo duplo)
    titulos = {"taxa_silabas_s": "taxa de fala (sílabas/s)", "prop_pausas": "proporção de pausas",
               "f0_desvio_st": "variação de F0 (semitons)", "f0_media_hz": "F0 média (Hz)",
               "jitter_pct": "jitter local (%)", "shimmer_pct": "shimmer local (%)"}
    fig, axs = plt.subplots(2, 3, figsize=(10, 5.4), sharey=True)
    rng = np.random.default_rng(0)
    for ax, (col, tit) in zip(axs.flat, titulos.items()):
        for y, c in enumerate(CLASSES):
            v = ac[ac.severity == c][col].dropna()
            ax.scatter(v, y + rng.uniform(-0.18, 0.18, len(v)), s=10, color=COR[c], alpha=0.55, linewidth=0)
            ax.plot([v.median()] * 2, [y - 0.32, y + 0.32], color="#191919", linewidth=2)
        ax.set_title(tit, fontsize=9)
        ax.grid(axis="y", visible=False)
    axs[0, 0].set_yticks(range(len(CLASSES)), CLASSES)
    axs[0, 0].invert_yaxis()
    fig.suptitle("Medidas acústicas por severidade (pontos = áudios; traço = mediana)",
                 x=0.01, ha="left", fontsize=11, fontweight="bold")
    fig.tight_layout()
    salvar(fig, "torgo_medidas_acusticas.png")

    escrever_md("torgo_tabelas.md", partes)


if __name__ == "__main__":
    main()
