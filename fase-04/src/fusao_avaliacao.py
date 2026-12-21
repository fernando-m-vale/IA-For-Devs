"""Avaliação da fusão (Etapa 5): roda os 4 pacientes integrados no simulador (velocidade máxima,
sem fluxo), compara os alertas com o gabarito do YAML e mede a latência do evento até o alerta.

Saídas em outputs/fusao/: avaliacao.md, gabarito_vs_obtido.csv, linha_do_tempo_<P>.md,
linhas_do_tempo.png e execucoes/ (eventos e alertas de cada paciente).
Uso: poetry run python src/fusao_avaliacao.py
"""

import json
import sys

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import simulador as sm
from eda_style import GRADE, TEXTO, TEXTO_2, md_tabela
import fusao as fu
from fusao import ORD, classe_medicamento

COR_NIVEL = {"observação": "#fbb315", "alerta": "#f18a59", "urgente": "#dc3c3d"}   # status (sempre com rótulo)


def referencia_h(item: dict, cfg: dict) -> tuple[float, str]:
    """Horário simulado do evento de origem (para a latência evento -> alerta)."""
    if item.get("ref_h") is not None:
        return float(item["ref_h"]), item["evento_referencia"]
    if "consulta" in item["evento_referencia"]:
        return float(cfg["consultas"][0]["hora"]), "início da gravação da consulta"
    if "queda" in item["evento_referencia"]:
        v = cfg["videos"][0]
        rot = json.load(open(sm.RAIZ / "outputs" / "relatorios" / v["fonte"] / "relatorio.json",
                             encoding="utf-8"))["rotulos"]
        return float(v["hora"]) + rot["inicio_caindo_s"] / 3600, "início da queda no vídeo (rótulo)"
    raise ValueError(item)


def comparar(nome: str, cfg: dict, alertas: list[dict]) -> list[dict]:
    linhas, usados = [], set()
    for item in cfg["gabarito"]["alertas"]:
        ref, ref_txt = referencia_h(item, cfg)
        cand = [a for a in alertas if a["nivel"] == item["nivel"] and item["de_h"] - 1e-9 <= a["t"] <= item["ate_h"]
                and a["id"] not in usados]
        a = cand[0] if cand else None
        if a:
            usados.add(a["id"])
        linhas.append({"paciente": nome, "previsto": f"{item['nivel']} ({item['regra']})",
                       "janela (h)": f"{item['de_h']:g}–{item['ate_h']:g}",
                       "obtido": f"{a['nivel']} em t = {a['t']:.3f} h" if a else "—",
                       "regra confere": ("sim" if a and any(item["regra"].split(" ")[0] in m for m in a["motivos"])
                                         else ("—" if not a else "não")),
                       "confere": "sim" if a else "não",
                       "evento de origem": ref_txt,
                       "latência": _lat(a["t"] - ref, item) if a else "—",
                       "processamento (ms)": a["latencia_processamento_ms"] if a else np.nan,
                       "motivos": " | ".join(a["motivos"]) if a else ""})
    for a in alertas:
        if a["id"] not in usados:
            linhas.append({"paciente": nome, "previsto": "— (não previsto)", "janela (h)": "",
                           "obtido": f"{a['nivel']} em t = {a['t']:.3f} h", "regra confere": "—", "confere": "não",
                           "evento de origem": a["evento_gatilho"]["modalidade"],
                           "latência": "—",
                           "processamento (ms)": a["latencia_processamento_ms"], "motivos": " | ".join(a["motivos"])})
    if not cfg["gabarito"]["alertas"] and not alertas:
        linhas.append({"paciente": nome, "previsto": "nenhum alerta", "janela (h)": "estadia inteira",
                       "obtido": "nenhum alerta", "regra confere": "—", "confere": "sim", "evento de origem": "",
                       "latência": "—", "processamento (ms)": np.nan, "motivos": ""})
    return linhas


