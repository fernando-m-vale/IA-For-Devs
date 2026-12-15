"""Extração de keypoints com YOLOv8n-pose (CPU) para REHAB24-6 e UR Fall.

Subcomandos:
  rehab    REHAB24-6, câmera horizontal (Camera17), só os trechos de repetição das
           anotações, 15 FPS (1 a cada 2 quadros). Em cada quadro escolhe a detecção
           mais próxima do esqueleto 2D do mocap (mesma câmera); sem mocap válido,
           cai para a maior caixa mais central. Grava erro por articulação vs mocap.
  rehab-multi  refaz só os quadros com > 1 pessoa guardando todas as detecções
           (para a seleção do paciente sem mocap).
  urfall-multi idem para o UR Fall (seleção com continuidade em quedas.py).
  urfall   UR Fall, câmera 0, metade RGB (direita) de cada MP4, todos os quadros;
           e YOLOv8n (detecção) a 1 FPS guardando caixas de bed/chair/couch.
  avaliar  Tabela de qualidade (erro px, erro / tronco, PCK@0.2) por exercício e luz,
           quadros sem paciente, tempo total e 3 quadros de exemplo com o esqueleto.

Idempotente e retomável: cada vídeo vira um parquet em data/processed/pose_partes/;
vídeos já processados são pulados. Ao fim, as partes são juntadas em
data/processed/rehab24_pose.parquet / urfall_pose.parquet / urfall_objetos.parquet.

Uso: poetry run python src/extrair_pose.py {rehab,urfall,avaliar} [--limite N]
"""

from __future__ import annotations

import argparse
import io
import json
import re
import sys
import time
import zipfile
from pathlib import Path

import cv2
import numpy as np
import pandas as pd

sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)

RAIZ = Path(__file__).resolve().parents[1]
RAW = RAIZ / "data" / "raw"
PROC = RAIZ / "data" / "processed"
PARTES = PROC / "pose_partes"
LOGS = RAIZ / "logs"
MODELOS = RAIZ / "models"
REHAB = RAW / "rehab24-6"
URFALL = RAW / "urfall"

KP = ["nariz", "olho_e", "olho_d", "orelha_e", "orelha_d", "ombro_e", "ombro_d",
      "cotovelo_e", "cotovelo_d", "punho_e", "punho_d", "quadril_e", "quadril_d",
      "joelho_e", "joelho_d", "tornozelo_e", "tornozelo_d"]
# COCO (YOLO) -> articulação equivalente do esqueleto do mocap (joints_names.txt).
# "LeftArm" é a articulação do ombro (LeftShoulder é a clavícula); "LeftUpLeg" é o
# quadril; "LeftLeg" o joelho; "LeftFoot" o tornozelo. Rosto fica de fora (o mocap
# só tem Head, no centro da cabeça).
COCO_MOCAP = {
    "ombro_e": "LeftArm", "ombro_d": "RightArm",
    "cotovelo_e": "LeftForeArm", "cotovelo_d": "RightForeArm",
    "punho_e": "LeftHand", "punho_d": "RightHand",
    "quadril_e": "LeftUpLeg", "quadril_d": "RightUpLeg",
    "joelho_e": "LeftLeg", "joelho_d": "RightLeg",
    "tornozelo_e": "LeftFoot", "tornozelo_d": "RightFoot",
}
IDX_COCO = [KP.index(k) for k in COCO_MOCAP]
CLASSES_OBJ = {56: "chair", 57: "couch", 59: "bed"}

_log_f = None


def log(msg: str):
    global _log_f
    linha = f"{time.strftime('%H:%M:%S')} {msg}"
    print(linha)
    if _log_f is None:
        LOGS.mkdir(exist_ok=True)
        _log_f = open(LOGS / "extrair_pose.log", "a", encoding="utf-8")
    _log_f.write(linha + "\n")
    _log_f.flush()


def fmt_t(s: float) -> str:
    s = int(s)
    return f"{s // 3600}h{s % 3600 // 60:02d}m" if s >= 3600 else f"{s // 60}m{s % 60:02d}s"


class Progresso:
    """Conta quadros feitos nesta execução e estima o tempo restante."""

    def __init__(self, total: int):
        self.total, self.feito, self.t0 = total, 0, time.perf_counter()

    def soma(self, n: int) -> str:
        self.feito += n
        dt = time.perf_counter() - self.t0
        taxa = self.feito / dt if dt else 0
        eta = (self.total - self.feito) / taxa if taxa else 0
        return (f"{self.feito:,}/{self.total:,} quadros ({100 * self.feito / max(self.total, 1):.0f}%), "
                f"{1000 / taxa if taxa else 0:.0f} ms/quadro, decorrido {fmt_t(dt)}, ETA {fmt_t(eta)}")


