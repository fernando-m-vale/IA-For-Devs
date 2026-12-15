"""Qualidade da pose extraída por extrair_pose.py (REHAB24-6 vs mocap) e resumo do UR Fall.

Saídas em outputs/pose/: qualidade_pose.md (tabelas), qualidade_pose_pck.png e
3 quadros de exemplo (luz acesa, luz apagada, operador presente) com o esqueleto
escolhido desenhado, as outras detecções em cinza e o mocap como referência.

Métricas, nas 12 articulações com equivalente no mocap (ombros, cotovelos, punhos,
quadris, joelhos, tornozelos):
  erro (px)        distância entre o keypoint do YOLO e a articulação do mocap projetada;
  erro / tronco    erro dividido pelo tamanho do tronco no mocap (meio dos ombros ao
                   meio dos quadris), para comparar pessoas e distâncias da câmera;
  PCK@0.2          fração de articulações com erro < 0,2 × tronco.
Repetições marcadas com mocap_erroneous = 1 ficam fora das métricas.
"""

from __future__ import annotations

import cv2
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from eda_style import RAIZ, SERIES, TEXTO_2, md_tabela
from extrair_pose import COCO_MOCAP, KP, PROC, REHAB, modelo
from privacidade import borrar_rostos, pessoas_de_resultado

SAIDA = RAIZ / "outputs" / "pose"
ARTS = list(COCO_MOCAP)
ESQ = [(5, 7), (7, 9), (6, 8), (8, 10), (5, 6), (5, 11), (6, 12), (11, 12),
       (11, 13), (13, 15), (12, 14), (14, 16), (0, 1), (0, 2), (1, 3), (2, 4)]


def erros(df: pd.DataFrame) -> pd.DataFrame:
    """Acrescenta erro por articulação (px), tronco (px) e métricas por quadro."""
    e = {}
    for k in ARTS:
        e[k] = np.hypot(df[f"{k}_x"] - df[f"mocap_{k}_x"], df[f"{k}_y"] - df[f"mocap_{k}_y"])
    err = pd.DataFrame(e)
    mx = lambda a, b, c: (df[f"mocap_{a}_{c}"] + df[f"mocap_{b}_{c}"]) / 2  # noqa: E731
    tronco = np.hypot(mx("ombro_e", "ombro_d", "x") - mx("quadril_e", "quadril_d", "x"),
                      mx("ombro_e", "ombro_d", "y") - mx("quadril_e", "quadril_d", "y"))
    out = df.copy()
    out["tronco_px"] = tronco
    out["erro_px"] = err.mean(axis=1)
    out["erro_tronco"] = out.erro_px / tronco
    out["pck02"] = (err.lt(0.2 * tronco.values[:, None])).mean(axis=1).where(err.notna().all(axis=1))
    for k in ARTS:
        out[f"err_{k}"] = err[k]
    return out


def resumo(g: pd.DataFrame) -> pd.Series:
    v = g[g.pessoa_id >= 0]
    return pd.Series({
        "quadros": len(g),
        "sem paciente (%)": 100 * (g.pessoa_id < 0).mean(),
        "erro mediano (px)": v.erro_px.median(),
        "erro médio (px)": v.erro_px.mean(),
        "erro / tronco (%)": 100 * v.erro_tronco.median(),
        "PCK@0.2 (%)": 100 * v.pck02.mean(),
    })


def tab_por(df: pd.DataFrame, chave, nomes=None) -> pd.DataFrame:
    t = df.groupby(chave).apply(resumo, include_groups=False).reset_index()
    if nomes:
        t = t.replace(nomes)
    t["quadros"] = t.quadros.map(lambda x: f"{int(x):,}")
    return t


