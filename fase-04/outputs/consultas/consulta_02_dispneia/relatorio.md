# Relatório da consulta — `consulta_02_dispneia`

> Consulta encenada: o autor leu os dois papéis a partir de um roteiro. Demonstração do pipeline, sem valor clínico.

**Alerta: ALERTA** (esperado no gabarito: alerta)

- **alerta** — dispneia + febre: dispneia (falta de ar) e febre (febre) relatadas pelo paciente
- reforço: sinal vocal alterado vs. referência: taxa de fala 33% menor; proporção de pausas 0.22 vs 0.05; pausa média 0.39 vs 0.25

## Transcrição por turno (WER da gravação: 9.0%)

| # | papel | início (s) | transcrição (Azure STT) | WER do turno |
|---|---|---|---|---|
| 1 | médico | 1.3 | Boa tarde, o senhor parece cansado ou o que está acontecendo? | 10% |
| 2 | paciente | 5.3 | Doutor. Por falta de ar. Há 3 dias. Piorou muito ontem à noite. Não consigo subir nem um lance de escadas. | 14% |
| 3 | médico | 17.6 | Tem tosse, dor no peito. | 0% |
| 4 | paciente | 20.1 | Tosse seca bastante. Dor no peito, não. Mas sinto um aperto quando respiro fundo. E tive febre ontem. 38 e meia. | 5% |
| 5 | médico | 31.7 | O senhor usa algum remédio? | 0% |
| 6 | paciente | 34.1 | Os losartana. 50 miligramas. Para pressão? E o médico tinha passado. Sabotamol. Mas não está adiantando. | 12% |
| 7 | médico | 47.6 | Vou medir sua saturação agora pode ser necessário fazer um raio x ou Torres. | 14% |
| 8 | paciente | 53.4 | Estou com medo, doutor. Nunca fiquei assim. | 0% |

## Entidades (Text Analytics for Health, turnos do paciente)

| texto | categoria | conceito normalizado (UMLS) | asserção |
|---|---|---|---|
| falta de ar | SymptomOrSign | Dyspnea C0013404 |  |
| Há 3 dias | Time |   |  |
| Piorou | SymptomOrSign |   |  |
| muito | ConditionQualifier |   |  |
| ontem à noite | Time |   |  |
| Tosse seca | SymptomOrSign | Dry cough C0850149 |  |
| bastante | ConditionQualifier |   |  |
| Dor no | SymptomOrSign |   | negative |
| peito | BodyStructure | Chest C0817096 |  |
| aperto | SymptomOrSign |   |  |
| febre | SymptomOrSign | Fever C0015967 |  |
| ontem | Time |   |  |
| 38 | MeasurementValue |   |  |
| losartana | MedicationName |   |  |
| 50 miligramas | Dosage |   |  |
| médico | HealthcareProfession |   |  |
| tinha | Diagnosis | Tinea C0040247 |  |
| Sabotamol | MedicationName |   |  |
| adiantando | SymptomOrSign |   | negative |

### Comparação com o gabarito

| escopo | entidades clínicas | corretas | precisão | itens | achados | recall |
|---|---|---|---|---|---|---|
| turnos do paciente | 11 | 7 | 0.64 | 9 | 7 | 0.78 |
| consulta inteira (pares M+P) | 18 | 11 | 0.61 | 11 | 9 | 0.82 |

- turnos do paciente — faltaram: salbutamol, hipertensão ("pressão"); sobraram: Piorou, Sabotamol, adiantando, tinha

- consulta inteira (pares M+P) — faltaram: salbutamol, hipertensão ("pressão"); sobraram: Piorou, Sabotamol, Torres, adiantando, cansado, medir, tinha

### Negação

| sintoma negado no roteiro | entidade encontrada | marcada como negada? |
|---|---|---|
| dor no peito (negada) | Dor no | sim |

## Sentimento (esperado: negativo (medo))

Geral (turnos do paciente juntos): **negative** (pos 0.00, neu 0.09, neg 0.91) — confere

| turno do paciente | sentimento | pos | neu | neg |
|---|---|---|---|---|
| 2 | negative | 0.00 | 0.20 | 0.80 |
| 4 | negative | 0.00 | 0.01 | 0.98 |
| 6 | neutral | 0.02 | 0.94 | 0.04 |
| 8 | negative | 0.00 | 0.01 | 0.99 |

## Medidas vocais (só trechos do paciente)

4 turnos, 35.5 s de fala. Referência: consulta_02_dispneia_normal (mesmo texto, voz normal).

| medida | paciente | referência | diferença | fora do limiar |
|---|---|---|---|---|
| taxa de fala | 3.49 | 5.25 | -33% | sim |
| proporção de pausas | 0.22 | 0.05 | +333% | sim |
| pausa média | 0.39 | 0.25 | +54% | sim |
| variação de F0 | 2.46 | 2.88 | -15% | não |
| F0 mediana (Hz, extra) | 114.74 | 127.29 | -10% |  |
| intensidade (dB, extra) | 44.39 | 54.85 | -10.5 dB |  |

Sinal vocal **alterado** (regra: ≥ 2 das 4 medidas fora do limiar).

Modelo do TORGO (demonstração; treinado em inglês, sílabas contadas por heurística): P(disartria) média nos turnos = 0.67 (turnos: 0.80, 0.59, 0.76, 0.53).