def _lat(dt_h: float, item: dict) -> str:
    if item.get("ref_h") is not None:      # sinais vitais: resolução horária
        return f"{dt_h:g} h (resolução de 1 h)"
    return f"{3600 * dt_h:.0f} s"


def eventos_relevantes(res: dict) -> list[dict]:
    """Linha do tempo legível: tudo menos as horas de sinais vitais sem mudança."""
    out, ant = [], "nenhum"
    for e in res["eventos"]:
        d = e.dados
        txt = None
        if e.modalidade == "sinais vitais":
            det = d["deteccao"]
            nv = det["nivel_vitais"]
            if nv != ant or det["spo2_alterada"]:
                est = det["estado"]
                cam = [c for c, on in [("NEWS2", est["NEWS2"] > 0), ("z", est["z"]), ("IF", est["IF"])] if on]
                txt = (f"sinais vitais: {nv} ({', '.join(cam) or 'nenhuma camada'}); NEWS2 {det['news2']}"
                       + (f"; SpO2 {det['spo2']:.0f}% ALTERADA" if det["spo2_alterada"] else ""))
            ant = nv
        elif e.modalidade == "prescrição":
            cl = classe_medicamento(d["drug"])
            det = d["deteccao"]
            if d["inserida"] or cl or det["sinalizada"]:
                txt = (f"prescrição {e.tipo}: {d['drug']} {d['dose']:g} {d['unidade']} {d['via']}"
                       + (" [INSERIDA]" if d["inserida"] else "") + (f" — classe: {cl}" if cl else "")
                       + (" — " + "; ".join(a["regra"] for a in det["alertas"]) if det["sinalizada"] else ""))
        elif e.modalidade == "consulta":
            al = d["alertas"]
            txt = (f"consulta {d['gravacao']}: nível {al['nível']}; regras: "
                   + (", ".join(x["regra"] for x in al["disparos"]) or "nenhuma")
                   + ("; voz alterada" if al.get("reforço vocal") else ""))
        else:
            if e.tipo == "queda":
                txt = f"vídeo {d['video']}: queda ({' + '.join(d['sensores'])}; Etapa 2: {d['nivel_etapa2']})"
            else:
                txt = (f"vídeo {d['video']}: fisioterapia, {d['previstas_incorretas']} de {d['avaliadas']} "
                       f"repetições avaliadas incorretas")
        if txt:
            out.append({"t (h)": round(e.t, 3), "relógio": e.relogio, "modalidade": e.modalidade, "evento": txt,
                        "origem": e.origem})
    for a in res["alertas"]:
        out.append({"t (h)": round(a["t"], 3), "relógio": a["relogio"], "modalidade": "ALERTA",
                    "evento": f"{a['nivel'].upper()} (antes: {a['nivel_anterior']}): " + " | ".join(a["motivos"]),
                    "origem": "fusão"})
    out.sort(key=lambda x: (x["t (h)"], x["modalidade"] == "ALERTA"))
    return out


