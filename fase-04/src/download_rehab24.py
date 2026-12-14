"""Baixa do REHAB24-6 (Zenodo 13305826) os vídeos RGB e as anotações.

Ficam de fora os esqueletos/marcadores de captura de movimento (2d/3d_*.zip, ~3 GB),
que só seriam necessários para comparar o YOLOv8-pose com o ground truth.
Para incluí-los: --com-esqueletos-2d (2d_joints.zip, 693 MB).

Integridade: MD5 publicado pelo Zenodo (fixado abaixo para não depender da API,
que passou por instabilidade e limite de requisições).
O videos.zip (2,65 GB) é extraído em videos/ e apagado em seguida; um arquivo
marcador registra o MD5 extraído, para que nova execução não baixe de novo.

Uso: poetry run python src/download_rehab24.py [--com-esqueletos-2d] [--manter-zip]
"""

import argparse
import sys
import zipfile

import requests

from download_utils import DATA_RAW, Resultado, baixar, licenca, resumo

URL = "https://zenodo.org/records/13305826/files/{}?download=1"
DESTINO = DATA_RAW / "rehab24-6"

# nome: (tamanho em bytes ou None, md5)
ANOTACOES = {
    "Segmentation.csv": "90b8fbd7445dd050bf27b17126c78fbe",
    "Segmentation.txt": "5f2a5b886c6f794f03e1a8f642738c86",
    "joints_names.txt": "3f04a37cce43086b1ea1fa49f1e4514f",
    "marker_names.txt": "40d7171ee72d44f40dfe54f941f0e083",
}
ZIPS = {
    "videos.zip": "ed183a245a1b171638e422f7a288e5a8",
    "2d_joints.zip": "dbfbc09d3f087482abc3f6c23bcf48bd",
}


def baixar_e_extrair(nome: str, md5: str, s: requests.Session, manter: bool) -> Resultado:
    pasta = DESTINO / nome.removesuffix(".zip")
    marcador = pasta / ".extraido_md5"
    if marcador.exists() and marcador.read_text().strip() == md5:
        return Resultado(pasta, "existente", 0)

    zip_path = DESTINO / nome
    print(f"  baixando {nome} (pode levar vários minutos)...", flush=True)
    res = baixar(URL.format(nome), zip_path, md5=md5, sessao=s)
    if res.status == "erro":
        return res

    print(f"  extraindo {nome} em {pasta.relative_to(DESTINO.parent.parent.parent)}...", flush=True)
    with zipfile.ZipFile(zip_path) as z:
        ruim = z.testzip()
        if ruim:
            return Resultado(zip_path, "erro", 0, f"CRC inválido em {ruim}")
        z.extractall(pasta)  # ZipFile.extractall descarta caminhos absolutos e '..'
    marcador.write_text(md5)
    if not manter:
        zip_path.unlink()
    return Resultado(pasta, res.status, res.tamanho)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--com-esqueletos-2d", action="store_true")
    ap.add_argument("--manter-zip", action="store_true")
    args = ap.parse_args()

    s = requests.Session()
    resultados = []
    for nome, md5 in ANOTACOES.items():
        res = baixar(URL.format(nome), DESTINO / nome, md5=md5, sessao=s)
        print(f"{res.status:9} {nome}")
        resultados.append(res)

    zips = ["videos.zip"] + (["2d_joints.zip"] if args.com_esqueletos_2d else [])
    for nome in zips:
        res = baixar_e_extrair(nome, ZIPS[nome], s, args.manter_zip)
        print(f"{res.status:9} {nome}")
        resultados.append(res)

    ok = resumo(resultados, DESTINO)
    licenca("""
REHAB24-6, CC BY-NC 4.0 (uso acadêmico/sem fins lucrativos; uso comercial: info@visioncraft.ai).
Citar: Černek, A., Sedmidubsky, J., Budikova, P. (2024). REHAB24-6: Physical Therapy Dataset
for Analyzing Pose Estimation Methods. SISAP 2024. Dados: https://doi.org/10.5281/zenodo.13305826
""")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
