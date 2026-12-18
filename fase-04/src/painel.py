"""Painel de alertas (Etapa 5b, Streamlit). Só LÊ o SQLite onde o simulador grava o estado da fusão
e o fluxo de alerta; a única escrita é a confirmação, feita pela MESMA função da CLI
(`confirmar_alerta.confirmar`).

Vistas (barra lateral, ou ?vista=geral|paciente|pendentes|auditoria&p=A&fluxo=...):
  - Visão geral: os 4 pacientes com o NÍVEL ATUAL (estado da fusão, não só o último alarme)
  - Paciente: linha do tempo (modalidades × tempo), evidências ativas, medicamentos ativos
  - Alertas pendentes: motivos, quem está sendo chamado na cadeia, prazo, confirmar
  - Auditoria: trilha completa de cada fluxo

Uso: poetry run streamlit run src/painel.py -- --banco data/processed/fluxo_alertas.sqlite
"""

import argparse
import os
import sys
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent))
import painel_dados as dados  # noqa: E402
from confirmar_alerta import confirmar  # noqa: E402
from fluxo_alerta import CADEIA, AlertaNaoPendente, FluxoAlerta  # noqa: E402

RAIZ = Path(__file__).resolve().parents[1]
COR = {"nenhum": "#e7e7e7", "observação": "#fbb315", "alerta": "#f18a59", "urgente": "#dc3c3d"}
TINTA = {"nenhum": "#0b0b0b", "observação": "#0b0b0b", "alerta": "#0b0b0b", "urgente": "#ffffff"}
ICONE = {"nenhum": "○", "observação": "◔", "alerta": "▲", "urgente": "⬣"}
VISTAS = {"geral": "Visão geral", "paciente": "Paciente", "pendentes": "Alertas pendentes", "auditoria": "Auditoria"}
FAIXAS = ["nível da fusão", "sinais vitais", "prescrição", "consulta", "vídeo"]


def args():
    ap = argparse.ArgumentParser()
    ap.add_argument("--banco", default=os.environ.get("PAINEL_BANCO",
                                                      str(RAIZ / "data" / "processed" / "fluxo_alertas.sqlite")))
    ap.add_argument("--intervalo", type=float, default=2.0, help="segundos entre atualizações")
    return ap.parse_known_args()[0]


def pilula(nivel: str, grande: bool = False) -> str:
    tam = "1.35rem" if grande else "0.85rem"
    return (f"<span style='background:{COR[nivel]};color:{TINTA[nivel]};padding:2px 10px;border-radius:10px;"
            f"font-weight:600;font-size:{tam}'>{ICONE[nivel]} {nivel.upper()}</span>")


SELO = ("<span style='border:1px solid #c2c2c2;color:#4a4a4a;padding:1px 8px;border-radius:8px;font-size:0.75rem;"
        "letter-spacing:0.04em'>COMPOSIÇÃO — não é paciente real</span>")


def tempo_txt(rel: dict | None) -> str:
    return f"{rel['relogio']} (T = {rel['t_sim']:.2f} h simuladas)" if rel else "—"


# ================================================================ vistas

def visao_geral(c, ex, rel):
    pacs = dados.pacientes(c, ex)
    ctl = dados.controle(c, ex)
    als = dados.alertas(c, ex)
    cols = st.columns(len(pacs) or 1)
    for col, p in zip(cols, pacs):
        est = p["estado"]
        pend = [x for x in ctl if x["paciente"] == p["paciente"] and x["estado"] == "aguardando"]
        notif = [a for a in als if a["paciente"] == p["paciente"] and a["decisao"] == "novo"]
        with col.container(border=True):
            st.markdown(f"**{p['nome']}**<br>{SELO}", unsafe_allow_html=True)
            st.markdown("Nível atual<br>" + pilula(p["nivel"], grande=True), unsafe_allow_html=True)
            st.caption(f"Estadia MIMIC {p['estadia'].get('stay_id')} · t = {p['t']:.1f} h da estadia · "
                       f"{p['relogio'] or '—'}")
            evid = [e for e in est.get("evidencias", []) if e["nivel"] != "nenhum"]
            st.markdown(f"**{len(evid)}** evidência(s) ativa(s) · **{len(notif)}** alerta(s) notificado(s) · "
                        f"**{len(pend)}** pendente(s)")
            for e in evid[:3]:
                st.markdown(f"{pilula(e['nivel'])} <small>{e['modalidade']}: {e['resumo'][:110]}</small>",
                            unsafe_allow_html=True)
            for x in pend:
                st.error(f"Aguardando confirmação: {x['alerta']} ({x['nivel']}) — chamando "
                         f"{x['destinatario']} ({x['etapa'] + 1}/{len(CADEIA)})", icon="⏳")
    st.subheader("Alertas da execução")
    if als:
        sit = {x["fluxo"]: x["estado"] for x in ctl}
        st.dataframe(pd.DataFrame([{"paciente": a["paciente"], "alerta": a["alerta"], "relógio": a["relogio"],
                                    "nível": f"{ICONE[a['nivel']]} {a['nivel']}", "decisão": a["decisao"],
                                    "situação": sit.get(a["fluxo"], "—") if a["decisao"] == "novo" else "—",
                                    "motivo": a["motivos"][0] if a["motivos"] else ""} for a in reversed(als)]),
                     hide_index=True, width="stretch")
    else:
        st.info("Nenhum alerta até agora.")


