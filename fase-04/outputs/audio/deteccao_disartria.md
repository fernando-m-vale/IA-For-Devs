# Áudio: detecção de disartria no TORGO

Gerado por `src/audio_torgo.py`. 9,028 falas (uma por fala: `arrayMic` se houver, senão `headMic`), 15 falantes (8 com disartria). Palavras isoladas: 6,751; frases (≥ 2 palavras): 2,277. Classe positiva = disartria; limiar 0,5.

## Por fala

| tipo | modelo | validação | n | acurácia bal. | AUC | recall disartria |
|---|---|---|---|---|---|---|
| palavra | LR | KFold | 6751 | 0.848 | 0.922 | 0.811 |
| palavra | LR | LOSO | 6751 | 0.623 | 0.623 | 0.566 |
| palavra | RF | KFold | 6751 | 0.921 | 0.982 | 0.879 |
| palavra | RF | LOSO | 6751 | 0.637 | 0.680 | 0.626 |
| frase | LR | KFold | 2277 | 0.929 | 0.981 | 0.919 |
| frase | LR | LOSO | 2277 | 0.638 | 0.654 | 0.585 |
| frase | RF | KFold | 2277 | 0.961 | 0.996 | 0.942 |
| frase | RF | LOSO | 2277 | 0.696 | 0.723 | 0.638 |

## Por falante (média das probabilidades das falas; voto = maioria das falas)

| tipo | modelo | validação | falantes | acertos (média) | acurácia bal. (média) | acertos (voto) | acurácia bal. (voto) | AUC (média) | recall disartria (média) |
|---|---|---|---|---|---|---|---|---|---|
| palavra | LR | KFold | 15 | 14/15 | 0.938 | 14/15 | 0.938 | 0.982 | 0.875 |
| palavra | LR | LOSO | 15 | 10/15 | 0.679 | 10/15 | 0.679 | 0.750 | 0.500 |
| palavra | RF | KFold | 15 | 15/15 | 1.000 | 15/15 | 1.000 | 1.000 | 1.000 |
| palavra | RF | LOSO | 15 | 10/15 | 0.670 | 10/15 | 0.670 | 0.768 | 0.625 |
| frase | LR | KFold | 15 | 15/15 | 1.000 | 15/15 | 1.000 | 1.000 | 1.000 |
| frase | LR | LOSO | 15 | 11/15 | 0.741 | 11/15 | 0.741 | 0.750 | 0.625 |
| frase | RF | KFold | 15 | 15/15 | 1.000 | 15/15 | 1.000 | 1.000 | 1.000 |
| frase | RF | LOSO | 15 | 10/15 | 0.670 | 10/15 | 0.670 | 0.786 | 0.625 |

## Subconjuntos de medidas (LOSO)

