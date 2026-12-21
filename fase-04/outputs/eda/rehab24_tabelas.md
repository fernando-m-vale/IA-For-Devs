## REHAB24-6: fisioterapia (vídeo)

1072 repetições anotadas em 65 gravações, 10 pessoas. As anotações são por gravação (quadros a 30 FPS) e valem para as duas câmeras, que são sincronizadas.

### Repetições corretas/incorretas por exercício

| exercicio | correta | incorreta | total | % incorretas | duração mediana (s) | mín (s) | máx (s) |
|---|---|---|---|---|---|---|---|
| Ex1 abdução de braço | 90 | 88 | 178 | 49.4 | 4.8 | 2.8 | 10.5 |
| Ex2 braços V–W | 94 | 114 | 208 | 54.8 | 4.8 | 3.0 | 19.5 |
| Ex3 flexão na mesa | 52 | 55 | 107 | 51.4 | 3.5 | 1.9 | 8.0 |
| Ex4 abdução de perna | 120 | 90 | 210 | 42.9 | 2.9 | 1.2 | 5.3 |
| Ex5 avanço (lunge) | 78 | 96 | 174 | 55.2 | 3.3 | 0.5 | 5.7 |
| Ex6 agachamento | 134 | 61 | 195 | 31.3 | 3.2 | 1.8 | 5.3 |
| total | 568 | 504 | 1072 | 47.0 | 3.7 | 0.5 | 19.5 |

### Por câmera e vista da pessoa

As duas câmeras filmam todas as repetições; muda o ângulo. Pela orientação anotada (`cam17_orientation`; a Camera18 é ortogonal):

| câmera | vista | corretas | incorretas |
|---|---|---|---|
| horizontal (Camera17) | front | 269 | 230 |
| horizontal (Camera17) | half-profile | 247 | 219 |
| horizontal (Camera17) | profile | 52 | 55 |
| vertical (Camera18) | front | 52 | 55 |
| vertical (Camera18) | half-profile | 247 | 219 |
| vertical (Camera18) | profile | 269 | 230 |

### Condições que afetam a estimativa de pose

| situação | repetições |
|---|---|
| luz apagada (luz natural fraca) | 308 |
| dado de mocap com erro | 15 |
| outra pessoa visível na Camera17 (nível ≥ 2) | 269 |
| outra pessoa visível na Camera18 (nível ≥ 2) | 8 |

### Vídeos

| camera | vídeos | resolução | fps | quadros | horas | duração_mediana_s | duração_mín_s | duração_máx_s | GB |
|---|---|---|---|---|---|---|---|---|---|
| horizontal (Camera17) | 65 | 1920x1080 | 30 | 186490 | 1.7 | 94.3 | 34.7 | 192.3 | 1.4 |
| vertical (Camera18) | 65 | 1080x1920 | 30 | 186490 | 1.7 | 94.3 | 34.7 | 192.3 | 1.3 |

### YOLOv8n-pose em CPU (1 vídeo inteiro)

| medida | valor |
|---|---|
| vídeo | videos\Ex3\PM_108-Camera17-30fps.mp4 |
| resolução / FPS | 1920x1080 / 30 |
| quadros processados | 2,829 |
| tempo total (s) | 421.5 |
| ms/quadro (parede: decodificação + modelo) | 149.0 |
| ms/quadro (só modelo: pré + inferência + pós) | 126.8 (mediana), p95 214.0 |
| quadros com ≥ 1 pessoa | 100.0% |
| quadros com > 1 pessoa (paciente + operador na borda) | 100.0% |
| velocidade vs. tempo real | 0.22x |

Estimativa linear com 149.0 ms/quadro (tempo de parede medido acima):

| escopo | quadros | horas estimadas |
|---|---|---|
| dataset inteiro (2 câmeras) | 372,980 | 15.4 |
| só câmera horizontal (Camera17) | 186,490 | 7.7 |
| só trechos de repetição, câmera horizontal | 128,447 | 5.3 |
| idem, amostrando 1 a cada 2 quadros (15 FPS) | 64,223 | 2.7 |

Quadro com o esqueleto: `outputs/eda/rehab24_pose_quadro.jpg`. Keypoints do vídeo: `data/processed/rehab24-6/pose_PM_108_Camera17.npz`.
