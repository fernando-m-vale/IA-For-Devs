"""Demonstração do fluxo de alerta com confirmação a partir de OUTRO processo.

Processos (cada um com seu PID, compartilhando só o SQLite do checkpoint):
  1. este orquestrador: só observa o banco e decide quando chamar a CLI;
  2. o simulador (src/simulador.py --paciente A --fluxo), em velocidade de demonstração: 2 h
     simuladas por segundo real; 1 minuto simulado por segundo enquanto houver alerta pendente;
  3. a CLI src/confirmar_alerta.py, um processo NOVO a cada confirmação;
  4. depois que o simulador termina, outro processo da CLI lê as trilhas de auditoria do banco
     (o estado sobrevive ao fim do processo que o criou).

Política da demonstração: confirmar o 1º e o 3º alertas assim que aparecem; deixar o 2º sem
resposta para mostrar o escalonamento (prazo: 10 min simulados para urgente, 30 para alerta).

Uso: poetry run python src/demo_fluxo.py
"""

import os
import subprocess
import sys
import time
from pathlib import Path

from eda_style import RAIZ
from fluxo_alerta import FluxoAlerta

SRC = Path(__file__).resolve().parent
PY = sys.executable
BANCO = RAIZ / "data" / "processed" / "fluxo_alertas.sqlite"
SAIDA = RAIZ / "outputs" / "fusao"
CONFIRMAR = {1: ("Enf. Ana (leito 12)", "avaliou à beira do leito; O2 por cateter 2 L/min; chamou o plantonista"),
             3: ("Dr. Bruno (plantonista)", "gasometria arterial, raio-x de tórax; ajuste de O2; reavaliar em 1 h")}


def rodar(args: list[str]) -> subprocess.CompletedProcess:
    env = {**os.environ, "PYTHONIOENCODING": "utf-8"}
    return subprocess.run([PY, *args], cwd=SRC, capture_output=True, text=True, encoding="utf-8", env=env)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    execucao = f"demo{int(time.time())}"
    env = {**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONUNBUFFERED": "1"}
    log_sim = open(SAIDA / "demo_simulador.log", "w", encoding="utf-8")
    sim = subprocess.Popen([PY, "simulador.py", "--paciente", "A", "--fluxo", "--velocidade", "7200",
                            "--velocidade-pendente", "60", "--execucao", execucao, "--banco", str(BANCO)],
                           cwd=SRC, stdout=log_sim, stderr=subprocess.STDOUT, env=env)
    print(f"orquestrador: processo {os.getpid()}; simulador: processo {sim.pid}; execução {execucao}", flush=True)
    obs = None
    confirmados, chamadas = set(), []
    t0 = time.time()
    while sim.poll() is None:
        time.sleep(0.5)
        if obs is None:
            if not BANCO.exists():
                continue
            obs = FluxoAlerta(str(BANCO), execucao=execucao)
        for p in obs.pendentes():
            n = int(p["alerta"].split("alerta")[-1])
            if n in CONFIRMAR and p["fluxo"] not in confirmados:
                quem, conduta = CONFIRMAR[n]
                time.sleep(2)   # alguém lendo o alerta
                r = rodar(["confirmar_alerta.py", "--banco", str(BANCO), "--fluxo", p["fluxo"], "--quem", quem,
                           "--conduta", conduta])
                confirmados.add(p["fluxo"])
                chamadas.append({"fluxo": p["fluxo"], "segundos_desde_inicio": round(time.time() - t0, 1),
                                 "saida": (r.stdout + r.stderr).strip()})
                print(f"[{time.time() - t0:5.1f} s] CLI confirmou {p['fluxo']}:\n{r.stdout.strip()}\n{r.stderr.strip()}",
                      flush=True)
    log_sim.close()
    print(f"simulador terminou (código {sim.returncode}) em {time.time() - t0:.0f} s", flush=True)

    # novo processo, depois do fim do simulador: lê as trilhas do banco
    obs = obs or FluxoAlerta(str(BANCO), execucao=execucao)
    trilhas = []
    for tid in obs.fluxos():
        r = rodar(["confirmar_alerta.py", "--banco", str(BANCO), "--trilha", tid])
        trilhas.append((tid, r.stdout.strip() + ("\n" + r.stderr.strip() if r.stderr.strip() else "")))
    sim_txt = (SAIDA / "demo_simulador.log").read_text(encoding="utf-8")
    (SAIDA / "demo_simulador.log").unlink()   # o conteúdo vai para o relatório
    import re
    m = re.search(r"processo (\d+)\)", sim_txt)
    pid_sim = m.group(1) if m else "?"   # no Windows o Popen devolve o PID do lançador do venv
    partes = [
        "# Demonstração: confirmação de alerta a partir de outro processo",
        "Gerado por `src/demo_fluxo.py`. Paciente integrado A (composição; ver `avaliacao.md`). O simulador roda "
        "num processo; cada confirmação é um processo NOVO da CLI `src/confirmar_alerta.py`; os dois só "
        "compartilham o banco SQLite do checkpoint do LangGraph (`data/processed/fluxo_alertas.sqlite`, fora do "
        "git). Velocidade: 2 h simuladas por segundo real; 1 min simulado por segundo enquanto há alerta "
        "pendente. Prazos: urgente 10 min simulados, alerta 30 min. Cadeia: enfermagem do leito → médico "
        "plantonista → coordenação médica. Política: confirmar o 1º e o 3º alertas; deixar o 2º sem resposta.",
        f"Execução `{execucao}`; orquestrador: processo {os.getpid()}; simulador: processo {pid_sim} (o campo "
        "`processo` de cada registro da trilha diz quem o gravou).",
        "## Saída do simulador (processo " + pid_sim + ")",
        "```\n" + sim_txt.strip() + "\n```",
        "## Confirmações feitas pela CLI (cada uma em um processo novo)",
        *[f"Aos {c['segundos_desde_inicio']} s de demonstração, fluxo `{c['fluxo']}`:\n\n```\n{c['saida']}\n```"
          for c in chamadas],
        "## Trilhas de auditoria lidas depois do fim do simulador (outro processo da CLI)",
        *[f"### `{tid}`\n\n```\n{txt}\n```" for tid, txt in trilhas],
    ]
    (SAIDA / "demo_confirmacao.md").write_text("\n\n".join(partes) + "\n", encoding="utf-8")
    print("\n".join(t for _, t in trilhas))


if __name__ == "__main__":
    main()
