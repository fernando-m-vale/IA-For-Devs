# Relatório da consulta — `consulta_03_fadiga_normal`

> Consulta encenada: o autor leu os dois papéis a partir de um roteiro. Demonstração do pipeline, sem valor clínico.

**Alerta: NENHUM** (esperado no gabarito: alerta)

- nenhuma regra disparou

## Transcrição por turno (WER da gravação: 10.0%)

| # | papel | início (s) | transcrição (Azure STT) | WER do turno |
|---|---|---|---|---|
| 1 | médico | 0.8 | Olá, como a senhora tem se sentido desde o último ciclo de quimioterapia? | 8% |
| 2 | paciente | 6.8 | Muito cansada, doutora. Oo cansaço que não passa nem dormindo. Faz uns 3 dias que mal consigo sair da cama. | 15% |
| 3 | médico | 13.2 | Está conseguindo se alimentar? | 0% |
| 4 | paciente | 15.6 | Pouco tem enjoo. Quase todo dia estou tomando ondacetrona 8 miligramas quando o enjoo vem, mas ajuda pouco. Acho que perdi uns 3 kg. | 8% |
| 5 | médico | 25.2 | E outras tusababi, a senhora fez a aplicação na data certa? | 18% |
| 6 | paciente | 29.7 | Fiz sim, mas ando com o coração em acelerado, principalmente à noite, e as pernas estão um pouco inchadas. | 5% |
| 7 | médico | 36.1 | Isso é importante, vamos antecipar seu ecocardiograma? | 12% |
| 8 | paciente | 39.6 | Está bem, só queria voltar a ter um pouco mais de energia. | 9% |

## Entidades (Text Analytics for Health, turnos do paciente)

| texto | categoria | conceito normalizado (UMLS) | asserção |
|---|---|---|---|
| Muito | ConditionQualifier |   |  |
| cansada | SymptomOrSign |   |  |
| doutora | HealthcareProfession |   |  |
| cansaço | SymptomOrSign | Fatigue C0015672 |  |
| dormindo | SymptomOrSign |   | negative |
| 3 dias | Time |   |  |
| mal | SymptomOrSign | MKL/Myocardin-Like Protein 1 C3273341 |  |
| consigo sair da cama | SymptomOrSign |   |  |
| Pouco | ConditionQualifier |   |  |
| enjoo | SymptomOrSign | Nausea C0027497 |  |
| todo dia | Frequency |   |  |
| ondacetrona | MedicationName |   |  |
| 8 miligramas | Dosage |   |  |
| enjoo | SymptomOrSign | Nausea C0027497 |  |
| perdi | SymptomOrSign |   |  |
| 3 | MeasurementValue |   |  |
| kg | MeasurementUnit |   |  |
| coração em acelerado | SymptomOrSign |   |  |
| pernas | BodyStructure |   |  |
| um pouco | SymptomOrSign |   |  |
| inchadas | SymptomOrSign |   |  |
| Está bem | SymptomOrSign |   |  |
| um pouco mais de energia | SymptomOrSign |   |  |

### Comparação com o gabarito

| escopo | entidades clínicas | corretas | precisão | itens | achados | recall |
|---|---|---|---|---|---|---|
| turnos do paciente | 16 | 9 | 0.56 | 8 | 6 | 0.75 |
| consulta inteira (pares M+P) | 18 | 10 | 0.56 | 11 | 8 | 0.73 |

- turnos do paciente — faltaram: ondansetrona, se necessário; sobraram: Está bem, consigo sair da cama, dormindo, mal, ondacetrona, todo dia, um pouco

- consulta inteira (pares M+P) — faltaram: ondansetrona, se necessário, trastuzumabe; sobraram: Está bem, conseguindo se alimentar, consigo sair da cama, dormindo, mal, ondacetrona, todo dia, um pouco

## Sentimento (esperado: negativo)

Geral (turnos do paciente juntos): **mixed** (pos 0.19, neu 0.07, neg 0.74) — NÃO confere

| turno do paciente | sentimento | pos | neu | neg |
|---|---|---|---|---|
| 2 | negative | 0.00 | 0.13 | 0.87 |
| 4 | negative | 0.12 | 0.15 | 0.73 |
| 6 | neutral | 0.04 | 0.89 | 0.06 |
| 8 | positive | 0.76 | 0.23 | 0.01 |

## Medidas vocais (só trechos do paciente)

4 turnos, 22.4 s de fala. Referência: — (esta gravação é referência).

| medida | valor |
|---|---|
| taxa de fala | 6.04 |
| proporção de pausas | 0.08 |
| pausa média | 0.29 |
| variação de F0 | 3.27 |
| F0 mediana (Hz, extra) | 139.32 |
| intensidade (dB, extra) | 53.43 |

Modelo do TORGO (demonstração; treinado em inglês, sílabas contadas por heurística): P(disartria) média nos turnos = 0.10 (turnos: 0.11, 0.15, 0.12, 0.03).
