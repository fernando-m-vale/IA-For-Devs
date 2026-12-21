"""Galeria de anomalias detectadas (Etapa 6): 2 a 3 exemplos por modalidade, cada um com legenda
curta e origem. Só reúne e desenha resultados já produzidos pelas etapas anteriores (nenhum
modelo é treinado de novo; os limiares de queda são os escolhidos sem a sequência, como no
relatório de vídeo). Rostos borrados em todo quadro de vídeo (privacidade.py).

Saídas: outputs/galeria/*.png|jpg e outputs/galeria/galeria.md.
Uso: poetry run python src/galeria.py
"""
from __future__ import annotations

import json
import shutil
import textwrap

import cv2
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from eda_style import RAIZ, TEXTO, TEXTO_2

SAIDA = RAIZ / "outputs" / "galeria"
OUT = RAIZ / "outputs"
COR_NIVEL = {"nenhum": "#e7e7e7", "observação": "#fbb315", "alerta": "#f18a59", "urgente": "#dc3c3d"}
ITENS: list[dict] = []


def item(modalidade, arquivo, titulo, legenda, origem):
    ITENS.append({"modalidade": modalidade, "arquivo": arquivo, "titulo": titulo, "legenda": legenda,
                  "origem": origem})


def ler_json(caminho):
    return json.loads(caminho.read_text(encoding="utf-8"))


# ---------------------------------------------------------------- vídeo: fisioterapia (REHAB24-6)

def fisioterapia():
    casos = {"PM_006": "acerto típico do relatório (10/10 repetições iguais ao fisioterapeuta)",
             "PM_101": "operador no quadro; a seleção do paciente sem mocap acompanha a pessoa certa",
             "PM_119": "caso de falha da versão populacional (corretas previstas como incorretas), "
                       "corrigido pela calibração por paciente"}
    for vid, nota in casos.items():
        d = OUT / "relatorios" / vid
        rel = ler_json(d / "relatorio.json")
        rep = next(r for r in rel["repeticoes"] if r["repeticao"] == rel["miniatura"]["repeticao"])
        destino = f"fisio_{vid}.jpg"
        shutil.copyfile(d / "miniatura.jpg", SAIDA / destino)
        desv = "; ".join(x["frase"] for x in rep.get("desvios_paciente") or rep["desvios"])
        item("vídeo: fisioterapia", destino,
             f"{vid}, Ex{rel['exercicio']}, repetição {rep['repeticao']}: prevista {rep['previsto']} "
             f"(P = {rep['prob_incorreta']:.2f}); fisioterapeuta: {rep['rotulo_fisioterapeuta']}",
             f"Maiores desvios: {desv}. {nota[0].upper() + nota[1:]}. Esqueleto azul = paciente escolhido; rosto borrado.",
             f"`outputs/relatorios/{vid}/` (`src/relatorio_video.py`; modelo sem a pessoa do vídeo, LOSO, "
             f"calibração por paciente)")


# ---------------------------------------------------------------- vídeo: quedas (UR Fall)