def modelo(nome: str):
    from ultralytics import YOLO
    MODELOS.mkdir(exist_ok=True)
    caminho = MODELOS / nome
    return YOLO(str(caminho) if caminho.exists() else nome)


def deteccoes(r) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """caixas (n,4 xyxy), conf caixa (n,), keypoints (n,17,2), conf keypoints (n,17)."""
    if r.boxes is None or len(r.boxes) == 0:
        return np.zeros((0, 4)), np.zeros(0), np.zeros((0, 17, 2)), np.zeros((0, 17))
    return (r.boxes.xyxy.numpy(), r.boxes.conf.numpy(),
            r.keypoints.xy.numpy(), r.keypoints.conf.numpy())


def maior_central(caixas: np.ndarray, w: int, h: int) -> int:
    """Maior caixa, penalizada pela distância do centro ao centro da imagem."""
    area = (caixas[:, 2] - caixas[:, 0]) * (caixas[:, 3] - caixas[:, 1]) / (w * h)
    cx = (caixas[:, 0] + caixas[:, 2]) / 2 / w
    cy = (caixas[:, 1] + caixas[:, 3]) / 2 / h
    dist = np.hypot(cx - 0.5, cy - 0.5)
    return int(np.argmax(area * (1 - dist)))


def linha_kp(xy: np.ndarray | None, conf: np.ndarray | None) -> dict:
    if xy is None:
        xy, conf = np.full((17, 2), np.nan), np.full(17, np.nan)
    d = {}
    for i, k in enumerate(KP):
        d[f"{k}_x"] = np.float32(xy[i, 0])
        d[f"{k}_y"] = np.float32(xy[i, 1])
        d[f"{k}_c"] = np.float32(conf[i])
    return d


# ----------------------------------------------------------------------------- REHAB24-6

def carregar_mocap(video_id: str) -> np.ndarray | None:
    """Esqueleto 2D do mocap projetado na Camera17, só as 12 articulações de COCO_MOCAP:
    (quadros, 12, 2) em pixels do vídeo 1920x1080 (verificado sobrepondo ao quadro);
    índice = número do quadro do vídeo de 30 FPS, base 0."""
    arqs = list((REHAB / "2d_joints").glob(f"Ex*/{video_id}-c17-30fps.npy"))
    if not arqs:
        return None
    nomes = [l.split(":", 1)[1].strip() for l in (REHAB / "joints_names.txt").read_text().splitlines() if ":" in l]
    idx = [nomes.index(j) for j in COCO_MOCAP.values()]
    return np.load(arqs[0])[:, idx].astype(np.float32)


def tarefas_rehab() -> pd.DataFrame:
    seg = pd.read_csv(REHAB / "Segmentation.csv", sep=";")
    seg["arquivo"] = [next((REHAB / "videos").glob(f"Ex{e}/{v}-Camera17-*.mp4"))
                      for v, e in zip(seg.video_id, seg.exercise_id)]
    return seg