def figura(resultados: dict, cfgs: dict, caminho):
    fig, axs = plt.subplots(len(resultados), 1, figsize=(10, 2.3 * len(resultados) + (0.6 if len(resultados) == 1 else 0)),
                            squeeze=False)
    axs = axs[:, 0]
    faixas = ["nível da fusão", "sinais vitais", "prescrição", "consulta", "vídeo"]
    for ax, (nome, res) in zip(axs, resultados.items()):
        cfg = cfgs[nome]
        evs = res["eventos"]
        tmax = max(e.t for e in evs)
        rotulados = set()
        # nível da fusão (faixa) e sinais vitais (por hora), com as cores de status
        niveis = res["fusao"].pacientes[nome].niveis
        pts = [(0.0, "nenhum")] + niveis + [(tmax, None)]
        for (t0, n), (t1, _) in zip(pts[:-1], pts[1:]):
            if n in COR_NIVEL:
                ax.barh(0, t1 - t0, left=t0, height=0.55, color=COR_NIVEL[n], edgecolor="white", linewidth=1)
        for e in evs:
            if e.modalidade == "sinais vitais":
                nv = e.dados["deteccao"]["nivel_vitais"]
                if nv in COR_NIVEL:
                    # estado calculado na hora t, vale até a próxima hora (mesma convenção da faixa da fusão)
                    ax.barh(1, 1, left=e.t, height=0.45, color=COR_NIVEL[nv], edgecolor="white", linewidth=0.5)
                if e.dados["deteccao"]["spo2_alterada"]:
                    ax.plot(e.t + 0.5, 1, marker="|", color=TEXTO, markersize=9)
            elif e.modalidade == "prescrição":
                d = e.dados
                cl = classe_medicamento(d["drug"])
                if d["inserida"] or cl or d["deteccao"]["sinalizada"]:
                    ax.plot(e.t, 2, marker="s", color=TEXTO_2, markersize=5, markeredgecolor="white")
                    if (d["inserida"] or cl) and d["drug"] not in rotulados:
                        rotulados.add(d["drug"])
                        ax.annotate(d["drug"] + (" (inserido)" if d["inserida"] else ""), (e.t, 2),
                                    xytext=(4, 4), textcoords="offset points", fontsize=7, color=TEXTO_2)
            elif e.modalidade in ("consulta", "vídeo"):
                y = 3 if e.modalidade == "consulta" else 4
                ax.plot(e.t, y, marker="o", color=TEXTO, markersize=6, markeredgecolor="white")
                rot = e.dados.get("gravacao") or e.dados.get("video")
                ax.annotate(rot, (e.t, y), xytext=(5, -3), textcoords="offset points", fontsize=7, color=TEXTO_2)
        for k, a in enumerate(res["alertas"]):
            ax.axvline(a["t"], color=TEXTO, linewidth=1, linestyle="--", zorder=0)
            ax.annotate(a["nivel"].upper(), (a["t"], -0.45 - 0.35 * (k % 2)), xytext=(3, 0), textcoords="offset points",
                        fontsize=7.5, fontweight="bold", color=TEXTO, va="center")
        ax.set_yticks(range(len(faixas)), faixas, fontsize=7.5)
        ax.set_ylim(len(faixas) - 0.5, -1.05)
        ax.set_xlim(-1, tmax + 1)
        ax.grid(axis="y", visible=False)
        st = cfg["estadia"]
        ax.set_title(f"{cfg['nome']}  (estadia {st['stay_id']}, composição)", fontsize=9.5)
        ax.tick_params(axis="x", labelsize=7.5)
    axs[-1].set_xlabel("horas desde a entrada na UTI (relógio simulado)")
    from matplotlib.lines import Line2D
    from matplotlib.patches import Patch
    leg = [Patch(color=c, label=n) for n, c in COR_NIVEL.items()]
    leg += [Line2D([], [], color=TEXTO, linestyle="--", linewidth=1, label="alerta emitido"),
            Line2D([], [], color=TEXTO, marker="|", linestyle="", markersize=9, label="SpO2 alterada")]
    axs[0].legend(handles=leg, loc="lower left", bbox_to_anchor=(0, 1.18), ncol=len(leg), fontsize=7.5)
    fig.tight_layout()
    fig.savefig(caminho)
    plt.close(fig)


# ================================================================ Etapa 5b: agrupamento e robustez de B