def quedas():
    import quedas as qd
    import relatorio_video as rv
    seqs = qd.carregar()
    pose = rv.modelo("yolov8n-pose.pt")
    poses_todas = pd.read_parquet(rv.PROC / "urfall_pose.parquet")
    notas = {"fall-01": "queda usada no paciente C da fusão",
             "fall-05": "queda que a v1 perdia (o corpo caído foi classificado como \"couch\"); "
                        "detectada depois do mapa da cena"}
    for seq, nota in notas.items():
        outras = [s for s in sorted(seqs) if s != seq]
        p = max(qd.GRADE, key=lambda g: qd.placar(seqs, outras, g))
        q = seqs[seq]
        tv, ta, ti, tc = qd.alarme_video(q, p), qd.alarme_acc(q), qd.inicio_queda(q), qd.inicio_chao(q)
        m = q["m"]
        t_q = np.array([qd.tempo(q, i) for i in range(len(m))])
        poses = poses_todas.query("seq == @seq").sort_values("quadro")
        quadros = rv.ler_rgb(seq)
        alvos = [ti - 0.8, ti + 0.4, tv, tv + 1.0]
        rotulos = ["antes da queda", "caindo", "alarme do vídeo", "1 s depois"]
        imgs = []
        for t_alvo, rot in zip(alvos, rotulos):
            i = int(np.clip(np.searchsorted(t_q, t_alvo), 0, min(len(quadros), len(poses)) - 1))
            img = rv.desenhar_queda(quadros[i], poses.iloc[i], pose, t_q[i], tv, ta, q, i)
            cv2.putText(img, rot, (10, 470), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 4, cv2.LINE_AA)
            cv2.putText(img, rot, (10, 470), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (40, 40, 40), 1, cv2.LINE_AA)
            imgs.append(cv2.resize(img, (480, 360)))
        faixa_img = np.hstack([np.pad(x, ((0, 0), (0, 6), (0, 0)), constant_values=255) for x in imgs])
        destino = f"queda_{seq}.jpg"
        cv2.imwrite(str(SAIDA / destino), faixa_img, [cv2.IMWRITE_JPEG_QUALITY, 88])
        item("vídeo: quedas", destino,
             f"{seq}: alarme do vídeo em {tv:.2f} s, acelerômetro em {ta:.2f} s (\"no chão\" em {tc:.2f} s)",
             f"Quatro quadros: antes, durante, no alarme e 1 s depois. {nota[0].upper() + nota[1:]}. Nível urgente "
             f"(vídeo E acelerômetro). Limiares escolhidos sem esta sequência; rostos borrados.",
             "`data/raw/urfall` + `src/quedas.py` (v2) + `src/relatorio_video.py`")
    shutil.copyfile(OUT / "video" / "quedas_erros.jpg", SAIDA / "queda_falsos_alarmes.jpg")
    item("vídeo: quedas", "queda_falsos_alarmes.jpg",
         "Os erros que sobraram: 6 falsos alarmes do nível urgente e a única queda perdida pelo vídeo",
         "Nos falsos alarmes a pessoa está de joelhos, de quatro ou deitada no chão (atividades que os "
         "autores rotulam como \"deitado\"); a fall-13 termina 0,4 s depois de chegar ao chão.",
         "`outputs/video/quedas_erros.jpg` (`src/quedas.py`)")


# ---------------------------------------------------------------- cartões de texto

def cartao(caminho, titulo, nivel, blocos, largura=10.5):
    """blocos: lista de (rótulo, texto). Desenha um cartão simples de texto com a pílula do nível."""
    linhas = []
    for rot, txt in blocos:
        corpo = textwrap.wrap(txt, 120) or [""]
        linhas.append((rot, corpo))
    altura = 1.1 + sum(0.26 + 0.2 * len(c) for _, c in linhas)
    fig = plt.figure(figsize=(largura, altura))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.axis("off")
    y = altura - 0.35
    fig.text(0.02, y / altura, titulo, fontsize=12, fontweight="bold", color=TEXTO, va="top")
    if nivel:
        fig.text(0.98, y / altura, f" {nivel.upper()} ", fontsize=10.5, fontweight="bold", va="top", ha="right",
                 color="white" if nivel in ("alerta", "urgente") else TEXTO,
                 bbox={"boxstyle": "round,pad=0.35", "fc": COR_NIVEL.get(nivel, "#e7e7e7"), "ec": "none"})
    y -= 0.55
    for rot, corpo in linhas:
        fig.text(0.02, y / altura, rot, fontsize=9, fontweight="bold", color=TEXTO_2, va="top")
        y -= 0.24
        for ln in corpo:
            fig.text(0.035, y / altura, ln, fontsize=9, color=TEXTO, va="top", family="DejaVu Sans")
            y -= 0.2
        y -= 0.06
    fig.savefig(caminho, dpi=130)
    plt.close(fig)


# ---------------------------------------------------------------- áudio: consultas