def linha_do_tempo(evs: pd.DataFrame, als: list[dict], fim: float) -> alt.Chart:
    """Modalidades × tempo (como outputs/fusao/linhas_do_tempo.png), com dica ao passar o mouse."""
    faixas, pontos = [], []
    niv = evs[["t", "nivel_paciente"]].copy()
    niv["fim"] = list(niv.t.iloc[1:]) + [fim]
    for _, g in niv.groupby((niv.nivel_paciente != niv.nivel_paciente.shift()).cumsum()):
        n = g.nivel_paciente.iloc[0]
        if n != "nenhum":
            faixas.append({"faixa": "nível da fusão", "de": g.t.iloc[0], "ate": g.fim.iloc[-1], "nível": n,
                           "descrição": f"nível {n} de {g.t.iloc[0]:.1f} a {g.fim.iloc[-1]:.1f} h"})
    for r in evs.itertuples():
        if r.modalidade == "sinais vitais":
            if r.nivel_evento in ("observação", "alerta", "urgente"):
                faixas.append({"faixa": "sinais vitais", "de": r.t, "ate": r.t + 1, "nível": r.nivel_evento,
                               "descrição": f"{r.t:.0f} h: {r.resumo}"})
            if r.marca == "SpO2 alterada":
                pontos.append({"faixa": "sinais vitais", "t": r.t + 0.5, "tipo": "SpO2 alterada",
                               "descrição": f"{r.t:.0f} h: {r.resumo}"})
        elif r.marca:
            pontos.append({"faixa": r.modalidade, "t": r.t, "tipo": r.marca, "descrição": f"{r.t:.2f} h: {r.resumo}"})
    escala_x = alt.Scale(domain=[-0.5, fim + 0.5])
    y = alt.Y("faixa:N", sort=FAIXAS, title=None, scale=alt.Scale(domain=FAIXAS),
              axis=alt.Axis(labelOverlap=False, labelLimit=200))
    cor = alt.Color("nível:N", scale=alt.Scale(domain=list(COR)[1:], range=list(COR.values())[1:]),
                    legend=alt.Legend(title="nível", orient="top"))
    camadas = []
    if faixas:
        camadas.append(alt.Chart(pd.DataFrame(faixas)).mark_bar(height=16, stroke="white", strokeWidth=1).encode(
            x=alt.X("de:Q", title="horas desde a entrada na UTI", scale=escala_x), x2="ate:Q", y=y, color=cor,
            tooltip=["descrição:N"]))
    if pontos:
        camadas.append(alt.Chart(pd.DataFrame(pontos)).mark_point(filled=True, size=90, color="#3a3a3a",
                                                                  shape="diamond").encode(
            x=alt.X("t:Q", scale=escala_x, title="horas desde a entrada na UTI"), y=y, tooltip=["tipo:N", "descrição:N"]))
    if als:
        a = pd.DataFrame([{"t": x["t"], "rótulo": f"{x['nivel'].upper()}" + ("" if x["decisao"] == "novo" else
                                                                             f" ({x['decisao']})"),
                           "descrição": f"{x['alerta']} {x['nivel']} — {x['decisao']}: " + " | ".join(x["motivos"])}
                          for x in als])
        camadas.append(alt.Chart(a).mark_rule(color="#191919", strokeDash=[4, 3], strokeWidth=1.5).encode(
            x=alt.X("t:Q", scale=escala_x), tooltip=["descrição:N"]))
        camadas.append(alt.Chart(a).mark_text(align="left", dx=4, dy=-6, fontWeight="bold", fontSize=11,
                                              color="#191919").encode(
            x=alt.X("t:Q", scale=escala_x), y=alt.value(0), text="rótulo:N"))
    if not camadas:
        return None
    return alt.layer(*camadas).properties(height=280).configure_axis(grid=True, gridColor="#ececec",
                                                                      labelFontSize=12)


