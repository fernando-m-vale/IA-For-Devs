# Relatório da consulta — `consulta_03_fadiga`

> Consulta encenada: o autor leu os dois papéis a partir de um roteiro. Demonstração do pipeline, sem valor clínico.

**Alerta: ALERTA** (esperado no gabarito: alerta)

- **alerta** — possível cardiotoxicidade (Fase 3): inchadas, meio acelerado em uso de trastuzumabe
- reforço: sinal vocal alterado vs. referência: taxa de fala 37% menor; proporção de pausas 0.18 vs 0.08; pausa média 0.51 vs 0.29

## Transcrição por turno (WER da gravação: 11.8%)

| # | papel | início (s) | transcrição (Azure STT) | WER do turno |
|---|---|---|---|---|
| 1 | médico | 0.7 | Olá, como a senhora tem 5 desde o último ciclo de quimioterapia? | 23% |
| 2 | paciente | 6.1 | Muito cansada, doutora? Um cansaço que não passa nem dormindo. Faz uns dias que mal consigo sair da cama. | 5% |
| 3 | médico | 14.6 | Está conseguindo se alimentar? | 0% |
| 4 | paciente | 17.6 | Pouco. Tem enjoo quase todo dia. Tomando um dancetrona 8 miligramas quando o enjoo vem? Mas ajuda a pouco. Acho que perdi uns 3 kg. | 21% |
| 5 | médico | 32.7 | E o trastuzumabe? A senhora fez a aplicação na data certa? | 0% |
| 6 | paciente | 38.1 | Fiz sim, mas a do coração meio acelerado. Principalmente à noite. E as pernas estão um pouco inchadas. | 16% |
| 7 | médico | 47.7 | Isso é importante, vamos antecipar o seu ecocardiograma? | 0% |
| 8 | paciente | 52.1 | Está bem? Só queria voltar a ter um pouco mais de energia. | 9% |

## Entidades (Text Analytics for Health, turnos do paciente)

| texto | categoria | conceito normalizado (UMLS) | asserção |
|---|---|---|---|
| Muito | ConditionQualifier |   |  |
| cansada | SymptomOrSign |   |  |
| doutora | HealthcareProfession |   |  |
| cansaço | SymptomOrSign | Fatigue C0015672 |  |
| passa | Course |   | negative |
| uns dias | Time |   |  |
| mal | SymptomOrSign | MKL/Myocardin-Like Protein 1 C3273341 |  |
| consigo sair da cama | SymptomOrSign |   |  |
| Pouco | ConditionQualifier |   |  |
| enjoo | SymptomOrSign | Nausea C0027497 |  |
| dancetrona | MedicationName |   |  |
| 8 miligramas | Dosage |   |  |
| enjoo | SymptomOrSign | Nausea C0027497 |  |
| perdi | SymptomOrSign |   |  |
| 3 | MeasurementValue |   |  |
| kg | MeasurementUnit |   |  |
| coração | BodyStructure | Heart C0018787 |  |
| meio acelerado | SymptomOrSign |   |  |
| à noite | Frequency |   |  |
| pernas | BodyStructure |   |  |
| um pouco | ConditionQualifier |   |  |
| inchadas | SymptomOrSign |   |  |
| Está bem | SymptomOrSign |   |  |

### Comparação com o gabarito

| escopo | entidades clínicas | corretas | precisão | itens | achados | recall |
|---|---|---|---|---|---|---|
| turnos do paciente | 13 | 8 | 0.62 | 8 | 6 | 0.75 |
| consulta inteira (pares M+P) | 16 | 10 | 0.62 | 11 | 9 | 0.82 |

- turnos do paciente — faltaram: ondansetrona, se necessário; sobraram: Está bem, consigo sair da cama, dancetrona, mal, à noite

- consulta inteira (pares M+P) — faltaram: ondansetrona, se necessário; sobraram: Está bem, conseguindo se alimentar, consigo sair da cama, dancetrona, mal, à noite

## Sentimento (esperado: negativo)

Geral (turnos do paciente juntos): **negative** (pos 0.00, neu 0.03, neg 0.97) — confere

| turno do paciente | sentimento | pos | neu | neg |
|---|---|---|---|---|
| 2 | negative | 0.00 | 0.00 | 1.00 |
| 4 | negative | 0.00 | 0.04 | 0.96 |
| 6 | neutral | 0.02 | 0.94 | 0.03 |
| 8 | neutral | 0.17 | 0.81 | 0.02 |

## Medidas vocais (só trechos do paciente)

4 turnos, 34.1 s de fala. Referência: consulta_03_fadiga_normal (mesmo texto, voz normal).

| medida | paciente | referência | diferença | fora do limiar |
|---|---|---|---|---|
| taxa de fala | 3.81 | 6.04 | -37% | sim |
| proporção de pausas | 0.18 | 0.08 | +132% | sim |
| pausa média | 0.51 | 0.29 | +77% | sim |
| variação de F0 | 3.05 | 3.27 | -7% | não |
| F0 mediana (Hz, extra) | 104.59 | 139.32 | -25% |  |
| intensidade (dB, extra) | 44.36 | 53.43 | -9.1 dB |  |

Sinal vocal **alterado** (regra: ≥ 2 das 4 medidas fora do limiar).

Modelo do TORGO (demonstração; treinado em inglês, sílabas contadas por heurística): P(disartria) média nos turnos = 0.65 (turnos: 0.56, 0.74, 0.52, 0.79).
