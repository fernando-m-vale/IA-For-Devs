"""Chamadas ao Azure para as consultas gravadas (com cache local, fora do git).

- converter():   .m4a -> WAV 16 kHz mono (PyAV, sem ffmpeg instalado no sistema)
- transcrever(): Azure Speech to Text pt-BR, reconhecimento contínuo, saída detalhada com
                 timestamps por palavra; resposta bruta salva em data/processed/consultas/
- saude(), sentimento(): Azure Language (Text Analytics for Health e sentimento), também em cache

As chaves vêm só do .env (python-dotenv) e nunca são impressas. Em erro, mostra o código e a
mensagem do serviço, passando pelo filtro que mascara as chaves.
"""

import hashlib
import json
import os
import threading
from pathlib import Path

import numpy as np
import soundfile as sf
from dotenv import load_dotenv

RAIZ = Path(__file__).resolve().parents[1]
load_dotenv(RAIZ / ".env")
BRUTO = RAIZ / "data" / "raw" / "consultas"
CACHE = RAIZ / "data" / "processed" / "consultas"
SR = 16000
SEGREDOS = ["AZURE_SPEECH_KEY", "AZURE_LANGUAGE_KEY"]
# Modo ao vivo (Etapa 5b, simulador --azure-ao-vivo): a transcrição vai para um cache SEPARADO
# (`<nome>_stt_aovivo.json`, não altera a da Etapa 3) e o Language é chamado sem ler o cache.
AO_VIVO = False


class ErroAzure(RuntimeError):
    pass


def seguro(texto: object) -> str:
    s = str(texto)
    for nome in SEGREDOS:
        v = os.getenv(nome)
        if v:
            s = s.replace(v, "***")
    return s


# ---------------------------------------------------------------- áudio

def converter(nome: str) -> Path:
    """data/raw/consultas/<nome>.m4a -> data/processed/consultas/<nome>.wav (16 kHz mono)."""
    import av
    CACHE.mkdir(parents=True, exist_ok=True)
    destino = CACHE / f"{nome}.wav"
    origem = BRUTO / f"{nome}.m4a"
    if destino.exists() and destino.stat().st_mtime >= origem.stat().st_mtime:
        return destino
    partes = []
    with av.open(str(origem)) as cont:
        res = av.AudioResampler(format="flt", layout="mono", rate=SR)
        for quadro in cont.decode(audio=0):
            for q in res.resample(quadro):
                partes.append(q.to_ndarray().ravel())
        for q in res.resample(None):
            partes.append(q.to_ndarray().ravel())
    y = np.concatenate(partes).astype(np.float32)
    sf.write(destino, y, SR, subtype="PCM_16")
    return destino


# ---------------------------------------------------------------- Speech to Text

def transcrever(nome: str, refazer: bool = False, lista: list[str] | None = None) -> list[dict]:
    """Lista de frases reconhecidas (JSON detalhado do serviço: Display, Lexical, Words...).
    `lista`: lista de frases (phrase list) para favorecer termos do domínio no reconhecimento."""
    import azure.cognitiveservices.speech as speechsdk
    cache = CACHE / f"{nome}_stt{'_lista' if lista else ''}{'_aovivo' if AO_VIVO else ''}.json"
    if cache.exists() and not refazer:
        return json.loads(cache.read_text(encoding="utf-8"))
    wav = converter(nome)
    cfg = speechsdk.SpeechConfig(subscription=os.environ["AZURE_SPEECH_KEY"],
                                 region=os.environ["AZURE_SPEECH_REGION"])
    cfg.speech_recognition_language = "pt-BR"
    cfg.output_format = speechsdk.OutputFormat.Detailed
    cfg.request_word_level_timestamps()
    cfg.set_profanity(speechsdk.ProfanityOption.Raw)
    rec = speechsdk.SpeechRecognizer(speech_config=cfg, audio_config=speechsdk.audio.AudioConfig(filename=str(wav)))
    if lista:
        pl = speechsdk.PhraseListGrammar.from_recognizer(rec)
        for termo in lista:
            pl.addPhrase(termo)
    frases, falha, fim = [], [], threading.Event()

    def reconhecida(ev):
        if ev.result.reason == speechsdk.ResultReason.RecognizedSpeech:
            frases.append(json.loads(ev.result.json))

    def cancelada(ev):
        d = ev.cancellation_details
        if d.reason == speechsdk.CancellationReason.Error:
            falha.append(f"código: {d.error_code} | {d.error_details}")
        fim.set()

    rec.recognized.connect(reconhecida)
    rec.canceled.connect(cancelada)
    rec.session_stopped.connect(lambda ev: fim.set())
    rec.start_continuous_recognition()
    fim.wait(timeout=900)
    rec.stop_continuous_recognition()
    del rec
    if falha:
        raise ErroAzure(seguro(f"Speech to Text ({nome}) | {falha[0]}"))
    cache.write_text(json.dumps(frases, ensure_ascii=False, indent=1), encoding="utf-8")
    return frases


