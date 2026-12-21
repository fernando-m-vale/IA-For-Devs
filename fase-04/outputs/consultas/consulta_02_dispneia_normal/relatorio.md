# Relatório da consulta — `consulta_02_dispneia_normal`

> Consulta encenada: o autor leu os dois papéis a partir de um roteiro. Demonstração do pipeline, sem valor clínico.

**Alerta: ALERTA** (esperado no gabarito: alerta)

- **alerta** — dispneia + febre: dispneia (falta de ar) e febre (febre) relatadas pelo paciente

## Transcrição por turno (WER da gravação: 8.0%)

| # | papel | início (s) | transcrição (Azure STT) | WER do turno |
|---|---|---|---|---|
| 1 | médico | 1.0 | Boa tarde. O senhor parece cansado, o que está acontecendo? | 0% |
| 2 | paciente | 5.9 | Doutor, estou com uma falta de ar há 3 dias. Piorou muito ontem à noite. Não consigo subir nenhum lance de escada. | 14% |
| 3 | médico | 13.9 | Tem tosse e dor no peito. | 20% |
| 4 | paciente | 16.7 | Tosse seca? Bastante. Dor no peito? Não, mas sinto um aperto quando respiro fundo e tive febre ontem à noite, 38 e meia. | 14% |
| 5 | médico | 25.4 | O senhor usa algum remédio? | 0% |
| 6 | paciente | 27.9 | Os losartana 50 miligramas para pressão e o médico tinha passado salbutamol. Mas não está adiantando, | 6% |
| 7 | médico | 36.3 | vou medir sua saturação agora pode ser necessário fazer um raio x do tórax. | 0% |
| 8 | paciente | 41.3 | Estou com medo, doutor, nunca fiquei assim. | 0% |

## Entidades (Text Analytics for Health, turnos do paciente)

| texto | categoria | conceito normalizado (UMLS) | asserção |
|---|---|---|---|
| falta de ar | SymptomOrSign | Dyspnea C0013404 |  |
| há 3 dias | Time |   |  |
| Piorou | SymptomOrSign |   |  |
| muito | ConditionQualifier |   |  |
| ontem à noite | Time |   |  |
| Tosse seca | Diagnosis | Dry cough C0850149 |  |
| Dor | SymptomOrSign | Pain C0030193 |  |
| peito | BodyStructure | Chest C0817096 |  |
| aperto | SymptomOrSign |   | conditional |
| febre | SymptomOrSign | Fever C0015967 |  |
| ontem à noite | Time |   |  |
| 38 e meia | MeasurementValue |   |  |
| losartana | MedicationName |   |  |
| 50 miligramas | Dosage |   |  |
| pressão | Diagnosis | Pressure - physical agent C0033095 |  |
| médico | HealthcareProfession |   |  |
| tinha | Diagnosis | Tinea C0040247 |  |
| salbutamol | MedicationName | albuterol C0001927 |  |

### Comparação com o gabarito

| escopo | entidades clínicas | corretas | precisão | itens | achados | recall |
|---|---|---|---|---|---|---|
| turnos do paciente | 11 | 9 | 0.82 | 9 | 9 | 1.00 |
| consulta inteira (pares M+P) | 17 | 13 | 0.76 | 11 | 11 | 1.00 |

- turnos do paciente — faltaram: nada; sobraram: Piorou, tinha

- consulta inteira (pares M+P) — faltaram: nada; sobraram: Piorou, cansado, medir, tinha

### Negação

| sintoma negado no roteiro | entidade encontrada | marcada como negada? |
|---|---|---|
| dor no peito (negada) | Dor | não |

## Sentimento (esperado: negativo (medo))

Geral (turnos do paciente juntos): **negative** (pos 0.00, neu 0.11, neg 0.89) — confere

| turno do paciente | sentimento | pos | neu | neg |
|---|---|---|---|---|
| 2 | negative | 0.00 | 0.22 | 0.78 |
| 4 | negative | 0.00 | 0.23 | 0.76 |
| 6 | neutral | 0.00 | 0.87 | 0.13 |
| 8 | negative | 0.00 | 0.01 | 0.99 |

## Medidas vocais (só trechos do paciente)

4 turnos, 25.0 s de fala. Referência: — (esta gravação é referência).

| medida | valor |
|---|---|
| taxa de fala | 5.25 |
| proporção de pausas | 0.05 |
| pausa média | 0.25 |
| variação de F0 | 2.88 |
| F0 mediana (Hz, extra) | 127.29 |
| intensidade (dB, extra) | 54.85 |

Modelo do TORGO (demonstração; treinado em inglês, sílabas contadas por heurística): P(disartria) média nos turnos = 0.23 (turnos: 0.16, 0.23, 0.30, 0.23).
