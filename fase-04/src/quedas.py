"""Detecção de quedas no UR Fall a partir da pose (vídeo) e comparação com o acelerômetro.

Por quadro (30 FPS, metade RGB 320x240): altura do quadril (meio dos quadris, ou centro
da caixa), velocidade vertical, inclinação do tronco, razão largura/altura da caixa e
presença da pessoa. Regra: alarme no primeiro quadro em que a pessoa está "deitada"
(caixa larga, tronco inclinado ou pessoa perdida) há K quadros seguidos, logo depois
de uma descida rápida, e a última posição conhecida NÃO está dentro da caixa de uma
cama ou sofá. Limiares escolhidos por validação cruzada estratificada (5 dobras por
sequência): escolhidos só nas sequências de treino, avaliados nas de teste.

Uso: poetry run python src/quedas.py
"""

from __future__ import annotations

import itertools
import sys
from dataclasses import dataclass

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from sklearn.model_selection import StratifiedKFold  # noqa: E402

from eda_style import RAIZ, SERIES, md_tabela  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)

PROC = RAIZ / "data" / "processed"
URFALL = RAIZ / "data" / "raw" / "urfall"
SAIDA = RAIZ / "outputs" / "video"
FPS = 30.0
ALTURA = 240.0
CONF_MIN = 0.3
LIMIAR_ACC_G = 2.5
MOVEIS = ("bed", "couch")
CONF_MOVEL = 0.4


@dataclass(frozen=True)
class Parametros:
    v_desc: float = 0.6   # velocidade de descida do quadril (alturas da imagem por segundo)
    razao: float = 1.2    # largura/altura da caixa a partir da qual a pessoa está "deitada"
    tronco: float = 60.0  # inclinação do tronco (graus) a partir da qual está "deitada"
    k: int = 15           # quadros seguidos "deitada" (0,5 s)
    janela: int = 45      # a descida tem de ter ocorrido até 1,5 s antes do início do "deitada"


GRADE = [Parametros(v, r, a) for v, r, a in itertools.product(
    [0.3, 0.45, 0.6, 0.8, 1.0, 1.3], [1.0, 1.2, 1.5], [45.0, 60.0])]


# ----------------------------------------------------------------------------- medidas

def medidas_quadro(df: pd.DataFrame) -> pd.DataFrame:
    """df: linhas de urfall_pose de UMA sequência, ordenadas por quadro."""
    df = df.sort_values("quadro").reset_index(drop=True)
    pres = df.pessoa_id.values >= 0
    qok = (df.quadril_e_c >= CONF_MIN) & (df.quadril_d_c >= CONF_MIN)
    ook = (df.ombro_e_c >= CONF_MIN) & (df.ombro_d_c >= CONF_MIN)
    hip_y = np.where(qok, (df.quadril_e_y + df.quadril_d_y) / 2, (df.caixa_y1 + df.caixa_y2) / 2)
    hip_x = np.where(qok, (df.quadril_e_x + df.quadril_d_x) / 2, (df.caixa_x1 + df.caixa_x2) / 2)
    hip_y = np.where(pres, hip_y, np.nan) / ALTURA
    # suaviza só dentro dos trechos com a pessoa presente (mediana móvel de 5 quadros)
    s = pd.Series(hip_y).rolling(5, center=True, min_periods=1).median()
    vy = np.gradient(s.interpolate(limit_area="inside").values) * FPS
    vy = np.where(pres, vy, np.nan)
    ox = (df.ombro_e_x + df.ombro_d_x) / 2 - (df.quadril_e_x + df.quadril_d_x) / 2
    oy = (df.ombro_e_y + df.ombro_d_y) / 2 - (df.quadril_e_y + df.quadril_d_y) / 2
    tronco = np.where(ook & qok, np.degrees(np.arctan2(np.abs(ox), -oy)), np.nan)
    razao = (df.caixa_x2 - df.caixa_x1) / (df.caixa_y2 - df.caixa_y1)
    return pd.DataFrame({"quadro": df.quadro, "rotulo": df.rotulo, "presente": pres,
                         "quadril_y": s.values, "quadril_x": np.where(pres, hip_x, np.nan),
                         "vy": vy, "tronco": tronco, "razao": razao.values})


