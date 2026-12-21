"""Números finais da avaliação consolidada (Etapa 6), com origem, conjunto, marca e tolerância.

O registro NUMEROS é a fonte das tabelas de `reports/avaliacao_final.md` (trechos entre
`<!-- tabela:<modalidade> -->` e `<!-- /tabela -->`) e da conferência do `src/reproduzir.py`:
cada número guarda o valor PUBLICADO (literal) e um extrator que relê o valor nos arquivos
regenerados.

Marcas:
  OTIMISTA  validação que vaza informação (KFold com a mesma pessoa no treino e no teste) ou
            escolha feita na mesma validação em que é medida;
  PÓS-HOC   regra ou ajuste decidido depois de olhar o resultado nos mesmos dados;
  ENCENADO  dados encenados pelo autor ou composições (demonstração, sem valor clínico);
  SINTÉTICO anomalias injetadas;
  LIMITE    limite superior (falsos alarmes contados contra eventos reais não rotulados).

Tolerâncias (conferência depois de regenerar):
  exato   determinístico (sementes fixas, mesmos dados): igual na precisão publicada;
  ±x      diferença absoluta permitida;
  ×3      tempos de execução: só a ordem de grandeza (máquina, carga da CPU);
  azure   serviço gerenciado (o modelo do Azure pode mudar): níveis de alerta iguais, números ±tol.

Uso: poetry run python src/avaliacao_final.py [--escrever] [--conferir]
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from functools import lru_cache

import pandas as pd

from eda_style import RAIZ

OUT = RAIZ / "outputs"
MD_FINAL = RAIZ / "reports" / "avaliacao_final.md"
SAIDA = OUT / "final"


# ---------------------------------------------------------------- leitura das tabelas markdown

@lru_cache(maxsize=None)
def _tabelas(arq: str) -> list[tuple[str, pd.DataFrame]]:
    """Todas as tabelas markdown do arquivo, com o último título (#) antes de cada uma."""
    linhas = (RAIZ / arq).read_text(encoding="utf-8").splitlines()
    out, titulo, i = [], "", 0
    while i < len(linhas):
        ln = linhas[i]
        if ln.startswith("#"):
            titulo = ln.lstrip("#").strip()
        if ln.startswith("|") and i + 1 < len(linhas) and re.match(r"^\|[\s:|-]+\|$", linhas[i + 1].strip()):
            cab = [c.strip() for c in ln.strip().strip("|").split("|")]
            corpo, j = [], i + 2
            while j < len(linhas) and linhas[j].startswith("|"):
                cel = [c.strip() for c in linhas[j].strip().strip("|").split("|")]
                corpo.append((cel + [""] * len(cab))[:len(cab)] if len(cel) <= len(cab) else
                             cel[:len(cab) - 1] + [" | ".join(cel[len(cab) - 1:])])
                j += 1
            out.append((titulo, pd.DataFrame(corpo, columns=cab)))
            i = j
            continue
        i += 1
    return out


def tab(arq: str, *colunas: str, titulo: str | None = None) -> pd.DataFrame:
    cands = [(t, df) for t, df in _tabelas(arq) if all(c in df.columns for c in colunas)]
    for t, df in cands:                    # título exato primeiro, depois contido
        if titulo is None or t == titulo:
            return df
    for t, df in cands:
        if titulo in t:
            return df
    raise KeyError(f"tabela com {colunas} (título {titulo!r}) não encontrada em {arq}")


def cel(arq: str, filtro: dict, coluna: str, titulo: str | None = None) -> str:
    df = tab(arq, coluna, *filtro, titulo=titulo)
    for k, v in filtro.items():
        df = df[df[k].str.replace("*", "", regex=False) == v]
    if len(df) != 1:
        raise KeyError(f"{arq}: {filtro} -> {len(df)} linhas")
    return df.iloc[0][coluna]


def ler_json(arq: str) -> dict:
    return json.loads((RAIZ / arq).read_text(encoding="utf-8"))


def ler_csv(arq: str) -> pd.DataFrame:
    return pd.read_csv(RAIZ / arq)


# ---------------------------------------------------------------- registro

POSE = "outputs/pose/qualidade_pose.md"
CLS = "outputs/video/classificacao_repeticoes.md"
CAL = "outputs/video/calibracao.md"
QDS = "outputs/video/quedas.md"
TORGO = "outputs/audio/deteccao_disartria.md"
CONS = "outputs/consultas/resumo.md"
CONSV = "outputs/consultas/variante_lista_medicamentos/resumo.md"
VIT = "outputs/anomalias/sinais_vitais.md"
RX = "outputs/anomalias/prescricoes.md"
FUS = "outputs/fusao/avaliacao.md"
LAT = "outputs/final/latencias.csv"
AZ = "outputs/fusao/azure_ao_vivo.json"

NUMEROS: list[dict] = []


def n(tabela, metrica, valor, origem, conjunto, extrator, tol="exato", marca="", nota=""):
    NUMEROS.append(dict(tabela=tabela, metrica=metrica, valor=valor, origem=origem, conjunto=conjunto,
                        extrator=extrator, tol=tol, marca=marca, nota=nota))


def qd_res(detector, coluna):
    return cel(QDS, {"detector": detector}, coluna, titulo="Resultado (v2)")


def faixa(valores, fmt="{:.2f}"):
    v = [float(x) for x in valores]
    return f"{fmt.format(min(v))}–{fmt.format(max(v))}"


def lat(etapa, modalidade, col="mediana_ms"):
    d = ler_csv(LAT)
    return str(d[(d.etapa == etapa) & (d.modalidade == modalidade)].iloc[0][col])


# ---- vídeo: pose
REHAB_POSE = "REHAB24-6, 65 vídeos (sem treino: modelo pré-treinado)"
n("video", "PCK@0.2 da pose (YOLOv8n-pose vs mocap), luz apagada / acesa (%)", "89.7 / 86.5", POSE, REHAB_POSE,
  lambda: cel(POSE, {"luz": "apagada"}, "PCK@0.2 (%)", "Por luz") + " / " + cel(POSE, {"luz": "acesa"}, "PCK@0.2 (%)", "Por luz"),
  tol="±0.5")
n("video", "PCK@0.2 no exercício de perfil (Ex3), o pior caso (%)", "67.4", POSE, REHAB_POSE,
  lambda: cel(POSE, {"exercicio": "3"}, "PCK@0.2 (%)", "Por exercício"), tol="±0.5")
n("video", "Seleção do paciente sem mocap: repetições com 100% dos quadros iguais à escolha do mocap (%)", "99.6",
  CLS, "REHAB24-6, 1.072 repetições", lambda: cel(CLS, {"exercício": "todos"}, "rep. 100% iguais (%)"), tol="±0.5")
n("video", "Repetição incorreta: acurácia balanceada média dos 6 exercícios, medidas populacionais", "0.682", CAL,
  "REHAB24-6, LOSO por pessoa (sem as 3 repetições de calibração)",
  lambda: cel(CAL, {"variante": "a) populacionais"}, "acurácia bal.", "Média dos 6"), tol="±0.02")
n("video", "Idem, com calibração por paciente (variante adotada)", "0.762", CAL,
  "REHAB24-6, LOSO por pessoa", lambda: cel(CAL, {"variante": "b) calibradas"}, "acurácia bal.", "Média dos 6"),
  tol="±0.02", marca="OTIMISTA",
  nota="variante escolhida entre 3 na mesma LOSO; o ganho vem das repetições da MESMA sessão da calibração")
n("video", "Idem, calibradas, só repetições de OUTRA sessão da pessoa (n = 105)", "0.74", CAL,
  "REHAB24-6, LOSO por pessoa", lambda: cel(CAL, {"repetições de teste": "outros vídeos da pessoa (outra sessão)"},
                                             "acurácia bal. b)"), tol="±0.03", nota="sem ganho fora da sessão (0.77 populacional)")
n("video", "AUC média, calibradas", "0.827", CAL, "REHAB24-6, LOSO por pessoa",
  lambda: cel(CAL, {"variante": "b) calibradas"}, "AUC", "Média dos 6"), tol="±0.02", marca="OTIMISTA")
n("video", "Ex1: acurácia balanceada com KFold aleatório × LOSO (RF, YOLO, populacional)", "0.92 × 0.73", CLS,
  "REHAB24-6", lambda: cel(CLS, {"exercício": "Ex1"}, "acurácia bal. YOLO KFold") + " × " +
  cel(CLS, {"exercício": "Ex1"}, "acurácia bal. YOLO LOSO"), tol="±0.02", marca="OTIMISTA",
  nota="o KFold põe a mesma pessoa no treino e no teste; só a LOSO vale")
n("video", "Quedas detectadas pelo vídeo (pose + regra)", "29/30", QDS, "UR Fall, 70 sequências, CV 5 dobras",
  lambda: qd_res("vídeo (pose, regra)", "quedas detectadas"), marca="PÓS-HOC",
  nota="limiares por CV, mas as 2 correções de desenho vieram da análise de erros nas mesmas sequências")
n("video", "Falsos alarmes do vídeo em atividades do dia a dia", "10/40", QDS, "UR Fall, CV 5 dobras",
  lambda: qd_res("vídeo (pose, regra)", "falsos alarmes (ADL)"), marca="PÓS-HOC")
n("video", "Acelerômetro (SV > 2,5 g): quedas / falsos alarmes", "30/30 · 10/40", QDS, "UR Fall, 70 sequências",
  lambda: qd_res("acelerômetro (SV > 2.5 g)", "quedas detectadas") + " · " +
  qd_res("acelerômetro (SV > 2.5 g)", "falsos alarmes (ADL)"), marca="PÓS-HOC",
  nota="limiar de 2,5 g fixado olhando a distribuição dos picos destas mesmas sequências (exploração, Etapa 1)")
n("video", "Nível urgente (vídeo E acelerômetro): quedas / falsos alarmes", "29/30 · 6/40", QDS, "UR Fall, CV 5 dobras",
  lambda: qd_res("vídeo E acelerômetro", "quedas detectadas") + " · " + qd_res("vídeo E acelerômetro", "falsos alarmes (ADL)"),
  marca="PÓS-HOC", nota="os 6 falsos alarmes: pessoa de joelhos/deitada no chão")
n("video", "Nível verificar (vídeo OU acelerômetro): quedas / falsos alarmes", "30/30 · 14/40", QDS,
  "UR Fall, CV 5 dobras", lambda: qd_res("vídeo OU acelerômetro", "quedas detectadas") + " · " +
  qd_res("vídeo OU acelerômetro", "falsos alarmes (ADL)"), marca="PÓS-HOC")

# ---- áudio: TORGO e consultas
TG = "TORGO, 15 falantes (8 com disartria), LOSO por falante"
n("audio", "Disartria por fala (frases), RF com todas as medidas: acurácia balanceada", "0.696", TORGO, TG,
  lambda: tab(TORGO, "tipo", "modelo", "validação", titulo="Por fala").query(
      "tipo == 'frase' and modelo == 'RF' and validação == 'LOSO'").iloc[0]["acurácia bal."], tol="±0.01")
n("audio", "Idem com KFold aleatório (mesmo falante no treino e no teste)", "0.961", TORGO, "TORGO, KFold",
  lambda: tab(TORGO, "tipo", "modelo", "validação", titulo="Por fala").query(
      "tipo == 'frase' and modelo == 'RF' and validação == 'KFold'").iloc[0]["acurácia bal."], tol="±0.01",
  marca="OTIMISTA", nota="vaza o falante")
n("audio", "Subconjunto explicável (ritmo + variação de F0, LR, frases): acurácia balanceada por fala", "0.758",
  TORGO, TG, lambda: tab(TORGO, "conjunto", "modelo", "tipo").query(
      "tipo == 'frase' and conjunto == 'ritmo + variação de F0' and modelo == 'LR'").iloc[0]["acurácia bal."],
  tol="±0.01", marca="OTIMISTA", nota="subconjuntos definidos antes, mas escolhidos entre 10 combinações na mesma LOSO")
n("audio", "Idem, falantes classificados corretamente (média das falas)", "12/15", TORGO, TG,
  lambda: tab(TORGO, "conjunto", "modelo", "tipo").query(
      "tipo == 'frase' and conjunto == 'ritmo + variação de F0' and modelo == 'LR'").iloc[0]["falantes: acertos"],
  marca="OTIMISTA", nota="IC 95% de 12/15: 52–96%")
CS = "6 gravações encenadas, 1 falante (o autor)"
n("audio", "WER da transcrição (Azure Speech to Text pt-BR) contra o roteiro", "0.080–0.200", CONS, CS,
  lambda: faixa(tab(CONS, "gravação", "WER")["WER"], "{:.3f}"), tol="azure ±0.05", marca="ENCENADO")
n("audio", "Recall dos itens do gabarito nos turnos do paciente (TA4H)", "0.58–1.00", CONS, CS,
  lambda: faixa(tab(CONS, "gravação", "escopo", "recall").query("escopo == 'paciente'")["recall"]),
  tol="azure ±0.15", marca="ENCENADO")
n("audio", "Alerta da consulta igual ao esperado no roteiro", "4/6", CONS, CS,
  lambda: f"{(tab(CONS, 'gravação', 'confere', 'reforço vocal')['confere'] == 'sim').sum()}/"
          f"{len(tab(CONS, 'gravação', 'confere', 'reforço vocal'))}", tol="azure ±0", marca="ENCENADO",
  nota="as 2 versões da consulta 03 (fadiga) não chegam ao alerta: o STT não transcreveu o trastuzumabe "
       "(\"zamab\", \"tusababi\"), e sem o medicamento a regra de cardiotoxicidade não dispara")
n("audio", "Idem, variante com lista de medicamentos no Speech to Text", "5/6", CONSV, CS,
  lambda: f"{(tab(CONSV, 'gravação', 'confere', 'reforço vocal')['confere'] == 'sim').sum()}/"
          f"{len(tab(CONSV, 'gravação', 'confere', 'reforço vocal'))}", tol="azure ±0", marca="ENCENADO · OTIMISTA",
  nota="a lista contém os nomes certos; a consulta 03 com voz alterada passa a dar alerta (trastuzumabe "
       "reconhecido); a versão normal continua sem alerta (\"tusababi\")")
n("audio", "Sentimento igual ao esperado", "4/6", CONS, CS,
  lambda: f"{(tab(CONS, 'gravação', 'confere', 'esperado', 'geral')['confere'] == 'sim').sum()}/6",
  tol="azure ±1", marca="ENCENADO")
n("audio", "Voz alterada × normal (mesmo texto): taxa de fala, dispneia / fadiga", "-33% / -37%", CONS,
  "2 pares de gravações", lambda: cel(CONS, {"par": "consulta_02_dispneia", "medida": "taxa de fala"}, "diferença")
  + " / " + cel(CONS, {"par": "consulta_03_fadiga", "medida": "taxa de fala"}, "diferença"), tol="±3",
  marca="ENCENADO", nota="voz alterada encenada pelo autor; sem rótulo clínico")
n("audio", "Gravações sinalizadas pela voz (P(disartria) TORGO > 0,5): alteradas / normais", "2/2 · 0/4", CONS, CS,
  lambda: (lambda d: f"{(d[d['gravação'].isin(['consulta_02_dispneia', 'consulta_03_fadiga'])]['P(disartria) TORGO'].astype(float) > .5).sum()}/2 · "
           f"{(d[~d['gravação'].isin(['consulta_02_dispneia', 'consulta_03_fadiga'])]['P(disartria) TORGO'].astype(float) > .5).sum()}/4")(
      tab(CONS, "gravação", "P(disartria) TORGO")), marca="ENCENADO",
  nota="modelo do TORGO (inglês, disartria) aplicado a fala em português: indicativo")

# ---- anomalias: sinais vitais
VT = "MIMIC-IV Demo, teste: 40 estadias (25 pacientes), 113 injeções"


def vit(camada, col):
    return cel(VIT, {"camada": camada}, col, titulo="Avaliação A")


n("vitais", "Recall, alerta = 2 camadas (NEWS2 alto, |z| ≥ 5, Isolation Forest ≥ p97,5)", "0.67", VIT, VT,
  lambda: vit("2 camadas", "recall"), tol="±0.01", marca="SINTÉTICO · PÓS-HOC",
  nota="'2 camadas = alerta' foi decidido na Etapa 5, depois de ver estas tabelas; limiares de cada camada vêm da validação")
n("vitais", "Falsos alarmes por paciente-dia, 2 camadas", "1.10", VIT, VT, lambda: vit("2 camadas", "falsos alarmes / paciente-dia"),
  tol="±0.05", marca="LIMITE · PÓS-HOC")
n("vitais", "Fração das mesmas janelas com alarme SEM injeção (acaso), 2 camadas", "0.28", VIT, VT,
  lambda: vit("2 camadas", "acaso"), tol="±0.01", nota="o recall acima do acaso é o que conta")
n("vitais", "Recall / falsos alarmes por paciente-dia, qualquer camada (= observação)", "0.90 / 3.46", VIT, VT,
  lambda: vit("qualquer", "recall") + " / " + vit("qualquer", "falsos alarmes / paciente-dia"), tol="±0.05",
  marca="SINTÉTICO · LIMITE")
DET = "outputs/anomalias/vitais_deteccoes_teste.csv"


def por_tipo(tipo):
    d = ler_csv(DET).query("camada == '2 camadas' and tipo == @tipo")
    r, a = d["detectou"].astype(bool).mean(), d["acaso"].astype(bool).mean()
    return f"{r:.2f} / {a:.2f} / {r - a:+.2f}"


for _t, _n, _m, _nota in [
        ("queda de SpO2", 24, "SINTÉTICO", ""),
        ("taquicardia", 23, "SINTÉTICO", ""),
        ("hipotensão", 23, "SINTÉTICO", "pouco acima do acaso: a PA dessas estadias já oscila muito"),
        ("febre", 22, "SINTÉTICO", "pouco acima do acaso"),
        ("deriva lenta da PA", 21, "SINTÉTICO",
         "NÃO detectada acima do acaso (16/21 contra 14/21): os alarmes caem sobre uma piora real já existente "
         "(exemplo_deriva_pa.png)")]:
    n("vitais", f"Recall por tipo, 2 camadas: {_t} (n = {_n}): recall / acaso / acima do acaso",
      {"queda de SpO2": "0.92 / 0.04 / +0.88", "taquicardia": "0.70 / 0.17 / +0.52",
       "hipotensão": "0.48 / 0.26 / +0.22", "febre": "0.50 / 0.32 / +0.18",
       "deriva lenta da PA": "0.76 / 0.67 / +0.10"}[_t], DET, VT, (lambda t=_t: por_tipo(t)), tol="±0.01",
      marca=_m, nota=_nota)
n("vitais", "Avaliação em dados reais: alarmes de 2 camadas seguidos de vasopressor/antibiótico em 6 h, razão sobre a taxa basal",
  "1.02", VIT, "MIMIC-IV Demo, 74 estadias", lambda: cel(VIT, {"camada": "2 camadas", "desfecho": "qualquer um"}, "razão"),
  tol="±0.02", nota="exploratória: sem sinal de antecipação nos dados reais")

# ---- anomalias: prescrições
RXC = "MIMIC-IV Demo, 25 pacientes de teste, 3.698 prescrições"


def rx_rec(erro, escopo, titulo):
    return cel(RX, {"erro": erro, "escopo": escopo}, "recall", titulo=titulo)


n("rx", "Recall de erro de casa decimal injetado (10x / 0,1x), todas as prescrições", "0.84 / 0.87", RX, RXC,
  lambda: rx_rec("10x", "todas", "Recall dos erros") + " / " + rx_rec("0,1x", "todas", "Recall dos erros"),
  tol="±0.01", marca="SINTÉTICO")
n("rx", "Recall de dose triplicada (3x), todas", "0.65", RX, RXC, lambda: rx_rec("3x", "todas", "Recall dos erros"),
  tol="±0.01", marca="SINTÉTICO")
n("rx", "Prescrições originais sinalizadas (Etapa 4)", "137 (3.7%)", RX, RXC,
  lambda: cel(RX, {"versão": "antes (Etapa 4)"}, "sinalizadas") + f" ({cel(RX, {'versão': 'antes (Etapa 4)'}, '% das originais')}%)",
  marca="LIMITE")
n("rx", "Idem depois de excluir flush e infusão contínua: sobre todas / sobre as que continuam checadas",
  "62/3698 = 1.7% · 62/3292 = 1.9%", RX, RXC,
  lambda: (lambda s, ok: f"{s}/3698 = {100 * s / 3698:.1f}% · {s}/{ok} = {100 * s / ok:.1f}%")(
      int(cel(RX, {"versão": "depois (ajuste pós-hoc)"}, "sinalizadas")),
      int(cel(RX, {"versão": "depois (ajuste pós-hoc)"}, "prescrições avaliadas"))),
  marca="PÓS-HOC · LIMITE", nota="exclusão decidida revendo a amostra destes mesmos pacientes de teste")
n("rx", "Recall 10x depois da exclusão: todas / fora de flush e infusão", "0.75 / 0.84", RX, RXC,
  lambda: rx_rec("10x", "todas", "Ajuste da Etapa 5") + " / " + rx_rec("10x", "fora de flush/infusão", "Ajuste da Etapa 5"),
  tol="±0.01", marca="SINTÉTICO · PÓS-HOC", nota="erros em flush e infusão deixam de ser checados")

# ---- fusão
FC = "4 composições (estadia real do MIMIC + consulta encenada / vídeo de outra pessoa); gabarito escrito antes"
n("fusao", "Alertas previstos no gabarito encontrados no nível, janela e regra certos", "4/4", FUS, FC,
  lambda: (lambda d: f"{(d.confere == 'sim').sum() - (d.paciente == 'D').sum()}/{(d.previsto != '— (não previsto)').sum() - (d.paciente == 'D').sum()}")(
      tab(FUS, "paciente", "previsto", "confere")), marca="ENCENADO",
  nota="confere a implementação das regras, não a validade clínica")
n("fusao", "Alertas não previstos", "1", FUS, FC, lambda: str((tab(FUS, "paciente", "previsto", "confere").previsto == "— (não previsto)").sum()),
  marca="ENCENADO", nota="A, 47 h: nova dessaturação real (SpO2 89%)")
n("fusao", "Alertas no paciente controle (D)", "0", FUS, FC,
  lambda: "0" if cel(FUS, {"paciente": "D"}, "obtido") == "nenhum alerta" else "≥1", marca="ENCENADO")
n("fusao", "Robustez de B: alerta R1 sem o ajuste pós-hoc \"acelerado\" + coração", "mantido (30.016 h)",
  "outputs/fusao/robustez_b.csv", "paciente B", lambda: "mantido (30.016 h)" if "30.016" in ler_csv(
      "outputs/fusao/robustez_b.csv").iloc[1]["alertas"] else "perdido", nota="sustentado só por \"inchadas\". A prescrição de trastuzumabe (inserida pela composição) recupera o alerta "
       "que a consulta 03 sozinha perdia no STT")
n("fusao", "Agrupamento: alertas anexados ou registrados sem notificar, nos 4 pacientes", "0",
  "outputs/fusao/agrupamento.csv", FC, lambda: str((ler_csv("outputs/fusao/agrupamento.csv")["decisão"] != "novo").sum()),
  nota="todos os alertas são 'novo'; A-alerta3 é piora (SpO2 90 -> 89)")

# ---- latências
n("latencia", "Pose: tempo por quadro na CPU, REHAB24-6 / UR Fall (ms)", "246.1 / 150.8", POSE, "CPU de notebook",
  lambda: cel(POSE, {"etapa": "REHAB24-6 (pose, 15 FPS)"}, "ms/quadro") + " / " +
  cel(POSE, {"etapa": "UR Fall (pose todos os quadros + objetos 1 FPS)"}, "ms/quadro"), tol="×3",
  nota="medido na reprodução do zero, com a máquina disputada; na Etapa 2 foram 172.1 / 141.9")
n("latencia", "Queda: alarme do vídeo depois do primeiro quadro \"no chão\", mediana / p90 (s)", "0.03 / 0.31", QDS,
  "UR Fall, 29 quedas detectadas", lambda: qd_res("vídeo (pose, regra)", "latência vs \"no chão\" (mediana, s)") + " / "
  + qd_res("vídeo (pose, regra)", "idem p90 (s)"), tol="±0.05", marca="PÓS-HOC",
  nota="tempo do vídeo, sem contar o processamento da pose")
n("latencia", "Queda: alarme do acelerômetro depois de \"no chão\", mediana (s)", "-0.00", QDS, "UR Fall, 30 quedas",
  lambda: qd_res("acelerômetro (SV > 2.5 g)", "latência vs \"no chão\" (mediana, s)"), tol="±0.05",
  nota="o rótulo \"no chão\" coincide com o pico do acelerômetro")
n("latencia", "Consulta ao vivo: gravação / processamento no Azure / do início da gravação ao resultado (s)",
  "57.6 / 42.6 / 100.2", AZ, "consulta 03, 1 execução com rede",
  lambda: (lambda j: f"{j['gravacao_s']:.1f} / {j['processamento_total_s']:.1f} / {j['gravacao_s'] + j['processamento_total_s']:.1f}")(ler_json(AZ)),
  tol="×3", nota="não reexecutado no reproduzir.py (chamada paga ao Azure ao vivo; ver tolerância)")
n("latencia", "Consulta ao vivo: Speech to Text / Text Analytics for Health / sentimento (s)", "26.66 / 13.15 / 1.47", AZ,
  "consulta 03, 1 execução", lambda: (lambda t: f"{t['Speech to Text']} / {t['Text Analytics for Health']} / {t['sentimento']}")(
      ler_json(AZ)["tempos_s"]), tol="×3")
n("latencia", "Sinais vitais: detecção por hora de dados (NEWS2 + z + Isolation Forest), mediana / p95 (ms)",
  "26.417 / 33.317", LAT, "4 composições, 179 horas", lambda: lat("detecção", "sinais vitais") + " / " +
  lat("detecção", "sinais vitais", "p95_ms"), tol="×3", nota="mais a espera da hora fechar: resolução de 1 h")
n("latencia", "Prescrição: detecção por prescrição, mediana (ms)", "0.008", LAT, "4 composições, 226 prescrições",
  lambda: lat("detecção", "prescrição"), tol="×3")
n("latencia", "Fusão: processamento por evento, mediana, sinais vitais / consulta / vídeo (ms)", "0.068 / 0.201 / 0.088",
  LAT, "4 composições", lambda: " / ".join(lat("fusão", m) for m in ["sinais vitais", "consulta", "vídeo"]), tol="×3")
n("latencia", "Notificação: abrir o fluxo (LangGraph + checkpoint SQLite), mediana (ms)", "11.781", LAT,
  "5 alertas", lambda: lat("notificação", "alerta"), tol="×3")


# ---------------------------------------------------------------- tabelas e conferência

TITULOS = {"video": "Vídeo", "audio": "Áudio", "vitais": "Sinais vitais", "rx": "Prescrições", "fusao": "Fusão",
           "latencia": "Latência"}


def _esc(s: str) -> str:
    return str(s).replace("|", "\\|")


def tabela_md(chave: str) -> str:
    linhas = ["| métrica | valor | conjunto | origem | marca |", "|---|---|---|---|---|"]
    for x in (x for x in NUMEROS if x["tabela"] == chave):
        marca = x["marca"] + (f": {x['nota']}" if x["nota"] and x["marca"] else x["nota"])
        linhas.append(f"| {_esc(x['metrica'])} | **{_esc(x['valor'])}** | {_esc(x['conjunto'])} | `{x['origem']}` | "
                      f"{_esc(marca) or '—'} |")
    return "\n".join(linhas)


def escrever():
    md = MD_FINAL.read_text(encoding="utf-8")
    for chave in TITULOS:
        ini, fim = f"<!-- tabela:{chave} -->", "<!-- /tabela -->"
        if ini not in md:
            continue
        a = md.index(ini) + len(ini)
        b = md.index(fim, a)
        md = md[:a] + "\n" + tabela_md(chave) + "\n" + md[b:]
    MD_FINAL.write_text(md, encoding="utf-8")


def _nums(s: str) -> list[float]:
    return [float(x) for x in re.findall(r"-?\d+(?:\.\d+)?", str(s).replace(",", ""))]


def _compara(pub: str, reg: str, tol: str) -> bool:
    a, b = _nums(pub), _nums(reg)
    if re.sub(r"[-\d.,]+", "#", pub) != re.sub(r"[-\d.,]+", "#", reg) or len(a) != len(b):
        return False
    if tol.startswith("×"):
        f = float(tol[1:])
        return all((x == y) or (x > 0 and y > 0 and 1 / f <= y / x <= f) or abs(x - y) < 0.01 for x, y in zip(a, b))
    m = re.search(r"±\s*([\d.]+)", tol)
    lim = float(m.group(1)) if m else 0.0
    return all(abs(x - y) <= lim + 1e-9 for x, y in zip(a, b))


def conferir() -> pd.DataFrame:
    _tabelas.cache_clear()
    linhas = []
    for x in NUMEROS:
        try:
            reg = str(x["extrator"]())
            ok = _compara(x["valor"], reg, x["tol"])
        except Exception as e:  # noqa: BLE001 — a conferência registra o erro em vez de parar
            reg, ok = f"ERRO: {type(e).__name__}: {e}", False
        linhas.append({"tabela": x["tabela"], "métrica": x["metrica"], "publicado": x["valor"], "regenerado": reg,
                       "tolerância": x["tol"], "confere": "sim" if ok else "NÃO"})
    return pd.DataFrame(linhas)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--escrever", action="store_true", help="reescreve as tabelas de reports/avaliacao_final.md")
    ap.add_argument("--conferir", action="store_true", help="confere os números publicados contra os arquivos atuais")
    a = ap.parse_args()
    if a.escrever:
        escrever()
    if a.conferir or not a.escrever:
        df = conferir()
        SAIDA.mkdir(parents=True, exist_ok=True)
        df.to_csv(SAIDA / "conferencia.csv", index=False)
        print(df.to_string(index=False, max_colwidth=60))
        print(f"\n{(df.confere == 'sim').sum()}/{len(df)} números conferem")


if __name__ == "__main__":
    main()
