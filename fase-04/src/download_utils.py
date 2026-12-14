"""Funções comuns aos scripts download_<dataset>.py.

- Idempotência: arquivo já existente e íntegro não é baixado de novo.
- Integridade: confere hash (sha256/md5) quando a fonte publica, senão o tamanho
  anunciado pelo servidor (Content-Length).
- Download atômico: grava em <arquivo>.part e só renomeia no fim.
"""

from __future__ import annotations

import hashlib
import sys
import time
from dataclasses import dataclass
from pathlib import Path

import requests

RAIZ = Path(__file__).resolve().parents[1]
DATA_RAW = RAIZ / "data" / "raw"
USER_AGENT = "tc-fase4-academic-downloader/0.1 (python-requests)"
CHUNK = 1 << 20

sys.stdout.reconfigure(encoding="utf-8")  # acentos corretos no console do Windows


@dataclass
class Resultado:
    caminho: Path
    status: str  # "baixado" | "existente" | "erro"
    tamanho: int = 0
    detalhe: str = ""


def hash_arquivo(caminho: Path, algoritmo: str) -> str:
    h = hashlib.new(algoritmo)
    with caminho.open("rb") as f:
        for bloco in iter(lambda: f.read(CHUNK), b""):
            h.update(bloco)
    return h.hexdigest()


def _confere(caminho: Path, tamanho: int | None, hashes: dict[str, str]) -> str | None:
    """Devolve None se o arquivo está íntegro, senão o motivo."""
    if not caminho.exists():
        return "ausente"
    if tamanho is not None and caminho.stat().st_size != tamanho:
        return f"tamanho {caminho.stat().st_size} != {tamanho}"
    for alg, esperado in hashes.items():
        obtido = hash_arquivo(caminho, alg)
        if obtido.lower() != esperado.lower():
            return f"{alg} diferente ({obtido[:12]}... != {esperado[:12]}...)"
    return None


def baixar(
    url: str,
    destino: Path,
    *,
    tamanho: int | None = None,
    sha256: str | None = None,
    md5: str | None = None,
    sessao: requests.Session | None = None,
    tentativas: int = 3,
) -> Resultado:
    hashes = {k: v for k, v in (("sha256", sha256), ("md5", md5)) if v}
    destino.parent.mkdir(parents=True, exist_ok=True)

    # Idempotência. Sem hash nem tamanho conhecido, existir já basta.
    if destino.exists() and _confere(destino, tamanho, hashes) is None:
        return Resultado(destino, "existente", destino.stat().st_size)

    s = sessao or requests.Session()
    s.headers.setdefault("User-Agent", USER_AGENT)
    parcial = destino.with_name(destino.name + ".part")
    ultimo_erro = ""
    for i in range(1, tentativas + 1):
        try:
            with s.get(url, stream=True, timeout=60) as r:
                r.raise_for_status()
                anunciado = r.headers.get("Content-Length")
                esperado = tamanho if tamanho is not None else (int(anunciado) if anunciado else None)
                with parcial.open("wb") as f:
                    for bloco in r.iter_content(CHUNK):
                        f.write(bloco)
            motivo = _confere(parcial, esperado, hashes)
            if motivo:
                raise OSError(f"integridade: {motivo}")
            parcial.replace(destino)
            return Resultado(destino, "baixado", destino.stat().st_size)
        except (requests.RequestException, OSError) as exc:
            ultimo_erro = str(exc)
            parcial.unlink(missing_ok=True)
            if i < tentativas:
                time.sleep(5 * i)
    return Resultado(destino, "erro", 0, ultimo_erro)


def resumo(resultados: list[Resultado], pasta: Path) -> bool:
    n = {k: sum(r.status == k for r in resultados) for k in ("baixado", "existente", "erro")}
    total = sum(p.stat().st_size for p in pasta.rglob("*") if p.is_file() and not p.name.endswith(".part"))
    print(f"\n{len(resultados)} arquivos: {n['baixado']} baixados, {n['existente']} já existiam, {n['erro']} com erro")
    print(f"Tamanho em disco ({pasta.relative_to(RAIZ)}): {total / 1e6:,.1f} MB")
    for r in resultados:
        if r.status == "erro":
            print(f"  [ERRO] {r.caminho.name}: {r.detalhe}")
    return n["erro"] == 0


def licenca(texto: str) -> None:
    print("\n" + "-" * 78)
    print(texto.strip())
    print("-" * 78)
