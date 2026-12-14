"""Teste rápido do ambiente: importa as dependências e roda o YOLOv8-pose na CPU.

Uso: poetry run python src/smoke_test.py
"""

import importlib
import platform
import sys
import time
from pathlib import Path

MODULOS = [
    "ultralytics", "cv2", "pandas", "numpy", "sklearn", "librosa", "parselmouth",
    "matplotlib", "dotenv", "datasets", "azure.cognitiveservices.speech",
    "azure.ai.textanalytics", "torch",
]

RAIZ = Path(__file__).resolve().parents[1]
PESOS = RAIZ / "models" / "yolov8n-pose.pt"


def main() -> None:
    print(f"Python {sys.version.split()[0]} ({platform.system()} {platform.machine()})")

    t0 = time.perf_counter()
    for nome in MODULOS:
        mod = importlib.import_module(nome)
        print(f"  ok  {nome:32s} {getattr(mod, '__version__', '')}")
    print(f"Imports: {time.perf_counter() - t0:.2f} s")

    from ultralytics import YOLO
    from ultralytics.utils import ASSETS

    PESOS.parent.mkdir(exist_ok=True)
    t0 = time.perf_counter()
    modelo = YOLO(str(PESOS))  # baixa os pesos na primeira execução
    print(f"Carga do modelo: {time.perf_counter() - t0:.2f} s")

    imagem = ASSETS / "bus.jpg"
    modelo.predict(imagem, device="cpu", verbose=False)  # aquecimento
    t0 = time.perf_counter()
    resultado = modelo.predict(imagem, device="cpu", verbose=False)[0]
    dt = time.perf_counter() - t0

    kp = resultado.keypoints
    print(f"Inferência CPU ({imagem.name}): {dt * 1000:.0f} ms")
    print(f"Pessoas detectadas: {len(resultado.boxes)} | keypoints por pessoa: {kp.shape[1]}")


if __name__ == "__main__":
    main()
