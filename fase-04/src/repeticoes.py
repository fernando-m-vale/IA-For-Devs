"""Funções puras das repetições (REHAB24-6): seleção do paciente sem mocap, suavização,
ângulos articulares, medidas por repetição e explicação por z-score.

Nada aqui lê vídeo nem roda modelo; tudo opera sobre os keypoints já extraídos
(data/processed/rehab24_pose.parquet e rehab24_deteccoes.parquet).
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.signal import savgol_filter

KP = ["nariz", "olho_e", "olho_d", "orelha_e", "orelha_d", "ombro_e", "ombro_d",
      "cotovelo_e", "cotovelo_d", "punho_e", "punho_d", "quadril_e", "quadril_d",
      "joelho_e", "joelho_d", "tornozelo_e", "tornozelo_d"]
CORPO = KP[5:]  # 12 articulações do corpo (sem rosto)
CONF_MIN = 0.3
FPS = 15.0  # amostragem usada na extração (1 a cada 2 quadros de 30 FPS)

# ângulo no vértice do meio, por lado
ANGULOS = {
    "ombro": ("quadril", "ombro", "cotovelo"),
    "cotovelo": ("ombro", "cotovelo", "punho"),
    "quadril": ("ombro", "quadril", "joelho"),
    "joelho": ("quadril", "joelho", "tornozelo"),
}
LADOS = {"e": "E", "d": "D"}
ESTATS = {"amp": "amplitude", "min": "ângulo mínimo", "max": "ângulo máximo",
          "vel": "velocidade de pico", "jerk": "irregularidade (jerk)"}
NOME_ANG = {"ombro": "do ombro", "cotovelo": "do cotovelo", "quadril": "do quadril",
            "joelho": "do joelho", "tronco": "da inclinação do tronco"}


# ----------------------------------------------------------------------------- seleção

def caixa_kp(xy: np.ndarray, conf: np.ndarray) -> np.ndarray:
    """Caixa (x1, y1, x2, y2) que envolve os keypoints confiáveis; NaN se não houver."""
    ok = conf >= CONF_MIN
    if ok.sum() < 2:
        return np.full(4, np.nan)
    p = xy[ok]
    return np.array([p[:, 0].min(), p[:, 1].min(), p[:, 0].max(), p[:, 1].max()])


def iou(a: np.ndarray, b: np.ndarray) -> float:
    if not (np.isfinite(a).all() and np.isfinite(b).all()):
        return 0.0
    ix = max(0.0, min(a[2], b[2]) - max(a[0], b[0]))
    iy = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    inter = ix * iy
    uni = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return float(inter / uni) if uni > 0 else 0.0


def pontuacao_central(caixas: np.ndarray, w: int, h: int) -> np.ndarray:
    """Área relativa × (1 − distância do centro da caixa ao centro da imagem)."""
    area = (caixas[:, 2] - caixas[:, 0]) * (caixas[:, 3] - caixas[:, 1]) / (w * h)
    cx = (caixas[:, 0] + caixas[:, 2]) / 2 / w
    cy = (caixas[:, 1] + caixas[:, 3]) / 2 / h
    return area * (1 - np.hypot(cx - 0.5, cy - 0.5))


def escolher(caixas: np.ndarray, caixas_kp: np.ndarray, anterior: np.ndarray | None,
             w: int = 1920, h: int = 1080, peso_iou: float = 1.0) -> int:
    """Regra sem mocap: maior caixa mais central (normalizada pela melhor do quadro)
    + continuidade (IoU com a caixa da pessoa escolhida no quadro anterior)."""
    s = pontuacao_central(caixas, w, h)
    s = s / s.max() if s.max() > 0 else s
    if anterior is not None:
        s = s + peso_iou * np.array([iou(c, anterior) for c in caixas_kp])
    return int(np.argmax(s))


def selecionar_video(quadros: list[int], dets: dict[int, tuple[np.ndarray, np.ndarray]],
                     unica: dict[int, np.ndarray], max_gap: int = 10,
                     w: int = 1920, h: int = 1080) -> dict[int, int]:
    """Percorre os quadros em ordem e escolhe uma detecção por quadro.

    dets[q] = (caixas (n,4), caixas_kp (n,4)) para quadros com > 1 pessoa;
    unica[q] = caixa_kp da única pessoa (quadros com 1 pessoa, escolha trivial = 0).
    Continuidade só vale se o quadro anterior estiver a ≤ max_gap quadros. Quadros sem
    ninguém não devem ser passados (quebram a continuidade pelo intervalo).
    """
    escolha, anterior, q_ant = {}, None, None
    for q in sorted(quadros):
        ant = anterior if (q_ant is not None and q - q_ant <= max_gap) else None
        if q in dets:
            caixas, ckp = dets[q]
            j = escolher(caixas, ckp, ant, w, h)
            anterior = ckp[j]
        else:
            j = 0
            anterior = unica.get(q)
        escolha[q], q_ant = j, q
    return escolha


# ----------------------------------------------------------------------------- séries

def angulo(a: np.ndarray, b: np.ndarray, c: np.ndarray) -> np.ndarray:
    """Ângulo em graus no vértice b, formado por a-b-c; a, b, c com forma (n, 2)."""
    v1, v2 = a - b, c - b
    cos = (v1 * v2).sum(-1) / (np.linalg.norm(v1, axis=-1) * np.linalg.norm(v2, axis=-1) + 1e-12)
    return np.degrees(np.arccos(np.clip(cos, -1, 1)))


def inclinacao(ombro: np.ndarray, quadril: np.ndarray) -> np.ndarray:
    """Inclinação do segmento quadril→ombro em relação à vertical (graus; 0 = em pé).
    Eixo y da imagem cresce para baixo."""
    v = ombro - quadril
    return np.degrees(np.arctan2(np.abs(v[:, 0]), -v[:, 1]))


def suavizar(xy: np.ndarray, conf: np.ndarray) -> np.ndarray:
    """xy (n, J, 2), conf (n, J): troca pontos de baixa confiança por interpolação
    linear no tempo e aplica Savitzky-Golay (janela 7 a 15 FPS ≈ 0,47 s, grau 2)."""
    out = xy.astype(float).copy()
    out[conf < CONF_MIN] = np.nan
    n = len(out)
    t = np.arange(n)
    for j in range(out.shape[1]):
        for d in range(2):
            s = out[:, j, d]
            ok = np.isfinite(s)
            if ok.sum() == 0:
                continue
            s = np.interp(t, t[ok], s[ok])
            if n >= 7:
                s = savgol_filter(s, 7, 2)
            out[:, j, d] = s
    return out


def jerk_adimensional(theta: np.ndarray, dt: float) -> float:
    """log10 do jerk adimensional: (T^5 / A^2) ∫ (d³θ/dt³)² dt. Maior = menos suave."""
    if len(theta) < 6:
        return np.nan
    T = dt * (len(theta) - 1)
    A = max(np.ptp(theta), 1.0)
    j = np.gradient(np.gradient(np.gradient(theta, dt), dt), dt)
    return float(np.log10((T ** 5 / A ** 2) * np.sum(j ** 2) * dt + 1e-12))


# ----------------------------------------------------------------------------- medidas

def series_angulos(xy: np.ndarray) -> dict[str, np.ndarray]:
    """xy suavizado (n, 12, 2) na ordem de CORPO -> séries de ângulos por lado."""
    p = {k: xy[:, i] for i, k in enumerate(CORPO)}
    s = {}
    for lado in LADOS:
        for nome, (a, b, c) in ANGULOS.items():
            s[f"{nome}_{lado}"] = angulo(p[f"{a}_{lado}"], p[f"{b}_{lado}"], p[f"{c}_{lado}"])
        s[f"tronco_{lado}"] = inclinacao(p[f"ombro_{lado}"], p[f"quadril_{lado}"])
    return s


def medidas(xy: np.ndarray, conf: np.ndarray, dt: float = 1 / FPS) -> dict[str, float]:
    """Medidas de uma repetição a partir dos 12 keypoints do corpo (n, 12, 2)."""
    xs = suavizar(xy, conf)
    p = {k: xs[:, i] for i, k in enumerate(CORPO)}
    meio_o = (p["ombro_e"] + p["ombro_d"]) / 2
    meio_q = (p["quadril_e"] + p["quadril_d"]) / 2
    tronco = float(np.nanmedian(np.linalg.norm(meio_o - meio_q, axis=1)))
    m = {"duracao_s": dt * len(xs)}
    amps = {}
    for nome, th in series_angulos(xs).items():
        vel = np.gradient(th, dt) if len(th) > 1 else np.zeros(1)
        m[f"amp_{nome}"] = amps[nome] = float(np.ptp(th))
        m[f"min_{nome}"] = float(th.min())
        m[f"max_{nome}"] = float(th.max())
        m[f"vel_{nome}"] = float(np.abs(vel).max())
        m[f"jerk_{nome}"] = jerk_adimensional(th, dt)
    for nome in [*ANGULOS, "tronco"]:
        e, d = amps[f"{nome}_e"], amps[f"{nome}_d"]
        m[f"assim_{nome}"] = abs(e - d) / ((e + d) / 2 + 1.0)
    # posições normalizadas pelo tronco (y da imagem cresce para baixo)
    for lado in LADOS:
        m[f"alt_punho_{lado}"] = float(np.max(p[f"ombro_{lado}"][:, 1] - p[f"punho_{lado}"][:, 1]) / tronco)
    m["desc_quadril"] = float(np.ptp(meio_q[:, 1]) / tronco)
    return m


def frase(medida: str, z: float) -> str:
    """'amp_ombro_d', -2.1 -> 'amplitude do ombro D 2,1 desvios abaixo do padrão'."""
    sentido = "acima" if z > 0 else "abaixo"
    v = "mais de 10" if abs(z) > 10 else f"{abs(z):.1f}".replace(".", ",")
    partes = medida.split("_")
    if medida == "duracao_s":
        nome = "duração"
    elif medida == "desc_quadril":
        nome = "descida do quadril"
    elif partes[0] == "alt":
        nome = f"altura máxima do punho {LADOS[partes[2]]}"
    elif partes[0] == "assim":
        nome = f"assimetria E/D {NOME_ANG[partes[1]]}"
    else:
        nome = f"{ESTATS[partes[0]]} {NOME_ANG[partes[1]]} {LADOS[partes[2]]}"
    return f"{nome} {v} desvios {sentido} do padrão"


def zscores(X: pd.DataFrame, pessoa: pd.Series, correto: pd.Series,
            piso: pd.Series | None = None) -> pd.DataFrame:
    """z ROBUSTO de cada medida de cada repetição contra as repetições CORRETAS das OUTRAS
    pessoas (a própria pessoa nunca entra na referência): (x − mediana) / (1,4826 × MAD).
    Mediana e MAD em vez de média e desvio-padrão porque poucos saltos de keypoint inflam o
    desvio e o pico. Piso do denominador: 5% da mediana absoluta e, se dado, `piso` por medida
    (ex.: 25% do desvio-padrão da medida no exercício inteiro), para que uma articulação que
    quase não se move nas corretas (MAD ~ 0) não gere z gigantes por tremor de keypoint."""
    Z = pd.DataFrame(np.nan, index=X.index, columns=X.columns)
    for p in pessoa.unique():
        ref = X[((pessoa != p) & (correto == 1)).values]
        med = ref.median()
        sd = 1.4826 * (ref - med).abs().median()
        sd = np.maximum(sd, 0.05 * ref.abs().median())
        if piso is not None:
            sd = np.maximum(sd, piso.reindex(sd.index).fillna(0))
        sd = sd.clip(lower=1e-6)
        alvo = (pessoa == p).values
        Z.loc[alvo] = ((X.loc[alvo] - med) / sd).values
    return Z


def principais_desvios(z: pd.Series, n: int = 3) -> list[dict]:
    top = z.dropna().abs().sort_values(ascending=False).head(n).index
    return [{"medida": k, "z": round(float(z[k]), 2), "frase": frase(k, float(z[k]))} for k in top]


# ----------------------------------------------------------------------------- calibração

REF_MIN_PCT = 20.0     # graus ou graus/s: abaixo disso a % não tem sentido (articulação quase parada)
VEL_IMPLAUSIVEL = 600.0  # graus/s: salto ou troca E/D de keypoint


def frase_calibrada(medida: str, x: float, ref: float) -> str | None:
    """Compara com as repetições de referência do próprio paciente, em unidades legíveis.
    Amplitude e velocidade: % se a referência for >= REF_MIN_PCT, senão em graus (°/s);
    ângulos mínimo/máximo em graus; altura do punho, descida do quadril e duração em %.
    jerk (log) e assimetria (razão) não têm frase calibrada."""
    if medida.startswith(("jerk_", "assim_")) or not np.isfinite([x, ref]).all():
        return None
    nome = frase(medida, 1.0).split(" 1,0 desvios")[0]
    alvo = "das suas repetições de referência"
    dif = x - ref
    if medida.startswith(("min_", "max_")):
        return f"{nome} {abs(dif):.0f}° {'acima' if dif > 0 else 'abaixo'} {alvo}"
    if medida.startswith(("amp_", "vel_")) and abs(ref) < REF_MIN_PCT:
        un = "°/s" if medida.startswith("vel_") else "°"
        return f"{nome} {abs(dif):.0f}{un} {'maior' if dif > 0 else 'menor'} que nas suas repetições de referência"
    if abs(ref) < 1e-6:
        return None
    pct = 100 * dif / abs(ref)
    return f"{nome} {abs(pct):.0f}% {'maior' if pct > 0 else 'menor'} que nas suas repetições de referência"


def desvios_calibrados(x: pd.Series, ref_med: pd.Series, ref_mad: pd.Series, piso: pd.Series,
                       n: int = 3) -> list[dict]:
    """Os n maiores desvios robustos em relação à calibração do paciente que têm frase legível.
    Articulações com velocidade de pico implausível são marcadas como provável artefato."""
    den = np.maximum(ref_mad.reindex(x.index), piso.reindex(x.index)).clip(lower=1e-6)
    z = ((x - ref_med.reindex(x.index)) / den).dropna()
    artef = {k.split("_", 1)[1] for k in x.index if k.startswith("vel_") and x[k] > VEL_IMPLAUSIVEL}
    out = []
    for k in z.abs().sort_values(ascending=False).index:
        f = frase_calibrada(k, float(x[k]), float(ref_med[k]))
        if f:
            d = {"medida": k, "z_calibrado": round(float(z[k]), 2), "frase": f}
            if k.split("_", 1)[-1] in artef and k.startswith(("vel_", "amp_", "min_", "max_")):
                d["frase"] += " (provável artefato de keypoint)"
                d["artefato"] = True
            out.append(d)
        if len(out) == n:
            break
    return out
