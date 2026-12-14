"""Teste de conexão com os serviços Azure usados no projeto.

  a) Speech: TTS pt-BR -> WAV temporário -> Speech to Text pt-BR
  b) Language: análise de sentimento (pt)
  c) Language: Text Analytics for Health (pt)

As credenciais vêm do .env (python-dotenv) e nunca são impressas: toda mensagem
de erro passa por `_seguro`, que mascara os valores das chaves.

Uso: poetry run python src/azure_check.py
"""

import os
import sys
import tempfile
import time
from pathlib import Path

from dotenv import load_dotenv

RAIZ = Path(__file__).resolve().parents[1]
load_dotenv(RAIZ / ".env")

VARIAVEIS = ["AZURE_SPEECH_KEY", "AZURE_SPEECH_REGION", "AZURE_LANGUAGE_KEY", "AZURE_LANGUAGE_ENDPOINT"]
SEGREDOS = ["AZURE_SPEECH_KEY", "AZURE_LANGUAGE_KEY"]

FRASE_FALA = "Paciente relata falta de ar e cansaço há três dias"
FRASE_SENTIMENTO = "Estou muito preocupado, a dor piorou e não consigo dormir direito."
FRASE_SAUDE = "Paciente relata falta de ar e cansaço há três dias, em uso de losartana 50 mg"
VOZ = "pt-BR-FranciscaNeural"


def _seguro(texto: object) -> str:
    """Remove das mensagens qualquer valor de chave que porventura apareça."""
    s = str(texto)
    for nome in SEGREDOS:
        valor = os.getenv(nome)
        if valor:
            s = s.replace(valor, "***")
    return s


def ok(msg: str) -> None:
    print(f"  [OK]   {msg}")


def erro(msg: str) -> None:
    print(f"  [ERRO] {_seguro(msg)}")


def erro_http(exc: Exception) -> None:
    """Formata HttpResponseError do azure-core: status, código e mensagem do serviço."""
    status = getattr(exc, "status_code", None)
    detalhe = getattr(exc, "error", None)
    codigo = getattr(detalhe, "code", None) or getattr(exc, "reason", None)
    mensagem = getattr(detalhe, "message", None) or getattr(exc, "message", None) or exc
    erro(f"HTTP {status} | código: {codigo} | {mensagem}")


def checar_variaveis() -> bool:
    print("Variáveis de ambiente (.env)")
    faltando = [v for v in VARIAVEIS if not os.getenv(v)]
    for v in VARIAVEIS:
        if v in faltando:
            erro(f"{v} ausente ou vazia")
        else:
            ok(f"{v} definida")
    return not faltando


# --------------------------------------------------------------------------- a)
def testar_speech() -> bool:
    import azure.cognitiveservices.speech as speechsdk

    print("\na) Azure Speech: TTS pt-BR -> WAV -> Speech to Text pt-BR")
    config = speechsdk.SpeechConfig(
        subscription=os.environ["AZURE_SPEECH_KEY"], region=os.environ["AZURE_SPEECH_REGION"]
    )
    config.speech_synthesis_voice_name = VOZ
    config.speech_recognition_language = "pt-BR"

    fd, caminho = tempfile.mkstemp(suffix=".wav", prefix="azure_check_")
    os.close(fd)
    try:
        t0 = time.perf_counter()
        sintetizador = speechsdk.SpeechSynthesizer(
            speech_config=config, audio_config=speechsdk.audio.AudioOutputConfig(filename=caminho)
        )
        r = sintetizador.speak_text_async(FRASE_FALA).get()
        del sintetizador  # libera o arquivo (Windows)
        if r.reason != speechsdk.ResultReason.SynthesizingAudioCompleted:
            d = r.cancellation_details
            erro(f"TTS cancelado | código: {d.error_code} | {d.error_details}")
            return False
        ok(f"TTS ({VOZ}): {len(r.audio_data) / 1024:.0f} KB de áudio em {time.perf_counter() - t0:.1f} s")

        t0 = time.perf_counter()
        reconhecedor = speechsdk.SpeechRecognizer(
            speech_config=config, audio_config=speechsdk.audio.AudioConfig(filename=caminho)
        )
        r = reconhecedor.recognize_once_async().get()
        del reconhecedor
        if r.reason == speechsdk.ResultReason.RecognizedSpeech:
            ok(f"STT pt-BR em {time.perf_counter() - t0:.1f} s")
            print(f"         original:   {FRASE_FALA}")
            print(f"         reconhecido: {r.text}")
            return True
        if r.reason == speechsdk.ResultReason.Canceled:
            d = r.cancellation_details
            erro(f"STT cancelado | código: {d.error_code} | {d.error_details}")
        else:
            erro(f"STT sem reconhecimento | motivo: {r.reason}")
        return False
    except Exception as exc:  # noqa: BLE001
        erro(f"{type(exc).__name__}: {exc}")
        return False
    finally:
        Path(caminho).unlink(missing_ok=True)