def consultas():
    casos = {"consulta_02_dispneia": "usada no paciente A",
             "consulta_04_dor_toracica": "única consulta urgente",
             "consulta_03_fadiga": "fica em observação porque o STT transcreveu o trastuzumabe como \"zamab\"; "
                                   "no paciente B, a prescrição completa a informação e a regra R1 dispara"}
    for g, nota in casos.items():
        r = ler_json(OUT / "consultas" / g / "relatorio.json")
        turnos = [t for t in r["transcricao"] if t["papel"] == "P"][:3]
        trecho = " / ".join(f"[{t['inicio_s']:.0f}–{t['fim_s']:.0f} s] {t['transcricao']}" for t in turnos)
        conc = [c for c in r["conceitos_paciente"] if c["categoria"] in ("SymptomOrSign", "Diagnosis",
                                                                           "MedicationName", "BodyStructure")]
        txt_conc = "; ".join(f"{c['texto']} ({c['categoria']}{', ' + c['cui'] if c.get('cui') else ''}"
                             f"{', NEGADO' if c.get('negado') else ''}{', ' + c['origem'] if c['origem'] != 'TA4H' else ''})"
                             for c in conc)
        al = r["alertas"]
        regras = "; ".join(f"{d['regra']}: {d['motivo']}" for d in al.get("disparos", [])) or "nenhuma regra"
        sent = r["sentimento"]["geral"]
        blocos = [("Trecho transcrito (Azure Speech to Text, turnos do paciente)", trecho),
                  ("Conceitos (Text Analytics for Health)", txt_conc),
                  ("Regras", regras),
                  ("Voz", al.get("reforço vocal") or "sem alteração vocal em relação à referência"),
                  ("Sentimento (Azure Language)", f"{sent['sentimento']} (neg {sent['negativo']:.2f}, "
                                                  f"neu {sent['neutro']:.2f}, pos {sent['positivo']:.2f})")]
        destino = f"consulta_{g.split('_', 1)[1]}.png"
        cartao(SAIDA / destino, f"{g} (consulta encenada, {r['duracao_s']:.0f} s)", al["nível"], blocos)
        item("áudio: consulta", destino, f"{g}: nível {al['nível']}",
             f"Trecho, conceitos extraídos e alerta. {nota[0].upper() + nota[1:]}. Consulta encenada pelo autor, "
             f"sem valor clínico.", f"`outputs/consultas/{g}/relatorio.json` (`src/consultas.py`)")


# ---------------------------------------------------------------- sinais vitais

def vitais():
    leg = {"exemplo_real.png": ("Alarmes em dados reais de uma estadia de teste",
                                "NEWS2, z robusto e Isolation Forest sobre os sinais vitais horários reais; "
                                "marcas nos alarmes (borda de subida)."),
           "exemplo_hipotensao.png": ("Hipotensão injetada detectada",
                                      "Anomalia sintética numa estadia de teste: as três camadas e o momento "
                                      "do alarme."),
           "exemplo_deriva_pa.png": ("Deriva lenta da PA injetada",
                                     "Não detectada acima do acaso (2 camadas: 16/21 janelas com alarme contra "
                                     "14/21 sem injeção). Os alarmes caem sobre uma piora real já existente; o z "
                                     "robusto acompanha a deriva.")}
    for arq, (tit, txt) in leg.items():
        destino = f"vitais_{arq.removeprefix('exemplo_')}"
        shutil.copyfile(OUT / "anomalias" / arq, SAIDA / destino)
        item("sinais vitais", destino, tit, txt, f"`outputs/anomalias/{arq}` (`src/anomalias_vitais.py`, MIMIC-IV Demo)")


# ---------------------------------------------------------------- prescrições

