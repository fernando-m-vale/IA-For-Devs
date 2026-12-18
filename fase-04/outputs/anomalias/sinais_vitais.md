# Anomalias em sinais vitais (MIMIC-IV Demo)

Gerado por `src/anomalias_vitais.py`. Séries horárias por estadia de UTI; detectores causais e incrementais (`src/anomalias.py`). Separação por paciente: treino 66 estadias (50 pacientes), validação 34 estadias (25 pacientes), teste 40 estadias (25 pacientes).

## Cobertura dos componentes do NEWS2 (% das horas com valor vigente)

| index | % das horas |
|---|---|
| FR | 99.0 |
| SpO2 | 98.5 |
| O2 | 94.4 |
| PAS | 96.2 |
| FC | 98.7 |
| consciência | 94.4 |
| Temp | 96.7 |
| não alerta | 56.7 |
| O2 suplementar | 74.3 |

## Limiares escolhidos na validação

Critério: maior recall médio com ≤ 1 falso alarme por paciente-dia na validação. Escolhidos: NEWS2 a partir do nível **alto**, |z| ≥ **5**, Isolation Forest ≥ percentil **97.5** das horas de treino.

| camada | limiar | recall | falsos alarmes / paciente-dia | atraso_mediano_h | escolhido |
|---|---|---|---|---|---|
| NEWS2 | médio | 0.622 | 3.738 | 1.000 | False |
| NEWS2 | alto | 0.495 | 2.520 | 1.000 | True |
| z | 3.000 | 0.838 | 2.699 | 0.000 | False |
| z | 4.000 | 0.703 | 1.659 | 0.500 | False |
| z | 5.000 | 0.523 | 0.902 | 0.000 | True |
| z | 6.000 | 0.441 | 0.585 | 0.000 | False |
| IF | 97.500 | 0.459 | 0.585 | 2.000 | True |
| IF | 99.000 | 0.270 | 0.337 | 3.000 | False |
| IF | 99.500 | 0.135 | 0.241 | 4.000 | False |
| IF | 99.900 | 0.036 | 0.021 | 1.500 | False |

## Avaliação A — teste (anomalias injetadas)

113 injeções em 40 estadias de teste (uma de cada tipo por estadia, depois de 36 h). Detecção = alarme (borda de subida) entre o início e o fim da anomalia. `acaso` = fração das mesmas janelas com alarme na estadia SEM injeção. Falsos alarmes = todos os alarmes nas estadias de teste sem injeção, por paciente-dia (limite superior: inclui eventos reais).

| camada | recall | acaso | atraso_mediano_h | falsos alarmes / paciente-dia |
|---|---|---|---|---|
| NEWS2 | 0.62 | 0.50 | 1.00 | 2.33 |
| z | 0.56 | 0.27 | 0.00 | 0.96 |
| IF | 0.39 | 0.19 | 3.00 | 0.56 |
| qualquer | 0.90 | 0.62 | 0.50 | 3.46 |
| 2 camadas | 0.67 | 0.28 | 1.00 | 1.10 |

### Recall por tipo de anomalia

| tipo | NEWS2 | z | IF | qualquer | 2 camadas | n |
|---|---|---|---|---|---|---|
| deriva lenta da PA | 0.81 | 0.57 | 0.57 | 1.00 | 0.76 | 21 |
| febre | 0.55 | 0.23 | 0.64 | 0.91 | 0.50 | 22 |
| hipotensão | 0.57 | 0.39 | 0.30 | 0.78 | 0.48 | 23 |
| queda de SpO2 | 0.71 | 0.83 | 0.29 | 0.96 | 0.92 | 24 |
| taquicardia | 0.48 | 0.74 | 0.17 | 0.87 | 0.70 | 23 |

### Atraso mediano (h) por tipo

| tipo | NEWS2 | z | IF | qualquer | 2 camadas |
|---|---|---|---|---|---|
| deriva lenta da PA | 2.0 | 11.0 | 15.5 | 3.0 | 11.0 |
| febre | 2.0 | 4.0 | 3.0 | 2.0 | 3.0 |
| hipotensão | 1.0 | 1.0 | 0.0 | 1.0 | 1.0 |
| queda de SpO2 | 0.0 | 0.0 | 1.0 | 0.0 | 0.0 |
| taquicardia | 1.0 | 0.0 | 0.5 | 0.0 | 0.0 |

## Avaliação B — exploratória (dados reais)

Início de vasopressor (sem vasopressor nas 6 h anteriores) ou antibiótico IV novo (`inputevents`) nas 6 h seguintes a um alarme, contra a fração de todas as horas seguidas de um início. Total de inícios: 83 de vasopressor e 231 de antibiótico. Amostra pequena; sem ajuste para gravidade de base.

| camada | desfecho | estadias | alarmes | seguidos em 6 h | % após alarme | % basal (todas as horas) | razão |
|---|---|---|---|---|---|---|---|
| NEWS2 | vasopressor | 140 | 1211 | 36 | 2.97 | 2.41 | 1.24 |
| NEWS2 | antibiótico | 140 | 1211 | 112 | 9.25 | 7.68 | 1.20 |
| NEWS2 | qualquer um | 140 | 1211 | 141 | 11.64 | 9.72 | 1.20 |
| z | vasopressor | 140 | 454 | 19 | 4.19 | 2.41 | 1.74 |
| z | antibiótico | 140 | 454 | 27 | 5.95 | 7.68 | 0.77 |
| z | qualquer um | 140 | 454 | 44 | 9.69 | 9.72 | 1.00 |
| IF | vasopressor | 74 | 185 | 1 | 0.54 | 2.07 | 0.26 |
| IF | antibiótico | 74 | 185 | 16 | 8.65 | 7.33 | 1.18 |
| IF | qualquer um | 74 | 185 | 17 | 9.19 | 9.08 | 1.01 |
| qualquer | vasopressor | 74 | 1142 | 32 | 2.80 | 2.07 | 1.35 |
| qualquer | antibiótico | 74 | 1142 | 95 | 8.32 | 7.33 | 1.13 |
| qualquer | qualquer um | 74 | 1142 | 122 | 10.68 | 9.08 | 1.18 |
| 2 camadas | vasopressor | 74 | 325 | 9 | 2.77 | 2.07 | 1.34 |
| 2 camadas | antibiótico | 74 | 325 | 21 | 6.46 | 7.33 | 0.88 |
| 2 camadas | qualquer um | 74 | 325 | 30 | 9.23 | 9.08 | 1.02 |

## Figuras

![exemplo_hipotensao.png](exemplo_hipotensao.png)

![exemplo_deriva_pa.png](exemplo_deriva_pa.png)

![exemplo_real.png](exemplo_real.png)
