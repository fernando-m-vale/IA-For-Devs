# Relatório de vídeo: fall-01 (UR Fall (câmera 0, metade RGB))

Queda real (rótulo do dataset): sim. Limiares do vídeo escolhidos sem esta sequência: descida ≥ 0.45 alturas/s, razão da caixa ≥ 1.0, tronco ≥ 60°, 15 quadros.

| evento | tempo | latência vs "no chão" |
|---|---|---|
| rótulo "caindo" (autores) | 2.74 s | |
| rótulo "no chão" (autores) | 3.74 s | |
| alarme do vídeo | 3.90 s | 0.17 s |
| alarme do acelerômetro (> 2,5 g) | 3.71 s | -0.03 s |
| vídeo OU acelerômetro | 3.71 s | |
| vídeo E acelerômetro | 3.90 s | |

Pico do acelerômetro: 6.75 g. Cama/sofá detectado na cena: não.

Quadro do alarme (ou do meio, se não houve alarme); rosto borrado:

![miniatura](miniatura.jpg)

Vídeo com esqueleto, SV e alarmes: `video.mp4` (fora do git).
