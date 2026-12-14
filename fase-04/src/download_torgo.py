"""Baixa o TORGO (espelho Hugging Face abnerh/TORGO-database): 4 arquivos parquet
com áudio embutido (palavras curtas e frases restritas; ~16,5 mil áudios).

Integridade: o OID LFS que a API do Hugging Face informa para cada arquivo é o
SHA-256 do conteúdo, conferido após o download.
Uso: poetry run python src/download_torgo.py
"""

import sys

import requests

from download_utils import DATA_RAW, baixar, licenca, resumo

REPO = "abnerh/TORGO-database"
API = f"https://huggingface.co/api/datasets/{REPO}/tree/main?recursive=true"
RESOLVE = f"https://huggingface.co/datasets/{REPO}/resolve/main/"
DESTINO = DATA_RAW / "torgo"


def main() -> int:
    s = requests.Session()
    arvore = s.get(API, timeout=60)
    arvore.raise_for_status()
    arquivos = [f for f in arvore.json() if f["type"] == "file"]

    resultados = []
    for i, f in enumerate(arquivos, 1):
        lfs = f.get("lfs") or {}
        res = baixar(RESOLVE + f["path"], DESTINO / f["path"], tamanho=f["size"],
                     sha256=lfs.get("oid"), sessao=s)
        print(f"[{i}/{len(arquivos)}] {res.status:9} {f['path']} ({res.tamanho / 1e6:.1f} MB)")
        resultados.append(res)

    ok = resumo(resultados, DESTINO)
    licenca("""
TORGO Database: uso gratuito apenas para fins acadêmicos sem fins lucrativos; outros usos via
LDC (LDC2012S02). Citar: Rudzicz, F., Namasivayam, A. K., Wolff, T. (2012). The TORGO database
of acoustic and articulatory speech from speakers with dysarthria. Language Resources and
Evaluation, 46(4), 523-541. Fonte: https://www.cs.toronto.edu/~complingweb/data/TORGO/torgo.html
Espelho usado: https://huggingface.co/datasets/abnerh/TORGO-database
""")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
