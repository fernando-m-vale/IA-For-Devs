# Relatório de vídeo: PM_101 (REHAB24-6, Ex1, pessoa 6)

Modelo: Random Forest por exercício, treinado sem esta pessoa (LOSO); limiar 0,5.

10 repetições, 10 avaliadas; previstas incorretas: 5; incorretas segundo o fisioterapeuta: 5; concordância com o fisioterapeuta: 100%.

| rep | quadros | luz | previsto | P(incorreta) | fisioterapeuta | 3 maiores desvios |
|---|---|---|---|---|---|---|
| 1 | 35–154 | acesa | correta | 0.20 | correta | altura máxima do punho E 7,2 desvios acima do padrão; assimetria E/D do cotovelo 5,1 desvios abaixo do padrão; amplitude do cotovelo E 4,4 desvios acima do padrão |
| 2 | 155–285 | acesa | correta | 0.18 | correta | ângulo mínimo do ombro E 3,1 desvios abaixo do padrão; velocidade de pico do cotovelo D 2,6 desvios acima do padrão; ângulo mínimo do ombro D 2,6 desvios abaixo do padrão |
| 3 | 286–409 | acesa | correta | 0.20 | correta | ângulo mínimo do ombro E 3,1 desvios abaixo do padrão; ângulo máximo do ombro E 2,5 desvios abaixo do padrão; ângulo mínimo do ombro D 2,4 desvios abaixo do padrão |
| 4 | 410–532 | acesa | correta | 0.24 | correta | ângulo mínimo do ombro E 3,1 desvios abaixo do padrão; ângulo mínimo do ombro D 2,9 desvios abaixo do padrão; ângulo máximo do ombro E 2,7 desvios abaixo do padrão |
| 5 | 533–640 | acesa | correta | 0.27 | correta | ângulo mínimo do ombro D 4,3 desvios abaixo do padrão; ângulo mínimo do ombro E 3,0 desvios abaixo do padrão; ângulo máximo do ombro E 2,5 desvios abaixo do padrão |
| 6 | 680–810 | acesa | incorreta | 0.67 | incorreta | velocidade de pico do cotovelo D mais de 10 desvios acima do padrão (provável artefato de keypoint); ângulo mínimo do cotovelo D mais de 10 desvios abaixo do padrão (provável artefato de keypoint); amplitude do cotovelo D mais de 10 desvios acima do padrão (provável artefato de keypoint) |
| 7 | 811–940 | acesa | incorreta | 0.71 | incorreta | velocidade de pico do cotovelo D mais de 10 desvios acima do padrão (provável artefato de keypoint); amplitude do cotovelo D mais de 10 desvios acima do padrão (provável artefato de keypoint); ângulo mínimo do cotovelo D mais de 10 desvios abaixo do padrão (provável artefato de keypoint) |
| 8 | 941–1065 | acesa | incorreta | 0.71 | incorreta | amplitude do cotovelo D mais de 10 desvios acima do padrão (provável artefato de keypoint); ângulo mínimo do cotovelo D mais de 10 desvios abaixo do padrão (provável artefato de keypoint); velocidade de pico do cotovelo D mais de 10 desvios acima do padrão (provável artefato de keypoint) |
| 9 | 1066–1185 | acesa | incorreta | 0.74 | incorreta | velocidade de pico do ombro D mais de 10 desvios acima do padrão (provável artefato de keypoint); velocidade de pico do cotovelo D mais de 10 desvios acima do padrão (provável artefato de keypoint); amplitude do cotovelo D mais de 10 desvios acima do padrão (provável artefato de keypoint) |
| 10 | 1186–1296 | acesa | incorreta | 0.68 | incorreta | velocidade de pico do ombro D mais de 10 desvios acima do padrão (provável artefato de keypoint); velocidade de pico do cotovelo D mais de 10 desvios acima do padrão (provável artefato de keypoint); amplitude do cotovelo D mais de 10 desvios acima do padrão (provável artefato de keypoint) |

Repetição mais desviante (rep 1, quadro 95); rosto borrado:

![miniatura](miniatura.jpg)

Desvios = z-score robusto contra as repetições corretas do mesmo exercício e do mesmo lado feitas por outras pessoas. Um desvio que aparece em TODAS as repetições, inclusive nas corretas, é traço da pessoa, não erro. Velocidades fisicamente implausíveis aparecem como "provável artefato de keypoint".

Vídeo com esqueleto e repetições sinalizadas: `video.mp4` (fora do git).
