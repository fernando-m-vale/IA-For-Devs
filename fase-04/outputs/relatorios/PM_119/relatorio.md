# Relatório de vídeo: PM_119 (REHAB24-6, Ex3, pessoa 9)

Modelo: Random Forest por exercício, treinado sem esta pessoa (LOSO); limiar 0,5.

11 repetições, 11 avaliadas; previstas incorretas: 11; incorretas segundo o fisioterapeuta: 6; concordância com o fisioterapeuta: 55%.

| rep | quadros | luz | previsto | P(incorreta) | fisioterapeuta | 3 maiores desvios |
|---|---|---|---|---|---|---|
| 1 | 180–260 | acesa | **incorreta** (diverge) | 0.72 | correta | ângulo mínimo do ombro D 4,4 desvios acima do padrão; amplitude do cotovelo D 3,0 desvios abaixo do padrão; ângulo mínimo do cotovelo D 2,2 desvios acima do padrão |
| 2 | 261–340 | acesa | **incorreta** (diverge) | 0.61 | correta | ângulo mínimo do ombro D 4,6 desvios acima do padrão; velocidade de pico do joelho E 3,1 desvios acima do padrão; amplitude do cotovelo D 2,5 desvios abaixo do padrão |
| 3 | 341–425 | acesa | **incorreta** (diverge) | 0.57 | correta | velocidade de pico do joelho E 3,3 desvios acima do padrão; ângulo mínimo do ombro D 2,6 desvios acima do padrão; amplitude do cotovelo D 2,5 desvios abaixo do padrão |
| 4 | 426–506 | acesa | **incorreta** (diverge) | 0.63 | correta | ângulo mínimo do ombro D 3,0 desvios acima do padrão; irregularidade (jerk) do joelho E 2,4 desvios abaixo do padrão; irregularidade (jerk) do ombro E 2,3 desvios abaixo do padrão |
| 5 | 507–590 | acesa | **incorreta** (diverge) | 0.55 | correta | ângulo mínimo do ombro D 3,9 desvios acima do padrão; amplitude do cotovelo D 2,0 desvios abaixo do padrão; ângulo mínimo do cotovelo D 1,9 desvios acima do padrão |
| 6 | 915–972 | acesa | incorreta | 0.89 | incorreta | amplitude do joelho D mais de 10 desvios acima do padrão; amplitude do joelho E 8,0 desvios acima do padrão; velocidade de pico do quadril E 7,9 desvios acima do padrão |
| 7 | 973–1035 | acesa | incorreta | 0.94 | incorreta | amplitude do joelho D 7,2 desvios acima do padrão; velocidade de pico do joelho D 6,3 desvios acima do padrão; ângulo mínimo do ombro D 5,3 desvios acima do padrão |
| 8 | 1050–1120 | acesa | incorreta | 0.91 | incorreta | ângulo mínimo do ombro D 5,5 desvios acima do padrão; ângulo mínimo do ombro E 4,8 desvios acima do padrão; ângulo máximo do ombro D 4,5 desvios acima do padrão |
| 9 | 1121–1195 | acesa | incorreta | 0.92 | incorreta | ângulo mínimo do ombro D 5,7 desvios acima do padrão; ângulo mínimo do ombro E 4,4 desvios acima do padrão; ângulo máximo do ombro D 3,9 desvios acima do padrão |
| 10 | 1196–1275 | acesa | incorreta | 0.93 | incorreta | ângulo mínimo do ombro D 6,5 desvios acima do padrão; ângulo mínimo do cotovelo D 4,9 desvios acima do padrão; amplitude do cotovelo D 4,4 desvios abaixo do padrão |
| 11 | 1276–1355 | acesa | incorreta | 0.89 | incorreta | velocidade de pico do cotovelo E mais de 10 desvios acima do padrão (provável artefato de keypoint); amplitude do joelho D mais de 10 desvios acima do padrão; amplitude do cotovelo D 7,8 desvios acima do padrão (provável artefato de keypoint) |

Repetição mais desviante (rep 6, quadro 943); rosto borrado:

![miniatura](miniatura.jpg)

Desvios = z-score robusto contra as repetições corretas do mesmo exercício e do mesmo lado feitas por outras pessoas. Um desvio que aparece em TODAS as repetições, inclusive nas corretas, é traço da pessoa, não erro. Velocidades fisicamente implausíveis aparecem como "provável artefato de keypoint".
