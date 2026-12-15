# Repetições do REHAB24-6: seleção, classificação e explicação

## 1. Seleção do paciente sem mocap

Regra: maior caixa mais central (área relativa × (1 − distância ao centro), normalizada pela melhor do quadro) + IoU com a caixa da pessoa escolhida no quadro anterior (até 10 quadros de distância). Concordância com a escolha feita pelo mocap:

| exercício | quadros | quadros com > 1 pessoa | mesma pessoa, todos (%) | mesma pessoa, com > 1 pessoa (%) | repetições | rep. 100% iguais (%) | rep. ≥ 90% iguais (%) |
|---|---|---|---|---|---|---|---|
| Ex1 | 13766 | 8970 | 100.0 | 99.9 | 178 | 99.4 | 100.0 |
| Ex2 | 16868 | 11578 | 100.0 | 100.0 | 208 | 100.0 | 100.0 |
| Ex3 | 6053 | 4028 | 100.0 | 100.0 | 107 | 100.0 | 100.0 |
| Ex4 | 9213 | 7157 | 99.8 | 99.8 | 210 | 98.6 | 99.5 |
| Ex5 | 8845 | 6961 | 100.0 | 100.0 | 174 | 100.0 | 100.0 |
| Ex6 | 9740 | 6714 | 100.0 | 100.0 | 195 | 100.0 | 100.0 |
| **todos** | 64485 | 45408 | 100.0 | 100.0 | 1072 | 99.6 | 99.9 |

## 2. Medidas por repetição

59 medidas iguais para todos os exercícios: por ângulo (ombro, cotovelo, quadril, joelho e inclinação do tronco, lados E/D) amplitude, mínimo, máximo, velocidade de pico e jerk adimensional (log10); assimetria E/D da amplitude de cada ângulo; altura máxima de cada punho acima do ombro e descida do quadril (em troncos); duração. Keypoints com conf < 0,3 interpolados, Savitzky-Golay (7 quadros, grau 2).

Descarte: repetição com > 25% dos pares (quadro, articulação) com conf < 0,3 ou < 5 quadros. Repetições com mocap errôneo saem de todas as comparações.

| exercício | total | descartadas | mocap errôneo | usadas |
|---|---|---|---|---|
| 1 | 178 | 0 | 0 | 178 |
| 2 | 208 | 0 | 0 | 208 |
| 3 | 107 | 0 | 11 | 96 |
| 4 | 210 | 0 | 0 | 210 |
| 5 | 174 | 0 | 0 | 174 |
| 6 | 195 | 0 | 4 | 191 |

Fração de keypoints com conf < 0,3 por repetição: mediana 0.0%, máximo 6.2%; por isso nenhuma repetição foi descartada por confiança.

## 3. Classificação (correta × incorreta), por exercício

Probabilidades fora da dobra, agrupadas; limiar 0,5; classe positiva = incorreta.

### Random Forest: KFold aleatório × LOSO (por pessoa) × teto com mocap

| exercício | AUC YOLO KFold | AUC YOLO LOSO | AUC mocap LOSO | acurácia bal. YOLO KFold | acurácia bal. YOLO LOSO | acurácia bal. mocap LOSO |
|---|---|---|---|---|---|---|
| Ex1 | 0.96 | 0.82 | 0.87 | 0.92 | 0.73 | 0.75 |
| Ex2 | 0.91 | 0.61 | 0.72 | 0.82 | 0.59 | 0.67 |
| Ex3 | 1.00 | 0.92 | 0.90 | 0.95 | 0.83 | 0.87 |
| Ex4 | 0.93 | 0.80 | 0.88 | 0.86 | 0.73 | 0.77 |
| Ex5 | 0.93 | 0.60 | 0.53 | 0.85 | 0.57 | 0.52 |
| Ex6 | 0.96 | 0.73 | 0.79 | 0.90 | 0.69 | 0.72 |

### Todas as combinações