# --------------------------------------------------------------------------- b, c)
def cliente_language():
    from azure.ai.textanalytics import TextAnalyticsClient
    from azure.core.credentials import AzureKeyCredential

    return TextAnalyticsClient(
        endpoint=os.environ["AZURE_LANGUAGE_ENDPOINT"],
        credential=AzureKeyCredential(os.environ["AZURE_LANGUAGE_KEY"]),
    )


def testar_sentimento(cliente) -> bool:
    from azure.core.exceptions import HttpResponseError

    print("\nb) Azure Language: análise de sentimento (pt)")
    try:
        doc = cliente.analyze_sentiment([FRASE_SENTIMENTO], language="pt")[0]
    except HttpResponseError as exc:
        erro_http(exc)
        return False
    except Exception as exc:  # noqa: BLE001
        erro(f"{type(exc).__name__}: {exc}")
        return False
    if doc.is_error:
        erro(f"código: {doc.error.code} | {doc.error.message}")
        return False
    s = doc.confidence_scores
    ok(f'"{FRASE_SENTIMENTO}"')
    print(f"         sentimento: {doc.sentiment} (pos {s.positive:.2f} | neu {s.neutral:.2f} | neg {s.negative:.2f})")
    return True


def testar_saude(cliente) -> bool:
    from azure.core.exceptions import HttpResponseError

    print("\nc) Azure Language: Text Analytics for Health (pt)")
    try:
        t0 = time.perf_counter()
        poller = cliente.begin_analyze_healthcare_entities([FRASE_SAUDE], language="pt")
        doc = next(iter(poller.result()))
    except HttpResponseError as exc:
        erro_http(exc)
        return False
    except Exception as exc:  # noqa: BLE001
        erro(f"{type(exc).__name__}: {exc}")
        return False
    if doc.is_error:
        erro(f"código: {doc.error.code} | {doc.error.message}")
        return False

    ok(f'"{FRASE_SAUDE}" ({time.perf_counter() - t0:.1f} s)')
    print(f"         entidades ({len(doc.entities)}):")
    for e in doc.entities:
        extras = []
        if e.normalized_text:
            extras.append(f"normalizado: {e.normalized_text}")
        if e.assertion:
            a = e.assertion
            extras.extend(f"{k}: {v}" for k, v in
                          (("certeza", a.certainty), ("condicional", a.conditionality), ("associação", a.association))
                          if v)
        if e.data_sources:
            extras.append("fontes: " + ", ".join(f"{d.name}:{d.entity_id}" for d in e.data_sources[:3]))
        sufixo = f"  [{'; '.join(extras)}]" if extras else ""
        print(f"           - {e.text!r:24} {e.category:22} conf {e.confidence_score:.2f}{sufixo}")

    print(f"         relações ({len(doc.entity_relations)}):")
    for rel in doc.entity_relations:
        papeis = ", ".join(f"{p.name}={p.entity.text!r}" for p in rel.roles)
        print(f"           - {rel.relation_type}: {papeis}")
    return True


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")  # acentos corretos no console do Windows
    if not checar_variaveis():
        print("\nPreencha o .env a partir do .env.example.")
        return 1

    resultados = {"Speech (TTS + STT)": testar_speech()}
    cliente = cliente_language()
    resultados["Language: sentimento"] = testar_sentimento(cliente)
    resultados["Language: Text Analytics for Health"] = testar_saude(cliente)

    print("\nResumo")
    for nome, passou in resultados.items():
        (ok if passou else erro)(nome)
    return 0 if all(resultados.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