def vista_paciente(c, ex, rel, paciente, banco):
    pacs = {p["paciente"]: p for p in dados.pacientes(c, ex)}
    if paciente not in pacs:
        st.info("Paciente ainda não iniciado nesta execução.")
        return
    p = pacs[paciente]
    st.markdown(f"### {p['nome']} &nbsp; {pilula(p['nivel'], grande=True)}<br>{SELO}", unsafe_allow_html=True)
    e = p["estadia"]
    st.caption(f"Estadia MIMIC-IV Demo {e.get('stay_id')} (paciente MIMIC {e.get('subject_id')}) · "
               f"t = {p['t']:.2f} h da estadia · relógio {tempo_txt(rel)}")
    evs = pd.DataFrame(dados.eventos(c, ex, paciente))
    als = [a for a in dados.alertas(c, ex) if a["paciente"] == paciente]
    if len(evs):
        ch = linha_do_tempo(evs, als, float(evs.t.max()) + 1)     # o estado da última hora vale até a próxima
        if ch is not None:
            st.altair_chart(ch, width="stretch")
    pend = [x for x in dados.controle(c, ex) if x["paciente"] == paciente and x["estado"] == "aguardando"]
    if pend:
        st.subheader("Alerta pendente")
        for x in pend:
            cartao_pendente(c, ex, x, rel, banco)
    est = p["estado"]
    c1, c2 = st.columns([3, 2])
    with c1:
        st.subheader("Evidências ativas")
        ev = est.get("evidencias", [])
        if ev:
            st.dataframe(pd.DataFrame([{"nível": f"{ICONE[x['nivel']]} {x['nivel']}", "modalidade": x["modalidade"],
                                        "desde (h)": round(x["desde"], 2), "válida até (h)": round(x["ate"], 2),
                                        "resumo": x["resumo"], "origem": x["origem"]} for x in ev]),
                         hide_index=True, width="stretch")
        else:
            st.caption("Nenhuma evidência ativa.")
        if est.get("regras_ativas"):
            st.markdown("**Regras cruzadas valendo:** " + "; ".join(f"{r['regra']} → {r['nivel']}"
                                                                   for r in est["regras_ativas"]))
    with c2:
        st.subheader("Medicamentos ativos")
        meds = est.get("medicamentos_ativos", [])
        if meds:
            st.dataframe(pd.DataFrame([{"medicamento": m["drug"], "dose": m["dose"], "via": m["via"],
                                        "classe": m["classe"] or "", "inserido pela composição":
                                            "INSERIDO" if m["inserida"] else ""} for m in meds]),
                         hide_index=True, width="stretch")
        else:
            st.caption("Nenhum medicamento ativo.")


def cartao_pendente(c, ex, x, rel, banco):
    al = next((a for a in dados.alertas(c, ex) if a["fluxo"] == x["fluxo"] and a["decisao"] == "novo"), None)
    anexos = [a for a in dados.alertas(c, ex) if a["fluxo"] == x["fluxo"] and a["decisao"] == "anexado"]
    resta = None if rel is None else 60 * (x["prazo_sim_h"] - rel["t_sim"])
    with st.container(border=True):
        st.markdown(f"{pilula(x['nivel'])} **{x['alerta']}** · paciente {x['paciente']} · chamando agora: "
                    f"**{x['destinatario']}** ({x['etapa'] + 1}/{len(CADEIA)} na cadeia: {' → '.join(CADEIA)})",
                    unsafe_allow_html=True)
        if resta is not None:
            st.markdown(f"⏱️ Prazo: **{max(resta, 0):.0f} min simulados** até escalonar"
                        + (" — vencido, escalona no próximo passo" if resta <= 0 else ""))
        if al:
            for m in al["motivos"]:
                st.markdown(f"- {m}")
        if anexos:
            st.caption(f"{len(anexos)} evidência(s) anexada(s) sem nova notificação: "
                       + "; ".join(a["alerta"] for a in anexos))
        with st.form(f"conf-{x['fluxo']}", clear_on_submit=True):
            quem = st.text_input("Quem confirma", key=f"q-{x['fluxo']}")
            conduta = st.text_area("Conduta", key=f"c-{x['fluxo']}", height=68)
            if st.form_submit_button("Confirmar"):
                try:
                    tr = confirmar(banco, x["fluxo"], quem, conduta)
                    st.success(f"Confirmado às {tr['relogio'].get('relogio')} (relógio simulado).")
                except AlertaNaoPendente as e:
                    st.warning(f"Não confirmado: {e}")
                except ValueError as e:
                    st.error(str(e))


