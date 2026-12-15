# Relatório de vídeo: PM_006 (REHAB24-6, Ex4, pessoa 1)

Modelo: Random Forest por exercício, treinado sem esta pessoa (LOSO); limiar 0,5.

10 repetições, 10 avaliadas; previstas incorretas: 6; incorretas segundo o fisioterapeuta: 5; concordância com o fisioterapeuta: 90%.

| rep | quadros | luz | previsto | P(incorreta) | fisioterapeuta | 3 maiores desvios |
|---|---|---|---|---|---|---|
| 1 | 80–155 | apagada | correta | 0.22 | correta | ângulo mínimo do ombro D 7,6 desvios abaixo do padrão; altura máxima do punho D 2,6 desvios abaixo do padrão; amplitude do ombro E 2,4 desvios abaixo do padrão |
| 2 | 156–230 | apagada | correta | 0.30 | correta | ângulo mínimo do ombro D 7,7 desvios abaixo do padrão; altura máxima do punho D 2,7 desvios abaixo do padrão; ângulo máximo do cotovelo D 2,3 desvios acima do padrão |
| 3 | 231–305 | apagada | **incorreta** (diverge) | 0.53 | correta | ângulo mínimo do ombro D 6,9 desvios abaixo do padrão; velocidade de pico do ombro E 3,4 desvios acima do padrão; ângulo máximo do cotovelo D 2,4 desvios acima do padrão |
| 4 | 306–375 | apagada | correta | 0.12 | correta | ângulo mínimo do ombro D 5,8 desvios abaixo do padrão; ângulo máximo do cotovelo D 2,1 desvios acima do padrão; ângulo máximo do ombro D 2,0 desvios abaixo do padrão |
| 5 | 376–435 | apagada | correta | 0.11 | correta | ângulo mínimo do ombro D 5,2 desvios abaixo do padrão; irregularidade (jerk) do joelho D 2,5 desvios abaixo do padrão; ângulo máximo do cotovelo D 2,4 desvios acima do padrão |
| 6 | 560–645 | apagada | incorreta | 0.71 | incorreta | ângulo mínimo do ombro D 7,0 desvios abaixo do padrão; amplitude da inclinação do tronco D 4,9 desvios acima do padrão; ângulo máximo da inclinação do tronco D 4,5 desvios acima do padrão |
| 7 | 646–735 | apagada | incorreta | 0.88 | incorreta | ângulo mínimo do ombro D 6,8 desvios abaixo do padrão; amplitude da inclinação do tronco E 4,3 desvios acima do padrão; amplitude da inclinação do tronco D 3,8 desvios acima do padrão |
| 8 | 736–835 | apagada | incorreta | 0.76 | incorreta | ângulo mínimo do ombro D 7,1 desvios abaixo do padrão; amplitude da inclinação do tronco D 4,7 desvios acima do padrão; amplitude da inclinação do tronco E 4,5 desvios acima do padrão |
| 9 | 836–920 | apagada | incorreta | 0.95 | incorreta | amplitude da inclinação do tronco D mais de 10 desvios acima do padrão; ângulo máximo da inclinação do tronco D mais de 10 desvios acima do padrão; amplitude do quadril E 9,7 desvios acima do padrão |
| 10 | 921–1010 | apagada | incorreta | 0.93 | incorreta | amplitude da inclinação do tronco D mais de 10 desvios acima do padrão; ângulo máximo da inclinação do tronco D mais de 10 desvios acima do padrão; amplitude do quadril E 7,7 desvios acima do padrão |

Repetição mais desviante (rep 9, quadro 878); rosto borrado:

![miniatura](miniatura.jpg)

Desvios = z-score robusto contra as repetições corretas do mesmo exercício e do mesmo lado feitas por outras pessoas. Um desvio que aparece em TODAS as repetições, inclusive nas corretas, é traço da pessoa, não erro. Velocidades fisicamente implausíveis aparecem como "provável artefato de keypoint".

Vídeo com esqueleto e repetições sinalizadas: `video.mp4` (fora do git).
