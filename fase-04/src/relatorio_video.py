"""Relatório automático de um vídeo: JSON + Markdown + miniatura [+ MP4 com --render].

REHAB24-6 (--video PM_xxx): cada repetição com o rótulo previsto (Random Forest treinado
SEM a pessoa do vídeo, validação LOSO), a probabilidade de incorreta, o rótulo do
fisioterapeuta e os 3 maiores desvios em linguagem clara; miniatura da repetição mais
desviante com o esqueleto.
UR Fall (--video fall-NN ou adl-NN): alarme do vídeo (limiares escolhidos SEM esta
sequência), alarme do acelerômetro, rótulos dos autores e latências.

Rostos de todas as pessoas são borrados em toda imagem e vídeo salvos (privacidade.py).
Saída em outputs/relatorios/<id>/ (o MP4 fica fora do git).

Uso: poetry run python src/relatorio_video.py --video PM_108 [--render]
"""

from __future__ import annotations

import argparse
import json
import sys

import cv2
import numpy as np
import pandas as pd

import quedas as qd
import repeticoes as rp
from extrair_pose import KP, PROC, RAIZ, REHAB, URFALL, modelo
from privacidade import borrar_com_modelo

sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)

SAIDA = RAIZ / "outputs" / "relatorios"
ESQ = [(5, 7), (7, 9), (6, 8), (8, 10), (5, 6), (5, 11), (6, 12), (11, 12),
       (11, 13), (13, 15), (12, 14), (14, 16)]
AZUL, VERMELHO, BRANCO, TINTA = (224, 125, 37), (71, 70, 236), (255, 255, 255), (25, 25, 25)


def desenhar_esqueleto(img, xy, conf, cor, esp=4):
    for a, b in ESQ:
        if conf[a] >= 0.3 and conf[b] >= 0.3:
            cv2.line(img, tuple(xy[a].astype(int)), tuple(xy[b].astype(int)), cor, esp, cv2.LINE_AA)
    for i in range(5, 17):
        if conf[i] >= 0.3:
            cv2.circle(img, tuple(xy[i].astype(int)), esp + 2, cor, -1, cv2.LINE_AA)
    return img


def faixa(img, texto, cor_fundo=BRANCO, cor_texto=TINTA, escala=None):
    h, w = img.shape[:2]
    escala = escala or w / 1600
    alt = int(44 * escala) + 10
    cv2.rectangle(img, (0, 0), (w, alt), cor_fundo, -1)
    cv2.putText(img, texto, (12, alt - 14), cv2.FONT_HERSHEY_SIMPLEX, escala, cor_texto, max(1, int(2 * escala)),
                cv2.LINE_AA)
    return img


def kp_linha(r) -> tuple[np.ndarray, np.ndarray]:
    xy = np.array([[r[f"{k}_x"], r[f"{k}_y"]] for k in KP], float)
    return xy, np.array([r[f"{k}_c"] for k in KP], float)


# ----------------------------------------------------------------------------- REHAB24-6

