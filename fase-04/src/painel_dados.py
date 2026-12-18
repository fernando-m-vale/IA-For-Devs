"""Dados do painel (Etapa 5b): o simulador GRAVA o estado da fusão no mesmo SQLite do fluxo de
alerta, e o painel (src/painel.py) só LÊ. Separado da interface para poder ser testado.

Tabelas (além das do LangGraph e de `controle`/`relogio` do fluxo):
  painel_execucoes  execução, início, descrição, velocidade, pacientes (JSON)
  painel_pacientes  estado atual de cada paciente (nível, evidências, medicamentos), por execução
  painel_eventos    todos os eventos simulados, com o nível do paciente depois de cada um
  painel_alertas    alertas da fusão com a decisão do agrupamento (novo / anexado / registrado)
"""

import json
import sqlite3
from datetime import datetime

from fusao import classe_medicamento

TABELAS = [
    "CREATE TABLE IF NOT EXISTS painel_execucoes (execucao TEXT PRIMARY KEY, inicio TEXT, descricao TEXT, "
    "velocidade TEXT, pacientes TEXT)",
    "CREATE TABLE IF NOT EXISTS painel_pacientes (execucao TEXT, paciente TEXT, nome TEXT, aviso TEXT, estadia TEXT, "
    "nivel TEXT, t REAL, t_demo REAL, relogio TEXT, estado TEXT, atualizado TEXT, PRIMARY KEY (execucao, paciente))",
    "CREATE TABLE IF NOT EXISTS painel_eventos (execucao TEXT, paciente TEXT, seq INTEGER, t REAL, t_demo REAL, "
    "relogio TEXT, modalidade TEXT, tipo TEXT, resumo TEXT, nivel_evento TEXT, nivel_paciente TEXT, marca TEXT, "
    "origem TEXT)",
    "CREATE TABLE IF NOT EXISTS painel_alertas (execucao TEXT, paciente TEXT, alerta TEXT, t REAL, t_demo REAL, "
    "relogio TEXT, nivel TEXT, nivel_anterior TEXT, decisao TEXT, motivo_decisao TEXT, fluxo TEXT, chave TEXT, "
    "motivos TEXT)",
]


def _js(x):
    from simulador import _js as j
    return j(x)


def resumo_evento(e) -> tuple[str, str | None, str | None]:
    """(texto, nível do evento, marca para a linha do tempo)."""
    d = e.dados
    if e.modalidade == "sinais vitais":
        det = d["deteccao"]
        est = det["estado"]
        cam = [c for c, on in [("NEWS2", est["NEWS2"] > 0), ("z", est["z"]), ("IF", est["IF"])] if on]
        txt = f"{det['nivel_vitais']} ({', '.join(cam) or 'nenhuma camada'}); NEWS2 {det['news2']}"
        if det.get("spo2") is not None:
            txt += f"; SpO2 {det['spo2']:.0f}%" + (" ALTERADA" if det["spo2_alterada"] else "")
        return txt, det["nivel_vitais"], "SpO2 alterada" if det["spo2_alterada"] else None
    if e.modalidade == "prescrição":
        cl = classe_medicamento(d["drug"])
        det = d["deteccao"]
        txt = (f"{e.tipo}: {d['drug']} {d['dose']:g} {d['unidade']} {d['via']}" + (" [INSERIDA]" if d["inserida"] else "")
               + (f" — {cl}" if cl else "") + (" — " + "; ".join(a["regra"] for a in det["alertas"])
                                               if det["sinalizada"] else ""))
        marca = "inserida" if d["inserida"] else (cl or ("sinalizada" if det["sinalizada"] else None))
        return txt, None, marca
    if e.modalidade == "consulta":
        al = d["alertas"]
        return (f"{d['gravacao']}: nível {al['nível']}; regras: "
                + (", ".join(x["regra"] for x in al["disparos"]) or "nenhuma")
                + ("; voz alterada" if al.get("reforço vocal") else "")), al["nível"], d["gravacao"]
    if e.tipo == "queda":
        return f"{d['video']}: queda ({' + '.join(d['sensores'])})", None, d["video"]
    return (f"{d['video']}: fisioterapia, {d['previstas_incorretas']} de {d['avaliadas']} repetições incorretas",
            None, d["video"])