def dentro_de_movel(x: float, y: float, moveis: np.ndarray) -> bool:
    """moveis (n, 4) em pixels da metade RGB; y aqui em pixels."""
    if not np.isfinite([x, y]).all() or len(moveis) == 0:
        return False
    return bool(((moveis[:, 0] <= x) & (x <= moveis[:, 2]) & (moveis[:, 1] <= y) & (y <= moveis[:, 3])).any())


def detectar(m: pd.DataFrame, p: Parametros, moveis: np.ndarray | None = None) -> int | None:
    """Índice (posição em m) do primeiro quadro de alarme, ou None. Usa só o passado."""
    moveis = np.zeros((0, 4)) if moveis is None else moveis
    pres = m.presente.values.astype(bool)
    deitada = (~pres) | (m.razao.values >= p.razao) | (np.nan_to_num(m.tronco.values) >= p.tronco)
    vy = np.nan_to_num(m.vy.values, nan=-np.inf)
    hx, hy = m.quadril_x.values, m.quadril_y.values * ALTURA
    # comprimento da sequência de "deitada" terminando em cada quadro
    seguidos = np.zeros(len(m), int)
    c = 0
    for t, d in enumerate(deitada):
        c = c + 1 if d else 0
        seguidos[t] = c
    # última posição conhecida da pessoa em cada quadro
    idx = np.where(pres, np.arange(len(m)), -1)
    ult = np.maximum.accumulate(idx) if len(idx) else idx
    for t in np.flatnonzero(seguidos >= p.k):
        inicio = t - seguidos[t] + 1
        if vy[max(0, inicio - p.janela): t + 1].max() < p.v_desc:
            continue
        u = ult[t]
        if u >= 0 and dentro_de_movel(hx[u], hy[u], moveis):
            continue
        return int(t)
    return None


# ----------------------------------------------------------------------------- dados

VY_MAPA = 0.3  # = menor v_desc da grade: o mapa da cena usa só quadros ANTES de qualquer descida candidata
CLASSES_MAPA = ("bed", "couch", "chair")
IOU_PESSOA_MAX = 0.5  # caixa de móvel que coincide com a pessoa no mesmo quadro é a própria pessoa


def selecao_continuidade(g: pd.DataFrame, det: pd.DataFrame) -> pd.DataFrame:
    """Mesma regra do REHAB24-6 (repeticoes.selecionar_video): maior caixa central +
    IoU com a pessoa do quadro anterior (até 20 quadros = 0,67 s a 30 FPS)."""
    import repeticoes as rp

    kx = [f"{k}_x" for k in rp.KP]
    ky = [f"{k}_y" for k in rp.KP]
    kc = [f"{k}_c" for k in rp.KP]
    dets, linhas_det = {}, {}
    for q, d in det.groupby("quadro"):
        d = d.sort_values("det")
        xy = np.stack([d[kx].values, d[ky].values], axis=-1)
        ckp = np.array([rp.caixa_kp(xy[i], d[kc].values[i]) for i in range(len(d))])
        dets[q], linhas_det[q] = (d[["x1", "y1", "x2", "y2"]].values, ckp), d
    g = g.sort_values("quadro").copy()
    unica = {}
    for _, r in g[g.n_pessoas == 1].iterrows():
        xy = np.array([[r[f"{k}_x"], r[f"{k}_y"]] for k in rp.KP])
        unica[r.quadro] = rp.caixa_kp(xy, np.array([r[f"{k}_c"] for k in rp.KP]))
    com_gente = list(g.quadro[g.n_pessoas > 0])
    escolha = rp.selecionar_video(com_gente, dets, unica, max_gap=20, w=320, h=240)
    for idx in g.index[g.n_pessoas > 1]:
        q = g.at[idx, "quadro"]
        j = escolha[q]
        d = linhas_det[q]
        lin = d[d.det == j].iloc[0]
        g.loc[idx, kx + ky + kc] = lin[kx + ky + kc].values
        g.loc[idx, ["caixa_x1", "caixa_y1", "caixa_x2", "caixa_y2"]] = lin[["x1", "y1", "x2", "y2"]].values
        g.at[idx, "pessoa_id"] = j
    return g