| exercício | modelo | fonte | validação | pessoas | n | acurácia bal. | F1 incorreta | recall incorreta | AUC |
|---|---|---|---|---|---|---|---|---|---|
| Ex1 | RF | YOLO | KFold | 9 | 178 | 0.92 | 0.91 | 0.90 | 0.96 |
| Ex1 | RF | YOLO | LOSO | 9 | 178 | 0.73 | 0.73 | 0.76 | 0.82 |
| Ex1 | RF | mocap | LOSO | 9 | 178 | 0.75 | 0.76 | 0.81 | 0.87 |
| Ex1 | LR | YOLO | KFold | 9 | 178 | 0.89 | 0.89 | 0.89 | 0.94 |
| Ex1 | LR | YOLO | LOSO | 9 | 178 | 0.71 | 0.74 | 0.83 | 0.81 |
| Ex1 | LR | mocap | LOSO | 9 | 178 | 0.75 | 0.76 | 0.77 | 0.82 |
| Ex2 | RF | YOLO | KFold | 9 | 208 | 0.82 | 0.84 | 0.83 | 0.91 |
| Ex2 | RF | YOLO | LOSO | 9 | 208 | 0.59 | 0.64 | 0.66 | 0.61 |
| Ex2 | RF | mocap | LOSO | 9 | 208 | 0.67 | 0.71 | 0.73 | 0.72 |
| Ex2 | LR | YOLO | KFold | 9 | 208 | 0.74 | 0.75 | 0.71 | 0.84 |
| Ex2 | LR | YOLO | LOSO | 9 | 208 | 0.62 | 0.65 | 0.64 | 0.66 |
| Ex2 | LR | mocap | LOSO | 9 | 208 | 0.69 | 0.71 | 0.71 | 0.73 |
| Ex3 | RF | YOLO | KFold | 9 | 96 | 0.95 | 0.95 | 0.92 | 1.00 |
| Ex3 | RF | YOLO | LOSO | 9 | 96 | 0.83 | 0.83 | 0.80 | 0.92 |
| Ex3 | RF | mocap | LOSO | 9 | 96 | 0.87 | 0.88 | 0.90 | 0.90 |
| Ex3 | LR | YOLO | KFold | 9 | 96 | 0.93 | 0.93 | 0.90 | 0.96 |
| Ex3 | LR | YOLO | LOSO | 9 | 96 | 0.61 | 0.63 | 0.62 | 0.71 |
| Ex3 | LR | mocap | LOSO | 9 | 96 | 0.75 | 0.75 | 0.72 | 0.87 |
| Ex4 | RF | YOLO | KFold | 9 | 210 | 0.86 | 0.84 | 0.84 | 0.93 |
| Ex4 | RF | YOLO | LOSO | 9 | 210 | 0.73 | 0.68 | 0.63 | 0.80 |
| Ex4 | RF | mocap | LOSO | 9 | 210 | 0.77 | 0.73 | 0.70 | 0.88 |
| Ex4 | LR | YOLO | KFold | 9 | 210 | 0.82 | 0.80 | 0.81 | 0.88 |
| Ex4 | LR | YOLO | LOSO | 9 | 210 | 0.73 | 0.68 | 0.63 | 0.77 |
| Ex4 | LR | mocap | LOSO | 9 | 210 | 0.70 | 0.66 | 0.63 | 0.78 |
| Ex5 | RF | YOLO | KFold | 8 | 174 | 0.85 | 0.85 | 0.78 | 0.93 |
| Ex5 | RF | YOLO | LOSO | 8 | 174 | 0.57 | 0.65 | 0.70 | 0.60 |
| Ex5 | RF | mocap | LOSO | 8 | 174 | 0.52 | 0.63 | 0.70 | 0.53 |
| Ex5 | LR | YOLO | KFold | 8 | 174 | 0.71 | 0.73 | 0.70 | 0.77 |
| Ex5 | LR | YOLO | LOSO | 8 | 174 | 0.46 | 0.48 | 0.46 | 0.41 |
| Ex5 | LR | mocap | LOSO | 8 | 174 | 0.46 | 0.54 | 0.56 | 0.50 |
| Ex6 | RF | YOLO | KFold | 9 | 191 | 0.90 | 0.85 | 0.87 | 0.96 |
| Ex6 | RF | YOLO | LOSO | 9 | 191 | 0.69 | 0.58 | 0.56 | 0.73 |
| Ex6 | RF | mocap | LOSO | 9 | 191 | 0.72 | 0.62 | 0.64 | 0.79 |
| Ex6 | LR | YOLO | KFold | 9 | 191 | 0.88 | 0.83 | 0.89 | 0.93 |
| Ex6 | LR | YOLO | LOSO | 9 | 191 | 0.71 | 0.61 | 0.70 | 0.75 |
| Ex6 | LR | mocap | LOSO | 9 | 191 | 0.66 | 0.55 | 0.62 | 0.71 |

### Por luz (RF, YOLO, LOSO)