| tipo | conjunto | nº medidas | modelo | acurácia bal. | AUC | recall disartria | falantes: acertos | falantes: AUC |
|---|---|---|---|---|---|---|---|---|
| palavra | completo (com MFCC) | 34 | LR | 0.623 | 0.623 | 0.566 | 10/15 | 0.750 |
| palavra | completo (com MFCC) | 34 | RF | 0.637 | 0.680 | 0.626 | 10/15 | 0.768 |
| palavra | sem MFCC (prosódia + voz) | 8 | LR | 0.727 | 0.781 | 0.739 | 13/15 | 0.875 |
| palavra | sem MFCC (prosódia + voz) | 8 | RF | 0.645 | 0.698 | 0.695 | 12/15 | 0.804 |
| palavra | duração + variação de F0 | 2 | LR | 0.672 | 0.707 | 0.601 | 13/15 | 0.839 |
| palavra | duração + variação de F0 | 2 | RF | 0.629 | 0.669 | 0.563 | 12/15 | 0.821 |
| palavra | duração + F0 var. + qualidade vocal | 5 | LR | 0.677 | 0.741 | 0.638 | 12/15 | 0.893 |
| palavra | duração + F0 var. + qualidade vocal | 5 | RF | 0.674 | 0.720 | 0.590 | 12/15 | 0.875 |
| palavra | só MFCC | 26 | LR | 0.574 | 0.560 | 0.531 | 8/15 | 0.625 |
| palavra | só MFCC | 26 | RF | 0.650 | 0.616 | 0.535 | 10/15 | 0.714 |
| frase | completo (com MFCC) | 37 | LR | 0.638 | 0.654 | 0.585 | 11/15 | 0.750 |
| frase | completo (com MFCC) | 37 | RF | 0.696 | 0.723 | 0.638 | 10/15 | 0.786 |
| frase | sem MFCC (prosódia + voz) | 11 | LR | 0.713 | 0.752 | 0.685 | 12/15 | 0.875 |
| frase | sem MFCC (prosódia + voz) | 11 | RF | 0.570 | 0.668 | 0.619 | 9/15 | 0.750 |
| frase | ritmo + variação de F0 | 4 | LR | 0.758 | 0.793 | 0.684 | 12/15 | 0.911 |
| frase | ritmo + variação de F0 | 4 | RF | 0.738 | 0.722 | 0.635 | 12/15 | 0.768 |
| frase | ritmo + F0 var. + qualidade vocal | 7 | LR | 0.730 | 0.795 | 0.692 | 13/15 | 0.857 |
| frase | ritmo + F0 var. + qualidade vocal | 7 | RF | 0.720 | 0.725 | 0.657 | 12/15 | 0.804 |
| frase | só MFCC | 26 | LR | 0.563 | 0.591 | 0.559 | 8/15 | 0.643 |
| frase | só MFCC | 26 | RF | 0.673 | 0.701 | 0.626 | 12/15 | 0.679 |

## Importância por permutação (RF, LOSO; queda da AUC por fala)

Por grupo de medidas (embaralha o grupo inteiro de uma vez):

| index | palavra | frase |
|---|---|---|
| F0 | -0.018 | -0.001 |
| MFCC | 0.071 | 0.088 |
| duração | 0.068 | 0.011 |
| intensidade | 0.075 | 0.028 |
| qualidade vocal | 0.006 | 0.007 |
| ritmo | nan | 0.068 |

10 medidas individuais mais importantes:

- palavra: dur_fala_s (0.068), intensidade_db (0.064), mfcc1_media (0.024), mfcc1_desvio (0.022), intensidade_var_db (0.010), shimmer_pct (0.007), mfcc12_media (0.004), mfcc11_desvio (0.003), f0_var_st (0.002), mfcc8_media (0.002)

- frase: taxa_silabas_s (0.035), mfcc1_desvio (0.029), mfcc12_media (0.023), intensidade_db (0.022), pausa_media_s (0.013), dur_fala_s (0.012), shimmer_pct (0.011), intensidade_var_db (0.011), mfcc1_media (0.009), prop_pausas (0.004)

## Por falante: probabilidade média de disartria (LOSO; falante nunca visto no treino)

`LR subconjunto` = regressão logística com ritmo + variação de F0 (frases) ou duração + variação de F0 (palavras).

