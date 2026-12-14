## UR Fall: câmera 0 + acelerômetro

70 sequências. Resolução: {'640x240': 70}. FPS declarado no MP4: {30.0: 70}; FPS real pelo arquivo de sincronização: mediana 30.0. Acelerômetro: mediana 48 Hz.

| tipo | sequências | duração_total_min | duração_mediana_s | duração_mín_s | duração_máx_s | fps_real_mediano | SV_pico_mediano_g | SV_pico_mín_g | SV_pico_máx_g | seq_com_rótulo |
|---|---|---|---|---|---|---|---|---|---|---|
| atividade normal (ADL) | 40 | 4.96 | 7.72 | 2.30 | 13.50 | 29.97 | 1.67 | 1.37 | 4.58 | 40 |
| queda | 30 | 1.65 | 3.09 | 1.80 | 7.21 | 29.97 | 7.84 | 2.92 | 11.40 | 30 |

Pico do vetor resultante (SV): só com um limiar fixo de 2.5 g, 0 de 30 quedas ficariam abaixo e 10 de 40 ADLs acima; um sinal de vídeo (postura) ajuda a separar esses casos.

Rótulos por quadro (`urfall-cam0-*.csv`): 70 sequências com rótulo; quadros 'caindo' (0): 1719, 'no chão' (1): 2373, 'em pé/não deitado' (−1): 7452. As ADLs também têm quadros 0/1 (819 e 1470): são atividades como deitar, sentar no chão ou agachar, os casos difíceis para um detector de queda.

Cada MP4 tem dois quadros lado a lado: mapa de profundidade (esquerda) e RGB (direita), 320x240 cada. Para o YOLOv8-pose usamos só a metade direita.
