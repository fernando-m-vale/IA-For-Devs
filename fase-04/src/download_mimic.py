"""Baixa o MIMIC-IV Clinical Database Demo v2.2 (PhysioNet, acesso aberto) completo.

Integridade: SHA-256 de cada arquivo conferido contra o SHA256SUMS.txt oficial.
Uso: poetry run python src/download_mimic.py
"""

import sys

import requests

from download_utils import DATA_RAW, baixar, licenca, resumo

BASE = "https://physionet.org/files/mimic-iv-demo/2.2/"
DESTINO = DATA_RAW / "mimic-iv-demo"


def main() -> int:
    s = requests.Session()
    r = baixar(BASE + "SHA256SUMS.txt", DESTINO / "SHA256SUMS.txt", sessao=s)
    if r.status == "erro":
        print(f"Falha ao obter SHA256SUMS.txt: {r.detalhe}")
        return 1

    resultados = [r]
    linhas = (DESTINO / "SHA256SUMS.txt").read_text().split("\n")
    entradas = [l.split(maxsplit=1) for l in linhas if l.strip()]
    for i, (sha, nome) in enumerate(entradas, 1):
        res = baixar(BASE + nome, DESTINO / nome, sha256=sha, sessao=s)
        print(f"[{i:2}/{len(entradas)}] {res.status:9} {nome} ({res.tamanho / 1e6:.1f} MB)")
        resultados.append(res)

    ok = resumo(resultados, DESTINO)
    licenca("""
MIMIC-IV Clinical Database Demo v2.2 (PhysioNet), Open Data Commons Open Database License v1.0.
Citar: Johnson, A., Bulgarelli, L., Pollard, T., Horng, S., Celi, L. A., & Mark, R. (2023).
MIMIC-IV Clinical Database Demo (version 2.2). PhysioNet. https://doi.org/10.13026/dp1f-ex47
e Goldberger, A., et al. (2000). PhysioBank, PhysioToolkit, and PhysioNet. Circulation 101(23).
""")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
