"""Tempo de processamento por modalidade no simulador (Etapa 6, só medição; não muda resultado).

Roda os 4 pacientes integrados na velocidade máxima e mede, por evento:
- detecção (`Simulador.detectar`): sinais vitais (NEWS2 + z + Isolation Forest) e prescrição
  (faixa, mudança >= 3x, casa decimal). Consulta, vídeo e fisioterapia chegam ao simulador já
  processados (Etapas 2 e 3), então o custo delas é o das próprias etapas (ver avaliacao_final.md);
- fusão (`Fusao.processar`), por modalidade do evento;
- notificação (`FluxoAlerta.abrir`: grafo LangGraph + checkpoint SQLite + tabela de controle), num
  banco temporário.
Saída: outputs/final/latencias.csv. Uso: poetry run python src/latencias.py
"""
from __future__ import annotations

import tempfile
import time
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd

import fusao as fu
import simulador as sm
from eda_style import RAIZ
from fluxo_alerta import FluxoAlerta

SAIDA = RAIZ / "outputs" / "final"


def medir() -> pd.DataFrame:
    tempos = defaultdict(list)
    det_orig, proc_orig = sm.Simulador.detectar, fu.Fusao.processar

    def detectar(self, e):
        t0 = time.perf_counter()
        r = det_orig(self, e)
        tempos[("detecção", e.modalidade)].append(time.perf_counter() - t0)
        return r

    def processar(self, ev):
        t0 = time.perf_counter()
        r = proc_orig(self, ev)
        tempos[("fusão", ev.modalidade)].append(time.perf_counter() - t0)
        return r

    sm.Simulador.detectar, fu.Fusao.processar = detectar, processar
    try:
        cfgs = sm.ler_config()["pacientes"]
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
            fl = FluxoAlerta(str(Path(d) / "lat.sqlite"), execucao="latencia")
            abrir_orig = fl.abrir

            def abrir(alerta):
                t0 = time.perf_counter()
                r = abrir_orig(alerta)
                tempos[("notificação", "alerta")].append(time.perf_counter() - t0)
                return r

            fl.abrir = abrir
            fl.verificar_prazos = lambda t: []          # sem escalonamento: só o custo de abrir
            fl.pendentes = lambda execucao=None: []      # não segura o relógio no fim
            for nome, cfg in cfgs.items():
                sm.executar(nome, cfg, fluxo=fl)
            fl.fechar()
    finally:
        sm.Simulador.detectar, fu.Fusao.processar = det_orig, proc_orig
    linhas = []
    for (etapa, mod), v in sorted(tempos.items()):
        ms = np.array(v) * 1000
        if etapa == "detecção" and mod not in ("sinais vitais", "prescrição"):
            continue                                     # já vem processado das Etapas 2 e 3
        linhas.append({"etapa": etapa, "modalidade": mod, "eventos": len(ms),
                       "mediana_ms": round(float(np.median(ms)), 3), "p95_ms": round(float(np.percentile(ms, 95)), 3),
                       "max_ms": round(float(ms.max()), 3)})
    return pd.DataFrame(linhas)


def main():
    SAIDA.mkdir(parents=True, exist_ok=True)
    df = medir()
    df.to_csv(SAIDA / "latencias.csv", index=False)
    print(df.to_string(index=False))


if __name__ == "__main__":
    main()
