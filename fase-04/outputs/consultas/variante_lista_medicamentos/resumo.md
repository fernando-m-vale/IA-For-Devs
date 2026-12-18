# Consultas encenadas: resumo do pipeline de áudio

Gerado por `src/consultas.py`. O autor leu os dois papéis dos roteiros de `reports/roteiros_consultas.md`; as gravações ficam fora do git. Demonstração, sem valor clínico.

**Variante:** Speech to Text com lista de frases (phrase list) de 40 medicamentos comuns, que inclui os 7 dos roteiros (otimista).

## Transcrição (Azure Speech to Text pt-BR) — WER contra o roteiro

Números por extenso convertidos para algarismos nos dois lados; pontuação e maiúsculas ignoradas.

| gravação | duração (s) | palavras_roteiro | substituições | remoções | inserções | WER | WER paciente |
|---|---|---|---|---|---|---|---|
| consulta_01_controle | 51.669 | 122 | 6 | 3 | 2 | 0.090 | 0.090 |
| consulta_02_dispneia | 57.131 | 100 | 6 | 1 | 1 | 0.080 | 0.076 |
| consulta_02_dispneia_normal | 44.245 | 100 | 3 | 1 | 4 | 0.080 | 0.106 |
| consulta_03_fadiga | 57.600 | 110 | 8 | 3 | 2 | 0.118 | 0.135 |
| consulta_03_fadiga_normal | 42.688 | 110 | 8 | 1 | 2 | 0.100 | 0.095 |
| consulta_04_dor_toracica | 30.848 | 90 | 13 | 3 | 1 | 0.189 | 0.233 |

## Entidades (Text Analytics for Health) contra o gabarito

Escopo `paciente`: só turnos do paciente e itens ditos por ele. Escopo `consulta inteira`: pares pergunta do médico + resposta do paciente, todos os itens (inclusive os acrescentados ao gabarito, marcados no código). Precisão sobre entidades das categorias sintoma, diagnóstico, medicamento, dose, frequência e exame.

| gravação | escopo | entidades | corretas | precisão | itens | achados | recall | faltaram |
|---|---|---|---|---|---|---|---|---|
| consulta_01_controle | paciente | 8 | 6 | 0.75 | 4 | 4 | 1.00 |  |
| consulta_01_controle | consulta inteira | 19 | 15 | 0.79 | 11 | 10 | 0.91 | alteração urinária |
| consulta_02_dispneia | paciente | 11 | 8 | 0.73 | 9 | 8 | 0.89 | hipertensão ("pressão") |
| consulta_02_dispneia | consulta inteira | 18 | 12 | 0.67 | 11 | 10 | 0.91 | hipertensão ("pressão") |
| consulta_02_dispneia_normal | paciente | 11 | 9 | 0.82 | 9 | 9 | 1.00 |  |
| consulta_02_dispneia_normal | consulta inteira | 17 | 13 | 0.76 | 11 | 11 | 1.00 |  |
| consulta_03_fadiga | paciente | 13 | 8 | 0.62 | 8 | 6 | 0.75 | ondansetrona; se necessário |
| consulta_03_fadiga | consulta inteira | 16 | 10 | 0.62 | 11 | 9 | 0.82 | ondansetrona; se necessário |
| consulta_03_fadiga_normal | paciente | 16 | 9 | 0.56 | 8 | 6 | 0.75 | ondansetrona; se necessário |
| consulta_03_fadiga_normal | consulta inteira | 18 | 10 | 0.56 | 11 | 8 | 0.73 | ondansetrona; se necessário; trastuzumabe |
| consulta_04_dor_toracica | paciente | 13 | 8 | 0.62 | 12 | 8 | 0.67 | sudorese fria; infarto (pai); 2× ao dia; AAS |
| consulta_04_dor_toracica | consulta inteira | 16 | 11 | 0.69 | 13 | 10 | 0.77 | infarto (pai); 2× ao dia; AAS |

### Negação

| gravação | item | entidade | negado |
|---|---|---|---|
| consulta_01_controle | irradiação para a perna | nan | — |
| consulta_01_controle | formigamento | formigamento | não |
| consulta_01_controle | fraqueza | fraqueza | não |
| consulta_01_controle | febre | Febre | não |
| consulta_01_controle | perda de peso | perda de peso | não |
| consulta_01_controle | alteração urinária | nan | — |
| consulta_02_dispneia | dor no peito (negada) | Dor no | sim |
| consulta_02_dispneia_normal | dor no peito (negada) | Dor | não |

## Sentimento (turnos do paciente)

