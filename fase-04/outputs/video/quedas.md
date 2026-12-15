# Quedas no UR Fall: vídeo (pose) × acelerômetro

Regra do vídeo: alarme quando a pessoa está "deitada" (caixa larga, tronco inclinado ou pessoa perdida) há 0,5 s seguidos, depois de uma descida rápida do quadril nos 1,5 s anteriores, e a última posição conhecida não está dentro da caixa de uma cama ou sofá (YOLOv8n a 1 FPS, conf ≥ 0.4; 22 das 70 sequências têm cama/sofá detectado).

Limiares escolhidos por validação cruzada estratificada (5 dobras por sequência), numa grade de 36 combinações; cada dobra escolhe nos dados de treino e é avaliada nas de teste. Critério: recall − taxa de falso alarme; empate → menor latência.

Parâmetros escolhidos por dobra: v ≥ 0.45, razão ≥ 1.0, tronco ≥ 60°; v ≥ 0.45, razão ≥ 1.0, tronco ≥ 60°; v ≥ 0.45, razão ≥ 1.0, tronco ≥ 60°; v ≥ 0.45, razão ≥ 1.0, tronco ≥ 60°; v ≥ 0.45, razão ≥ 1.0, tronco ≥ 60°

Latência = alarme − primeiro quadro rotulado "caindo" e − primeiro quadro "no chão". Atenção: o trecho "caindo" dos autores tem exatamente 30 quadros (1 s) em todas as 30 quedas, ou seja, é uma marca convencional de 1 s antes do chão, não o início medido do movimento; a referência mais informativa é "no chão". O acelerômetro usa o mesmo relógio dos quadros (data.csv).

## Antes × depois das correções de desenho

v1: pessoa = maior caixa central quadro a quadro; cama/sofá detectados em QUALQUER quadro (inclusive durante e depois da queda) podiam suprimir o alarme. v2: seleção com continuidade (IoU com a pessoa do quadro anterior, mesma regra do REHAB24-6) e mapa da cena = móveis detectados só ANTES da primeira descida candidata (vy ≥ 0.3 alturas/s), sem caixas que coincidem com a pessoa (IoU > 0.5). Mesma validação cruzada nas duas versões.

| detector | quedas antes | quedas depois | falsos alarmes antes | falsos alarmes depois |
|---|---|---|---|---|
| vídeo (pose, regra) | 28/30 | 29/30 | 10/40 | 10/40 |
| acelerômetro (SV > 2.5 g) | 30/30 | 30/30 | 10/40 | 10/40 |
| vídeo OU acelerômetro | 30/30 | 30/30 | 14/40 | 14/40 |
| vídeo E acelerômetro | 28/30 | 29/30 | 6/40 | 6/40 |
| nível: verificar (vídeo OU acelerômetro) | 30/30 | 30/30 | 14/40 | 14/40 |
| nível: urgente (vídeo E acelerômetro) | 28/30 | 29/30 | 6/40 | 6/40 |
| nível: quedas só em "verificar" (nunca chegam a urgente) | 2/30 | 1/30 | 8/40 | 8/40 |

O que mudou por sequência:

| sequência | queda real | alarme vídeo antes (s) | alarme vídeo depois (s) | por quê |
|---|---|---|---|---|
| adl-09 | não | 4.06 | nan | limiares da dobra mudaram |
| adl-21 | não | nan | 8.03 | caixas de cama/sofá: 3 → 1 |
| fall-05 | sim | nan | 3.71 | caixas de cama/sofá: 1 → 0 |
| fall-10 | sim | 1.80 | 1.97 | limiares da dobra mudaram |

## Resultado (v2)