def processar_video_rehab(yolo, video_id: str, reps: pd.DataFrame, prog: Progresso) -> pd.DataFrame:
    mocap = carregar_mocap(video_id)
    caminho = reps.arquivo.iloc[0]
    cap = cv2.VideoCapture(str(caminho))
    w, h = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    # quadro (base 0 do vídeo) -> repetição; 15 FPS = quadros pares de cada trecho
    alvo = {}
    for r in reps.itertuples():
        for q in range(r.first_frame, r.last_frame + 1, 2):
            alvo[q] = r
    ultimo = max(alvo)
    linhas = []
    q = -1
    while q < ultimo:
        if not cap.grab():
            break
        q += 1
        if q not in alvo:
            continue
        ok, img = cap.retrieve()
        if not ok:
            break
        r = alvo[q]
        t = time.perf_counter()
        res = yolo.predict(img, device="cpu", verbose=False)[0]
        ms = 1000 * (time.perf_counter() - t)
        caixas, cconf, kxy, kc = deteccoes(res)
        ref = mocap[q] if mocap is not None and q < len(mocap) else None
        ref_ok = ref is not None and np.isfinite(ref).all()
        escolhido, metodo, dist_sel = -1, "nenhuma", np.nan
        if len(caixas):
            if ref_ok:
                d = np.nanmean(np.linalg.norm(kxy[:, IDX_COCO] - ref[None], axis=2), axis=1)
                escolhido, metodo, dist_sel = int(np.argmin(d)), "mocap", float(d.min())
            else:
                escolhido, metodo = maior_central(caixas, w, h), "maior_central"
        linha = {
            "video_id": video_id, "repeticao": r.repetition_number, "exercicio": r.exercise_id,
            "correto": r.correctness, "luz": r.lights_on, "orientacao": r.cam17_orientation,
            "pessoa_extra": r.extra_person_in_cam17, "mocap_erroneo": r.mocap_erroneous,
            "quadro": q, "n_pessoas": len(caixas), "pessoa_id": escolhido, "selecao": metodo,
            "conf_caixa": np.float32(cconf[escolhido]) if escolhido >= 0 else np.nan,
            "dist_mocap_px": np.float32(dist_sel), "ms": np.float32(ms),
        }
        linha.update(linha_kp(kxy[escolhido] if escolhido >= 0 else None,
                              kc[escolhido] if escolhido >= 0 else None))
        # referência do mocap nas 12 articulações equivalentes (para o erro)
        for i, k in enumerate(COCO_MOCAP):
            linha[f"mocap_{k}_x"] = np.float32(ref[i, 0]) if ref_ok else np.nan
            linha[f"mocap_{k}_y"] = np.float32(ref[i, 1]) if ref_ok else np.nan
        linhas.append(linha)
        if len(linhas) % 200 == 0:
            log(f"  {video_id}: {prog.soma(200)}")
    cap.release()
    prog.soma(len(linhas) % 200)
    return pd.DataFrame(linhas)


def rodar_rehab(limite: int | None):
    seg = tarefas_rehab()
    destino = PARTES / "rehab24"
    destino.mkdir(parents=True, exist_ok=True)
    videos = sorted(seg.video_id.unique())[:limite]
    pendentes = [v for v in videos if not (destino / f"{v}.parquet").exists()]
    quadros = lambda v: sum(len(range(a, b + 1, 2)) for a, b in  # noqa: E731
                            seg.loc[seg.video_id == v, ["first_frame", "last_frame"]].values)
    total = sum(quadros(v) for v in pendentes)
    log(f"REHAB24-6: {len(videos)} vídeos, {len(videos) - len(pendentes)} já feitos, "
        f"{len(pendentes)} pendentes ({total:,} quadros a 15 FPS)")
    yolo = modelo("yolov8n-pose.pt")
    prog = Progresso(total)
    t0 = time.perf_counter()
    for i, v in enumerate(pendentes, 1):
        tv = time.perf_counter()
        df = processar_video_rehab(yolo, v, seg[seg.video_id == v], prog)
        df["seg_video"] = np.float32(time.perf_counter() - tv)
        df.to_parquet(destino / f"{v}.parquet.part", index=False)
        (destino / f"{v}.parquet.part").replace(destino / f"{v}.parquet")
        log(f"[{i}/{len(pendentes)}] {v} ok: {len(df):,} quadros em {fmt_t(time.perf_counter() - tv)}; "
            f"{prog.soma(0)}")
    juntar(destino, PROC / "rehab24_pose.parquet")
    log(f"REHAB24-6 concluído em {fmt_t(time.perf_counter() - t0)} nesta execução")


def rodar_rehab_multi(limite: int | None):
    """Reinferência só nos quadros com > 1 pessoa, guardando TODAS as detecções (caixa,
    conf, 17 keypoints) para a seleção do paciente sem mocap (classificar_repeticoes).
    Formato longo em data/processed/rehab24_deteccoes.parquet: uma linha por detecção."""
    base = pd.read_parquet(PROC / "rehab24_pose.parquet",
                           columns=["video_id", "exercicio", "quadro", "n_pessoas"])
    multi = base[base.n_pessoas > 1]
    destino = PARTES / "rehab24_deteccoes"
    destino.mkdir(parents=True, exist_ok=True)
    videos = sorted(multi.video_id.unique())[:limite]
    pendentes = [v for v in videos if not (destino / f"{v}.parquet").exists()]
    total = int(multi.video_id.isin(pendentes).sum())
    log(f"REHAB24-6 (todas as detecções): {len(videos)} vídeos com quadros de > 1 pessoa, "
        f"{len(pendentes)} pendentes ({total:,} quadros)")
    yolo = modelo("yolov8n-pose.pt")
    prog = Progresso(total)
    for i, v in enumerate(pendentes, 1):
        tv = time.perf_counter()
        mv = multi[multi.video_id == v]
        alvo, ultimo = set(mv.quadro), int(mv.quadro.max())
        arq = next((REHAB / "videos").glob(f"Ex{mv.exercicio.iloc[0]}/{v}-Camera17-*.mp4"))
        cap = cv2.VideoCapture(str(arq))
        linhas, q = [], -1
        while q < ultimo and cap.grab():
            q += 1
            if q not in alvo:
                continue
            ok, img = cap.retrieve()
            if not ok:
                break
            caixas, cconf, kxy, kc = deteccoes(yolo.predict(img, device="cpu", verbose=False)[0])
            for d in range(len(caixas)):
                linha = {"video_id": v, "quadro": q, "det": d, "conf_caixa": np.float32(cconf[d]),
                         "x1": np.float32(caixas[d, 0]), "y1": np.float32(caixas[d, 1]),
                         "x2": np.float32(caixas[d, 2]), "y2": np.float32(caixas[d, 3])}
                linha.update(linha_kp(kxy[d], kc[d]))
                linhas.append(linha)
        cap.release()
        prog.soma(len(alvo))
        df = pd.DataFrame(linhas)
        df.to_parquet(destino / f"{v}.parquet.part", index=False)
        (destino / f"{v}.parquet.part").replace(destino / f"{v}.parquet")
        log(f"[{i}/{len(pendentes)}] {v} ok: {len(alvo):,} quadros em {fmt_t(time.perf_counter() - tv)}; "
            f"{prog.soma(0)}")
    juntar(destino, PROC / "rehab24_deteccoes.parquet")