| gravação | esperado | geral | neg | neu | pos | por turno | confere |
|---|---|---|---|---|---|---|---|
| consulta_01_controle | neutro ou levemente positivo | mixed | 0.50 | 0.06 | 0.44 | mix mix mix pos | não |
| consulta_02_dispneia | negativo (medo) | negative | 0.91 | 0.09 | 0.00 | neg neg neu neg | sim |
| consulta_02_dispneia_normal | negativo (medo) | negative | 0.89 | 0.11 | 0.00 | neg neg neu neg | sim |
| consulta_03_fadiga | negativo | negative | 0.97 | 0.03 | 0.00 | neg neg neu neu | sim |
| consulta_03_fadiga_normal | negativo | mixed | 0.74 | 0.07 | 0.19 | neg neg neu pos | não |
| consulta_04_dor_toracica | muito negativo (medo e ansiedade) | negative | 0.98 | 0.02 | 0.00 | neg neg neg | sim |

## Medidas vocais do paciente

| gravação | taxa_silabas_s | prop_pausas | pausa_media_s | f0_var_st | f0_mediana_hz | intensidade_db | P(disartria) TORGO | alterado vs ref. | fora do limiar |
|---|---|---|---|---|---|---|---|---|---|
| consulta_01_controle | 5.33 | 0.10 | 0.30 | 3.15 | 116.63 | 50.04 | 0.19 | não |  |
| consulta_02_dispneia | 3.49 | 0.22 | 0.39 | 2.46 | 114.74 | 44.39 | 0.67 | sim | taxa de fala 33% menor; proporção de pausas 0.22 vs 0.05; pausa média 0.39 vs 0.25 |
| consulta_02_dispneia_normal | 5.25 | 0.05 | 0.25 | 2.88 | 127.29 | 54.85 | 0.23 | — |  |
| consulta_03_fadiga | 3.81 | 0.18 | 0.51 | 3.05 | 104.59 | 44.36 | 0.65 | sim | taxa de fala 37% menor; proporção de pausas 0.18 vs 0.08; pausa média 0.51 vs 0.29 |
| consulta_03_fadiga_normal | 6.04 | 0.08 | 0.29 | 3.27 | 139.32 | 53.43 | 0.10 | — |  |
| consulta_04_dor_toracica | 6.72 | 0.07 | 0.34 | 2.54 | 124.33 | 55.77 | 0.08 | não | taxa de fala 21% maior |

### Pares (mesmo texto, voz alterada × normal)

| par | medida | alterada | normal | diferença |
|---|---|---|---|---|
| consulta_02_dispneia | taxa de fala | 3.49 | 5.25 | -33% |
| consulta_02_dispneia | proporção de pausas | 0.22 | 0.05 | +333% |
| consulta_02_dispneia | pausa média | 0.39 | 0.25 | +54% |
| consulta_02_dispneia | variação de F0 | 2.46 | 2.88 | -15% |
| consulta_02_dispneia | F0 mediana (Hz, extra) | 114.74 | 127.29 | -10% |
| consulta_02_dispneia | intensidade (dB, extra) | 44.39 | 54.85 | -10.5 dB |
| consulta_03_fadiga | taxa de fala | 3.81 | 6.04 | -37% |
| consulta_03_fadiga | proporção de pausas | 0.18 | 0.08 | +132% |
| consulta_03_fadiga | pausa média | 0.51 | 0.29 | +77% |
| consulta_03_fadiga | variação de F0 | 3.05 | 3.27 | -7% |
| consulta_03_fadiga | F0 mediana (Hz, extra) | 104.59 | 139.32 | -25% |
| consulta_03_fadiga | intensidade (dB, extra) | 44.36 | 53.43 | -9.1 dB |

## Alertas

| gravação | esperado | nível | regras | reforço vocal | confere |
|---|---|---|---|---|---|
| consulta_01_controle | nenhum | nenhum | — | — | sim |
| consulta_02_dispneia | alerta | alerta | dispneia + febre: dispneia (falta de ar) e febre (febre) relatadas pelo paciente | sinal vocal alterado vs. referência: taxa de fala 33% menor; proporção de pausas 0.22 vs 0.05; pausa média 0.39 vs 0.25 | sim |
| consulta_02_dispneia_normal | alerta | alerta | dispneia + febre: dispneia (falta de ar) e febre (febre) relatadas pelo paciente | — | sim |
| consulta_03_fadiga | alerta | alerta | possível cardiotoxicidade (Fase 3): inchadas, meio acelerado em uso de trastuzumabe | sinal vocal alterado vs. referência: taxa de fala 37% menor; proporção de pausas 0.18 vs 0.08; pausa média 0.51 vs 0.29 | sim |
| consulta_03_fadiga_normal | alerta | nenhum | — | — | não |
| consulta_04_dor_toracica | urgente | urgente | dor torácica com irradiação ou sudorese: dor torácica (dor + local: peito); irradiação: braço | — | sim |
