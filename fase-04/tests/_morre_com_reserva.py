"""Processo auxiliar: reserva o alerta e morre sem liberar (os._exit), simulando uma queda do processo.
modo "antes": morre logo depois de reservar; modo "depois": confirma no grafo e morre antes de
atualizar o controle."""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from langgraph.types import Command  # noqa: E402

from fluxo_alerta import FluxoAlerta  # noqa: E402

banco, fluxo, modo, validade = sys.argv[1], sys.argv[2], sys.argv[3], float(sys.argv[4])
fl = FluxoAlerta(banco, validade_reserva_s=validade)
assert fl._reservar(fluxo)
if modo == "depois":
    fl.grafo.invoke(Command(resume={"tipo": "confirmacao", "quem": "processo morto", "conduta": "x",
                                    "quando_real": "", "quando_sim_h": None, "quando_relogio": None,
                                    "processo": os.getpid()}), fl._cfg(fluxo))
print(os.getpid(), flush=True)
os._exit(0)
