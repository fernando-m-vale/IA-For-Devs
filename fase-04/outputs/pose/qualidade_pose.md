# Qualidade da pose (YOLOv8n-pose vs mocap, REHAB24-6, câmera horizontal)

64,485 quadros (15 FPS, só trechos de repetição) em 65 vídeos; 823 quadros de repetições com mocap errôneo ficam fora das métricas. Erro nas 12 articulações com equivalente no mocap.

## Por exercício e luz

| exercicio | luz | quadros | sem paciente (%) | erro mediano (px) | erro médio (px) | erro / tronco (%) | PCK@0.2 (%) |
|---|---|---|---|---|---|---|---|
| 1 | apagada | 5,513 | 0.0 | 20.1 | 22.0 | 9.5 | 93.0 |
| 1 | acesa | 8,253 | 0.0 | 18.5 | 18.9 | 10.1 | 91.6 |
| 2 | apagada | 6,463 | 0.0 | 19.9 | 21.9 | 9.1 | 95.2 |
| 2 | acesa | 10,405 | 0.0 | 18.7 | 19.3 | 9.7 | 93.3 |
| 3 | apagada | 1,307 | 0.0 | 40.4 | 42.0 | 19.2 | 64.7 |
| 3 | acesa | 4,141 | 0.0 | 34.6 | 35.5 | 17.9 | 68.2 |
| 4 | apagada | 3,551 | 0.0 | 24.4 | 30.3 | 11.8 | 84.5 |
| 4 | acesa | 5,662 | 0.0 | 22.0 | 24.9 | 11.9 | 85.6 |
| 5 | apagada | 963 | 0.0 | 28.9 | 30.6 | 12.6 | 83.3 |
| 5 | acesa | 7,882 | 0.0 | 24.1 | 25.9 | 13.0 | 82.1 |
| 6 | apagada | 2,402 | 0.0 | 22.2 | 23.4 | 10.6 | 91.4 |
| 6 | acesa | 7,120 | 0.0 | 21.0 | 22.3 | 11.8 | 86.9 |

## Por exercício

| exercicio | quadros | sem paciente (%) | erro mediano (px) | erro médio (px) | erro / tronco (%) | PCK@0.2 (%) |
|---|---|---|---|---|---|---|
| 1 | 13,766 | 0.0 | 19.2 | 20.2 | 9.8 | 92.2 |
| 2 | 16,868 | 0.0 | 19.1 | 20.3 | 9.5 | 94.1 |
| 3 | 5,448 | 0.0 | 35.7 | 37.1 | 18.2 | 67.4 |
| 4 | 9,213 | 0.0 | 22.6 | 27.0 | 11.8 | 85.2 |
| 5 | 8,845 | 0.0 | 24.7 | 26.5 | 13.0 | 82.2 |
| 6 | 9,522 | 0.0 | 21.2 | 22.6 | 11.5 | 88.0 |

## Por luz

| luz | quadros | sem paciente (%) | erro mediano (px) | erro médio (px) | erro / tronco (%) | PCK@0.2 (%) |
|---|---|---|---|---|---|---|
| apagada | 20,199 | 0.0 | 22.2 | 25.3 | 10.2 | 89.7 |
| acesa | 43,463 | 0.0 | 21.0 | 23.2 | 11.2 | 86.5 |

## Por pessoa extra na câmera (0 nenhuma … 3 grande parte)

| pessoa_extra | quadros | sem paciente (%) | erro mediano (px) | erro médio (px) | erro / tronco (%) | PCK@0.2 (%) |
|---|---|---|---|---|---|---|
| 0 | 39,764 | 0.0 | 21.4 | 23.9 | 11.0 | 87.3 |
| 1 | 8,020 | 0.0 | 21.0 | 22.9 | 10.9 | 89.1 |
| 2 | 12,611 | 0.0 | 21.1 | 23.7 | 10.9 | 87.4 |
| 3 | 3,267 | 0.0 | 22.8 | 26.2 | 11.3 | 86.7 |

## Por orientação em relação à câmera

| orientacao | quadros | sem paciente (%) | erro mediano (px) | erro médio (px) | erro / tronco (%) | PCK@0.2 (%) |
|---|---|---|---|---|---|---|
| front | 31,132 | 0.0 | 18.8 | 20.0 | 9.6 | 92.5 |
| half-profile | 27,082 | 0.0 | 24.0 | 25.7 | 11.9 | 85.9 |
| profile | 5,448 | 0.0 | 35.7 | 37.1 | 18.2 | 67.4 |

## Por articulação

| articulação | erro mediano (px) | PCK@0.2 (%) |
|---|---|---|
| ombro_e | 13.9 | 93.4 |
| ombro_d | 13.5 | 97.3 |
| cotovelo_e | 16.0 | 85.1 |
| cotovelo_d | 21.4 | 85.5 |
| punho_e | 23.6 | 84.4 |
| punho_d | 24.2 | 87.5 |
| quadril_e | 32.8 | 71.3 |
| quadril_d | 29.6 | 79.1 |
| joelho_e | 13.8 | 91.4 |
| joelho_d | 16.2 | 91.3 |
| tornozelo_e | 14.8 | 89.5 |
| tornozelo_d | 18.7 | 94.8 |

## Seleção do paciente

| medida | valor |
|---|---|
| quadros sem nenhuma detecção | 0 (0.00%) |
| quadros com > 1 pessoa | 45,408 (70.4%) |
| seleção pelo mocap | 64,485 |
| seleção pela maior caixa central (sem mocap válido) | 0 |
| tronco mediano no mocap (px) | 199 |

## UR Fall

| tipo | sequências | quadros | sem pessoa (%) | > 1 pessoa (%) |
|---|---|---|---|---|
| adl | 40 | 8941 | 16.1 | 0.6 |
| fall | 30 | 2995 | 7.3 | 6.2 |

Quadros sem pessoa por rótulo dos autores (−1 em pé/sentado, 0 caindo, 1 no chão): -1: 5.5%, 0: 5.4%, 1: 34.3%

Objetos (1 FPS, conf ≥ 0,25): bed em 19 sequências, chair em 58 sequências, couch em 18 sequências

## Tempo de processamento (CPU)

| etapa | quadros | tempo | ms/quadro |
|---|---|---|---|
| REHAB24-6 (pose, 15 FPS) | 64,485 | 3.08 h | 172.1 |
| UR Fall (pose todos os quadros + objetos 1 FPS) | 11,936 | 0.47 h | 141.9 |

## Quadros de exemplo

- luz_acesa: `outputs/pose/exemplo_luz_acesa.jpg` (PM_028, quadro 735, Ex5, 1 pessoa(s) detectada(s), seleção por mocap)

- luz_apagada: `outputs/pose/exemplo_luz_apagada.jpg` (PM_003, quadro 176, Ex2, 1 pessoa(s) detectada(s), seleção por mocap)

- operador_presente: `outputs/pose/exemplo_operador_presente.jpg` (PM_119, quadro 504, Ex3, 3 pessoa(s) detectada(s), seleção por mocap)

Esqueleto azul: pessoa escolhida; cruzes laranja: mocap; caixas cinza: outras detecções.
