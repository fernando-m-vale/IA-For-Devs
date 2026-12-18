"""Fluxo de alerta (Etapa 5): LangGraph com checkpoint persistente em SQLite (SqliteSaver).

Um fluxo (thread do LangGraph) por alerta da fusão:

    receber -> aguardar (interrupt: espera confirmação) --confirmação--> confirmar -> FIM
                  ^                                      \\--prazo esgotado--> escalonar --+
                  +--------------------------------------------------------------------+
                                                        (último nível sem resposta -> FIM)

- A confirmação (quem, quando, conduta) pode vir de OUTRO processo: o estado do fluxo fica no
  SQLite, então `src/confirmar_alerta.py` abre o mesmo banco e retoma o fluxo com
  Command(resume=...).
- Prazo em minutos SIMULADOS (padrão: urgente 10 min, alerta 30 min). Quem verifica os prazos é o
  simulador, a cada passo do relógio simulado; sem confirmação, o alerta sobe na cadeia
  (enfermagem -> médico plantonista -> coordenação médica).
- Trilha de auditoria: cada passo acrescenta um registro (evento, horário simulado e real, processo,
  quem) ao estado do fluxo, que fica salvo a cada checkpoint.
"""

import operator
import os
import sqlite3
from datetime import datetime
from typing import Annotated, TypedDict

from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt

CADEIA = ["enfermagem do leito", "médico plantonista", "coordenação médica"]
PRAZO_MIN = {"alerta": 30.0, "urgente": 10.0}


class EstadoFluxo(TypedDict, total=False):
    alerta: dict
    execucao: str
    prazo_min: float
    destinatario: str
    escalonamento: int
    prazo_sim_h: float
    status: str               # aguardando | confirmado | sem resposta
    resposta: dict
    confirmacao: dict
    auditoria: Annotated[list, operator.add]


def _agora() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _registro(evento: str, t_sim: float, **kw) -> dict:
    return {"evento": evento, "t_sim_h": round(float(t_sim), 4), "hora_real": _agora(), "processo": os.getpid(), **kw}


# ------------------------------------------------------------------ nós

def receber(s: EstadoFluxo) -> dict:
    a = s["alerta"]
    prazo = a["t"] + s["prazo_min"] / 60
    return {"destinatario": CADEIA[0], "escalonamento": 0, "prazo_sim_h": prazo, "status": "aguardando",
            "auditoria": [_registro("alerta recebido; notificado", a["t"], nivel=a["nivel"], para=CADEIA[0],
                                    prazo_sim_h=round(prazo, 4), motivos=a["motivos"])]}


def aguardar(s: EstadoFluxo) -> dict:
    # sem efeitos antes do interrupt: o nó é reexecutado do início quando o fluxo é retomado
    resp = interrupt({"alerta": s["alerta"]["id"], "nivel": s["alerta"]["nivel"], "destinatario": s["destinatario"],
                      "prazo_sim_h": s["prazo_sim_h"], "escalonamento": s["escalonamento"]})
    return {"resposta": resp}


def depois_de_aguardar(s: EstadoFluxo) -> str:
    return "confirmar" if s["resposta"].get("tipo") == "confirmacao" else "escalonar"


def confirmar(s: EstadoFluxo) -> dict:
    r = s["resposta"]
    conf = {k: r.get(k) for k in ["quem", "conduta", "quando_real", "quando_sim_h", "quando_relogio", "processo"]}
    return {"status": "confirmado", "confirmacao": conf,
            "auditoria": [{"evento": "confirmado", "t_sim_h": r.get("quando_sim_h"), "hora_real": r.get("quando_real"),
                           "processo": r.get("processo"), "quem": r.get("quem"), "conduta": r.get("conduta"),
                           "nivel_da_cadeia": s["destinatario"], "registrado_pelo_processo": os.getpid()}]}


def escalonar(s: EstadoFluxo) -> Command:
    r = s["resposta"]
    k = s["escalonamento"] + 1
    t = r.get("t_sim_h", s["prazo_sim_h"])
    if k >= len(CADEIA):
        return Command(goto=END, update={"status": "sem resposta", "auditoria": [_registro(
            "prazo esgotado no último nível: sem resposta", t, de=s["destinatario"], verificado_por=r.get("processo"))]})
    prazo = t + s["prazo_min"] / 60
    return Command(goto="aguardar", update={
        "escalonamento": k, "destinatario": CADEIA[k], "prazo_sim_h": prazo,
        "auditoria": [_registro("prazo esgotado: escalonado", t, de=s["destinatario"], para=CADEIA[k],
                                prazo_sim_h=round(prazo, 4), verificado_por=r.get("processo"))]})


def construir() -> StateGraph:
    g = StateGraph(EstadoFluxo)
    g.add_node("receber", receber)
    g.add_node("aguardar", aguardar)
    g.add_node("confirmar", confirmar)
    g.add_node("escalonar", escalonar, destinations=("aguardar", END))
    g.add_edge(START, "receber")
    g.add_edge("receber", "aguardar")
    g.add_conditional_edges("aguardar", depois_de_aguardar, ["confirmar", "escalonar"])
    g.add_edge("confirmar", END)
    return g