def mapa_cena(g: pd.DataFrame, m: pd.DataFrame, obj: pd.DataFrame) -> dict:
    """Móveis fixos da cena: detecções (YOLOv8n, 1 FPS, conf >= CONF_MOVEL) só nos quadros
    ANTES da primeira descida candidata (vy >= VY_MAPA), descartando caixas que coincidem
    com a pessoa naquele quadro. Nada detectado durante ou depois da queda entra no mapa."""
    import repeticoes as rp

    vy = np.nan_to_num(m.vy.values, nan=-np.inf)
    desc = np.flatnonzero(vy >= VY_MAPA)
    q_desc = int(m.quadro.iloc[desc[0]]) if len(desc) else int(m.quadro.max()) + 1
    o = obj[(obj.quadro < q_desc) & (obj.conf >= CONF_MOVEL)]
    pessoa = g.set_index("quadro")[["caixa_x1", "caixa_y1", "caixa_x2", "caixa_y2"]]
    mapa = {c: [] for c in CLASSES_MAPA}
    for r in o.itertuples():
        b = np.array([r.x1, r.y1, r.x2, r.y2], float)
        if r.quadro in pessoa.index and rp.iou(b, pessoa.loc[r.quadro].values.astype(float)) > IOU_PESSOA_MAX:
            continue
        if r.classe in mapa:
            mapa[r.classe].append(b)
    out = {c: np.array(v).reshape(-1, 4) for c, v in mapa.items()}
    out["quadro_limite"] = q_desc
    return out


def carregar(versao: str = "v2"):
    """v1 = desenho anterior (pessoa = maior caixa central quadro a quadro; móveis de TODOS os
    quadros, inclusive durante e depois da queda). v2 = seleção com continuidade + mapa da cena."""
    pose = pd.read_parquet(PROC / "urfall_pose.parquet")
    obj = pd.read_parquet(PROC / "urfall_objetos.parquet")
    det = pd.read_parquet(PROC / "urfall_deteccoes.parquet") if versao == "v2" else None
    seqs = {}
    for s, g in pose.groupby("seq"):
        sync = pd.read_csv(URFALL / f"{s}-data.csv", header=None, names=["quadro1", "t_ms", "sv"])
        acc = pd.read_csv(URFALL / f"{s}-acc.csv", header=None, names=["t_ms", "SV", "Ax", "Ay", "Az"])
        o = obj[obj.seq == s]
        trocas = 0
        if versao == "v2":
            g0 = g.sort_values("quadro")
            g = selecao_continuidade(g, det[det.seq == s])
            trocas = int((g.pessoa_id.values != g0.pessoa_id.values).sum())
            m = medidas_quadro(g)
            mapa = mapa_cena(g, m, o)
            moveis = np.vstack([mapa["bed"], mapa["couch"]])
        else:
            m = medidas_quadro(g)
            o1 = o[o.classe.isin(MOVEIS) & (o.conf >= CONF_MOVEL)]
            mapa, moveis = None, o1[["x1", "y1", "x2", "y2"]].values
        seqs[s] = {"m": m, "moveis": moveis, "mapa": mapa, "trocas_pessoa": trocas,
                   "t_ms": sync.set_index("quadro1").t_ms, "acc": acc, "queda": s.startswith("fall")}
    return seqs


def tempo(seq: dict, idx: int) -> float:
    """Tempo (s) do quadro de posição idx (base 0 -> quadro1 = idx + 1 no data.csv)."""
    t = seq["t_ms"]
    q = int(seq["m"].quadro.iloc[idx]) + 1
    return float(t.get(q, t.iloc[min(idx, len(t) - 1)])) / 1000


def inicio_queda(seq: dict) -> float | None:
    """Tempo (s) do primeiro quadro rotulado 0 (caindo); sem ele, o primeiro 1 (no chão)."""
    m = seq["m"]
    for rot in (0, 1):
        i = np.flatnonzero(m.rotulo.values == rot)
        if len(i):
            return tempo(seq, int(i[0]))
    return None


def inicio_chao(seq: dict) -> float | None:
    """Tempo (s) do primeiro quadro rotulado 1 (no chão)."""
    i = np.flatnonzero(seq["m"].rotulo.values == 1)
    return tempo(seq, int(i[0])) if len(i) else None


def alarme_acc(seq: dict) -> float | None:
    a = seq["acc"]
    i = np.flatnonzero(a.SV.values > LIMIAR_ACC_G)
    return float(a.t_ms.values[i[0]]) / 1000 if len(i) else None


def alarme_video(seq: dict, p: Parametros) -> float | None:
    cache = seq.setdefault("_cache", {})
    if p not in cache:
        i = detectar(seq["m"], p, seq["moveis"])
        cache[p] = tempo(seq, i) if i is not None else None
    return cache[p]


