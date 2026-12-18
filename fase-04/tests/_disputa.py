"""Processo auxiliar do teste de concorrência: espera o instante combinado e tenta confirmar ou
escalonar o mesmo alerta que os outros processos. Imprime uma linha JSON com o resultado."""
import json
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from fluxo_alerta import AlertaNaoPendente, FluxoAlerta  # noqa: E402

banco, fluxo, acao, inicio = sys.argv[1], sys.argv[2], sys.argv[3], float(sys.argv[4])
fl = FluxoAlerta(banco)
while time.time() < inicio:
    time.sleep(0.001)
try:
    if acao == "confirmar":
        fl.confirmar(fluxo, f"processo {os.getpid()}", "disputa")
        ok = True
    else:
        ok = fl.escalar(fluxo, 10.2, 0)
except AlertaNaoPendente:
    ok = False
print(json.dumps({"pid": os.getpid(), "acao": acao, "ok": ok}))