# ------------------------------------------------------------------ interface usada pelo simulador e pela CLI

class FluxoAlerta:
    def __init__(self, banco: str, execucao: str | None = None, prazo_min: dict | None = None):
        self.banco, self.execucao = str(banco), execucao
        self.prazo_min = prazo_min or PRAZO_MIN
        self.conn = sqlite3.connect(self.banco, check_same_thread=False, timeout=30)
        self.conn.execute("PRAGMA journal_mode=WAL")
        self.saver = SqliteSaver(self.conn)
        self.saver.setup()
        self.conn.execute("CREATE TABLE IF NOT EXISTS relogio (execucao TEXT PRIMARY KEY, t_sim REAL, relogio TEXT, "
                          "processo INTEGER, atualizado TEXT)")
        self.conn.commit()
        self.grafo = construir().compile(checkpointer=self.saver)

    @staticmethod
    def _cfg(tid: str) -> dict:
        return {"configurable": {"thread_id": tid}}

    def abrir(self, alerta: dict) -> str:
        tid = f"{self.execucao}:{alerta['id']}"
        resumo = {k: alerta[k] for k in ["id", "paciente", "t", "relogio", "nivel", "nivel_anterior", "motivos",
                                         "regras"]}
        self.grafo.invoke({"alerta": resumo, "execucao": self.execucao, "prazo_min": self.prazo_min[alerta["nivel"]]},
                          self._cfg(tid))
        return tid

    def fluxos(self, execucao: str | None = None) -> list[str]:
        ex = self.execucao if execucao is None else execucao
        q = "SELECT DISTINCT thread_id FROM checkpoints"
        rows = self.conn.execute(q + " WHERE thread_id LIKE ?", (f"{ex}:%",)) if ex else self.conn.execute(q)
        return sorted(r[0] for r in rows)

    def situacao(self, tid: str) -> dict:
        st = self.grafo.get_state(self._cfg(tid))
        v = st.values
        return {"fluxo": tid, "alerta": v.get("alerta", {}).get("id"), "paciente": v.get("alerta", {}).get("paciente"),
                "nivel": v.get("alerta", {}).get("nivel"), "status": v.get("status"),
                "aguardando": "aguardar" in (st.next or ()), "destinatario": v.get("destinatario"),
                "prazo_sim_h": v.get("prazo_sim_h"), "escalonamento": v.get("escalonamento")}

    def pendentes(self, execucao: str | None = None) -> list[dict]:
        return [s for s in (self.situacao(t) for t in self.fluxos(execucao)) if s["aguardando"]]

    def proximo_prazo(self) -> float | None:
        p = [s["prazo_sim_h"] for s in self.pendentes()]
        return min(p) if p else None

    def verificar_prazos(self, t_sim: float) -> list[str]:
        esc = []
        for s in self.pendentes():
            if s["prazo_sim_h"] <= t_sim + 1e-9:
                if not self.situacao(s["fluxo"])["aguardando"]:      # confirmado agora por outro processo
                    continue
                self.grafo.invoke(Command(resume={"tipo": "prazo_esgotado", "t_sim_h": s["prazo_sim_h"],
                                                  "processo": os.getpid()}), self._cfg(s["fluxo"]))
                esc.append(s["fluxo"])
        return esc

    def confirmar(self, tid: str, quem: str, conduta: str, quando_sim_h: float | None = None,
                  quando_relogio: str | None = None) -> dict:
        s = self.situacao(tid)
        if not s["aguardando"]:
            raise ValueError(f"fluxo {tid} não está aguardando confirmação (status: {s['status']})")
        if not quem.strip() or not conduta.strip():
            raise ValueError("confirmação precisa de quem e conduta")
        self.grafo.invoke(Command(resume={"tipo": "confirmacao", "quem": quem, "conduta": conduta,
                                          "quando_real": _agora(), "quando_sim_h": quando_sim_h,
                                          "quando_relogio": quando_relogio, "processo": os.getpid()}), self._cfg(tid))
        return self.trilha(tid)

    def trilha(self, tid: str) -> dict:
        v = self.grafo.get_state(self._cfg(tid)).values
        return {"fluxo": tid, "status": v.get("status"), "confirmacao": v.get("confirmacao"),
                "auditoria": v.get("auditoria", [])}

    def marcar_relogio(self, t_sim: float, relogio: str):
        self.conn.execute("INSERT INTO relogio VALUES (?, ?, ?, ?, ?) ON CONFLICT(execucao) DO UPDATE SET "
                          "t_sim=excluded.t_sim, relogio=excluded.relogio, processo=excluded.processo, "
                          "atualizado=excluded.atualizado", (self.execucao, t_sim, relogio, os.getpid(), _agora()))
        self.conn.commit()

    def ler_relogio(self, execucao: str) -> dict | None:
        r = self.conn.execute("SELECT t_sim, relogio, processo, atualizado FROM relogio WHERE execucao = ?",
                              (execucao,)).fetchone()
        return dict(zip(["t_sim", "relogio", "processo", "atualizado"], r)) if r else None