def placar(seqs: dict, nomes: list[str], p: Parametros) -> tuple[float, float]:
    """(recall − taxa de falso alarme, −latência média) para escolher parâmetros."""
    tp = fp = nq = na = 0
    lat = []
    for s in nomes:
        q = seqs[s]
        a = alarme_video(q, p)
        if q["queda"]:
            nq += 1
            if a is not None:
                tp += 1
                ini = inicio_queda(q)
                lat.append(a - ini if ini is not None else 0)
        else:
            na += 1
            fp += a is not None
    return (tp / max(nq, 1) - fp / max(na, 1), -np.mean(lat) if lat else -99)


# ----------------------------------------------------------------------------- avaliação

def validar(seqs: dict) -> tuple[pd.DataFrame, list[Parametros]]:
    nomes = np.array(sorted(seqs))
    y = np.array([seqs[s]["queda"] for s in nomes])
    escolhidos, linhas = [], []
    for dobra, (tr, te) in enumerate(StratifiedKFold(5, shuffle=True, random_state=0).split(nomes, y)):
        p = max(GRADE, key=lambda g: placar(seqs, list(nomes[tr]), g))
        escolhidos.append(p)
        for s in nomes[te]:
            linhas.append({"seq": s, "dobra": dobra, "queda": seqs[s]["queda"], "t_video": alarme_video(seqs[s], p)})
    r = pd.DataFrame(linhas)
    r["t_acc"] = [alarme_acc(seqs[s]) for s in r.seq]
    r["t_inicio"] = [inicio_queda(seqs[s]) for s in r.seq]
    r["t_chao"] = [inicio_chao(seqs[s]) for s in r.seq]
    return r.sort_values("seq").reset_index(drop=True), escolhidos


def resumo(r: pd.DataFrame) -> pd.DataFrame:
    r = r.copy()
    r["t_ou"] = r[["t_video", "t_acc"]].min(axis=1)
    r["t_e"] = r[["t_video", "t_acc"]].max(axis=1).where(r.t_video.notna() & r.t_acc.notna())
    linhas = []
    for nome, c in [("vídeo (pose, regra)", "t_video"), (f"acelerômetro (SV > {LIMIAR_ACC_G} g)", "t_acc"),
                    ("vídeo OU acelerômetro", "t_ou"), ("vídeo E acelerômetro", "t_e")]:
        q, a = r[r.queda], r[~r.queda]
        lat = (q[c] - q.t_inicio).dropna()
        lat_c = (q[c] - q.t_chao).dropna()
        linhas.append({"detector": nome, "quedas detectadas": f"{int(q[c].notna().sum())}/{len(q)}",
                       "recall": q[c].notna().mean(),
                       "falsos alarmes (ADL)": f"{int(a[c].notna().sum())}/{len(a)}",
                       "latência vs \"caindo\" (mediana, s)": lat.median(),
                       "latência vs \"no chão\" (mediana, s)": lat_c.median(),
                       "idem p90 (s)": lat_c.quantile(0.9)})
    return pd.DataFrame(linhas)


def niveis(r: pd.DataFrame) -> pd.DataFrame:
    """Estratégia em dois níveis: "verificar" = qualquer sensor; "urgente" = os dois."""
    v = r.t_video.notna() | r.t_acc.notna()
    u = r.t_video.notna() & r.t_acc.notna()
    linhas = []
    for nome, a in [("verificar (vídeo OU acelerômetro)", v), ("urgente (vídeo E acelerômetro)", u)]:
        linhas.append({"nível": nome, "quedas": f"{int(a[r.queda].sum())}/{int(r.queda.sum())}",
                       "falsos alarmes": f"{int(a[~r.queda].sum())}/{int((~r.queda).sum())}"})
    so_v = int((u ^ v)[r.queda].sum())
    linhas.append({"nível": "quedas só em \"verificar\" (nunca chegam a urgente)", "quedas": f"{so_v}/{int(r.queda.sum())}",
                   "falsos alarmes": f"{int((v & ~u)[~r.queda].sum())}/{int((~r.queda).sum())}"})
    return pd.DataFrame(linhas)


