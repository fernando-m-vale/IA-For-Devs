"""Reprodução de ponta a ponta (Etapa 6): regenera todas as saídas a partir de data/raw, em ordem,
e confere os números publicados em reports/avaliacao_final.md (src/avaliacao_final.py).

Pré-requisitos: data/raw/ com os 4 datasets e as gravações das consultas (ver os scripts
download_*.py e o diário, seção 1), .env com as chaves do Azure (as consultas chamam o Speech to
Text e o Language de novo quando o cache não existe) e os pesos do YOLOv8 em models/ (o
ultralytics baixa se faltarem).

--do-zero  move TODO o conteúdo de data/processed/ (partes da pose, medidas, modelos, caches do
           Azure, banco do fluxo) para data/backup/processed_<data>/ antes de começar; nada é
           apagado. Sem a opção, os scripts retomáveis aproveitam o que já existe.
--de N / --ate N   roda só as etapas N..M (retomar depois de uma falha).
--so-conferir      não roda nada; só a conferência.

Fora da reprodução (dependem de interação ou de execução ao vivo; números citados com a origem):
`src/azure_ao_vivo.py` (consulta ao vivo com o Azure), `src/demo_fluxo.py`, `src/demo_painel.py`,
`src/prints_painel.py`.

Saídas: outputs/final/reproducao.md (tempo por etapa e conferência) e outputs/final/conferencia.csv;
logs completos de cada etapa em logs/reproducao/ (fora do git).
Uso: poetry run python src/reproduzir.py --do-zero
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import time
from datetime import datetime

import avaliacao_final as af
from eda_style import RAIZ

SRC = RAIZ / "src"
PROC = RAIZ / "data" / "processed"
LOGS = RAIZ / "logs" / "reproducao"
SAIDA = RAIZ / "outputs" / "final"
REGISTRO = LOGS / "registro.json"   # etapas de todas as execuções (para retomar e somar o tempo)

ETAPAS: list[tuple[str, list[str]]] = [
    ("exploração: MIMIC-IV Demo", ["eda_mimic.py"]),
    ("exploração: UR Fall", ["eda_urfall.py"]),
    ("exploração: TORGO", ["eda_torgo.py"]),
    ("exploração: REHAB24-6 (inclui YOLOv8-pose num vídeo)", ["eda_rehab24.py"]),
    ("pose: REHAB24-6, pessoa escolhida pelo mocap", ["extrair_pose.py", "rehab"]),
    ("pose: REHAB24-6, todas as detecções nos quadros com > 1 pessoa", ["extrair_pose.py", "rehab-multi"]),
    ("pose: UR Fall + objetos (cama, sofá, cadeira)", ["extrair_pose.py", "urfall"]),
    ("pose: UR Fall, todas as detecções nos quadros com > 1 pessoa", ["extrair_pose.py", "urfall-multi"]),
    ("qualidade da pose", ["avaliar_pose.py"]),
    ("repetições: seleção, medidas, classificação", ["classificar_repeticoes.py"]),
    ("repetições: calibração por paciente", ["calibracao.py"]),
    ("quedas: vídeo × acelerômetro", ["quedas.py"]),
    ("relatório de vídeo: PM_006", ["relatorio_video.py", "--video", "PM_006", "--render"]),
    ("relatório de vídeo: PM_101", ["relatorio_video.py", "--video", "PM_101", "--render"]),
    ("relatório de vídeo: PM_119", ["relatorio_video.py", "--video", "PM_119"]),
    ("relatório de vídeo: fall-01", ["relatorio_video.py", "--video", "fall-01", "--render"]),
    ("TORGO: medidas acústicas", ["audio_torgo.py", "extrair"]),
    ("TORGO: classificadores", ["audio_torgo.py", "avaliar"]),
    ("consultas (Azure Speech + Language)", ["consultas.py"]),
    ("consultas, variante com lista de medicamentos", ["consultas.py", "--lista-medicamentos"]),
    ("anomalias: sinais vitais", ["anomalias_vitais.py"]),
    ("anomalias: prescrições", ["anomalias_prescricoes.py"]),
    ("fusão: escolha das estadias e gabarito", ["pacientes_integrados.py"]),
    ("fusão: avaliação, robustez de B, agrupamento", ["fusao_avaliacao.py"]),
    ("latências por modalidade", ["latencias.py"]),
    ("galeria de anomalias", ["galeria.py"]),
]


def mover_processados() -> str:
    destino = RAIZ / "data" / "backup" / f"processed_{datetime.now():%Y%m%d_%H%M%S}"
    destino.mkdir(parents=True)
    for p in PROC.iterdir():
        if p.name != ".gitkeep":
            shutil.move(str(p), str(destino / p.name))
    return str(destino.relative_to(RAIZ))


def fmt(s: float) -> str:
    h, r = divmod(int(round(s)), 3600)
    m, s = divmod(r, 60)
    return f"{h}h{m:02d}min{s:02d}s" if h else f"{m}min{s:02d}s"


def rodar(de: int, ate: int, registro: list[dict]) -> bool:
    LOGS.mkdir(parents=True, exist_ok=True)
    env = {k: v for k, v in os.environ.items() if k != "VIRTUAL_ENV"}
    env["PYTHONIOENCODING"] = "utf-8"
    for i, (nome, cmd) in enumerate(ETAPAS, 1):
        if not de <= i <= ate:
            continue
        log = LOGS / f"{i:02d}_{cmd[0].removesuffix('.py')}{'_' + cmd[1] if len(cmd) > 1 else ''}.log"
        print(f"[{datetime.now():%H:%M:%S}] {i:02d}/{len(ETAPAS)} {nome}: python src/{' '.join(cmd)}", flush=True)
        t0 = time.time()
        with open(log, "w", encoding="utf-8") as f:
            r = subprocess.run([sys.executable, *cmd], cwd=SRC, env=env, stdout=f, stderr=subprocess.STDOUT)
        dt = time.time() - t0
        registro.append({"n": i, "etapa": nome, "comando": "python src/" + " ".join(cmd), "segundos": dt,
                         "status": "ok" if r.returncode == 0 else f"FALHOU (código {r.returncode})",
                         "log": str(log.relative_to(RAIZ))})
        print(f"    {registro[-1]['status']} em {fmt(dt)}", flush=True)
        salvar_registro(registro)
        if r.returncode != 0:
            print(f"    ver {log}", flush=True)
            return False
    return True


def salvar_registro(registro):
    REGISTRO.parent.mkdir(parents=True, exist_ok=True)
    REGISTRO.write_text(json.dumps(registro, ensure_ascii=False, indent=1), encoding="utf-8")


def ler_registro() -> list[dict]:
    return json.loads(REGISTRO.read_text(encoding="utf-8")) if REGISTRO.exists() else []


def relatorio(registro, backup, inicio, fim, conf):
    total = sum(r["segundos"] for r in registro)    # inclui tentativas que falharam (tempo gasto de fato)
    suspenso = sum(r.get("suspenso_s", 0) for r in registro)   # PC suspenso no meio de uma etapa (log do Windows)
    ini = registro[0].get("inicio") if registro else None
    fim_txt = registro[-1].get("fim") if registro else None
    linhas = ["# Reprodução de ponta a ponta", "",
              f"Gerado por `src/reproduzir.py` em {fim:%d/%m/%Y %H:%M}. "
              + (f"Execução do zero iniciada em {ini}" + (f", última etapa concluída em {fim_txt}" if fim_txt else "")
                 + ". " if ini else "")
              + f"Tempo total das etapas, somando tentativas interrompidas: **{fmt(total - suspenso)} de execução**"
              + (f" ({fmt(total)} de relógio, dos quais {fmt(suspenso)} com o computador suspenso)" if suspenso else "")
              + ".", ""]
    falhas = [r for r in registro if r["status"] != "ok"]
    if falhas:
        linhas += ["Tentativas interrompidas e retomadas com `--de N` (os scripts de pose e do TORGO são "
                   "retomáveis: o que já estava pronto foi aproveitado):", ""]
        linhas += [f"- etapa {r['n']} ({r['etapa']}): {r['status']} depois de {fmt(r['segundos'])}"
                   + (f". {r['nota']}" if r.get("nota") else "") for r in falhas]
        linhas.append("")
    notas = [r for r in registro if r["status"] == "ok" and r.get("nota")]
    if notas:
        linhas += ["Observações:", ""]
        linhas += [f"- etapa {r['n']} ({r['etapa']}): {r['nota']}" for r in notas]
        linhas.append("")
    if backup:
        linhas += [f"Do zero: o conteúdo anterior de `data/processed/` foi movido para `{backup}` antes de começar "
                   "(nada foi apagado). Só `data/raw/` e os pesos do YOLOv8 foram reaproveitados.", ""]
    linhas += ["| # | etapa | comando | tempo de execução | status |", "|---|---|---|---|---|"]
    linhas += [f"| {r['n']} | {r['etapa']} | `{r['comando']}` | {fmt(r['segundos'] - r.get('suspenso_s', 0))}"
               + (f" (relógio {fmt(r['segundos'])})" if r.get("suspenso_s") else "")
               + f" | {r['status']} |" for r in registro]
    if conf is not None:
        ok = (conf.confere == "sim").sum()
        linhas += ["", "## Conferência com `reports/avaliacao_final.md`", "",
                   f"**{ok}/{len(conf)}** números publicados conferem com os regenerados, dentro da tolerância "
                   "de cada um (ver `src/avaliacao_final.py`).", "",
                   "Tolerâncias: `exato` = determinístico (sementes fixas); `±x` = diferença absoluta; `×3` = tempos "
                   "de execução, só a ordem de grandeza; `azure` = serviço gerenciado (o modelo pode mudar entre "
                   "execuções).", "",
                   "| tabela | métrica | publicado | regenerado | tolerância | confere |", "|---|---|---|---|---|---|"]
        linhas += [f"| {r.tabela} | {af._esc(r.métrica)} | {af._esc(r.publicado)} | {af._esc(r.regenerado)} | "
                   f"{r.tolerância} | {r.confere} |" for r in conf.itertuples()]
    SAIDA.mkdir(parents=True, exist_ok=True)
    (SAIDA / "reproducao.md").write_text("\n".join(linhas) + "\n", encoding="utf-8")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--do-zero", action="store_true")
    ap.add_argument("--de", type=int, default=1)
    ap.add_argument("--ate", type=int, default=len(ETAPAS))
    ap.add_argument("--so-conferir", action="store_true")
    a = ap.parse_args()
    inicio = datetime.now()
    registro, backup, ok = [], None, True
    if not a.so_conferir:
        if a.do_zero:
            REGISTRO.unlink(missing_ok=True)
            backup = mover_processados()
        else:
            registro = ler_registro()            # retomada: mantém as etapas anteriores (e as falhas)
            backup = next((r.get("backup") for r in registro if r.get("backup")), None)
        if backup and registro == []:
            registro.append({"n": 0, "etapa": "mover data/processed", "comando": "-", "segundos": 0.0,
                             "status": "ok", "log": "", "backup": backup})
            print(f"data/processed movido para {backup}", flush=True)
        ok = rodar(a.de, a.ate, registro)
    else:
        registro = ler_registro()
        backup = next((r.get("backup") for r in registro if r.get("backup")), None)
    conf = af.conferir() if ok else None
    if conf is not None:
        conf.to_csv(SAIDA / "conferencia.csv", index=False)
    relatorio(registro, backup, inicio, datetime.now(), conf)
    if conf is not None:
        print(f"conferência: {(conf.confere == 'sim').sum()}/{len(conf)} números conferem", flush=True)
        print(conf[conf.confere != "sim"].to_string(index=False), flush=True)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