def prescricoes():
    md = (OUT / "anomalias" / "prescricoes.md").read_text(encoding="utf-8")
    sec = md.split("## Exemplos de erros injetados sinalizados", 1)[1].split("##", 1)[0]
    linhas = [ln.strip().strip("|").split("|") for ln in sec.strip().splitlines()[2:] if ln.startswith("|")]
    ex = [[c.strip() for c in ln] for ln in linhas]
    escolhidos = [e for e in ex if e[1] in ("Vancomycin", "Ondansetron")]
    for e in escolhidos:
        erro, drug, real, injetada, via, *resto = e
        alertas = " | ".join(resto)
        blocos = [("Prescrição real (paciente de teste)", f"{drug} {real} {via}"),
                  ("Erro injetado", f"dose × {erro.replace('x', '')} → {injetada}"),
                  ("Alertas", alertas.replace(" | ", "; "))]
        destino = f"prescricao_{drug.lower()}.png"
        cartao(SAIDA / destino, f"Erro de casa decimal: {drug} {real} → {injetada}", "alerta", blocos, largura=9)
        item("prescrição", destino, f"Casa decimal: {drug} {real} → {injetada}",
             "Erro INJETADO numa prescrição real de teste; sinalizado pela faixa típica e pela regra de casa "
             "decimal (contra a dose anterior ou a mediana do medicamento).",
             "`outputs/anomalias/prescricoes.md` (`src/anomalias_prescricoes.py`)")
    amostra = pd.read_csv(OUT / "anomalias" / "prescricoes_amostra_revisao.csv")
    r = amostra[(amostra.drug == "Amiodarone")].iloc[0]
    blocos = [("Prescrição original do MIMIC-IV Demo (sem injeção)",
               f"{r.drug} {r.dose_val_rx:g} {r.dose_unit_rx} {r.route}, paciente {r.subject_id}, {r.starttime}"),
              ("Sinalização", r.motivos),
              ("Leitura", "Não revisada por profissional de saúde: pode ser uma troca legítima de esquema "
                          "(ataque × manutenção). Entra na taxa de falsos alarmes como limite superior.")]
    cartao(SAIDA / "prescricao_real_amiodarona.png", f"Sinalização em dado real: {r.drug}", "observação", blocos,
           largura=9)
    item("prescrição", "prescricao_real_amiodarona.png", f"Sinalização real: {r.drug} {r.motivos.split(': ')[1]}",
         "Prescrição original (não injetada) sinalizada pela mudança ≥ 3x; mostra o tipo de alarme que precisa de "
         "revisão humana.", "`outputs/anomalias/prescricoes_amostra_revisao.csv`")


# ---------------------------------------------------------------- fusão

def fusao():
    import fusao_avaliacao as fa
    import simulador as sm
    cfgs = sm.ler_config()["pacientes"]
    for nome, txt in {"B": "consulta com edema/palpitação + trastuzumabe INSERIDO ativo → regra R1 (alerta)",
                      "C": "queda no vídeo + heparina SC real ativa → regra R2 (urgente)"}.items():
        res = sm.executar(nome, cfgs[nome])
        destino = f"fusao_linha_do_tempo_{nome}.png"
        fa.figura({nome: res}, cfgs, SAIDA / destino)
        item("fusão", destino, f"Linha do tempo do paciente {nome} ({cfgs[nome]['nome']})",
             f"{txt.capitalize()}. Composição: estadia real do MIMIC-IV Demo + consulta/vídeo de outras pessoas.",
             "`src/fusao_avaliacao.py` (função `figura`) sobre `data/processed/pacientes_integrados.yaml`")
    shutil.copyfile(OUT / "fusao" / "painel" / "painel_paciente_A_pendente.png", SAIDA / "fusao_painel_A.png")
    item("fusão", "fusao_painel_A.png", "Painel: paciente A com alerta urgente pendente",
         "R3 (dispneia na consulta + SpO2 90%) chamando o médico plantonista (2/3 da cadeia), com prazo, "
         "motivos, evidências e formulário de confirmação.", "`outputs/fusao/painel/` (`src/painel.py`)")


def escrever_md():
    partes = ["# Galeria de anomalias detectadas", "",
              "Gerado por `src/galeria.py`. Exemplos escolhidos para ilustrar; os números de desempenho estão em "
              "`reports/avaliacao_final.md`. Pacientes integrados e consultas são COMPOSIÇÕES / encenações, sem "
              "valor clínico. Rostos borrados em todos os quadros.", ""]
    for mod in dict.fromkeys(i["modalidade"] for i in ITENS):
        partes += [f"## {mod.capitalize()}", ""]
        for i in (x for x in ITENS if x["modalidade"] == mod):
            partes += [f"### {i['titulo']}", "", f"![{i['titulo']}]({i['arquivo']})", "", i["legenda"], "",
                       f"Origem: {i['origem']}", ""]
    (SAIDA / "galeria.md").write_text("\n".join(partes), encoding="utf-8")


def main():
    SAIDA.mkdir(parents=True, exist_ok=True)
    fisioterapia()
    quedas()
    consultas()
    vitais()
    prescricoes()
    fusao()
    escrever_md()
    print(f"{len(ITENS)} itens em {SAIDA}")


if __name__ == "__main__":
    main()