def relatorio_rehab(vid: str, render: bool):
    seg = pd.read_csv(REHAB / "Segmentation.csv", sep=";")
    seg = seg[seg.video_id == vid].rename(columns={"repetition_number": "repeticao"})
    if seg.empty:
        raise SystemExit(f"vídeo {vid} não está nas anotações")
    sel = pd.read_parquet(PROC / "rehab24_pose_regra.parquet").query("video_id == @vid")
    prev = pd.read_parquet(PROC / "rehab24_previsoes.parquet").query("video_id == @vid")
    exp = pd.DataFrame(json.loads((PROC / "rehab24_explicacoes.json").read_text(encoding="utf-8")))
    exp = exp[exp.video_id == vid]
    med_all = pd.read_parquet(PROC / "rehab24_medidas.parquet").query("fonte == 'yolo'")
    med = med_all[med_all.video_id == vid]
    e = int(seg.exercise_id.iloc[0])
    pessoa = int(seg.person_id.iloc[0])

    # calibração por paciente (src/calibracao.py): previsão da variante b) e referência do paciente
    cal = pd.read_parquet(PROC / "rehab24_previsoes_calibradas.parquet").query("video_id == @vid")
    refs = pd.read_parquet(PROC / "rehab24_calibracao_referencia.parquet")
    ref = refs[(refs.exercise_id == e) & (refs.person_id == pessoa)]
    usa_calib = len(cal) > 0 and len(ref) > 0
    feats = [c[4:] for c in refs.columns if c.startswith("med_")]
    if usa_calib:
        ref_med = ref[[f"med_{f}" for f in feats]].iloc[0].set_axis(feats).astype(float)
        ref_mad = ref[[f"mad_{f}" for f in feats]].iloc[0].set_axis(feats).astype(float)
        outros = med_all[(med_all.exercise_id == e) & (med_all.person_id != pessoa) & ~med_all.descartada]
        piso = 0.25 * outros[feats].std()

    reps = []
    for s in seg.itertuples():
        p = prev[prev.repeticao == s.repeticao]
        c = cal[cal.repeticao == s.repeticao] if usa_calib else cal.iloc[0:0]
        x = exp[exp.repeticao == s.repeticao]
        m = med[med.repeticao == s.repeticao]
        item = {"repeticao": int(s.repeticao), "quadros": [int(s.first_frame), int(s.last_frame)],
                "rotulo_fisioterapeuta": "correta" if s.correctness else "incorreta",
                "luz": "acesa" if s.lights_on else "apagada"}
        if len(c) and bool(c.calib.iloc[0]):
            item.update({"previsto": None, "prob_incorreta": None, "desvios": x.desvios.iloc[0] if len(x) else [],
                         "desvios_paciente": [],
                         "observacao": "calibração: referência do paciente (3 primeiras corretas)"})
        elif len(c) and np.isfinite(c.p_b.iloc[0]):
            pi = float(c.p_b.iloc[0])
            xm = m[feats].iloc[0].astype(float)
            item.update({"previsto": "incorreta" if pi >= 0.5 else "correta", "prob_incorreta": round(pi, 3),
                         "prob_incorreta_populacional": round(float(c.p_a.iloc[0]), 3),
                         "desvios": x.desvios.iloc[0] if len(x) else [],
                         "desvios_paciente": rp.desvios_calibrados(xm, ref_med, ref_mad, piso),
                         "desvio_max": float(x.desvio_max.iloc[0]) if len(x) else None})
        elif len(p):
            pi = float(p.p_incorreta.iloc[0])
            item.update({"previsto": "incorreta" if pi >= 0.5 else "correta", "prob_incorreta": round(pi, 3),
                         "desvios": x.desvios.iloc[0] if len(x) else [], "desvios_paciente": [],
                         "desvio_max": float(x.desvio_max.iloc[0]) if len(x) else None})
        else:
            motivo = ("mocap errôneo (fora da avaliação)" if s.mocap_erroneous
                      else "descartada: keypoints de baixa confiança" if len(m) and bool(m.descartada.iloc[0])
                      else "sem previsão")
            item.update({"previsto": None, "prob_incorreta": None, "desvios": [], "observacao": motivo})
        reps.append(item)

    avaliadas = [r for r in reps if r["previsto"]]
    acertos = sum(r["previsto"] == r["rotulo_fisioterapeuta"] for r in avaliadas)
    rel = {"video": vid, "dataset": "REHAB24-6", "camera": "Camera17 (horizontal)", "exercicio": e,
           "pessoa": int(seg.person_id.iloc[0]),
           "modelo": ("Random Forest por exercício com medidas calibradas pelo paciente (desvio em relação às suas "
                      "3 primeiras repetições corretas), treinado sem esta pessoa (LOSO); limiar 0,5"
                      if usa_calib else
                      "Random Forest por exercício com medidas populacionais, treinado sem esta pessoa (LOSO); "
                      "limiar 0,5 (pessoa sem 3 repetições corretas para calibrar)"),
           "calibracao_por_paciente": bool(usa_calib),
           "resumo": {"repeticoes": len(reps), "avaliadas": len(avaliadas),
                      "previstas_incorretas": sum(r["previsto"] == "incorreta" for r in avaliadas),
                      "incorretas_fisioterapeuta": sum(r["rotulo_fisioterapeuta"] == "incorreta" for r in reps),
                      "concordancia_com_fisioterapeuta": round(acertos / max(len(avaliadas), 1), 3)},
           "repeticoes": reps}

    destino = SAIDA / vid
    destino.mkdir(parents=True, exist_ok=True)
    pose = modelo("yolov8n-pose.pt")
    real = lambda r: max([abs(d["z"]) for d in r["desvios"] if not d.get("artefato")], default=0)  # noqa: E731
    alvo = max(avaliadas, key=real) if avaliadas else reps[0]  # maior desvio que não é artefato de keypoint
    q_meio = int(np.mean(alvo["quadros"]))
    q_meio = int(sel.quadro.iloc[(sel.quadro - q_meio).abs().argsort().iloc[0]])
    arq = next((REHAB / "videos").glob(f"Ex{e}/{vid}-Camera17-*.mp4"))
    cap = cv2.VideoCapture(str(arq))
    cap.set(cv2.CAP_PROP_POS_FRAMES, q_meio)
    _, img = cap.read()
    cap.release()
    img, _ = borrar_com_modelo(img, pose)
    xy, cf = kp_linha(sel[sel.quadro == q_meio].iloc[0])
    cor = VERMELHO if alvo["previsto"] == "incorreta" else AZUL
    desenhar_esqueleto(img, xy, cf, cor, 6)
    faixa(img, f"{vid} rep {alvo['repeticao']} | prevista {alvo['previsto']} "
               f"(P={alvo.get('prob_incorreta')}) | fisio: {alvo['rotulo_fisioterapeuta']}")
    mini = cv2.resize(img, (960, 540), interpolation=cv2.INTER_AREA)
    cv2.imwrite(str(destino / "miniatura.jpg"), mini, [cv2.IMWRITE_JPEG_QUALITY, 85])
    rel["miniatura"] = {"arquivo": "miniatura.jpg", "repeticao": alvo["repeticao"], "quadro": q_meio}

    if render:
        rel["video_renderizado"] = renderizar_rehab(vid, arq, sel, reps, pose, destino)
    escrever(rel, destino, md_rehab(rel))