def cenario_agrupamento(nome: str, cfg: dict, cenario: str, pasta) -> list[dict]:
    """Roda um paciente com fluxo real (SQLite temporário) e o agrupamento ligado.
    cenario: "ninguém responde" (todo alerta escalona até sem resposta) ou "confirma em 5 min"."""
    from fluxo_alerta import FluxoAlerta
    fl = FluxoAlerta(str(pasta / f"{nome}_{len(cenario)}.sqlite"), execucao=f"aval-{nome}")
    notificar = None
    if cenario.startswith("confirma"):
        def notificar(a, T):
            fl.confirmar(a["fluxo"], "robô de avaliação", "confirmação automática", T + 5 / 60, None)
    res = sm.executar_varios([sm.Plano(nome, cfg)], fluxo=fl, ao_notificar=notificar)[nome]
    out = [{"paciente": nome, "cenário": cenario, "alerta": a["id"], "t (h)": round(a["t"], 3), "nível": a["nivel"],
             "motivo (chave)": a["chave"], "decisão": a["decisao"], "por quê": a["motivo_decisao"],
             "fluxo": (fl.situacao(a["fluxo"])["status"] if a.get("fluxo") else "—")} for a in res["alertas"]]
    fl.fechar()
    return out


def robustez_b(cfg: dict) -> tuple[pd.DataFrame, list[dict]]:
    """R1 sem o ajuste pós-hoc da Etapa 3 que lê "acelerado" + coração como palpitação."""
    import copy
    var = copy.deepcopy(cfg)
    var["consultas"][0]["excluir_origem"] = "complemento (local: coração)"
    linhas = []
    for rotulo, c in [("com o ajuste (Etapa 3)", cfg), ("sem 'acelerado' + coração", var)]:
        res = sm.executar("B", c)
        cons = next(e for e in res["eventos"] if e.modalidade == "consulta")
        card = sorted({x["texto"] for x in cons.dados["conceitos"] if x["cui"] in ({fu.PALPITACAO} | fu.EDEMA)})
        linhas.append({"variante": rotulo, "sintomas cardíacos na consulta": ", ".join(card) or "—",
                       "alertas": "; ".join(f"{a['nivel']} em {a['t']:.3f} h ({', '.join(a['regras'])})"
                                            for a in res["alertas"]) or "nenhum",
                       "motivo R1": next((m for a in res["alertas"] for m in a["motivos"] if m.startswith("regra R1")),
                                         "—")})
    return pd.DataFrame(linhas), linhas


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    conf = sm.ler_config()
    cfgs = conf["pacientes"]
    sm.SAIDA.mkdir(parents=True, exist_ok=True)
    resultados, linhas = {}, []
    for nome, cfg in cfgs.items():
        res = sm.executar(nome, cfg, saida=sm.SAIDA / "execucoes")
        resultados[nome] = res
        linhas += comparar(nome, cfg, res["alertas"])
        tl = pd.DataFrame(eventos_relevantes(res))
        st = cfg["estadia"]
        partes = [f"# Linha do tempo — {cfg['nome']}", conf["aviso"],
                  f"Estadia {st['stay_id']} (paciente MIMIC {st['subject_id']}, grupo {st['grupo_etapa4']} da Etapa 4; "
                  f"{st['horas']:g} h). Critério: {cfg['criterio']}." + (f" {cfg['nota_janela']}." if cfg.get("nota_janela") else ""),
                  f"{len(res['eventos'])} eventos simulados; abaixo, só os que mudam algo (horas de sinais vitais "
                  "sem mudança de nível omitidas).",
                  md_tabela(tl),
                  "## Estado final (consultável a qualquer momento: `Fusao.estado(paciente)`)",
                  "```json\n" + json.dumps(res["estado_final"], ensure_ascii=False, indent=1, default=sm._js)[:6000]
                  + "\n```"]
        (sm.SAIDA / f"linha_do_tempo_{nome}.md").write_text("\n\n".join(partes) + "\n", encoding="utf-8")
        print(f"{nome}: {len(res['eventos'])} eventos, {len(res['alertas'])} alertas", flush=True)
        for a in res["alertas"]:
            print(f"   t={a['t']:.3f} {a['nivel']}: {' | '.join(a['motivos'])}")
    gab = pd.DataFrame(linhas)
    gab.to_csv(sm.SAIDA / "gabarito_vs_obtido.csv", index=False)
    rob, _ = robustez_b(cfgs["B"])
    rob.to_csv(sm.SAIDA / "robustez_b.csv", index=False)
    import tempfile
    from pathlib import Path
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        agr = pd.DataFrame([x for cen in ["ninguém responde", "confirma em 5 min"] for nome, cfg in cfgs.items()
                            for x in cenario_agrupamento(nome, cfg, cen, Path(tmp))])
    agr.to_csv(sm.SAIDA / "agrupamento.csv", index=False)
    agr_resumo = (agr.groupby(["cenário", "paciente"]).decisão.value_counts().unstack(fill_value=0)
                  .reindex(columns=["novo", "anexado", "registrado"], fill_value=0).reset_index()
                  .assign(**{"alertas da fusão": lambda d: d[["novo", "anexado", "registrado"]].sum(axis=1)}))
    print(rob.to_string(index=False))
    print(agr.to_string(index=False))
    figura(resultados, cfgs, sm.SAIDA / "linhas_do_tempo.png")
    print(gab.drop(columns=["motivos"]).to_string(index=False))

    n_prev = sum(len(c["gabarito"]["alertas"]) for c in cfgs.values())
    n_ok = int(((gab.confere == "sim") & ~gab.previsto.str.startswith("—") & (gab.previsto != "nenhum alerta")).sum())
    n_extra = int(gab.previsto.str.startswith("—").sum())
    partes = [
        "# Fusão multimodal: gabarito × obtido",
        conf["aviso"],
        "Gerado por `src/fusao_avaliacao.py`: os 4 pacientes integrados rodam no simulador na velocidade máxima "
        "(sem fluxo de confirmação) e os alertas da fusão são comparados com o gabarito escrito ANTES, em "
        "`data/processed/pacientes_integrados.yaml` (nível e janela de horário). `latência` = do evento de origem "
        "ao alerta, em tempo simulado; sinais vitais têm resolução de 1 h (a hora h agrega as medidas de "
        "(h-1, h]). `processamento` = tempo real entre o simulador emitir o evento e a fusão emitir o alerta.",
        f"Alertas previstos: {n_prev}; encontrados no nível e na janela: {n_ok}; alertas não previstos: {n_extra}.",
        md_tabela(gab.drop(columns=["motivos"]), floatfmt=".1f"),
        "## Robustez de B: R1 sem o ajuste \"acelerado\" + coração = palpitação (Etapa 5b)",
        "Na Etapa 3, \"meio acelerado\" só virou palpitação por um complemento local (local: coração), decidido "
        "depois de ver a transcrição. Aqui a consulta 03 entra sem esse conceito; sobra o edema (\"inchadas\").",
        md_tabela(rob),
        "## Agrupamento de alertas (Etapa 5b)",
        "Decisão de desenho (`fusao.Agrupador`): mesmo motivo com alerta pendente → anexa evidência sem notificar; "
        "confirmado há < 2 h simuladas e sem piora → registra sem notificar; expirado sem resposta, confirmado "
        "há ≥ 2 h, ou piora (nível maior, SpO2 menor ou NEWS2 maior que no alerta notificado) → novo alerta. "
        "Rodado com o fluxo real (SQLite temporário) em dois cenários de resposta.",
        md_tabela(agr_resumo),
        md_tabela(agr),
        "## Motivos de cada alerta obtido",
        md_tabela(gab[gab.motivos != ""][["paciente", "obtido", "motivos"]]),
        "## Linhas do tempo",
        "![linhas do tempo](linhas_do_tempo.png)",
        "Detalhe por paciente: " + ", ".join(f"[{k}](linha_do_tempo_{k}.md)" for k in cfgs) + ". Escolha das "
        "estadias: [escolha_estadias.md](escolha_estadias.md).",
    ]
    (sm.SAIDA / "avaliacao.md").write_text("\n\n".join(partes) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