# ---------------------------------------------------------------- Language

def _cliente():
    from azure.ai.textanalytics import TextAnalyticsClient
    from azure.core.credentials import AzureKeyCredential
    return TextAnalyticsClient(endpoint=os.environ["AZURE_LANGUAGE_ENDPOINT"],
                               credential=AzureKeyCredential(os.environ["AZURE_LANGUAGE_KEY"]))


def _chave(tipo: str, textos: list[str], lingua: str) -> Path:
    h = hashlib.sha256(json.dumps([tipo, lingua, textos], ensure_ascii=False).encode()).hexdigest()[:16]
    return CACHE / "language" / f"{tipo}_{h}.json"


def _erro_http(servico: str, exc: Exception) -> ErroAzure:
    detalhe = getattr(exc, "error", None)
    codigo = getattr(detalhe, "code", None) or getattr(exc, "reason", None)
    msg = getattr(detalhe, "message", None) or getattr(exc, "message", None) or exc
    return ErroAzure(seguro(f"{servico} | HTTP {getattr(exc, 'status_code', None)} | código: {codigo} | {msg}"))


def _entidade(e) -> dict:
    return {
        "texto": e.text, "categoria": e.category, "subcategoria": e.subcategory,
        "normalizado": e.normalized_text, "offset": e.offset, "tamanho": e.length,
        "confianca": e.confidence_score,
        "assercao": None if e.assertion is None else {
            "certeza": e.assertion.certainty, "condicionalidade": e.assertion.conditionality,
            "associacao": e.assertion.association},
        "fontes": [{"fonte": d.name, "id": d.entity_id} for d in (e.data_sources or [])],
    }


def saude(textos: list[str], lingua: str = "pt") -> list[dict]:
    """Text Analytics for Health, um documento por texto: entidades e relações."""
    from azure.core.exceptions import HttpResponseError
    cache = _chave("ta4h", textos, lingua)
    if cache.exists() and not AO_VIVO:
        return json.loads(cache.read_text(encoding="utf-8"))
    cli = _cliente()
    try:
        docs = list(cli.begin_analyze_healthcare_entities(textos, language=lingua).result())
    except HttpResponseError as exc:
        raise _erro_http("Text Analytics for Health", exc) from None
    saida = []
    for t, d in zip(textos, docs):
        if d.is_error:
            raise ErroAzure(seguro(f"Text Analytics for Health | código: {d.error.code} | {d.error.message}"))
        ids = {id(e): i for i, e in enumerate(d.entities)}
        rel = [{"tipo": r.relation_type,
                "papeis": [{"nome": p.name, "entidade": ids.get(id(p.entity))} for p in r.roles]}
               for r in d.entity_relations]
        saida.append({"texto": t, "entidades": [_entidade(e) for e in d.entities], "relacoes": rel})
    cache.parent.mkdir(parents=True, exist_ok=True)
    cache.write_text(json.dumps(saida, ensure_ascii=False, indent=1), encoding="utf-8")
    return saida


def sentimento(textos: list[str], lingua: str = "pt-BR") -> list[dict]:
    from azure.core.exceptions import HttpResponseError
    cache = _chave("sent", textos, lingua)
    if cache.exists() and not AO_VIVO:
        return json.loads(cache.read_text(encoding="utf-8"))
    cli = _cliente()
    saida = []
    try:
        for i in range(0, len(textos), 10):
            for t, d in zip(textos[i:i + 10], cli.analyze_sentiment(textos[i:i + 10], language=lingua)):
                if d.is_error:
                    raise ErroAzure(seguro(f"Sentimento | código: {d.error.code} | {d.error.message}"))
                s = d.confidence_scores
                saida.append({"texto": t, "sentimento": d.sentiment,
                              "positivo": s.positive, "neutro": s.neutral, "negativo": s.negative})
    except HttpResponseError as exc:
        raise _erro_http("Sentimento", exc) from None
    cache.parent.mkdir(parents=True, exist_ok=True)
    cache.write_text(json.dumps(saida, ensure_ascii=False, indent=1), encoding="utf-8")
    return saida