| detector | quedas detectadas | recall | falsos alarmes (ADL) | latência vs "caindo" (mediana, s) | latência vs "no chão" (mediana, s) | idem p90 (s) |
|---|---|---|---|---|---|---|
| vídeo (pose, regra) | 29/30 | 0.97 | 10/40 | 1.03 | 0.03 | 0.31 |
| acelerômetro (SV > 2.5 g) | 30/30 | 1.00 | 10/40 | 1.00 | -0.00 | 0.01 |
| vídeo OU acelerômetro | 30/30 | 1.00 | 14/40 | 0.80 | -0.20 | 0.00 |
| vídeo E acelerômetro | 29/30 | 0.97 | 6/40 | 1.03 | 0.03 | 0.31 |

## Estratégia em dois níveis

| nível | quedas | falsos alarmes |
|---|---|---|
| verificar (vídeo OU acelerômetro) | 30/30 | 14/40 |
| urgente (vídeo E acelerômetro) | 29/30 | 6/40 |
| quedas só em "verificar" (nunca chegam a urgente) | 1/30 | 8/40 |

## Erros: falsos alarmes dos dois sensores e quedas perdidas pelo vídeo

Parâmetros da dobra em que cada sequência foi teste (validação cruzada; nenhuma sequência ajudou a escolher os próprios limiares).

| sequência | alarme vídeo (s) | alarme acc (s) | quadros "deitado" (rótulo) | pessoa presente (%) | objetos (conf. máx.) | motivo pela regra |
|---|---|---|---|---|---|---|
| adl-30 | 6.7 | 7.3 | 181 | 73.0 | bed 0.91 | atividade com quadros rotulados "deitado" pelos autores |
| adl-31 | 3.9 | 4.9 | 76 | 89.6 | chair 0.84 | atividade com quadros rotulados "deitado" pelos autores |
| adl-33 | 4.0 | 3.5 | 65 | 80.0 | chair 0.84, couch 0.32 | atividade com quadros rotulados "deitado" pelos autores |
| adl-35 | 2.8 | 3.0 | 108 | 80.4 | bed 0.30, chair 0.85, couch 0.34 | atividade com quadros rotulados "deitado" pelos autores |
| adl-39 | 6.9 | 6.8 | 77 | 85.2 | bed 0.91 | atividade com quadros rotulados "deitado" pelos autores |
| adl-40 | 8.0 | 8.6 | 71 | 66.1 | bed 0.92 | atividade com quadros rotulados "deitado" pelos autores |
| fall-13 | nan | 2.1 | 12 | 100.0 | chair 0.93 | gravação termina 12 quadros após o primeiro "no chão" (regra exige 15) |

Prancha `outputs/video/quedas_erros.jpg` (quadro do alarme, ou o último quadro nas quedas perdidas; caixa laranja = cama/sofá usada pela regra; ponto vermelho = último quadril conhecido; rostos borrados). Leitura visual (inspeção da prancha): nos 6 falsos alarmes dos dois sensores a pessoa está de joelhos, de quatro ou deitada NO CHÃO (ao lado da cama em adl-30/39/40; abaixando-se para pegar algo em adl-31/33/35), atividades que os autores incluíram por parecerem queda; não é deitar na cama. fall-13 (única queda perdida pelo vídeo na v2): na v1 a seleção escolhia uma segunda pessoa sentada à esquerda; a continuidade corrigiu 21 quadros, mas a gravação termina 12 quadros (0,4 s) depois do primeiro "no chão", menos que os 0,5 s exigidos. Na v1, fall-05 era perdida porque o YOLOv8n classificou o corpo caído como "couch" e essa caixa suprimiu o alarme; o mapa da cena resolve.

Custo do mapa da cena: adl-21 (deitar num sofá preto, quarto escuro) virou falso alarme do vídeo, porque o sofá só é detectado depois que a pessoa está nele; antes da descida só a poltrona vermelha aparece como "couch". O acelerômetro não disparou nessa sequência, então o nível urgente não muda.

Nos quadros rotulados "no chão", a pessoa não é detectada em 27% (média por sequência de queda); por isso a pessoa perdida conta como "deitada".

Fusão formal fica para a Etapa 5; aqui só OU / E por sequência.

Figura de exemplo: `outputs/video/queda_fall-01.png`.