def desenhar(img, r: pd.Series, outras: list[np.ndarray]) -> np.ndarray:
    img = img.copy()
    for b in outras:  # outras detecções do quadro, em cinza
        cv2.rectangle(img, (int(b[0]), int(b[1])), (int(b[2]), int(b[3])), (160, 160, 160), 3)
    pts = np.array([[r[f"{k}_x"], r[f"{k}_y"]] for k in KP])
    cor = tuple(int(SERIES[0][i:i + 2], 16) for i in (5, 3, 1))  # BGR
    for a, b in ESQ:
        if np.isfinite(pts[[a, b]]).all():
            cv2.line(img, tuple(pts[a].astype(int)), tuple(pts[b].astype(int)), cor, 6, cv2.LINE_AA)
    for p in pts:
        if np.isfinite(p).all():
            cv2.circle(img, tuple(p.astype(int)), 9, cor, -1, cv2.LINE_AA)
    laranja = tuple(int(SERIES[1][i:i + 2], 16) for i in (5, 3, 1))
    for k in ARTS:  # mocap: cruz laranja
        x, y = r[f"mocap_{k}_x"], r[f"mocap_{k}_y"]
        if np.isfinite([x, y]).all():
            cv2.drawMarker(img, (int(x), int(y)), laranja, cv2.MARKER_CROSS, 28, 5)
    txt = (f"{r.video_id} quadro {r.quadro} | luz {'acesa' if r.luz else 'apagada'} | "
           f"pessoas detectadas {r.n_pessoas} | erro {r.erro_px:.0f} px, PCK@0.2 {100 * r.pck02:.0f}%")
    cv2.rectangle(img, (0, 0), (img.shape[1], 60), (255, 255, 255), -1)
    cv2.putText(img, txt, (20, 42), cv2.FONT_HERSHEY_SIMPLEX, 1.1, (25, 25, 25), 2, cv2.LINE_AA)
    return img


def exemplos(df: pd.DataFrame) -> list[str]:
    ok = df[(df.pessoa_id >= 0) & df.pck02.notna() & (df.mocap_erroneo == 0)]
    casos = {
        "luz_acesa": ok[(ok.luz == 1) & (ok.pessoa_extra == 0) & (ok.n_pessoas == 1)],
        "luz_apagada": ok[(ok.luz == 0) & (ok.pessoa_extra == 0)],
        "operador_presente": ok[(ok.pessoa_extra == 3) & (ok.n_pessoas > 1)],
    }
    pose = modelo("yolov8n-pose.pt")
    saidas = []
    for nome, c in casos.items():
        if c.empty:
            saidas.append(f"- {nome}: nenhum quadro elegível")
            continue
        # quadro típico do grupo: PCK perto da mediana do grupo, determinístico
        r = c.iloc[(c.pck02 - c.pck02.median()).abs().argsort().iloc[0]]
        arq = next((REHAB / "videos").glob(f"Ex{r.exercicio}/{r.video_id}-Camera17-*.mp4"))
        cap = cv2.VideoCapture(str(arq))
        cap.set(cv2.CAP_PROP_POS_FRAMES, int(r.quadro))
        _, img = cap.read()
        cap.release()
        res = pose.predict(img, device="cpu", verbose=False)[0]
        caixas = res.boxes.xyxy.numpy()
        outras = [b for i, b in enumerate(caixas) if i != r.pessoa_id]
        destino = SAIDA / f"exemplo_{nome}.jpg"
        img = borrar_rostos(img, pessoas_de_resultado(res))  # privacidade: rosto de todas as pessoas
        cv2.imwrite(str(destino), desenhar(img, r, outras), [cv2.IMWRITE_JPEG_QUALITY, 85])
        saidas.append(f"- {nome}: `{destino.relative_to(RAIZ).as_posix()}` ({r.video_id}, quadro {r.quadro}, "
                      f"Ex{r.exercicio}, {r.n_pessoas} pessoa(s) detectada(s), seleção por {r.selecao})")
        print(saidas[-1])
    return saidas


def figura_pck(df: pd.DataFrame):
    t = df[df.pessoa_id >= 0].groupby(["exercicio", "luz"]).pck02.mean().unstack().reindex(columns=[1, 0]) * 100
    fig, ax = plt.subplots(figsize=(7.5, 3.2))
    x = np.arange(len(t))
    for i, (luz, nome) in enumerate([(1, "luz acesa"), (0, "luz apagada")]):
        ax.bar(x + (i - 0.5) * 0.36, t[luz], width=0.34, color=SERIES[i], label=nome)
    ax.set_xticks(x, [f"Ex{e}" for e in t.index])
    ax.set_ylim(0, 100)
    ax.set_ylabel("PCK@0.2 (%)")
    ax.set_title("Pose YOLOv8n vs mocap: acerto por exercício e iluminação", pad=22)
    ax.legend(loc="lower left", bbox_to_anchor=(0, 1.0), ncol=2)
    fig.savefig(SAIDA / "qualidade_pose_pck.png")
    plt.close(fig)