def vista_pendentes(c, ex, rel, banco):
    pend = [x for x in dados.controle(c, ex) if x["estado"] == "aguardando"]
    st.caption(f"Relógio: {tempo_txt(rel)}")
    if not pend:
        st.info("Nenhum alerta aguardando confirmação.")
    for x in pend:
        cartao_pendente(c, ex, x, rel, banco)
    resolvidos = [x for x in dados.controle(c, ex) if x["estado"] != "aguardando"]
    if resolvidos:
        st.subheader("Resolvidos")
        st.dataframe(pd.DataFrame([{"alerta": x["alerta"], "nível": x["nivel"], "situação": x["estado"],
                                    "último na cadeia": x["destinatario"]} for x in resolvidos]),
                     hide_index=True, width="stretch")


@st.cache_resource
def fluxo_leitura(banco: str) -> FluxoAlerta:
    return FluxoAlerta(banco)


def vista_auditoria(c, ex, banco, fluxo_sel):
    ctl = dados.controle(c, ex)
    if not ctl:
        st.info("Nenhum fluxo de alerta nesta execução.")
        return
    nomes = [x["fluxo"] for x in ctl]
    i = nomes.index(fluxo_sel) if fluxo_sel in nomes else 0
    tid = st.selectbox("Fluxo", nomes, index=i, format_func=lambda f: f.split(":", 1)[1])
    tr = fluxo_leitura(banco).trilha(tid)
    st.markdown(f"Situação: **{tr['status']}**")
    linhas = []
    for r in tr["auditoria"]:
        extra = {k: v for k, v in r.items() if k not in ("evento", "t_sim_h", "hora_real", "processo")}
        linhas.append({"evento": r["evento"], "t simulado (h)": r.get("t_sim_h"), "hora real": r.get("hora_real"),
                       "processo (PID)": r.get("processo"),
                       "detalhes": "; ".join(f"{k}: {v}" for k, v in extra.items())})
    st.dataframe(pd.DataFrame(linhas), hide_index=True, width="stretch")


# ================================================================ página

def main():
    a = args()
    st.set_page_config(page_title="Painel de alertas — monitoramento multimodal", layout="wide", page_icon="🩺")
    st.markdown(f"#### Painel de alertas — monitoramento multimodal &nbsp; {SELO}", unsafe_allow_html=True)
    st.caption("Pacientes integrados = COMPOSIÇÕES: estadia real do MIMIC-IV Demo + consultas encenadas pelo autor + "
               "vídeos de outras pessoas. Demonstração, sem valor clínico.")
    if not Path(a.banco).exists():
        st.warning(f"Banco ainda não existe: {a.banco}. Inicie a demonstração (src/demo_painel.py).")
        return
    qp = st.query_params
    c = dados.conectar(a.banco)
    exs = dados.execucoes(c)
    if not exs:
        st.info("Nenhuma execução com painel neste banco ainda.")
        return
    nomes = [e["execucao"] for e in exs]
    with st.sidebar:
        ex = st.selectbox("Execução", nomes, index=nomes.index(qp["ex"]) if qp.get("ex") in nomes else 0,
                          format_func=lambda e: f"{e} — {next(x['descricao'] for x in exs if x['execucao'] == e)}")
        chaves = list(VISTAS)
        vista = st.radio("Vista", chaves, format_func=VISTAS.get,
                         index=chaves.index(qp["vista"]) if qp.get("vista") in chaves else 0)
        pac = [p["paciente"] for p in dados.pacientes(c, ex)]
        paciente = st.selectbox("Paciente", pac, index=pac.index(qp["p"]) if qp.get("p") in pac else 0) if pac else None
        auto = st.toggle("Atualização automática", value=True)
        st.caption(f"Banco: {Path(a.banco).name}")

    @st.fragment(run_every=a.intervalo if auto else None)
    def corpo():
        cc = dados.conectar(a.banco)
        rel = dados.relogio(cc, ex)
        st.caption(f"Relógio simulado: {tempo_txt(rel)} · atualizado em {rel['atualizado'] if rel else '—'}")
        if vista == "geral":
            visao_geral(cc, ex, rel)
        elif vista == "paciente":
            vista_paciente(cc, ex, rel, paciente, a.banco)
        elif vista == "pendentes":
            vista_pendentes(cc, ex, rel, a.banco)
        else:
            vista_auditoria(cc, ex, a.banco, qp.get("fluxo"))
        cc.close()

    corpo()


main()