class LojaPainel:
    def __init__(self, banco: str, execucao: str):
        self.execucao = execucao
        self.conn = sqlite3.connect(str(banco), check_same_thread=False, timeout=30, isolation_level=None)
        self.conn.execute("PRAGMA journal_mode=WAL")
        for t in TABELAS:
            self.conn.execute(t)
        self.seq = 0

    def iniciar(self, planos, descricao: str, velocidade: str, aviso: str):
        pac = [{"paciente": p.nome, "nome": p.cfg.get("nome", p.nome), "offset_h": p.offset_h, "de_h": p.de_h}
               for p in planos]
        self.conn.execute("INSERT OR REPLACE INTO painel_execucoes VALUES (?, ?, ?, ?, ?)",
                          (self.execucao, datetime.now().isoformat(timespec="seconds"), descricao, velocidade,
                           json.dumps(pac, ensure_ascii=False)))
        for p in planos:
            self.conn.execute("INSERT OR REPLACE INTO painel_pacientes VALUES (?, ?, ?, ?, ?, 'nenhum', 0, 0, '', '{}', ?)",
                              (self.execucao, p.nome, p.cfg.get("nome", p.nome), aviso,
                               json.dumps(p.cfg["estadia"], ensure_ascii=False), datetime.now().isoformat()))

    def evento(self, e, T: float, estado: dict):
        txt, nv, marca = resumo_evento(e)
        self.seq += 1
        self.conn.execute("BEGIN")
        self.conn.execute("INSERT INTO painel_eventos VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                          (self.execucao, e.paciente, self.seq, e.t, T, e.relogio, e.modalidade, e.tipo, txt, nv,
                           estado["nivel"], marca, e.origem))
        self.conn.execute("UPDATE painel_pacientes SET nivel = ?, t = ?, t_demo = ?, relogio = ?, estado = ?, atualizado = ? "
                          "WHERE execucao = ? AND paciente = ?",
                          (estado["nivel"], e.t, T, e.relogio, json.dumps(estado, ensure_ascii=False, default=_js),
                           datetime.now().isoformat(timespec="seconds"), self.execucao, e.paciente))
        self.conn.execute("COMMIT")

    def alerta(self, a: dict):
        self.conn.execute("INSERT INTO painel_alertas VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                          (self.execucao, a["paciente"], a["id"], a["t"], a.get("T", a["t"]), a["relogio"], a["nivel"],
                           a["nivel_anterior"], a.get("decisao", "novo"), a.get("motivo_decisao", ""), a.get("fluxo"),
                           a.get("chave"), json.dumps(a["motivos"], ensure_ascii=False)))


# ================================================================ leitura (painel)

def conectar(banco: str) -> sqlite3.Connection:
    from pathlib import Path
    c = sqlite3.connect(f"file:{Path(banco).resolve().as_posix()}?mode=ro", uri=True, check_same_thread=False,
                        timeout=10)
    c.row_factory = sqlite3.Row
    return c


def _q(c, sql, args=()) -> list[dict]:
    try:
        return [dict(r) for r in c.execute(sql, args)]
    except sqlite3.OperationalError:       # tabela ainda não criada
        return []


def execucoes(c) -> list[dict]:
    return _q(c, "SELECT * FROM painel_execucoes ORDER BY inicio DESC")


def pacientes(c, ex: str) -> list[dict]:
    out = _q(c, "SELECT * FROM painel_pacientes WHERE execucao = ? ORDER BY paciente", (ex,))
    for p in out:
        p["estado"] = json.loads(p["estado"] or "{}")
        p["estadia"] = json.loads(p["estadia"] or "{}")
    return out


def eventos(c, ex: str, paciente: str) -> list[dict]:
    return _q(c, "SELECT * FROM painel_eventos WHERE execucao = ? AND paciente = ? ORDER BY seq", (ex, paciente))


def alertas(c, ex: str) -> list[dict]:
    out = _q(c, "SELECT * FROM painel_alertas WHERE execucao = ? ORDER BY t_demo, alerta", (ex,))
    for a in out:
        a["motivos"] = json.loads(a["motivos"])
    return out


def controle(c, ex: str) -> list[dict]:
    return _q(c, "SELECT * FROM controle WHERE execucao = ? ORDER BY t_alerta", (ex,))


def relogio(c, ex: str) -> dict | None:
    r = _q(c, "SELECT * FROM relogio WHERE execucao = ?", (ex,))
    return r[0] if r else None