def renderizar_rehab(vid, arq, sel, reps, pose, destino) -> str:
    por_q = {int(r.quadro): r for _, r in sel.iterrows()}
    rep_de = {}
    for r in reps:
        for q in range(r["quadros"][0], r["quadros"][1] + 1):
            rep_de[q] = r
    out = cv2.VideoWriter(str(destino / "video.mp4"), cv2.VideoWriter_fourcc(*"mp4v"), 15, (960, 540))
    cap = cv2.VideoCapture(str(arq))
    q, ultimo = -1, max(por_q)
    n = 0
    while q < ultimo and cap.grab():
        q += 1
        if q not in por_q:
            continue
        _, img = cap.retrieve()
        img, _ = borrar_com_modelo(img, pose)
        r = rep_de.get(q)
        sinal = r is not None and r.get("previsto") == "incorreta"
        xy, cf = kp_linha(por_q[q])
        desenhar_esqueleto(img, xy, cf, VERMELHO if sinal else AZUL, 6)
        if r is not None and str(r.get("observacao", "")).startswith("calibração"):
            faixa(img, f"rep {r['repeticao']} | calibração: referência do paciente | fisio: {r['rotulo_fisioterapeuta']}")
        elif r is not None:
            txt = (f"rep {r['repeticao']} | prevista: {r['previsto'] or '-'}"
                   + (f" (P={r['prob_incorreta']:.2f})" if r.get('prob_incorreta') is not None else "")
                   + f" | fisio: {r['rotulo_fisioterapeuta']}")
            faixa(img, txt, VERMELHO if sinal else BRANCO, BRANCO if sinal else TINTA)
            frases = r.get("desvios_paciente") or r["desvios"]
            if sinal and frases:
                cv2.putText(img, frases[0]["frase"], (12, img.shape[0] - 24), cv2.FONT_HERSHEY_SIMPLEX,
                            1.1, BRANCO, 5, cv2.LINE_AA)
                cv2.putText(img, frases[0]["frase"], (12, img.shape[0] - 24), cv2.FONT_HERSHEY_SIMPLEX,
                            1.1, VERMELHO, 2, cv2.LINE_AA)
        if sinal:
            cv2.rectangle(img, (0, 0), (img.shape[1] - 1, img.shape[0] - 1), VERMELHO, 16)
        out.write(cv2.resize(img, (960, 540), interpolation=cv2.INTER_AREA))
        n += 1
    cap.release()
    out.release()
    print(f"vídeo: {n} quadros a 15 FPS -> {destino / 'video.mp4'}")
    return "video.mp4"


