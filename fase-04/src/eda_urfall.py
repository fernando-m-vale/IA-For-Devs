"""Exploração do UR Fall (câmera 0 + acelerômetro).

Saídas: outputs/eda/urfall_*.png, outputs/eda/urfall_tabelas.md, outputs/eda/urfall_sequencias.csv
Uso: poetry run python src/eda_urfall.py
"""

import cv2
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from eda_style import CRITICO, EDA, RAW, SERIES, TEXTO_2, escrever_md, md_tabela, salvar

R = RAW / "urfall"
COLS_ACC = ["t_ms", "SV", "Ax", "Ay", "Az"]
COLS_ROT = ["seq", "frame", "label", "HeightWidthRatio", "MajorMinorRatio", "BoundingBoxOccupancy",
            "MaxStdXZ", "HHmaxRatio", "H", "D", "P40"]


def info_video(caminho):
    cap = cv2.VideoCapture(str(caminho))
    fps = cap.get(cv2.CAP_PROP_FPS)
    n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    w, h = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    cap.release()
    return fps, n, w, h


def main():
    rot = pd.concat([pd.read_csv(R / f, header=None, names=COLS_ROT)
                     for f in ("urfall-cam0-falls.csv", "urfall-cam0-adls.csv")])
    linhas = []
    for mp4 in sorted(R.glob("*-cam0.mp4")):
        seq = mp4.name.removesuffix("-cam0.mp4")
        fps, n, w, h = info_video(mp4)
        sync = pd.read_csv(R / f"{seq}-data.csv", header=None)
        acc = pd.read_csv(R / f"{seq}-acc.csv", header=None, names=COLS_ACC)
        r = rot[rot.seq == seq]
        linhas.append({
            "seq": seq, "tipo": "queda" if seq.startswith("fall") else "atividade normal (ADL)",
            "fps_arquivo": fps, "quadros": n, "resolução": f"{w}x{h}",
            "duração_sync_s": sync[1].iloc[-1] / 1000, "quadros_sync": len(sync),
            "fps_real": (len(sync) - 1) / (sync[1].iloc[-1] / 1000),
            "acc_hz": (len(acc) - 1) / ((acc.t_ms.iloc[-1] - acc.t_ms.iloc[0]) / 1000),
            "SV_pico_g": acc.SV.max(),
            "quadros_rotulados": len(r),
            "quadros_caindo": int((r.label == 0).sum()), "quadros_no_chão": int((r.label == 1).sum()),
        })
    s = pd.DataFrame(linhas)
    s.to_csv(EDA / "urfall_sequencias.csv", index=False)

    resumo = s.groupby("tipo").agg(
        sequências=("seq", "size"),
        duração_total_min=("duração_sync_s", lambda x: x.sum() / 60),
        duração_mediana_s=("duração_sync_s", "median"),
        duração_mín_s=("duração_sync_s", "min"), duração_máx_s=("duração_sync_s", "max"),
        fps_real_mediano=("fps_real", "median"),
        SV_pico_mediano_g=("SV_pico_g", "median"), SV_pico_mín_g=("SV_pico_g", "min"),
        SV_pico_máx_g=("SV_pico_g", "max"),
        seq_com_rótulo=("quadros_rotulados", lambda x: int((x > 0).sum())),
    ).reset_index()
    resolucoes = s["resolução"].value_counts().to_dict()
    fps_arq = s.fps_arquivo.round(1).value_counts().to_dict()

    # limiar simples de SV: quantas ADLs passariam de 2,5 g, quantas quedas não
    lim = 2.5
    fp = int(((s.tipo != "queda") & (s.SV_pico_g >= lim)).sum())
    fn = int(((s.tipo == "queda") & (s.SV_pico_g < lim)).sum())

    partes = [
        "## UR Fall: câmera 0 + acelerômetro",
        f"{len(s)} sequências. Resolução: {resolucoes}. FPS declarado no MP4: {fps_arq}; "
        f"FPS real pelo arquivo de sincronização: mediana {s.fps_real.median():.1f}. "
        f"Acelerômetro: mediana {s.acc_hz.median():.0f} Hz.",
        md_tabela(resumo, floatfmt=".2f"),
        f"Pico do vetor resultante (SV): só com um limiar fixo de {lim} g, {fn} de 30 quedas ficariam "
        f"abaixo e {fp} de 40 ADLs acima; um sinal de vídeo (postura) ajuda a separar esses casos.",
        f"Rótulos por quadro (`urfall-cam0-*.csv`): {int((s.quadros_rotulados > 0).sum())} sequências com rótulo; "
        f"quadros 'caindo' (0): {int(s.quadros_caindo.sum())}, 'no chão' (1): {int(s.quadros_no_chão.sum())}, "
        f"'em pé/não deitado' (−1): {int((rot.label == -1).sum())}. As ADLs também têm quadros 0/1 "
        f"({int(s[s.tipo != 'queda'].quadros_caindo.sum())} e {int(s[s.tipo != 'queda'].quadros_no_chão.sum())}): "
        "são atividades como deitar, sentar no chão ou agachar, os casos difíceis para um detector de queda.",
        "Cada MP4 tem dois quadros lado a lado: mapa de profundidade (esquerda) e RGB (direita), "
        "320x240 cada. Para o YOLOv8-pose usamos só a metade direita.",
    ]

    # Figura 1: SV ao longo do tempo, 1 queda x 1 ADL (dois painéis, mesma escala)
    queda, adl = "fall-01", "adl-01"
    fig, axs = plt.subplots(2, 1, figsize=(8, 5), sharey=True)
    for ax, seq, cor in ((axs[0], queda, SERIES[0]), (axs[1], adl, SERIES[0])):
        acc = pd.read_csv(R / f"{seq}-acc.csv", header=None, names=COLS_ACC)
        t = acc.t_ms / 1000
        ax.plot(t, acc.SV, color=cor, linewidth=1.5)
        ax.axhline(lim, color=TEXTO_2, linewidth=1, linestyle="--")
        ax.text(t.iloc[-1], lim, f"{lim} g", ha="right", va="bottom", fontsize=8, color=TEXTO_2)
        r = rot[rot.seq == seq]
        sync = pd.read_csv(R / f"{seq}-data.csv", header=None)  # quadro, tempo (ms)[, SV]
        tempo_quadro = sync.set_index(0)[1] / 1000
        for lab, cor_fundo, nome in ((0, "#f2a600", "caindo"), (1, CRITICO, "no chão")):
            fr = r[r.label == lab].frame
            if len(fr):
                t0, t1 = tempo_quadro.reindex(fr).min(), tempo_quadro.reindex(fr).max()
                ax.axvspan(t0, t1, color=cor_fundo, alpha=0.18, linewidth=0, label=f"rótulo: {nome}")
        tipo = "queda" if seq.startswith("fall") else "atividade normal"
        ax.set_title(f"{seq} ({tipo}): vetor resultante do acelerômetro")
        ax.set_ylabel("SV (g)")
        if len(r[r.label >= 0]):
            ax.legend(loc="upper left")
    axs[1].set_xlabel("tempo desde o início da sequência (s)")
    fig.tight_layout()
    salvar(fig, "urfall_acelerometro_queda_vs_adl.png")

    # Figura 2: pico de SV por sequência, quedas x ADLs (pontos)
    fig, ax = plt.subplots(figsize=(7, 2.8))
    for y, (tipo, cor) in enumerate((("queda", SERIES[0]), ("atividade normal (ADL)", SERIES[1]))):
        v = s[s.tipo == tipo].SV_pico_g
        jitter = np.random.default_rng(0).uniform(-0.15, 0.15, len(v))
        ax.scatter(v, y + jitter, s=28, color=cor, edgecolor="white", linewidth=1, zorder=3)
    ax.axvline(lim, color=TEXTO_2, linewidth=1, linestyle="--")
    ax.set_yticks([0, 1], ["quedas (30)", "ADLs (40)"])
    ax.set_ylim(-0.6, 1.6)
    ax.invert_yaxis()
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("pico do vetor resultante na sequência (g)")
    ax.set_title("Pico de aceleração por sequência")
    salvar(fig, "urfall_pico_sv.png")

    escrever_md("urfall_tabelas.md", partes)


if __name__ == "__main__":
    main()