def diagnostico(seqs: dict, r: pd.DataFrame, escolhidos: list[Parametros]) -> tuple[pd.DataFrame, list[str]]:
    """Falsos alarmes dos dois sensores e quedas perdidas pelo vídeo, com o motivo pela regra.
    Usa os parâmetros da dobra em que cada sequência foi TESTE. Salva uma prancha (rosto borrado)."""
    import cv2

    from extrair_pose import modelo
    from privacidade import borrar_com_modelo

    obj = pd.read_parquet(PROC / "urfall_objetos.parquet")
    casos = list(r[~r.queda & r.t_video.notna() & r.t_acc.notna()].seq) + list(r[r.queda & r.t_video.isna()].seq)
    linhas, tiles = [], []
    pose = modelo("yolov8n-pose.pt")
    for s in casos:
        q, m = seqs[s], seqs[s]["m"]
        p = escolhidos[int(r.loc[r.seq == s, "dobra"].iloc[0])]
        i_sem, i_com = detectar(m, p, None), detectar(m, p, q["moveis"])
        if q["queda"]:
            if i_sem is not None and i_com is None:
                motivo = "alarme suprimido: última posição dentro de uma caixa de cama/sofá"
            elif not m.presente[m.rotulo == 1].any():
                motivo = "pessoa não detectada no chão"
            elif m.vy.max() < p.v_desc:
                motivo = "descida lenta"
            elif (m.rotulo == 1).sum() < p.k:
                motivo = (f"gravação termina {int((m.rotulo == 1).sum())} quadros após o primeiro \"no chão\" "
                          f"(regra exige {p.k})")
            else:
                motivo = "nunca ficou \"deitada\" por 0,5 s (pessoa escolhida pode ser outra)"
        else:
            motivo = "atividade com quadros rotulados \"deitado\" pelos autores"
        o = obj[obj.seq == s].groupby("classe").conf.max()
        linhas.append({"sequência": s, "alarme vídeo (s)": r.loc[r.seq == s, "t_video"].iloc[0],
                       "alarme acc (s)": r.loc[r.seq == s, "t_acc"].iloc[0],
                       "quadros \"deitado\" (rótulo)": int((m.rotulo == 1).sum()),
                       "pessoa presente (%)": 100 * m.presente.mean(),
                       "objetos (conf. máx.)": ", ".join(f"{k} {v:.2f}" for k, v in o.items()) or "-",
                       "motivo pela regra": motivo})
        i = i_com if i_com is not None else len(m) - 1
        cap = cv2.VideoCapture(str(URFALL / f"{s}-cam0.mp4"))
        cap.set(cv2.CAP_PROP_POS_FRAMES, int(m.quadro.iloc[i]))
        _, img = cap.read()
        cap.release()
        rgb, _ = borrar_com_modelo(np.ascontiguousarray(img[:, img.shape[1] // 2:]), pose)
        for b in q["moveis"][:1]:
            cv2.rectangle(rgb, (int(b[0]), int(b[1])), (int(b[2]), int(b[3])), (0, 165, 255), 2)
        u = np.flatnonzero(m.presente.values)
        if len(u):
            cv2.circle(rgb, (int(m.quadril_x.iloc[u[-1]]), int(m.quadril_y.iloc[u[-1]] * ALTURA)), 5, (71, 70, 236), -1)
        cv2.putText(rgb, s, (6, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.65, (255, 255, 255), 2, cv2.LINE_AA)
        tiles.append(rgb)
    while len(tiles) % 4:
        tiles.append(np.full_like(tiles[0], 255))
    cv2.imwrite(str(SAIDA / "quedas_erros.jpg"),
                np.vstack([np.hstack(tiles[i:i + 4]) for i in range(0, len(tiles), 4)]), [cv2.IMWRITE_JPEG_QUALITY, 88])
    return pd.DataFrame(linhas), casos


def antes_depois(r1, r2, res1, res2, niv1, niv2, seqs1, seqs2):
    c = list(res1.columns)
    linhas = []
    for (_, a), (_, b) in zip(res1.iterrows(), res2.iterrows()):
        linhas.append({"detector": a[c[0]], "quedas antes": a[c[1]], "quedas depois": b[c[1]],
                       "falsos alarmes antes": a[c[3]], "falsos alarmes depois": b[c[3]]})
    for (_, a), (_, b) in zip(niv1.iterrows(), niv2.iterrows()):
        linhas.append({"detector": f"nível: {a['nível']}", "quedas antes": a["quedas"], "quedas depois": b["quedas"],
                       "falsos alarmes antes": a["falsos alarmes"], "falsos alarmes depois": b["falsos alarmes"]})
    mud = []
    for s in sorted(r1.seq):
        t1 = r1.loc[r1.seq == s, "t_video"].iloc[0]
        t2 = r2.loc[r2.seq == s, "t_video"].iloc[0]
        if pd.isna(t1) != pd.isna(t2) or (pd.notna(t1) and pd.notna(t2) and abs(t1 - t2) > 0.05):
            q1, q2 = seqs1[s], seqs2[s]
            motivos = []
            if q2["trocas_pessoa"]:
                motivos.append(f"pessoa trocada em {q2['trocas_pessoa']} quadros")
            if len(q1["moveis"]) != len(q2["moveis"]):
                motivos.append(f"caixas de cama/sofá: {len(q1['moveis'])} → {len(q2['moveis'])}")
            mud.append({"sequência": s, "queda real": "sim" if q2["queda"] else "não",
                        "alarme vídeo antes (s)": t1, "alarme vídeo depois (s)": t2,
                        "por quê": "; ".join(motivos) or "limiares da dobra mudaram"})
    return pd.DataFrame(linhas), pd.DataFrame(mud)


def figura(seqs: dict, s: str, p: Parametros):
    q = seqs[s]
    m = q["m"]
    t = np.array([tempo(q, i) for i in range(len(m))])
    fig, ax = plt.subplots(3, 1, figsize=(8, 5.6), sharex=True)
    ax[0].plot(t, 1 - m.quadril_y, color=SERIES[0])
    ax[0].set_ylabel("altura do quadril\n(fração da imagem)")
    ax[1].plot(t, m.vy, color=SERIES[0])
    ax[1].axhline(p.v_desc, color="#9c9c9c", linestyle="--", linewidth=1)
    ax[1].set_ylabel("velocidade de descida\n(alturas/s)")
    a = q["acc"]
    ax[2].plot(a.t_ms / 1000, a.SV, color=SERIES[1])
    ax[2].axhline(LIMIAR_ACC_G, color="#9c9c9c", linestyle="--", linewidth=1)
    ax[2].set_ylabel("acelerômetro\nSV (g)")
    ax[2].set_xlabel("tempo (s)")
    tv, ta, ti = alarme_video(q, p), alarme_acc(q), inicio_queda(q)
    for x in ax:
        for tt, cor in [(ti, "#666666")]:
            if tt is not None:
                x.axvspan(tt, t[np.flatnonzero(m.rotulo.values == 1)[-1]] if (m.rotulo == 1).any() else tt,
                          color="#e6e6e6", zorder=0)
        if tv is not None:
            x.axvline(tv, color=SERIES[0], linewidth=1.5)
        if ta is not None:
            x.axvline(ta, color=SERIES[1], linewidth=1.5)
    ax[0].set_title(f"{s}: alarme do vídeo (linha azul) e do acelerômetro (linha laranja); "
                    "faixa cinza = rótulo caindo/no chão", fontsize=9, loc="left")
    fig.savefig(SAIDA / f"queda_{s}.png")
    plt.close(fig)


def main():
    SAIDA.mkdir(parents=True, exist_ok=True)
    seqs1 = carregar("v1")
    r1, _ = validar(seqs1)
    r1.to_csv(SAIDA / "quedas_por_sequencia_v1.csv", index=False)
    seqs = carregar("v2")
    r, escolhidos = validar(seqs)
    res = resumo(r)
    r.to_csv(SAIDA / "quedas_por_sequencia.csv", index=False)
    comp, mudou = antes_depois(r1, r, resumo(r1), res, niveis(r1), niveis(r), seqs1, seqs)
    p_final = max(GRADE, key=lambda g: placar(seqs, sorted(seqs), g))  # só para relatório/demonstração
    figura(seqs, "fall-01", p_final)
    perdida = []
    for s, q in seqs.items():
        if q["queda"]:
            m = q["m"]
            i1 = np.flatnonzero(m.rotulo.values == 1)
            if len(i1):
                perdida.append((~m.presente.values[i1]).mean())
    q_mov = sum(len(q["moveis"]) > 0 for q in seqs.values())
    niv = niveis(r)
    diag, _ = diagnostico(seqs, r, escolhidos)
    partes = [
        "# Quedas no UR Fall: vídeo (pose) × acelerômetro",
        "Regra do vídeo: alarme quando a pessoa está \"deitada\" (caixa larga, tronco inclinado ou "
        "pessoa perdida) há 0,5 s seguidos, depois de uma descida rápida do quadril nos 1,5 s anteriores, "
        "e a última posição conhecida não está dentro da caixa de uma cama ou sofá (YOLOv8n a 1 FPS, "
        f"conf ≥ {CONF_MOVEL}; {q_mov} das 70 sequências têm cama/sofá detectado).",
        f"Limiares escolhidos por validação cruzada estratificada (5 dobras por sequência), numa grade de "
        f"{len(GRADE)} combinações; cada dobra escolhe nos dados de treino e é avaliada nas de teste. "
        "Critério: recall − taxa de falso alarme; empate → menor latência.",
        "Parâmetros escolhidos por dobra: " + "; ".join(
            f"v ≥ {p.v_desc}, razão ≥ {p.razao}, tronco ≥ {p.tronco:.0f}°" for p in escolhidos),
        "Latência = alarme − primeiro quadro rotulado \"caindo\" e − primeiro quadro \"no chão\". Atenção: "
        "o trecho \"caindo\" dos autores tem exatamente 30 quadros (1 s) em todas as 30 quedas, ou seja, é "
        "uma marca convencional de 1 s antes do chão, não o início medido do movimento; a referência mais "
        "informativa é \"no chão\". O acelerômetro usa o mesmo relógio dos quadros (data.csv).",
        "## Antes × depois das correções de desenho",
        "v1: pessoa = maior caixa central quadro a quadro; cama/sofá detectados em QUALQUER quadro (inclusive "
        "durante e depois da queda) podiam suprimir o alarme. v2: seleção com continuidade (IoU com a pessoa do "
        "quadro anterior, mesma regra do REHAB24-6) e mapa da cena = móveis detectados só ANTES da primeira "
        f"descida candidata (vy ≥ {VY_MAPA} alturas/s), sem caixas que coincidem com a pessoa (IoU > "
        f"{IOU_PESSOA_MAX}). Mesma validação cruzada nas duas versões.", md_tabela(comp),
        "O que mudou por sequência:", md_tabela(mudou, ".2f") if len(mudou) else "nenhuma mudança",
        "## Resultado (v2)",
        md_tabela(res, ".2f"),
        "## Estratégia em dois níveis", md_tabela(niv),
        "## Erros: falsos alarmes dos dois sensores e quedas perdidas pelo vídeo",
        "Parâmetros da dobra em que cada sequência foi teste (validação cruzada; nenhuma sequência "
        "ajudou a escolher os próprios limiares).", md_tabela(diag, ".1f"),
        "Prancha `outputs/video/quedas_erros.jpg` (quadro do alarme, ou o último quadro nas quedas perdidas; "
        "caixa laranja = cama/sofá usada pela regra; ponto vermelho = último quadril conhecido; rostos borrados). "
        "Leitura visual (inspeção da prancha): nos 6 falsos alarmes dos dois sensores a pessoa está de joelhos, "
        "de quatro ou deitada NO CHÃO (ao lado da cama em adl-30/39/40; abaixando-se para pegar algo em "
        "adl-31/33/35), atividades que os autores incluíram por parecerem queda; não é deitar na cama. "
        "fall-13 (única queda perdida pelo vídeo na v2): na v1 a seleção escolhia uma segunda pessoa sentada à "
        "esquerda; a continuidade corrigiu 21 quadros, mas a gravação termina 12 quadros (0,4 s) depois do "
        "primeiro \"no chão\", menos que os 0,5 s exigidos. Na v1, fall-05 era perdida porque o YOLOv8n "
        "classificou o corpo caído como \"couch\" e essa caixa suprimiu o alarme; o mapa da cena resolve.",
        "Custo do mapa da cena: adl-21 (deitar num sofá preto, quarto escuro) virou falso alarme do vídeo, "
        "porque o sofá só é detectado depois que a pessoa está nele; antes da descida só a poltrona vermelha "
        "aparece como \"couch\". O acelerômetro não disparou nessa sequência, então o nível urgente não muda.",
        f"Nos quadros rotulados \"no chão\", a pessoa não é detectada em {100 * np.mean(perdida):.0f}% "
        "(média por sequência de queda); por isso a pessoa perdida conta como \"deitada\".",
        "Fusão formal fica para a Etapa 5; aqui só OU / E por sequência.",
        "Figura de exemplo: `outputs/video/queda_fall-01.png`.",
    ]
    (SAIDA / "quedas.md").write_text("\n\n".join(partes) + "\n", encoding="utf-8")
    print("\n\n".join(partes))


if __name__ == "__main__":
    main()
