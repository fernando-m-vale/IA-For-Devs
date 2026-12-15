"""Borra rostos a partir dos keypoints (nariz, olhos, orelhas) antes de salvar qualquer
imagem ou vídeo em outputs/. Toda função que grava mídia deve passar por aqui.

Sem keypoints de rosto confiáveis, estima a cabeça acima do meio dos ombros; sem
ombros, usa o topo da caixa da pessoa. Prefere borrar demais a deixar um rosto visível.
"""

from __future__ import annotations

import cv2
import numpy as np

ROSTO = [0, 1, 2, 3, 4]  # nariz, olhos, orelhas (COCO)
OMBROS = [5, 6]
CONF_MIN = 0.3
CONF_FRACA = 0.1


def regioes_rosto(xy: np.ndarray, conf: np.ndarray, caixa: np.ndarray | None = None):
    """Lista de (centro (x, y), raio) a borrar para uma pessoa (vazia se não há como estimar)."""
    ok = conf[ROSTO] >= CONF_MIN
    om = conf[OMBROS] >= CONF_MIN
    larg_ombro = float(np.linalg.norm(xy[5] - xy[6])) if om.all() else 0.0
    if ok.any():
        p = xy[ROSTO][ok]
        extensao = float(np.ptp(p, axis=0).max()) if len(p) > 1 else 0.0
        return [(p.mean(axis=0), max(extensao * 1.1, larg_ombro * 0.45, 14.0))]
    if om.all():
        meio = xy[OMBROS].mean(axis=0)
        return [(meio - np.array([0.0, 0.6 * larg_ombro]), max(0.55 * larg_ombro, 14.0))]
    fraco = (conf[ROSTO] >= CONF_FRACA) & (np.abs(xy[ROSTO]).sum(axis=1) > 0)
    if fraco.any():  # rosto pouco visível (ex.: pessoa deitada): ainda é a melhor pista
        p = xy[ROSTO][fraco]
        alt = (caixa[3] - caixa[1]) if caixa is not None and np.isfinite(caixa).all() else 60.0
        return [(p.mean(axis=0), max(float(np.ptp(p, axis=0).max()) * 1.5, 0.3 * alt, 14.0))]
    if caixa is not None and np.isfinite(caixa).all():
        x1, y1, x2, y2 = caixa
        w, h = x2 - x1, y2 - y1
        if w > h:  # deitada: a cabeça está numa das pontas
            r = max(0.3 * h, 14.0)
            cy = (y1 + y2) / 2
            return [(np.array([x1 + r, cy]), r), (np.array([x2 - r, cy]), r)]
        r = max(0.3 * w, 14.0)
        return [(np.array([(x1 + x2) / 2, y1 + r]), r)]  # em pé: topo da caixa
    return []


def regiao_rosto(xy, conf, caixa=None):
    """Primeira região (compatibilidade com os testes); None se não houver."""
    r = regioes_rosto(xy, conf, caixa)
    return r[0] if r else None


def borrar_rostos(img: np.ndarray, pessoas: list[tuple[np.ndarray, np.ndarray, np.ndarray | None]]) -> np.ndarray:
    """img BGR; pessoas = [(xy (17,2), conf (17,), caixa (4,) ou None), ...]. Devolve cópia."""
    out = img.copy()
    h, w = out.shape[:2]
    regioes = [r for xy, conf, caixa in pessoas
               for r in regioes_rosto(np.asarray(xy, float), np.nan_to_num(np.asarray(conf, float)), caixa)]
    for centro, raio in regioes:
        cx, cy = float(centro[0]), float(centro[1])
        raio = int(raio)
        x1, y1 = max(int(cx) - raio, 0), max(int(cy) - raio, 0)
        x2, y2 = min(int(cx) + raio, w), min(int(cy) + raio, h)
        if x2 <= x1 or y2 <= y1:
            continue
        roi = out[y1:y2, x1:x2]
        k = max(31, (raio // 2) * 2 + 1)
        borrado = cv2.GaussianBlur(cv2.resize(roi, None, fx=0.25, fy=0.25) if min(roi.shape[:2]) > 8 else roi,
                                   (k // 4 * 2 + 1, k // 4 * 2 + 1), 0)
        borrado = cv2.resize(borrado, (x2 - x1, y2 - y1), interpolation=cv2.INTER_LINEAR)
        mascara = np.zeros(roi.shape[:2], np.uint8)
        cv2.ellipse(mascara, (int(cx) - x1, int(cy) - y1), (raio, raio), 0, 0, 360, 255, -1)
        out[y1:y2, x1:x2] = np.where(mascara[..., None] > 0, borrado, roi)
    return out


def pessoas_de_resultado(r) -> list[tuple[np.ndarray, np.ndarray, np.ndarray]]:
    """Converte um resultado do ultralytics (pose) na lista esperada por borrar_rostos."""
    if r.boxes is None or len(r.boxes) == 0:
        return []
    xy, conf, cx = r.keypoints.xy.numpy(), r.keypoints.conf.numpy(), r.boxes.xyxy.numpy()
    return [(xy[i], conf[i], cx[i]) for i in range(len(cx))]


def borrar_com_modelo(img: np.ndarray, modelo_pose) -> tuple[np.ndarray, object]:
    """Roda o modelo de pose em img e borra o rosto de TODAS as pessoas detectadas."""
    r = modelo_pose.predict(img, device="cpu", verbose=False)[0]
    return borrar_rostos(img, pessoas_de_resultado(r)), r
