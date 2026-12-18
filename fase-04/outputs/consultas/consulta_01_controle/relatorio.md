# Relatório da consulta — `consulta_01_controle`

> Consulta encenada: o autor leu os dois papéis a partir de um roteiro. Demonstração do pipeline, sem valor clínico.

**Alerta: NENHUM** (esperado no gabarito: nenhum)

- nenhuma regra disparou

## Transcrição por turno (WER da gravação: 9.0%)

| # | papel | início (s) | transcrição (Azure STT) | WER do turno |
|---|---|---|---|---|
| 1 | médico | 1.5 | Bom dia, o que trouxe o senhor aqui hoje? | 0% |
| 2 | paciente | 4.7 | Bom dia, doutor. Estou com uma dor nas costas, na região lombar, há uns 5 dias. Começou depois que carreguei umas caixas pesadas da mudança. | 4% |
| 3 | médico | 13.4 | Adorece para a perna, formigamento, fraqueza. | 38% |
| 4 | paciente | 17.2 | Não só fica nas costas. Pior é quando eu abaixo, mas melhora com o repouso. Tomei dipirona, 500 miligramas, 2 vezes ao dia e ajudou um pouco. | 20% |
| 5 | médico | 27.3 | Febre, perda de peso, alguma alteração paulinar? | 25% |
| 6 | paciente | 31.9 | Nada disso. Estou dormindo bem e comendo normal. É só essa dor chata mesmo. | 0% |
| 7 | médico | 38.1 | Pelo exame, parece uma distensão muscular. Vamos manter a dipirona, fazer compressa morna e alongamentos leves. Se a dor descer para a perna ou aparecer fraqueza, o senhor volta antes. | 0% |
| 8 | paciente | 49.3 | Combinado, doutor, obrigado. | 0% |

## Entidades (Text Analytics for Health, turnos do paciente)

| texto | categoria | conceito normalizado (UMLS) | asserção |
|---|---|---|---|
| doutor | HealthcareProfession |   |  |
| dor nas costas | SymptomOrSign | Back Pain C0004604 |  |
| região lombar | BodyStructure | Lumbar Region C0024090 |  |
| 5 dias | Time |   |  |
| costas | SymptomOrSign | Back C0004600 |  |
| Pior | Course |   | conditional |
| melhora | Course |   | conditional |
| dipirona | MedicationName | dipyrone C0012586 |  |
| 500 miligramas | Dosage |   |  |
| 2 vezes ao dia | Frequency |   |  |
| dormindo bem | SymptomOrSign |   |  |
| comendo normal | SymptomOrSign |   |  |
| dor chata | SymptomOrSign |   |  |
| doutor | HealthcareProfession |   |  |

### Comparação com o gabarito

| escopo | entidades clínicas | corretas | precisão | itens | achados | recall |
|---|---|---|---|---|---|---|
| turnos do paciente | 8 | 6 | 0.75 | 4 | 4 | 1.00 |
| consulta inteira (pares M+P) | 19 | 15 | 0.79 | 11 | 10 | 0.91 |

- turnos do paciente — faltaram: nada; sobraram: comendo normal, costas

- consulta inteira (pares M+P) — faltaram: alteração urinária; sobraram: alteração paulinar, comendo normal, costas, exame

### Negação

| sintoma negado no roteiro | entidade encontrada | marcada como negada? |
|---|---|---|
| irradiação para a perna | — | — |
| formigamento | formigamento | não |
| fraqueza | fraqueza | não |
| febre | Febre | não |
| perda de peso | perda de peso | não |
| alteração urinária | — | — |

## Sentimento (esperado: neutro ou levemente positivo)

Geral (turnos do paciente juntos): **mixed** (pos 0.44, neu 0.06, neg 0.50) — NÃO confere

| turno do paciente | sentimento | pos | neu | neg |
|---|---|---|---|---|
| 2 | mixed | 0.33 | 0.00 | 0.66 |
| 4 | mixed | 0.38 | 0.12 | 0.50 |
| 6 | mixed | 0.49 | 0.01 | 0.50 |
| 8 | positive | 1.00 | 0.00 | 0.00 |

## Medidas vocais (só trechos do paciente)

4 turnos, 23.8 s de fala. Referência: média de consulta_02_dispneia_normal, consulta_03_fadiga_normal (outro texto, voz normal).

| medida | paciente | referência | diferença | fora do limiar |
|---|---|---|---|---|
| taxa de fala | 5.33 | 5.64 | -6% | não |
| proporção de pausas | 0.10 | 0.06 | +59% | não |
| pausa média | 0.30 | 0.27 | +12% | não |
| variação de F0 | 3.15 | 3.08 | +2% | não |
| F0 mediana (Hz, extra) | 116.63 | 133.30 | -13% |  |
| intensidade (dB, extra) | 50.04 | 54.14 | -4.1 dB |  |

Sinal vocal **sem alteração** (regra: ≥ 2 das 4 medidas fora do limiar).

Modelo do TORGO (demonstração; treinado em inglês, sílabas contadas por heurística): P(disartria) média nos turnos = 0.19 (turnos: 0.18, 0.26, 0.25, 0.06).
