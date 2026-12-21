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
- Concorrência (Etapa 5b): confirmar/escalonar/anexar só depois de reservar o alerta numa transação
  que verifica e grava ao mesmo tempo (tabela `controle`, ver FluxoAlerta._reservar).
- Trilha de auditoria: cada passo acrescenta um registro (evento, horário simulado e real, processo,
  quem) ao estado do fluxo, que fica salvo a cada checkpoint.
"""

import operator
import os
import time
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
    t0 = a["T"] if a.get("T") is not None else a["t"]     # T = relógio comum da demonstração com vários pacientes
    prazo = t0 + s["prazo_min"] / 60
    return {"destinatario": CADEIA[0], "escalonamento": 0, "prazo_sim_h": prazo, "status": "aguardando",
            "auditoria": [_registro("alerta recebido; notificado", t0, nivel=a["nivel"], para=CADEIA[0],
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

class AlertaNaoPendente(ValueError):
    """Confirmação, escalonamento ou anexo pedidos para um alerta que já não está aguardando."""


class FluxoAlerta:
    """Interface usada pelo simulador, pela CLI e pelo painel.

    Concorrência (Etapa 5b): a tabela `controle` diz se cada alerta está aguardando. Antes de
    confirmar, escalonar ou anexar, o processo RESERVA o alerta numa transação `BEGIN IMMEDIATE`
    que verifica o estado e grava a reserva (estado = "ocupado", dono = PID) de uma vez; só quem
    reservou retoma o grafo. Assim dois processos não confirmam/escalonam o mesmo alerta.

    Validade da reserva (Etapa 6): a reserva vale `validade_reserva_s` segundos reais (padrão 30).
    Se o processo morrer com o alerta reservado, outro processo pode retomá-la depois do prazo.
    Na retomada, o grafo é conferido: se o processo morto chegou a retomá-lo (confirmou ou
    escalonou mas não atualizou o controle), o controle é sincronizado com o grafo e nada é
    regravado; senão, a retomada fica registrada na trilha e a operação segue.
    """

    VALIDADE_RESERVA_S = 30.0

    def __init__(self, banco: str, execucao: str | None = None, prazo_min: dict | None = None,
                 validade_reserva_s: float | None = None):
        self.banco, self.execucao = str(banco), execucao
        self.validade_reserva_s = self.VALIDADE_RESERVA_S if validade_reserva_s is None else validade_reserva_s
        self.prazo_min = prazo_min or PRAZO_MIN
        self.conn = sqlite3.connect(self.banco, check_same_thread=False, timeout=30)
        self.conn.execute("PRAGMA journal_mode=WAL")
        self.saver = SqliteSaver(self.conn)
        self.saver.setup()
        # conexão própria, em modo autocommit, para as transações explícitas do controle
        self.ctl = sqlite3.connect(self.banco, check_same_thread=False, timeout=30, isolation_level=None)
        self.ctl.execute("CREATE TABLE IF NOT EXISTS relogio (execucao TEXT PRIMARY KEY, t_sim REAL, relogio TEXT, "
                         "processo INTEGER, atualizado TEXT)")
        self.ctl.execute("CREATE TABLE IF NOT EXISTS controle (fluxo TEXT PRIMARY KEY, execucao TEXT, paciente TEXT, "
                         "alerta TEXT, nivel TEXT, estado TEXT, etapa INTEGER, destinatario TEXT, prazo_sim_h REAL, "
                         "t_alerta REAL, t_confirmacao REAL, dono INTEGER, atualizado TEXT)")
        if "reservado_ate" not in {c[1] for c in self.ctl.execute("PRAGMA table_info(controle)")}:
            self.ctl.execute("ALTER TABLE controle ADD COLUMN reservado_ate REAL")   # bancos da Etapa 5b
        self.grafo = construir().compile(checkpointer=self.saver)

    def fechar(self):
        self.ctl.close()
        self.conn.close()

    @staticmethod
    def _cfg(tid: str) -> dict:
        return {"configurable": {"thread_id": tid}}

    # ------------------------------------------------------------ controle (verificação + escrita atômicas)
    def _reservar(self, tid: str, etapa: int | None = None) -> bool:
        agora = time.time()
        self.ctl.execute("BEGIN IMMEDIATE")
        try:
            r = self.ctl.execute("SELECT estado, etapa, dono, reservado_ate FROM controle WHERE fluxo = ?",
                                 (tid,)).fetchone()
            vencida = r is not None and r[0] == "ocupado" and (r[3] is None or r[3] < agora)
            ok = r is not None and (r[0] == "aguardando" or vencida) and (etapa is None or r[1] == etapa)
            if ok:
                self.ctl.execute("UPDATE controle SET estado = 'ocupado', dono = ?, atualizado = ?, reservado_ate = ? "
                                 "WHERE fluxo = ?", (os.getpid(), _agora(), agora + self.validade_reserva_s, tid))
            self.ctl.execute("COMMIT")
        except BaseException:
            self.ctl.execute("ROLLBACK")
            raise
        if ok and vencida:
            st = self.grafo.get_state(self._cfg(tid))
            if not st.next or st.values.get("status") != "aguardando" or st.values.get("escalonamento") != r[1]:
                self._sincronizar(tid)        # o processo morto já tinha retomado o grafo: só acerta o controle
                return False
            al = st.values.get("alerta") or {}
            t_sim = (self.ler_relogio(tid.split(":")[0]) or {}).get("t_sim")
            t_sim = t_sim if t_sim is not None else (al.get("T") if al.get("T") is not None else al.get("t", 0.0))
            self.grafo.update_state(self._cfg(tid), {"auditoria": [_registro(
                "reserva vencida retomada", t_sim, dono_anterior=r[2])]})
        return ok

    def _sincronizar(self, tid: str, t_confirmacao: float | None = None):
        """Copia para o controle o estado do grafo depois de uma retomada (libera a reserva)."""
        v = self.grafo.get_state(self._cfg(tid)).values
        self.ctl.execute("UPDATE controle SET estado = ?, etapa = ?, destinatario = ?, prazo_sim_h = ?, "
                         "t_confirmacao = COALESCE(?, t_confirmacao), dono = ?, atualizado = ?, reservado_ate = NULL "
                         "WHERE fluxo = ?",
                         (v["status"], v["escalonamento"], v["destinatario"], v["prazo_sim_h"], t_confirmacao,
                          os.getpid(), _agora(), tid))

    def _liberar(self, tid: str):
        self.ctl.execute("UPDATE controle SET estado = 'aguardando', reservado_ate = NULL "
                         "WHERE fluxo = ? AND estado = 'ocupado'", (tid,))

    # ------------------------------------------------------------ operações
    def abrir(self, alerta: dict) -> str:
        tid = f"{self.execucao}:{alerta['id']}"
        resumo = {k: alerta.get(k) for k in ["id", "paciente", "t", "T", "relogio", "nivel", "nivel_anterior",
                                             "motivos", "regras", "chave", "valores"]}
        self.grafo.invoke({"alerta": resumo, "execucao": self.execucao, "prazo_min": self.prazo_min[alerta["nivel"]]},
                          self._cfg(tid))
        v = self.grafo.get_state(self._cfg(tid)).values
        self.ctl.execute("INSERT OR REPLACE INTO controle VALUES (?, ?, ?, ?, ?, 'aguardando', 0, ?, ?, ?, NULL, ?, ?, NULL)",
                         (tid, self.execucao, alerta["paciente"], alerta["id"], alerta["nivel"], v["destinatario"],
                          v["prazo_sim_h"], alerta.get("T", alerta["t"]), os.getpid(), _agora()))
        return tid

    def confirmar(self, tid: str, quem: str, conduta: str, quando_sim_h: float | None = None,
                  quando_relogio: str | None = None) -> dict:
        if not quem.strip() or not conduta.strip():
            raise ValueError("confirmação precisa de quem e conduta")
        if not self._reservar(tid):
            s = self.situacao(tid)
            raise AlertaNaoPendente(f"fluxo {tid} não está aguardando confirmação (estado: {s['status']}, "
                                    f"último processo: {s['dono']})")
        try:
            self.grafo.invoke(Command(resume={"tipo": "confirmacao", "quem": quem, "conduta": conduta,
                                              "quando_real": _agora(), "quando_sim_h": quando_sim_h,
                                              "quando_relogio": quando_relogio, "processo": os.getpid()}),
                              self._cfg(tid))
        except BaseException:
            self._liberar(tid)
            raise
        self._sincronizar(tid, t_confirmacao=quando_sim_h)
        return self.trilha(tid)

    def escalar(self, tid: str, t_sim: float, etapa: int) -> bool:
        """Prazo esgotado na etapa `etapa` da cadeia. False se outro processo resolveu antes."""
        if not self._reservar(tid, etapa):
            return False
        try:
            self.grafo.invoke(Command(resume={"tipo": "prazo_esgotado", "t_sim_h": t_sim, "processo": os.getpid()}),
                              self._cfg(tid))
        except BaseException:
            self._liberar(tid)
            raise
        self._sincronizar(tid)
        return True

    def anexar(self, tid: str, t_sim: float, evidencia: dict) -> bool:
        """Anexa evidência a um alerta ainda pendente, sem nova notificação (agrupamento)."""
        if not self._reservar(tid):
            return False
        try:
            self.grafo.update_state(self._cfg(tid), {"auditoria": [_registro(
                "evidência anexada (mesmo motivo, alerta pendente; sem nova notificação)", t_sim, **evidencia)]})
        finally:
            self._liberar(tid)
        return True

    def verificar_prazos(self, t_sim: float) -> list[str]:
        esc = []
        for s in self.pendentes():
            if s["prazo_sim_h"] <= t_sim + 1e-9 and self.escalar(s["fluxo"], s["prazo_sim_h"], s["escalonamento"]):
                esc.append(s["fluxo"])
        return esc

    # ------------------------------------------------------------ consultas
    COLS = ["fluxo", "execucao", "paciente", "alerta", "nivel", "status", "escalonamento", "destinatario",
            "prazo_sim_h", "t_alerta", "t_confirmacao", "dono", "atualizado"]

    def _linhas(self, where: str = "", args: tuple = ()) -> list[dict]:
        q = ("SELECT fluxo, execucao, paciente, alerta, nivel, estado, etapa, destinatario, prazo_sim_h, t_alerta, "
             "t_confirmacao, dono, atualizado FROM controle " + where + " ORDER BY t_alerta, fluxo")
        out = []
        for r in self.ctl.execute(q, args):
            d = dict(zip(self.COLS, r))
            d["aguardando"] = d["status"] == "aguardando"
            out.append(d)
        return out

    def fluxos(self, execucao: str | None = None) -> list[str]:
        return [d["fluxo"] for d in self.todos(execucao)]

    def situacao(self, tid: str) -> dict:
        r = self._linhas("WHERE fluxo = ?", (tid,))
        return r[0] if r else {"fluxo": tid, "status": None, "aguardando": False, "dono": None}

    def todos(self, execucao: str | None = None) -> list[dict]:
        ex = self.execucao if execucao is None else execucao
        return self._linhas("WHERE execucao = ?", (ex,)) if ex else self._linhas()

    def pendentes(self, execucao: str | None = None) -> list[dict]:
        ex = self.execucao if execucao is None else execucao
        pend = "(estado = 'aguardando' OR (estado = 'ocupado' AND COALESCE(reservado_ate, 0) < ?))"
        return (self._linhas(f"WHERE execucao = ? AND {pend}", (ex, time.time())) if ex
                else self._linhas(f"WHERE {pend}", (time.time(),)))

    def proximo_prazo(self) -> float | None:
        p = [s["prazo_sim_h"] for s in self.pendentes()]
        return min(p) if p else None

    def trilha(self, tid: str) -> dict:
        v = self.grafo.get_state(self._cfg(tid)).values
        return {"fluxo": tid, "status": v.get("status"), "confirmacao": v.get("confirmacao"),
                "alerta": v.get("alerta"), "auditoria": v.get("auditoria", [])}

    def marcar_relogio(self, t_sim: float, relogio: str):
        self.ctl.execute("INSERT INTO relogio VALUES (?, ?, ?, ?, ?) ON CONFLICT(execucao) DO UPDATE SET "
                         "t_sim=excluded.t_sim, relogio=excluded.relogio, processo=excluded.processo, "
                         "atualizado=excluded.atualizado", (self.execucao, t_sim, relogio, os.getpid(), _agora()))

    def ler_relogio(self, execucao: str) -> dict | None:
        r = self.ctl.execute("SELECT t_sim, relogio, processo, atualizado FROM relogio WHERE execucao = ?",
                             (execucao,)).fetchone()
        return dict(zip(["t_sim", "relogio", "processo", "atualizado"], r)) if r else None
