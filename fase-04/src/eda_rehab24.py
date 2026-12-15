"""Exploração do REHAB24-6 e teste de custo do YOLOv8-pose em CPU.

1) Anotações (Segmentation.csv): repetições corretas/incorretas por exercício e câmera.
2) Vídeos: resolução, FPS, duração por câmera.
3) YOLOv8n-pose em 1 vídeo inteiro da câmera horizontal (Camera17): ms/quadro, tempo
   total, estimativa para o dataset todo e só para a câmera horizontal; salva 1 quadro
   com o esqueleto e os keypoints em data/processed/.

Saídas: outputs/eda/rehab24_*.png, outputs/eda/rehab24_tabelas.md, outputs/eda/rehab24_videos.csv
Uso: poetry run python src/eda_rehab24.py [--video PM_000] [--pular-pose]
"""

import argparse
import re
import time

import cv2
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from eda_style import EDA, RAIZ, RAW, SERIES, TEXTO_2, escrever_md, md_tabela, salvar

R = RAW / "rehab24-6"
PROC = RAIZ / "data" / "processed" / "rehab24-6"
PESOS = RAIZ / "models" / "yolov8n-pose.pt"
EXERCICIOS = {1: "Ex1 abdução de braço", 2: "Ex2 braços V–W", 3: "Ex3 flexão na mesa",
              4: "Ex4 abdução de perna", 5: "Ex5 avanço (lunge)", 6: "Ex6 agachamento"}
CAMERA = {"Camera17": "horizontal (Camera17)", "Camera18": "vertical (Camera18)"}


def listar_videos() -> pd.DataFrame:
    linhas = []
    for p in sorted((R / "videos").rglob("*")):
        if p.suffix.lower() not in {".mp4", ".avi", ".mov", ".mkv"}:
            continue
        cam = re.search(r"Camera1[78]", str(p))
        vid = re.search(r"[A-Z]{2}_\d{3}", p.name) or re.search(r"[A-Z]{2}_\d{3}", str(p))
        cap = cv2.VideoCapture(str(p))
        fps = cap.get(cv2.CAP_PROP_FPS)
        n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        w, h = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        cap.release()
        linhas.append({"arquivo": str(p.relative_to(R)), "video_id": vid.group(0) if vid else p.stem,
                       "camera": cam.group(0) if cam else "?", "fps": fps, "quadros": n,
                       "duração_s": n / fps if fps else np.nan, "resolução": f"{w}x{h}",
                       "MB": p.stat().st_size / 1e6})
    return pd.DataFrame(linhas)


def secao_anotacoes(seg: pd.DataFrame, partes: list):
    seg = seg.assign(exercicio=seg.exercise_id.map(EXERCICIOS),
                     rotulo=seg.correctness.map({1: "correta", 0: "incorreta"}))
    t = pd.crosstab(seg.exercicio, seg.rotulo, margins=True, margins_name="total")
    t["% incorretas"] = 100 * t["incorreta"] / t["total"]
    dur = (seg.last_frame - seg.first_frame + 1) / 30
    seg["dur_s"] = dur
    d = seg.groupby("exercicio").dur_s.agg(["median", "min", "max"]).round(1)
    d.loc["total"] = [seg.dur_s.median().round(1), seg.dur_s.min().round(1), seg.dur_s.max().round(1)]
    d.columns = ["duração mediana (s)", "mín (s)", "máx (s)"]
    partes += [
        "## REHAB24-6: fisioterapia (vídeo)",
        f"{len(seg)} repetições anotadas em {seg.video_id.nunique()} gravações, {seg.person_id.nunique()} pessoas. "
        "As anotações são por gravação (quadros a 30 FPS) e valem para as duas câmeras, que são sincronizadas.",
        "### Repetições corretas/incorretas por exercício", md_tabela(t.join(d), floatfmt=".1f", index=True),
    ]

    # Por câmera: a pessoa aparece de frente/meio-perfil/perfil conforme a orientação
    vista17 = seg.cam17_orientation
    vista18 = vista17.map({"front": "profile", "profile": "front", "half-profile": "half-profile"})
    lin = []
    for cam, vista in (("Camera17", vista17), ("Camera18", vista18)):
        for v in ("front", "half-profile", "profile"):
            m = vista == v
            if not m.any():
                continue
            lin.append({"câmera": CAMERA[cam], "vista": v, "corretas": int((seg.correctness[m] == 1).sum()),
                        "incorretas": int((seg.correctness[m] == 0).sum())})
    partes += ["### Por câmera e vista da pessoa",
               "As duas câmeras filmam todas as repetições; muda o ângulo. Pela orientação anotada "
               "(`cam17_orientation`; a Camera18 é ortogonal):",
               md_tabela(pd.DataFrame(lin))]

    q = pd.DataFrame({
        "situação": ["luz apagada (luz natural fraca)", "dado de mocap com erro",
                     "outra pessoa visível na Camera17 (nível ≥ 2)", "outra pessoa visível na Camera18 (nível ≥ 2)"],
        "repetições": [int((seg.lights_on == 0).sum()), int((seg.mocap_erroneous == 1).sum()),
                       int((seg.extra_person_in_cam17 >= 2).sum()), int((seg.extra_person_in_cam18 >= 2).sum())],
    })
    partes += ["### Condições que afetam a estimativa de pose", md_tabela(q)]

    # Figura: corretas x incorretas por exercício (barras agrupadas)
    c = pd.crosstab(seg.exercicio, seg.rotulo).reindex(list(EXERCICIOS.values()))
    fig, ax = plt.subplots(figsize=(7.5, 3.6))
    y = np.arange(len(c))
    for k, (rot, cor) in enumerate((("correta", SERIES[0]), ("incorreta", SERIES[1]))):
        ax.barh(y + (k - 0.5) * 0.38, c[rot], height=0.36, color=cor, label=rot)
        for yi, v in zip(y, c[rot]):
            ax.text(v + 1, yi + (k - 0.5) * 0.38, str(v), va="center", fontsize=8, color=TEXTO_2)
    ax.set_yticks(y, c.index)
    ax.invert_yaxis()
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("repetições")
    ax.legend(ncol=2, loc="lower left", bbox_to_anchor=(0, 1.0))
    ax.set_title("Repetições corretas e incorretas por exercício", pad=22)
    salvar(fig, "rehab24_repeticoes.png")
    return seg


