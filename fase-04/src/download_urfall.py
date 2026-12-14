"""Baixa do UR Fall Detection Dataset só o necessário: vídeo RGB da câmera 0
(paralela ao chão), acelerômetro e sincronização. Sem mapas de profundidade.

  fall-01..30 e adl-01..40:  <seq>-cam0.mp4, <seq>-acc.csv, <seq>-data.csv
  urfall-cam0-{falls,adls}.csv: rótulo por quadro da câmera 0 (-1 em pé/não deitado,
  0 caindo, 1 deitado no chão) + características extraídas da profundidade; serve de
  gabarito para avaliar a detecção de queda pelo vídeo.

Integridade: tamanho anunciado pelo servidor (Content-Length) e, para os MP4,
abertura com OpenCV (o site não publica hashes).
Uso: poetry run python src/download_urfall.py
"""

import sys

import cv2
import requests

from download_utils import DATA_RAW, baixar, licenca, resumo

BASE = "https://fenix.ur.edu.pl/~mkepski/ds/data/"
DESTINO = DATA_RAW / "urfall"
SEQUENCIAS = [f"fall-{i:02d}" for i in range(1, 31)] + [f"adl-{i:02d}" for i in range(1, 41)]
SUFIXOS = ["cam0.mp4", "acc.csv", "data.csv"]
ROTULOS = ["urfall-cam0-falls.csv", "urfall-cam0-adls.csv"]


def video_ok(caminho) -> str | None:
    cap = cv2.VideoCapture(str(caminho))
    try:
        if not cap.isOpened():
            return "OpenCV não abriu o vídeo"
        n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        lido, _ = cap.read()
        return None if lido and n > 0 else "vídeo sem quadros legíveis"
    finally:
        cap.release()


def main() -> int:
    s = requests.Session()
    resultados = []
    nomes = [f"{q}-{x}" for q in SEQUENCIAS for x in SUFIXOS] + ROTULOS
    total = len(nomes)
    for i, nome in enumerate(nomes, 1):
        res = baixar(BASE + nome, DESTINO / nome, sessao=s)
        if res.status != "erro" and nome.endswith(".mp4"):
            motivo = video_ok(res.caminho)
            if motivo:
                res.status, res.detalhe = "erro", motivo
        print(f"[{i:3}/{total}] {res.status:9} {nome} ({res.tamanho / 1e6:.2f} MB)")
        resultados.append(res)

    ok = resumo(resultados, DESTINO)
    licenca("""
UR Fall Detection Dataset, CC BY-NC-SA 4.0 (uso acadêmico não comercial).
Citar: Kwolek, B., Kepski, M. (2014). Human fall detection on embedded platform using depth
maps and wireless accelerometer. Computer Methods and Programs in Biomedicine, 117(3), 489-501.
Fonte: https://fenix.ur.edu.pl/~mkepski/ds/uf.html
""")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
