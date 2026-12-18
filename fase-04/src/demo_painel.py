"""Demonstração para o vídeo (Etapa 5b): sobe o painel (Streamlit) e roda os 4 pacientes integrados
num relógio comum, em cerca de 5 minutos de tempo real, com A e B intercalados para haver vários
alertas pendentes ao mesmo tempo.

Roteiro no relógio da demonstração (T, horas simuladas):
  T 0     aquecimento: as horas anteriores de cada estadia rodam de uma vez (detectores com histórico)
  T 2     D: consulta 01 (controle)                 T 4    C: queda com heparina -> URGENTE
  T 5     A: consulta 02 (dispneia + febre) -> ALERTA
  T 5,25  B: consulta 03 com trastuzumabe -> ALERTA (três alertas pendentes juntos)
  T 9     A: SpO2 90% -> URGENTE (fica sem resposta de propósito: escalona até a coordenação)
  T 10    D: fisioterapia correta                   T 13   A: SpO2 89% -> URGENTE (piora: novo alerta)

Velocidade: 450 s simulados por segundo real; 60 (1 min simulado por segundo) enquanto houver
alerta pendente. Quem não for confirmado no painel em `--auto-confirmar` segundos reais é confirmado
por um processo separado da CLI (exceto A-alerta2). Uso:

  poetry run python src/demo_painel.py                  # painel em http://localhost:8501
  poetry run python src/demo_painel.py --auto-confirmar 0          # só confirmações pelo painel
  poetry run python src/demo_painel.py --parar-em 9.05 --velocidade 0 --confirmar-ids C-alerta1,B-alerta1
                                                        # congela um estado (prints do painel)
"""

import argparse
import os
import subprocess
import sys
import time
from pathlib import Path

import simulador as sm
from fluxo_alerta import FluxoAlerta
from painel_dados import LojaPainel

SRC = Path(__file__).resolve().parent
PLANOS = [  # (paciente, offset_h no relógio da demonstração, de_h, ate_h)
    ("C", 0.0, 2.0, None),
    ("D", 0.0, 10.0, 24.0),
    ("A", 2.0, 36.0, 50.0),
    ("B", 1.25, 26.0, 41.0),
]
NAO_CONFIRMAR = {"A-alerta2"}
QUEM = {"A": "Enf. Ana (leito 12)", "B": "Dra. Carla (oncologia)", "C": "Enf. Davi (leito 3)", "D": "Enf. Eva"}
CONDUTA = {"A": "avaliou à beira do leito; O2 por cateter; chamou o plantonista",
           "B": "ECG e troponina; ecocardiograma; suspender a próxima dose até avaliação",
           "C": "avaliação neurológica; TC de crânio pelo anticoagulante; revisar heparina",
           "D": "avaliou"}


def cli_confirmar(banco: str, fluxo: str, paciente: str, esperar: bool):
    cmd = [sys.executable, str(SRC / "confirmar_alerta.py"), "--banco", banco, "--fluxo", fluxo,
           "--quem", QUEM[paciente] + " [confirmação automática da demonstração]", "--conduta", CONDUTA[paciente]]
    env = {**os.environ, "PYTHONIOENCODING": "utf-8"}
    if esperar:
        return subprocess.run(cmd, cwd=SRC, env=env, capture_output=True, text=True, encoding="utf-8")
    return subprocess.Popen(cmd, cwd=SRC, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--banco", default=str(sm.PROC / "fluxo_alertas.sqlite"))
    ap.add_argument("--velocidade", type=float, default=450.0)
    ap.add_argument("--velocidade-pendente", type=float, default=60.0)
    ap.add_argument("--auto-confirmar", type=float, default=25.0,
                    help="segundos reais até a CLI confirmar um alerta não confirmado no painel (0 = nunca)")
    ap.add_argument("--confirmar-ids", default="", help="confirma estes alertas pela CLI assim que notificados")
    ap.add_argument("--parar-em", type=float, default=None, help="para o relógio da demonstração nesta hora")
    ap.add_argument("--sem-painel", action="store_true")
    ap.add_argument("--porta", type=int, default=8501)
    a = ap.parse_args()

    execucao = f"video{int(time.time())}"
    cfgs = sm.ler_config()["pacientes"]
    planos = [sm.Plano(n, cfgs[n], off, de, ate) for n, off, de, ate in PLANOS]
    fluxo = FluxoAlerta(a.banco, execucao=execucao)
    loja = LojaPainel(a.banco, execucao)
    loja.iniciar(planos, "demonstração: 4 pacientes, A e B intercalados",
                 f"{a.velocidade:g} (pendente: {a.velocidade_pendente:g})", sm.ler_config()["aviso"])
    painel = None
    if not a.sem_painel:
        painel = subprocess.Popen([sys.executable, "-m", "streamlit", "run", str(SRC / "painel.py"),
                                   "--server.headless", "true", "--server.port", str(a.porta),
                                   "--browser.gatherUsageStats", "false", "--", "--banco", a.banco],
                                  cwd=SRC.parent, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        print(f"painel: http://localhost:{a.porta}  (execução {execucao})", flush=True)
        time.sleep(4)

    abertos, chamados = {}, set()
    ids = set(filter(None, a.confirmar_ids.split(",")))

    def ao_notificar(al, T):
        abertos[al["fluxo"]] = (time.time(), al)
        if al["id"] in ids:
            r = cli_confirmar(a.banco, al["fluxo"], al["paciente"], esperar=True)
            print(f"   CLI (outro processo) confirmou {al['id']}: {r.stdout.strip().splitlines()[-2:]}", flush=True)
            chamados.add(al["fluxo"])

    def ao_passo(T):
        if not a.auto_confirmar:
            return
        for s in fluxo.pendentes():
            t0, al = abertos.get(s["fluxo"], (None, None))
            if al and al["id"] not in NAO_CONFIRMAR and s["fluxo"] not in chamados \
                    and time.time() - t0 >= a.auto_confirmar:
                chamados.add(s["fluxo"])
                cli_confirmar(a.banco, s["fluxo"], al["paciente"], esperar=False)
                print(f"   [{time.strftime('%H:%M:%S')}] {al['id']} sem confirmação no painel há "
                      f"{a.auto_confirmar:g} s: CLI confirmando em outro processo", flush=True)

    t0 = time.time()
    print(f"simulador + fusão + fluxo: processo {os.getpid()}", flush=True)
    try:
        sm.executar_varios(planos, a.velocidade, a.velocidade_pendente, fluxo, loja, verbose=True,
                           parar_em=a.parar_em, ao_passo_extra=ao_passo, ao_notificar=ao_notificar)
    except KeyboardInterrupt:
        print("interrompido")
    print(f"demonstração terminou em {time.time() - t0:.0f} s reais (execução {execucao})", flush=True)
    for s in fluxo.todos():
        print(f"   {s['alerta']}: {s['status']} (último na cadeia: {s['destinatario']})")
    if painel is not None:
        print("painel continua aberto; Ctrl+C para encerrar", flush=True)
        try:
            painel.wait()
        except KeyboardInterrupt:
            painel.terminate()


if __name__ == "__main__":
    main()
