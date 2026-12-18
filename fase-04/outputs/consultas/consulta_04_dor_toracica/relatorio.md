# Relatório da consulta — `consulta_04_dor_toracica`

> Consulta encenada: o autor leu os dois papéis a partir de um roteiro. Demonstração do pipeline, sem valor clínico.

**Alerta: URGENTE** (esperado no gabarito: urgente)

- **urgente** — dor torácica com irradiação ou sudorese: dor torácica (dor + local: peito); irradiação: braço

## Transcrição por turno (WER da gravação: 20.0%)

| # | papel | início (s) | transcrição (Azure STT) | WER do turno |
|---|---|---|---|---|
| 1 | médico | 1.3 | O que o senhor está sentindo? | 0% |
| 2 | paciente | 3.7 | Doutor começou com uma dor forte no peito e faz 40 minutos uma pressão como se tivesse um peso em cima. Está indo para o braço esquerdo e para o queixo. | 13% |
| 3 | médico | 11.5 | Está suando, falta de ar. | 0% |
| 4 | paciente | 13.6 | Está sendo frio, um pouco de falta de ar, sim. Também sinto enjoo e tenho diabetes. Uso mediformina. 850 miligramas, às vezes ao dia toma AS 100 miligramas. | 33% |
| 5 | médico | 24.8 | Vamos fazer um eletrocardiograma agora mesmo. | 0% |
| 6 | paciente | 27.8 | Dr enfarte, meu pai morreu de farto. Eu estou muito nervoso. | 33% |

## Entidades (Text Analytics for Health, turnos do paciente)

| texto | categoria | conceito normalizado (UMLS) | asserção |
|---|---|---|---|
| dor | SymptomOrSign | Pain C0030193 |  |
| forte | ConditionQualifier |   |  |
| peito | BodyStructure | Chest C0817096 |  |
| 40 minutos | Time |   |  |
| pressão | TreatmentName | Pressure - physical agent C0033095 |  |
| peso em cima | SymptomOrSign |   |  |
| braço | BodyStructure | Upper arm C0446516 |  |
| esquerdo | Direction |   |  |
| frio | SymptomOrSign | Feels cold C0812387 |  |
| pouco | ConditionQualifier |   |  |
| falta de ar | SymptomOrSign | Dyspnea C0013404 |  |
| enjoo | SymptomOrSign | Nausea C0027497 |  |
| diabetes | Diagnosis | Diabetes Mellitus C0011849 |  |
| mediformina | MedicationName |   |  |
| 850 miligramas | Dosage |   |  |
| às vezes ao dia | Frequency |   |  |
| 100 miligramas | Dosage |   |  |
| pai | FamilyRelation | Father (person) C0015671 |  |
| morreu | Diagnosis |   | other |
| farto | Diagnosis |   | other |
| muito | ConditionQualifier |   |  |
| nervoso | SymptomOrSign | Nervousness C0027769 |  |

### Comparação com o gabarito

| escopo | entidades clínicas | corretas | precisão | itens | achados | recall |
|---|---|---|---|---|---|---|
| turnos do paciente | 13 | 7 | 0.54 | 12 | 7 | 0.58 |
| consulta inteira (pares M+P) | 16 | 10 | 0.62 | 13 | 9 | 0.69 |

- turnos do paciente — faltaram: sudorese fria, infarto (pai), metformina, 2× ao dia, AAS; sobraram: farto, frio, mediformina, morreu, nervoso, às vezes ao dia

- consulta inteira (pares M+P) — faltaram: infarto (pai), metformina, 2× ao dia, AAS; sobraram: farto, frio, mediformina, morreu, nervoso, às vezes ao dia

## Sentimento (esperado: muito negativo (medo e ansiedade))

Geral (turnos do paciente juntos): **negative** (pos 0.00, neu 0.01, neg 0.99) — confere

| turno do paciente | sentimento | pos | neu | neg |
|---|---|---|---|---|
| 2 | negative | 0.00 | 0.00 | 1.00 |
| 4 | negative | 0.00 | 0.12 | 0.88 |
| 6 | negative | 0.00 | 0.01 | 0.99 |

## Medidas vocais (só trechos do paciente)

3 turnos, 19.8 s de fala. Referência: média de consulta_01_controle, consulta_02_dispneia_normal, consulta_03_fadiga_normal (outro texto, voz normal).

| medida | paciente | referência | diferença | fora do limiar |
|---|---|---|---|---|
| taxa de fala | 6.77 | 5.54 | +22% | sim |
| proporção de pausas | 0.07 | 0.08 | -11% | não |
| pausa média | 0.34 | 0.28 | +19% | não |
| variação de F0 | 2.54 | 3.10 | -18% | não |
| F0 mediana (Hz, extra) | 124.33 | 127.75 | -3% |  |
| intensidade (dB, extra) | 55.77 | 52.77 | +3.0 dB |  |

Sinal vocal **sem alteração** (regra: ≥ 2 das 4 medidas fora do limiar).

Modelo do TORGO (demonstração; treinado em inglês, sílabas contadas por heurística): P(disartria) média nos turnos = 0.07 (turnos: 0.01, 0.16, 0.04).