| exercício | luz | n | acurácia bal. | F1 incorreta | recall incorreta | AUC |
|---|---|---|---|---|---|---|
| Ex1 | acesa | 114 | 0.73 | 0.75 | 0.81 | 0.86 |
| Ex1 | apagada | 64 | 0.72 | 0.69 | 0.67 | 0.79 |
| Ex2 | acesa | 135 | 0.57 | 0.66 | 0.70 | 0.58 |
| Ex2 | apagada | 73 | 0.62 | 0.60 | 0.57 | 0.65 |
| Ex3 | acesa | 72 | 0.82 | 0.84 | 0.83 | 0.92 |
| Ex3 | apagada | 24 | 0.81 | 0.77 | 0.62 | 0.81 |
| Ex4 | acesa | 132 | 0.73 | 0.66 | 0.63 | 0.81 |
| Ex4 | apagada | 78 | 0.74 | 0.71 | 0.63 | 0.79 |
| Ex5 | acesa | 154 | 0.56 | 0.65 | 0.71 | 0.60 |
| Ex5 | apagada | 20 | 0.60 | 0.60 | 0.60 | 0.73 |
| Ex6 | acesa | 142 | 0.67 | 0.58 | 0.52 | 0.74 |
| Ex6 | apagada | 49 | 0.83 | 0.57 | 0.86 | 0.90 |

## 4. Explicação

z-score robusto (mediana e MAD) de cada medida contra as repetições CORRETAS do mesmo exercício e do mesmo lado (subtipo braço/perna D ou E) feitas por OUTRAS pessoas; a própria pessoa fica fora da referência. Piso do desvio: 25% do desvio-padrão da medida no exercício (evita z gigantes em articulações que quase não se movem nas corretas). As 3 maiores |z| viram frases; acima de 10 desvios o texto diz "mais de 10".

Maior |z| por repetição: mediana 4.7, p90 11.9; 16.8% das repetições têm algum desvio acima de 10. Velocidade angular de pico acima de 600°/s é fisicamente implausível nestes exercícios (troca E/D ou salto do keypoint): o desvio dessa articulação é marcado como "provável artefato de keypoint" (166 repetições).

Repetições mais desviantes:

- PM_039 rep 18 (Ex1, fisio: incorreta, P(incorreta) = 0.88): velocidade de pico do ombro E mais de 10 desvios acima do padrão (provável artefato de keypoint); amplitude do ombro E mais de 10 desvios acima do padrão (provável artefato de keypoint); amplitude do cotovelo E mais de 10 desvios acima do padrão (provável artefato de keypoint)
- PM_032 rep 17 (Ex1, fisio: incorreta, P(incorreta) = 0.70): velocidade de pico do cotovelo E mais de 10 desvios acima do padrão (provável artefato de keypoint); altura máxima do punho E mais de 10 desvios acima do padrão; amplitude do cotovelo E mais de 10 desvios acima do padrão (provável artefato de keypoint)
- PM_035 rep 10 (Ex4, fisio: incorreta, P(incorreta) = 0.66): velocidade de pico do cotovelo D mais de 10 desvios acima do padrão (provável artefato de keypoint); amplitude do cotovelo D mais de 10 desvios acima do padrão (provável artefato de keypoint); velocidade de pico do cotovelo E mais de 10 desvios acima do padrão (provável artefato de keypoint)
- PM_005 rep 15 (Ex4, fisio: incorreta, P(incorreta) = 0.87): velocidade de pico do ombro E mais de 10 desvios acima do padrão; amplitude do ombro E mais de 10 desvios acima do padrão; velocidade de pico da inclinação do tronco E mais de 10 desvios acima do padrão
- PM_035 rep 7 (Ex4, fisio: incorreta, P(incorreta) = 0.70): velocidade de pico do cotovelo E mais de 10 desvios acima do padrão (provável artefato de keypoint); velocidade de pico do cotovelo D mais de 10 desvios acima do padrão; amplitude do cotovelo E mais de 10 desvios acima do padrão (provável artefato de keypoint)

### Medidas mais importantes por exercício (permutation importance, queda da AUC na validação LOSO)

| posição | Ex1 | Ex2 | Ex3 | Ex4 | Ex5 | Ex6 |
|---|---|---|---|---|---|---|
| 1º | max_ombro_e (0.028) | vel_tronco_e (0.026) | min_quadril_d (0.043) | vel_ombro_e (0.017) | min_cotovelo_d (0.049) | desc_quadril (0.060) |
| 2º | amp_cotovelo_d (0.018) | min_tronco_d (0.020) | min_quadril_e (0.032) | amp_tronco_d (0.014) | amp_cotovelo_d (0.033) | alt_punho_d (0.025) |
| 3º | min_cotovelo_e (0.014) | vel_ombro_e (0.007) | max_cotovelo_e (0.032) | vel_tronco_e (0.011) | alt_punho_d (0.015) | jerk_cotovelo_d (0.018) |
| 4º | vel_cotovelo_d (0.014) | jerk_ombro_e (0.007) | min_cotovelo_e (0.018) | amp_tronco_e (0.009) | min_tronco_e (0.012) | amp_tronco_e (0.010) |
| 5º | vel_joelho_d (0.014) | vel_ombro_d (0.006) | amp_joelho_d (0.009) | max_tronco_d (0.008) | max_tronco_d (0.012) | max_tronco_e (0.009) |