def avaliar():
    SAIDA.mkdir(parents=True, exist_ok=True)
    bruto = pd.read_parquet(PROC / "rehab24_pose.parquet")
    df = erros(bruto)
    valido = df[df.mocap_erroneo == 0]
    partes = ["# Qualidade da pose (YOLOv8n-pose vs mocap, REHAB24-6, câmera horizontal)",
              f"{len(df):,} quadros (15 FPS, só trechos de repetição) em {df.video_id.nunique()} vídeos; "
              f"{int((df.mocap_erroneo == 1).sum()):,} quadros de repetições com mocap errôneo ficam fora "
              f"das métricas. Erro nas 12 articulações com equivalente no mocap."]

    partes += ["## Por exercício e luz",
               md_tabela(tab_por(valido, ["exercicio", "luz"]).replace({"luz": {1: "acesa", 0: "apagada"}}))]
    partes += ["## Por exercício", md_tabela(tab_por(valido, "exercicio"))]
    partes += ["## Por luz", md_tabela(tab_por(valido, "luz").replace({"luz": {1: "acesa", 0: "apagada"}}))]
    partes += ["## Por pessoa extra na câmera (0 nenhuma … 3 grande parte)",
               md_tabela(tab_por(valido, "pessoa_extra"))]
    partes += ["## Por orientação em relação à câmera", md_tabela(tab_por(valido, "orientacao"))]

    v = valido[valido.pessoa_id >= 0]
    por_art = pd.DataFrame({
        "articulação": ARTS,
        "erro mediano (px)": [v[f"err_{k}"].median() for k in ARTS],
        "PCK@0.2 (%)": [100 * (v[f"err_{k}"] < 0.2 * v.tronco_px).mean() for k in ARTS],
    })
    partes += ["## Por articulação", md_tabela(por_art)]

    sel = pd.DataFrame({
        "medida": ["quadros sem nenhuma detecção", "quadros com > 1 pessoa",
                   "seleção pelo mocap", "seleção pela maior caixa central (sem mocap válido)",
                   "tronco mediano no mocap (px)"],
        "valor": [f"{int((df.pessoa_id < 0).sum()):,} ({100 * (df.pessoa_id < 0).mean():.2f}%)",
                  f"{int((df.n_pessoas > 1).sum()):,} ({100 * (df.n_pessoas > 1).mean():.1f}%)",
                  f"{int((df.selecao == 'mocap').sum()):,}",
                  f"{int((df.selecao == 'maior_central').sum()):,}",
                  f"{df.tronco_px.median():.0f}"],
    })
    partes += ["## Seleção do paciente", md_tabela(sel)]

    seg_r = bruto.groupby("video_id").seg_video.first().sum()
    tempos = [("REHAB24-6 (pose, 15 FPS)", len(bruto), seg_r)]
    uf = PROC / "urfall_pose.parquet"
    if uf.exists():
        u = pd.read_parquet(uf)
        tempos.append(("UR Fall (pose todos os quadros + objetos 1 FPS)", len(u), u.groupby("seq").seg_video.first().sum()))
        ob = pd.read_parquet(PROC / "urfall_objetos.parquet")
        uf_tab = u.groupby("tipo").agg(seqs=("seq", "nunique"), quadros=("quadro", "size"),
                                       sem_pessoa=("pessoa_id", lambda s: 100 * (s < 0).mean()),
                                       mais_de_uma=("n_pessoas", lambda s: 100 * (s > 1).mean())).reset_index()
        uf_tab.columns = ["tipo", "sequências", "quadros", "sem pessoa (%)", "> 1 pessoa (%)"]
        rot = u[u.rotulo.notna()].groupby("rotulo").pessoa_id.apply(lambda s: 100 * (s < 0).mean())
        partes += ["## UR Fall", md_tabela(uf_tab),
                   "Quadros sem pessoa por rótulo dos autores (−1 em pé/sentado, 0 caindo, 1 no chão): "
                   + ", ".join(f"{int(k)}: {val:.1f}%" for k, val in rot.items()),
                   "Objetos (1 FPS, conf ≥ 0,25): " + ", ".join(
                       f"{c} em {n} sequências" for c, n in ob.groupby("classe").seq.nunique().items())]
    tt = pd.DataFrame(tempos, columns=["etapa", "quadros", "seg"])
    tt["tempo"] = tt.seg.map(lambda s: f"{s / 3600:.2f} h")
    tt["ms/quadro"] = 1000 * tt.seg / tt.quadros
    tt["quadros"] = tt.quadros.map(lambda x: f"{x:,}")
    partes += ["## Tempo de processamento (CPU)", md_tabela(tt.drop(columns="seg"))]

    figura_pck(valido)
    partes += ["## Quadros de exemplo", *exemplos(df),
               "Esqueleto azul: pessoa escolhida; cruzes laranja: mocap; caixas cinza: outras detecções."]
    (SAIDA / "qualidade_pose.md").write_text("\n\n".join(partes) + "\n", encoding="utf-8")
    print("\n\n".join(partes))


if __name__ == "__main__":
    avaliar()