def secao_videos(v: pd.DataFrame, partes: list):
    v.to_csv(EDA / "rehab24_videos.csv", index=False)
    r = v.groupby("camera").agg(vídeos=("arquivo", "size"),
                                resolução=("resolução", lambda s: ", ".join(sorted(s.unique()))),
                                fps=("fps", lambda s: ", ".join(f"{x:.0f}" for x in sorted(s.unique()))),
                                quadros=("quadros", "sum"), horas=("duração_s", lambda s: s.sum() / 3600),
                                duração_mediana_s=("duração_s", "median"), duração_mín_s=("duração_s", "min"),
                                duração_máx_s=("duração_s", "max"), GB=("MB", lambda s: s.sum() / 1e3))
    r.index = r.index.map(lambda c: CAMERA.get(c, c))
    partes += ["### Vídeos", md_tabela(r, floatfmt=".1f", index=True)]


def secao_pose(v: pd.DataFrame, seg: pd.DataFrame, video_id: str | None, partes: list):
    from ultralytics import YOLO

    hor = v[v.camera == "Camera17"]
    if video_id is None:  # vídeo de duração mediana da câmera horizontal
        hor = hor.assign(d=(hor.duração_s - hor.duração_s.median()).abs())
        alvo = hor.sort_values("d").iloc[0]
    else:
        alvo = hor[hor.video_id == video_id].iloc[0]
    caminho = R / alvo.arquivo

    modelo = YOLO(str(PESOS))
    cap = cv2.VideoCapture(str(caminho))
    ok, quadro = cap.read()
    modelo.predict(quadro, device="cpu", verbose=False)  # aquecimento
    cap.set(cv2.CAP_PROP_POS_FRAMES, 0)

    seg_v = seg[seg.video_id == alvo.video_id]
    quadro_meio = int(seg_v.iloc[len(seg_v) // 2][["first_frame", "last_frame"]].mean()) if len(seg_v) else alvo.quadros // 2
    ms_inf, kps, confs, n_pessoas = [], [], [], []
    t0 = time.perf_counter()
    i = 0
    while True:
        ok, quadro = cap.read()
        if not ok:
            break
        r = modelo.predict(quadro, device="cpu", verbose=False)[0]
        ms_inf.append(sum(r.speed.values()))
        n_pessoas.append(len(r.boxes))
        if len(r.boxes):
            j = int(r.boxes.conf.argmax())  # pessoa de maior confiança
            kps.append(r.keypoints.xy[j].numpy())
            confs.append(r.keypoints.conf[j].numpy())
        else:
            kps.append(np.full((17, 2), np.nan))
            confs.append(np.zeros(17))
        if i == quadro_meio:
            from privacidade import borrar_rostos, pessoas_de_resultado
            img = r.plot(img=borrar_rostos(quadro, pessoas_de_resultado(r)))  # rosto borrado
            cv2.imwrite(str(EDA / "rehab24_pose_quadro.jpg"), img, [cv2.IMWRITE_JPEG_QUALITY, 85])
            print(f"figura: outputs/eda/rehab24_pose_quadro.jpg (quadro {i})")
        i += 1
    total = time.perf_counter() - t0
    cap.release()

    PROC.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(PROC / f"pose_{alvo.video_id}_Camera17.npz", xy=np.array(kps),
                        conf=np.array(confs), n_pessoas=np.array(n_pessoas))

    n = len(ms_inf)
    ms_wall = 1000 * total / n
    q_tot = v.quadros.sum()
    q_hor = v[v.camera == "Camera17"].quadros.sum()
    q_rep = int(((seg.last_frame - seg.first_frame + 1)).sum())
    est = lambda q: q * ms_wall / 1000 / 3600  # noqa: E731
    tab = pd.DataFrame({
        "medida": ["vídeo", "resolução / FPS", "quadros processados", "tempo total (s)",
                   "ms/quadro (parede: decodificação + modelo)", "ms/quadro (só modelo: pré + inferência + pós)",
                   "quadros com ≥ 1 pessoa", "quadros com > 1 pessoa (paciente + operador na borda)",
                   "velocidade vs. tempo real"],
        "valor": [f"{alvo.arquivo}", f"{alvo['resolução']} / {alvo.fps:.0f}", f"{n:,}", f"{total:.1f}",
                  f"{ms_wall:.1f}", f"{np.median(ms_inf):.1f} (mediana), p95 {np.percentile(ms_inf, 95):.1f}",
                  f"{100 * np.mean(np.array(n_pessoas) > 0):.1f}%", f"{100 * np.mean(np.array(n_pessoas) > 1):.1f}%",
                  f"{(n / alvo.fps) / total:.2f}x"],
    })
    est_tab = pd.DataFrame({
        "escopo": ["dataset inteiro (2 câmeras)", "só câmera horizontal (Camera17)",
                   "só trechos de repetição, câmera horizontal", "idem, amostrando 1 a cada 2 quadros (15 FPS)"],
        "quadros": [f"{q_tot:,}", f"{q_hor:,}", f"{q_rep:,}", f"{q_rep // 2:,}"],
        "horas estimadas": [est(q_tot), est(q_hor), est(q_rep), est(q_rep / 2)],
    })
    partes += ["### YOLOv8n-pose em CPU (1 vídeo inteiro)", md_tabela(tab),
               f"Estimativa linear com {ms_wall:.1f} ms/quadro (tempo de parede medido acima):",
               md_tabela(est_tab, floatfmt=".1f"),
               "Quadro com o esqueleto: `outputs/eda/rehab24_pose_quadro.jpg`. Keypoints do vídeo: "
               f"`data/processed/rehab24-6/pose_{alvo.video_id}_Camera17.npz`."]

    fig, ax = plt.subplots(figsize=(7.5, 2.8))
    ax.plot(np.arange(n) / alvo.fps, ms_inf, color=SERIES[0], linewidth=0.8)
    ax.axhline(np.median(ms_inf), color=TEXTO_2, linestyle="--", linewidth=1)
    ax.annotate(f"mediana {np.median(ms_inf):.0f} ms", xy=(1, np.median(ms_inf)), xycoords=("axes fraction", "data"),
                xytext=(0, -4), textcoords="offset points", ha="right", va="top", fontsize=8, color=TEXTO_2,
                bbox=dict(boxstyle="square,pad=0.15", facecolor="white", edgecolor="none"))
    ax.set_xlabel("tempo do vídeo (s)")
    ax.set_ylabel("ms por quadro (modelo)")
    ax.set_title(f"YOLOv8n-pose em CPU: {alvo.video_id}, câmera horizontal")
    salvar(fig, "rehab24_pose_ms_quadro.png")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--video", default=None)
    ap.add_argument("--pular-pose", action="store_true")
    args = ap.parse_args()

    seg = pd.read_csv(R / "Segmentation.csv", sep=";")
    partes = []
    seg = secao_anotacoes(seg, partes)
    v = listar_videos()
    secao_videos(v, partes)
    if not args.pular_pose:
        secao_pose(v, seg, args.video, partes)
    escrever_md("rehab24_tabelas.md", partes)


if __name__ == "__main__":
    main()