| falante | severity | sexo | frase LR | frase LR subconjunto | frase RF | palavra LR | palavra LR subconjunto | palavra RF |
|---|---|---|---|---|---|---|---|---|
| FC01 | typical | female | 0.45 | 0.33 | 0.49 | 0.17 | 0.43 | 0.32 |
| FC02 | typical | female | 0.28 | 0.36 | 0.51 | 0.42 | 0.38 | 0.51 |
| FC03 | typical | female | 0.90 | 0.42 | 0.57 | 0.77 | 0.50 | 0.66 |
| MC01 | typical | male | 0.40 | 0.39 | 0.26 | 0.29 | 0.37 | 0.30 |
| MC02 | typical | male | 0.19 | 0.24 | 0.23 | 0.47 | 0.37 | 0.39 |
| MC03 | typical | male | 0.07 | 0.21 | 0.14 | 0.14 | 0.36 | 0.20 |
| MC04 | typical | male | 0.13 | 0.24 | 0.40 | 0.23 | 0.45 | 0.44 |
| F04 | mild | female | 0.74 | 0.50 | 0.43 | 0.49 | 0.43 | 0.43 |
| M03 | mild | male | 0.10 | 0.25 | 0.26 | 0.31 | 0.54 | 0.45 |
| F03 | moderate | female | 0.10 | 0.41 | 0.30 | 0.09 | 0.32 | 0.17 |
| M05 | moderate-severe | male | 0.47 | 0.94 | 0.74 | 0.37 | 0.77 | 0.61 |
| F01 | severe | female | 1.00 | 0.84 | 0.88 | 0.88 | 0.59 | 0.75 |
| M01 | severe | male | 0.99 | 0.89 | 0.96 | 0.97 | 0.77 | 0.90 |
| M02 | severe | male | 0.99 | 0.88 | 0.96 | 0.93 | 0.78 | 0.88 |
| M04 | severe | male | 1.00 | 0.92 | 0.80 | 0.96 | 0.53 | 0.80 |

## Medianas das medidas por classe

| tipo | severity | taxa_silabas_s | prop_pausas | pausa_media_s | dur_fala_s | f0_mediana_hz | f0_var_st | intensidade_db | intensidade_var_db | jitter_pct | shimmer_pct | hnr_db |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| frase | mild | 4.260 | 0.000 | 0.000 | 2.385 | 205.781 | 2.605 | 66.523 | 9.497 | 1.748 | 10.005 | 10.466 |
| frase | moderate | 4.072 | 0.141 | 0.210 | 2.490 | 204.939 | 3.216 | 59.490 | 9.138 | 1.457 | 9.778 | 11.486 |
| frase | moderate-severe | 1.422 | 0.372 | 0.507 | 7.030 | 123.007 | 3.351 | 59.927 | 15.092 | 1.397 | 6.323 | 18.756 |
| frase | severe | 1.732 | 0.201 | 0.430 | 5.800 | 155.551 | 4.243 | 69.442 | 12.254 | 1.714 | 8.175 | 11.791 |
| frase | typical | 4.678 | 0.000 | 0.000 | 2.150 | 154.071 | 3.006 | 62.333 | 8.331 | 1.665 | 11.524 | 9.464 |
| palavra | mild | 2.632 | 0.000 | 0.000 | 0.440 | 204.867 | 1.259 | 70.177 | 6.720 | 1.825 | 9.739 | 9.958 |
| palavra | moderate | 4.000 | 0.000 | 0.000 | 0.290 | 203.381 | 1.050 | 65.480 | 4.007 | 1.593 | 10.178 | 9.395 |
| palavra | moderate-severe | 1.439 | 0.000 | 0.000 | 0.840 | 118.207 | 2.318 | 71.305 | 6.362 | 1.362 | 6.194 | 15.000 |
| palavra | severe | 1.818 | 0.000 | 0.000 | 0.630 | 154.846 | 2.650 | 74.827 | 7.336 | 1.759 | 8.644 | 10.034 |
| palavra | typical | 3.448 | 0.000 | 0.000 | 0.340 | 149.117 | 1.206 | 66.157 | 4.442 | 1.630 | 11.530 | 8.895 |

## Microfone usado por falante

| falante | arrayMic | headMic |
|---|---|---|
| F01 | 118 | 0 |
| F03 | 537 | 3 |
| F04 | 427 | 1 |
| FC01 | 151 | 0 |
| FC02 | 1215 | 1 |
| FC03 | 955 | 5 |
| M01 | 372 | 0 |
| M02 | 384 | 4 |
| M03 | 403 | 2 |
| M04 | 389 | 2 |
| M05 | 111 | 349 |
| MC01 | 1077 | 0 |
| MC02 | 674 | 3 |
| MC03 | 864 | 0 |
| MC04 | 979 | 2 |
