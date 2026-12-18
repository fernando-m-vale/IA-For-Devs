"""CLI separada para o fluxo de alerta: lista alertas pendentes, confirma um alerta e mostra a
trilha de auditoria. Roda em OUTRO processo que o simulador; os dois compartilham só o banco SQLite
do checkpoint do LangGraph.

Uso:
  poetry run python src/confirmar_alerta.py --listar [--execucao ID]
  poetry run python src/confirmar_alerta.py --fluxo ID:A-alerta1 --quem "Enf. Ana (leito 4)" --conduta "..."
  poetry run python src/confirmar_alerta.py --trilha ID:A-alerta1
"""

import argparse
import json
import os
import sys

from fluxo_alerta import AlertaNaoPendente, FluxoAlerta
from eda_style import RAIZ

PROC = RAIZ / "data" / "processed"


def confirmar(banco: str, fluxo: str, quem: str, conduta: str) -> dict:
    """Confirma um alerta pendente, com o relógio simulado da execução. Usada pela CLI e pelo
    painel (src/painel.py): a mesma função nos dois. Levanta AlertaNaoPendente se outro processo
    já confirmou ou escalonou."""
    fl = FluxoAlerta(banco)
    rel = fl.ler_relogio(fluxo.split(":")[0]) or {}
    tr = fl.confirmar(fluxo, quem or "", conduta or "", rel.get("t_sim"), rel.get("relogio"))
    tr["relogio"] = rel
    return tr


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--banco", default=str(PROC / "fluxo_alertas.sqlite"))
    ap.add_argument("--listar", action="store_true")
    ap.add_argument("--execucao", default="", help="filtra por execução (vazio = todas)")
    ap.add_argument("--fluxo", help="fluxo a confirmar (execução:alerta)")
    ap.add_argument("--quem")
    ap.add_argument("--conduta")
    ap.add_argument("--trilha", help="mostra a trilha de auditoria de um fluxo")
    a = ap.parse_args()
    fl = FluxoAlerta(a.banco)
    print(f"[confirmar_alerta] processo {os.getpid()}, banco {a.banco}")
    if a.listar:
        pend = fl.pendentes(a.execucao)
        print(f"{len(pend)} alerta(s) aguardando confirmação")
        for p in pend:
            print(json.dumps(p, ensure_ascii=False))
    if a.fluxo:
        try:
            tr = confirmar(a.banco, a.fluxo, a.quem, a.conduta)
        except AlertaNaoPendente as e:
            print(f"NÃO CONFIRMADO: {e}")
            raise SystemExit(2)
        rel = tr["relogio"]
        print(f"fluxo {a.fluxo}: {tr['status']} (relógio simulado {rel.get('relogio')}, t = {rel.get('t_sim')})")
        print(json.dumps(tr["confirmacao"], ensure_ascii=False))
    if a.trilha:
        tr = fl.trilha(a.trilha)
        print(f"fluxo {a.trilha}: {tr['status']}")
        for x in tr["auditoria"]:
            print(json.dumps(x, ensure_ascii=False))


if __name__ == "__main__":
    main()
