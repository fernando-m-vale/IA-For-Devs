"""Prints do painel (Etapa 5b) com o Playwright pilotando o Edge instalado (canal "msedge").
O painel precisa estar no ar (por exemplo: demo_painel.py --parar-em 9.05 ... e streamlit run).
Uso: poetry run python src/prints_painel.py --url http://localhost:8599 [--fluxo ID]
"""

import argparse
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

SAIDA = Path(__file__).resolve().parents[1] / "outputs" / "fusao" / "painel"


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="http://localhost:8501")
    ap.add_argument("--fluxo", default="")
    a = ap.parse_args()
    SAIDA.mkdir(parents=True, exist_ok=True)
    vistas = [("painel_visao_geral.png", "vista=geral", "Nível atual"),
              ("painel_paciente_A_pendente.png", "vista=paciente&p=A", "Alerta pendente"),
              ("painel_pendentes.png", "vista=pendentes", "Prazo"),
              ("painel_auditoria.png", f"vista=auditoria&fluxo={a.fluxo}", "Situação")]
    with sync_playwright() as p:
        nav = p.chromium.launch(channel="msedge", headless=True)
        pg = nav.new_page(viewport={"width": 1600, "height": 1500}, device_scale_factor=1)
        for arq, q, texto in vistas:
            pg.goto(f"{a.url}/?{q}")
            pg.get_by_text(texto).first.wait_for(timeout=60000)
            pg.wait_for_timeout(2500)          # gráficos (Vega) e tabelas terminam de desenhar
            pg.screenshot(path=str(SAIDA / arq), full_page=True)
            print("print:", SAIDA / arq)
        nav.close()


if __name__ == "__main__":
    main()