def md_rehab(rel: dict) -> str:
    r = rel["resumo"]
    linhas = [f"# Relatório de vídeo: {rel['video']} (REHAB24-6, Ex{rel['exercicio']}, pessoa {rel['pessoa']})",
              f"Modelo: {rel['modelo']}.",
              f"{r['repeticoes']} repetições, {r['avaliadas']} avaliadas; previstas incorretas: "
              f"{r['previstas_incorretas']}; incorretas segundo o fisioterapeuta: {r['incorretas_fisioterapeuta']}; "
              f"concordância com o fisioterapeuta: {100 * r['concordancia_com_fisioterapeuta']:.0f}%.",
              "| rep | quadros | luz | previsto | P(incorreta) | P(inc.) populacional | fisioterapeuta | "
              "vs. suas repetições de referência | vs. padrão de outras pessoas |",
              "|---|---|---|---|---|---|---|---|---|"]
    for x in rel["repeticoes"]:
        prob = f"{x['prob_incorreta']:.2f}" if x["prob_incorreta"] is not None else "-"
        prev = x["previsto"] or x.get("observacao", "-")
        if x["previsto"] and x["previsto"] != x["rotulo_fisioterapeuta"]:
            prev = f"**{prev}** (diverge)"
        desv = "; ".join(d["frase"] for d in x["desvios"]) or "-"
        dpac = "; ".join(d["frase"] for d in x.get("desvios_paciente", [])) or "-"
        ppop = x.get("prob_incorreta_populacional")
        ppop = f"{ppop:.2f}" if ppop is not None else "-"
        linhas.append(f"| {x['repeticao']} | {x['quadros'][0]}–{x['quadros'][1]} | {x['luz']} | {prev} | {prob} | "
                      f"{ppop} | {x['rotulo_fisioterapeuta']} | {dpac} | {desv} |")
    m = rel["miniatura"]
    cauda = [f"Repetição mais desviante (rep {m['repeticao']}, quadro {m['quadro']}); rosto borrado:",
               "![miniatura](miniatura.jpg)",
             "Referência do paciente = mediana das suas 3 primeiras repetições corretas (calibração). O ganho da "
             "calibração foi medido em repetições da MESMA sessão; o protocolo é calibrar no início de cada sessão. "
             "Desvios do padrão = z-score robusto contra as repetições corretas do mesmo exercício e do mesmo lado feitas "
             "por outras pessoas. Um desvio que aparece em TODAS as repetições, inclusive nas corretas, é traço "
             "da pessoa, não erro. Velocidades fisicamente implausíveis aparecem como \"provável artefato de "
             "keypoint\"."]
    if rel.get("video_renderizado"):
        cauda.append("Vídeo com esqueleto e repetições sinalizadas: `video.mp4` (fora do git).")
    return "\n\n".join(linhas[:3] + ["\n".join(linhas[3:])] + cauda) + "\n"