# ----------------------------------------------------------------------------- UR Fall

def rotulos_urfall() -> pd.DataFrame:
    cols = ["seq", "quadro", "rotulo"]
    return pd.concat([pd.read_csv(URFALL / f, header=None, usecols=[0, 1, 2], names=cols)
                      for f in ["urfall-cam0-falls.csv", "urfall-cam0-adls.csv"]])


def processar_video_urfall(pose, det, seq: str, rot: pd.DataFrame, prog: Progresso):
    cap = cv2.VideoCapture(str(URFALL / f"{seq}-cam0.mp4"))
    fps = cap.get(cv2.CAP_PROP_FPS) or 30
    passo_obj = max(1, round(fps))  # 1 FPS
    rot_q = dict(zip(rot.quadro, rot.rotulo))
    linhas, objs, q = [], [], -1
    while True:
        ok, img = cap.read()
        if not ok:
            break
        q += 1
        h, w = img.shape[:2]
        rgb = np.ascontiguousarray(img[:, w // 2:])  # metade direita = RGB
        t = time.perf_counter()
        res = pose.predict(rgb, device="cpu", verbose=False)[0]
        ms = 1000 * (time.perf_counter() - t)
        caixas, cconf, kxy, kc = deteccoes(res)
        j = maior_central(caixas, rgb.shape[1], rgb.shape[0]) if len(caixas) else -1
        linha = {"seq": seq, "tipo": seq.split("-")[0], "quadro": q,
                 "rotulo": rot_q.get(q + 1, np.nan),  # CSV dos autores numera a partir de 1
                 "n_pessoas": len(caixas), "pessoa_id": j,
                 "conf_caixa": np.float32(cconf[j]) if j >= 0 else np.nan, "ms": np.float32(ms)}
        for c, k in zip(("x1", "y1", "x2", "y2"), range(4)):
            linha[f"caixa_{c}"] = np.float32(caixas[j, k]) if j >= 0 else np.nan
        linha.update(linha_kp(kxy[j] if j >= 0 else None, kc[j] if j >= 0 else None))
        linhas.append(linha)
        if q % passo_obj == 0:
            rd = det.predict(rgb, device="cpu", verbose=False, classes=list(CLASSES_OBJ))[0]
            for b, c, cl in zip(rd.boxes.xyxy.numpy(), rd.boxes.conf.numpy(), rd.boxes.cls.numpy()):
                objs.append({"seq": seq, "quadro": q, "classe": CLASSES_OBJ[int(cl)], "conf": np.float32(c),
                             "x1": b[0], "y1": b[1], "x2": b[2], "y2": b[3]})
    cap.release()
    prog.soma(len(linhas))
    obj_df = pd.DataFrame(objs, columns=["seq", "quadro", "classe", "conf", "x1", "y1", "x2", "y2"])
    return pd.DataFrame(linhas), obj_df


def rodar_urfall(limite: int | None):
    seqs = sorted(p.name.removesuffix("-cam0.mp4") for p in URFALL.glob("*-cam0.mp4"))[:limite]
    dp, do = PARTES / "urfall_pose", PARTES / "urfall_objetos"
    dp.mkdir(parents=True, exist_ok=True)
    do.mkdir(parents=True, exist_ok=True)
    pendentes = [s for s in seqs if not (dp / f"{s}.parquet").exists()]
    total = sum(int(cv2.VideoCapture(str(URFALL / f"{s}-cam0.mp4")).get(cv2.CAP_PROP_FRAME_COUNT))
                for s in pendentes)
    log(f"UR Fall: {len(seqs)} sequências, {len(seqs) - len(pendentes)} já feitas, "
        f"{len(pendentes)} pendentes (~{total:,} quadros)")
    pose, det = modelo("yolov8n-pose.pt"), modelo("yolov8n.pt")
    rot = rotulos_urfall()
    prog = Progresso(total)
    t0 = time.perf_counter()
    for i, s in enumerate(pendentes, 1):
        tv = time.perf_counter()
        df, obj = processar_video_urfall(pose, det, s, rot[rot.seq == s], prog)
        df["seg_video"] = np.float32(time.perf_counter() - tv)
        obj.to_parquet(do / f"{s}.parquet", index=False)
        df.to_parquet(dp / f"{s}.parquet.part", index=False)  # pose por último: marca o vídeo como feito
        (dp / f"{s}.parquet.part").replace(dp / f"{s}.parquet")
        if i % 5 == 0 or i == len(pendentes):
            log(f"[{i}/{len(pendentes)}] {s} ok; {prog.soma(0)}")
    juntar(dp, PROC / "urfall_pose.parquet")
    juntar(do, PROC / "urfall_objetos.parquet")
    log(f"UR Fall concluído em {fmt_t(time.perf_counter() - t0)} nesta execução")


def rodar_urfall_multi():
    """UR Fall: reinferência só nos quadros com > 1 pessoa, guardando todas as detecções
    (para a seleção com continuidade em quedas.py). Rápido: poucas centenas de quadros."""
    base = pd.read_parquet(PROC / "urfall_pose.parquet", columns=["seq", "quadro", "n_pessoas"])
    multi = base[base.n_pessoas > 1]
    log(f"UR Fall (todas as detecções): {multi.seq.nunique()} sequências, {len(multi):,} quadros com > 1 pessoa")
    yolo = modelo("yolov8n-pose.pt")
    linhas = []
    for s, g in multi.groupby("seq"):
        alvo, ultimo = set(g.quadro), int(g.quadro.max())
        cap = cv2.VideoCapture(str(URFALL / f"{s}-cam0.mp4"))
        q = -1
        while q < ultimo:
            ok, img = cap.read()
            if not ok:
                break
            q += 1
            if q not in alvo:
                continue
            rgb = np.ascontiguousarray(img[:, img.shape[1] // 2:])
            caixas, cconf, kxy, kc = deteccoes(yolo.predict(rgb, device="cpu", verbose=False)[0])
            for d in range(len(caixas)):
                linha = {"seq": s, "quadro": q, "det": d, "conf_caixa": np.float32(cconf[d]),
                         "x1": np.float32(caixas[d, 0]), "y1": np.float32(caixas[d, 1]),
                         "x2": np.float32(caixas[d, 2]), "y2": np.float32(caixas[d, 3])}
                linha.update(linha_kp(kxy[d], kc[d]))
                linhas.append(linha)
        cap.release()
    df = pd.DataFrame(linhas)
    df.to_parquet(PROC / "urfall_deteccoes.parquet", index=False)
    log(f"gravado data/processed/urfall_deteccoes.parquet: {len(df):,} detecções")


def juntar(pasta: Path, destino: Path):
    partes = sorted(pasta.glob("*.parquet"))
    dfs = [d for d in (pd.read_parquet(p) for p in partes) if len(d)]
    df = pd.concat(dfs, ignore_index=True) if dfs else pd.DataFrame()
    df.to_parquet(destino, index=False)
    log(f"gravado {destino.relative_to(RAIZ)}: {len(df):,} linhas de {len(partes)} partes")


# ----------------------------------------------------------------------------- main

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("etapa", choices=["rehab", "rehab-multi", "urfall", "urfall-multi", "avaliar"])
    ap.add_argument("--limite", type=int, help="processa só os N primeiros vídeos (teste)")
    a = ap.parse_args()
    if a.etapa == "rehab":
        rodar_rehab(a.limite)
    elif a.etapa == "rehab-multi":
        rodar_rehab_multi(a.limite)
    elif a.etapa == "urfall-multi":
        rodar_urfall_multi()
    elif a.etapa == "urfall":
        rodar_urfall(a.limite)
    else:
        from avaliar_pose import avaliar
        avaliar()


if __name__ == "__main__":
    main()