# ----------------------------------------------------------------------------- UR Fall

def relatorio_queda(seq: str, render: bool):
    seqs = qd.carregar()
    if seq not in seqs:
        raise SystemExit(f"sequência {seq} não encontrada")
    outras = [s for s in sorted(seqs) if s != seq]
    p = max(qd.GRADE, key=lambda g: qd.placar(seqs, outras, g))  # limiares escolhidos sem esta sequência
    q = seqs[seq]
    tv, ta, ti, tc = qd.alarme_video(q, p), qd.alarme_acc(q), qd.inicio_queda(q), qd.inicio_chao(q)
    lat = lambda t, ref: round(t - ref, 2) if t is not None and ref is not None else None  # noqa: E731
    rel = {"video": seq, "dataset": "UR Fall (câmera 0, metade RGB)", "queda_real": q["queda"],
           "parametros": {"v_desc_alturas_s": p.v_desc, "razao_caixa": p.razao, "tronco_graus": p.tronco,
                          "quadros_deitada": p.k, "escolhidos_sem_esta_sequencia": True},
           "rotulos": {"inicio_caindo_s": ti, "inicio_no_chao_s": tc},
           "alarmes": {"video_s": tv, "acelerometro_s": ta,
                       "video_ou_acc_s": min([t for t in (tv, ta) if t is not None], default=None),
                       "video_e_acc_s": max(tv, ta) if tv is not None and ta is not None else None},
           "latencia_vs_no_chao_s": {"video": lat(tv, tc), "acelerometro": lat(ta, tc)},
           "pico_acelerometro_g": round(float(q["acc"].SV.max()), 2),
           "movel_detectado": bool(len(q["moveis"]))}
    destino = SAIDA / seq
    destino.mkdir(parents=True, exist_ok=True)
    pose = modelo("yolov8n-pose.pt")
    poses = pd.read_parquet(PROC / "urfall_pose.parquet").query("seq == @seq").sort_values("quadro")
    m = q["m"]
    t_q = np.array([qd.tempo(q, i) for i in range(len(m))])
    i_mini = int(np.searchsorted(t_q, tv)) if tv is not None else len(m) // 2
    quadros = ler_rgb(seq)
    img = desenhar_queda(quadros[i_mini], poses.iloc[i_mini], pose, t_q[i_mini], tv, ta, q, i_mini)
    cv2.imwrite(str(destino / "miniatura.jpg"), img, [cv2.IMWRITE_JPEG_QUALITY, 90])
    rel["miniatura"] = {"arquivo": "miniatura.jpg", "quadro": int(m.quadro.iloc[i_mini])}
    if render:
        out = cv2.VideoWriter(str(destino / "video.mp4"), cv2.VideoWriter_fourcc(*"mp4v"), 30, (640, 480))
        for i, fr in enumerate(quadros[:len(poses)]):
            out.write(desenhar_queda(fr, poses.iloc[i], pose, t_q[i], tv, ta, q, i))
        out.release()
        rel["video_renderizado"] = "video.mp4"
    escrever(rel, destino, md_queda(rel))


def ler_rgb(seq: str) -> list[np.ndarray]:
    cap = cv2.VideoCapture(str(URFALL / f"{seq}-cam0.mp4"))
    quadros = []
    while True:
        ok, img = cap.read()
        if not ok:
            break
        quadros.append(np.ascontiguousarray(img[:, img.shape[1] // 2:]))
    cap.release()
    return quadros


def desenhar_queda(rgb, r, pose, t, tv, ta, q, i):
    img, _ = borrar_com_modelo(rgb, pose)
    img = cv2.resize(img, (640, 480), interpolation=cv2.INTER_LINEAR)
    if r.pessoa_id >= 0:
        xy, cf = kp_linha(r)
        desenhar_esqueleto(img, xy * 2, cf, AZUL, 3)
    a = q["acc"]
    sv = float(np.interp(t * 1000, a.t_ms, a.SV))
    alarme_v = tv is not None and t >= tv
    alarme_a = ta is not None and t >= ta
    rot = {-1: "em pé/sentado", 0: "caindo", 1: "no chão"}.get(q["m"].rotulo.iloc[i], "-")
    estado = " | ".join(x for x in ("ALARME VÍDEO" if alarme_v else "", "ALARME ACC" if alarme_a else "") if x)
    faixa(img, f"t={t:4.1f}s  SV={sv:3.1f}g  rótulo: {rot}  {estado}", VERMELHO if estado else BRANCO,
          BRANCO if estado else TINTA, escala=0.55)
    return img


def md_queda(rel: dict) -> str:
    a, r, l = rel["alarmes"], rel["rotulos"], rel["latencia_vs_no_chao_s"]
    f = lambda x: f"{x:.2f} s" if x is not None else "sem alarme"  # noqa: E731
    p = rel["parametros"]
    return "\n\n".join([
        f"# Relatório de vídeo: {rel['video']} ({rel['dataset']})",
        f"Queda real (rótulo do dataset): {'sim' if rel['queda_real'] else 'não (atividade normal)'}. "
        f"Limiares do vídeo escolhidos sem esta sequência: descida ≥ {p['v_desc_alturas_s']} alturas/s, "
        f"razão da caixa ≥ {p['razao_caixa']}, tronco ≥ {p['tronco_graus']:.0f}°, {p['quadros_deitada']} quadros.",
        "| evento | tempo | latência vs \"no chão\" |\n|---|---|---|\n"
        f"| rótulo \"caindo\" (autores) | {f(r['inicio_caindo_s'])} | |\n"
        f"| rótulo \"no chão\" (autores) | {f(r['inicio_no_chao_s'])} | |\n"
        f"| alarme do vídeo | {f(a['video_s'])} | {f(l['video'])} |\n"
        f"| alarme do acelerômetro (> 2,5 g) | {f(a['acelerometro_s'])} | {f(l['acelerometro'])} |\n"
        f"| vídeo OU acelerômetro | {f(a['video_ou_acc_s'])} | |\n"
        f"| vídeo E acelerômetro | {f(a['video_e_acc_s'])} | |",
        f"Pico do acelerômetro: {rel['pico_acelerometro_g']} g. Cama/sofá detectado na cena: "
        f"{'sim' if rel['movel_detectado'] else 'não'}.",
        "Quadro do alarme (ou do meio, se não houve alarme); rosto borrado:\n\n![miniatura](miniatura.jpg)",
    ] + (["Vídeo com esqueleto, SV e alarmes: `video.mp4` (fora do git)."] if rel.get("video_renderizado") else [])) + "\n"


def escrever(rel: dict, destino, md: str):
    (destino / "relatorio.json").write_text(json.dumps(rel, ensure_ascii=False, indent=1, default=float),
                                            encoding="utf-8")
    (destino / "relatorio.md").write_text(md, encoding="utf-8")
    print(f"relatório: {destino.relative_to(RAIZ)} (relatorio.json, relatorio.md, miniatura.jpg)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--video", required=True, help="PM_xxx (REHAB24-6) ou fall-NN / adl-NN (UR Fall)")
    ap.add_argument("--render", action="store_true", help="gera MP4 com esqueleto e sinalizações")
    a = ap.parse_args()
    if a.video.startswith(("fall-", "adl-")):
        relatorio_queda(a.video, a.render)
    else:
        relatorio_rehab(a.video, a.render)


if __name__ == "__main__":
    main()
