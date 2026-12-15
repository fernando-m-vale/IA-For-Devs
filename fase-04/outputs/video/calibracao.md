# Calibração por paciente (REHAB24-6, LOSO por pessoa)

Calibração = as 3 primeiras repetições CORRETAS da pessoa no exercício, em ordem temporal (simula a 1ª sessão supervisionada); saem do teste nas três variantes. Medidas calibradas = desvio robusto em relação à mediana da calibração ((x − mediana) / max(1,4826 × MAD, piso), piso = 25% do desvio-padrão da medida no treino da dobra). As repetições de calibração das pessoas de treino também ficam fora do treino. Random Forest balanceado, limiar 0,5.

Fora do experimento (menos de 3 repetições corretas no exercício): Ex2: pessoas 8; Ex3: pessoas 5; Ex5: pessoas 3.

Atenção ao protocolo do dataset: em quase todos os vídeos as corretas vêm antes das incorretas, então a calibração costuma ser as 3 primeiras repetições do vídeo e o teste fica com proporção maior de incorretas. Medidas calibradas podem captar também deriva ao longo da sessão (fadiga, aquecimento), não só a técnica.

## Por exercício

| exercício | acurácia bal. a) populacionais | acurácia bal. b) calibradas | acurácia bal. c) ambas | recall incorreta a) populacionais | recall incorreta b) calibradas | recall incorreta c) ambas |
|---|---|---|---|---|---|---|
| Ex1 | 0.72 | 0.82 | 0.81 | 0.84 | 0.80 | 0.77 |
| Ex2 | 0.62 | 0.59 | 0.64 | 0.78 | 0.78 | 0.79 |
| Ex3 | 0.87 | 0.96 | 0.94 | 0.82 | 0.93 | 0.88 |
| Ex4 | 0.70 | 0.73 | 0.71 | 0.66 | 0.69 | 0.66 |
| Ex5 | 0.51 | 0.69 | 0.67 | 0.64 | 0.81 | 0.84 |
| Ex6 | 0.67 | 0.79 | 0.74 | 0.56 | 0.75 | 0.74 |

## Média dos 6 exercícios

| variante | acurácia bal. | recall incorreta | F1 incorreta | AUC |
|---|---|---|---|---|
| a) populacionais | 0.682 | 0.716 | 0.710 | 0.747 |
| b) calibradas | 0.762 | 0.792 | 0.784 | 0.827 |
| c) ambas | 0.751 | 0.778 | 0.769 | 0.824 |

## Todas as métricas

| exercício | variante | pessoas | teste (rep.) | incorretas no teste | n | acurácia bal. | F1 incorreta | recall incorreta | AUC |
|---|---|---|---|---|---|---|---|---|---|
| Ex1 | a) populacionais | 9 | 151 | 88 | 151 | 0.72 | 0.79 | 0.84 | 0.82 |
| Ex1 | b) calibradas | 9 | 151 | 88 | 151 | 0.82 | 0.83 | 0.80 | 0.86 |
| Ex1 | c) ambas | 9 | 151 | 88 | 151 | 0.81 | 0.82 | 0.77 | 0.86 |
| Ex2 | a) populacionais | 8 | 162 | 94 | 162 | 0.62 | 0.72 | 0.78 | 0.69 |
| Ex2 | b) calibradas | 8 | 162 | 94 | 162 | 0.59 | 0.70 | 0.78 | 0.66 |
| Ex2 | c) ambas | 8 | 162 | 94 | 162 | 0.64 | 0.73 | 0.79 | 0.68 |
| Ex3 | a) populacionais | 8 | 62 | 40 | 62 | 0.87 | 0.88 | 0.82 | 0.93 |
| Ex3 | b) calibradas | 8 | 62 | 40 | 62 | 0.96 | 0.96 | 0.93 | 0.99 |
| Ex3 | c) ambas | 8 | 62 | 40 | 62 | 0.94 | 0.93 | 0.88 | 0.99 |
| Ex4 | a) populacionais | 9 | 183 | 90 | 183 | 0.70 | 0.69 | 0.66 | 0.80 |
| Ex4 | b) calibradas | 9 | 183 | 90 | 183 | 0.73 | 0.71 | 0.69 | 0.78 |
| Ex4 | c) ambas | 9 | 183 | 90 | 183 | 0.71 | 0.69 | 0.66 | 0.81 |
| Ex5 | a) populacionais | 7 | 132 | 75 | 132 | 0.51 | 0.61 | 0.64 | 0.53 |
| Ex5 | b) calibradas | 7 | 132 | 75 | 132 | 0.69 | 0.76 | 0.81 | 0.80 |
| Ex5 | c) ambas | 7 | 132 | 75 | 132 | 0.67 | 0.75 | 0.84 | 0.78 |
| Ex6 | a) populacionais | 9 | 164 | 61 | 164 | 0.67 | 0.58 | 0.56 | 0.71 |
| Ex6 | b) calibradas | 9 | 164 | 61 | 164 | 0.79 | 0.74 | 0.75 | 0.86 |
| Ex6 | c) ambas | 9 | 164 | 61 | 164 | 0.74 | 0.68 | 0.74 | 0.82 |

## Viés de sessão: de onde vem o ganho

No dataset as corretas vêm antes das incorretas; medidas calibradas podem estar captando "distância das primeiras repetições do vídeo". Dois testes:

| repetições de teste | n | incorretas | acurácia bal. a) | acurácia bal. b) | acurácia bal. c) |
|---|---|---|---|---|---|
| mesmo vídeo da calibração (mesma sessão) | 749 | 395 | 0.67 | 0.75 | 0.73 |
| outros vídeos da pessoa (outra sessão) | 105 | 53 | 0.77 | 0.74 | 0.75 |

| grupo | n | falso alarme a) | falso alarme b) | falso alarme c) |
|---|---|---|---|---|
| corretas depois de incorretas | 249.00 | 0.34 | 0.33 | 0.29 |
| corretas logo após a calibração (posições 4–6) | 99.00 | 0.38 | 0.15 | 0.24 |
| corretas posteriores, sem incorretas antes | 58.00 | 0.38 | 0.31 | 0.45 |

Leitura: o ganho está nas repetições da MESMA sessão da calibração; em outros vídeos da pessoa (outra sessão; só quem tem mais de um vídeo no exercício, n pequeno) as calibradas não ajudam. Nas corretas, a queda do falso alarme se concentra logo após a calibração. Protocolo coerente com os dados: calibrar no início de CADA sessão (3 repetições supervisionadas), não uma vez para sempre.

## PM_119 (pessoa 9, Ex3): antes e depois

| rep | fisioterapeuta | uso | P(inc) a) pop. | P(inc) b) calib. | P(inc) c) ambas |
|---|---|---|---|---|---|
| 1 | correta | calibração | nan | nan | nan |
| 2 | correta | calibração | nan | nan | nan |
| 3 | correta | calibração | nan | nan | nan |
| 4 | correta | teste | 0.67 | 0.06 | 0.28 |
| 5 | correta | teste | 0.61 | 0.05 | 0.27 |
| 6 | incorreta | teste | 0.86 | 0.87 | 0.86 |
| 7 | incorreta | teste | 0.97 | 0.92 | 0.92 |
| 8 | incorreta | teste | 0.90 | 0.90 | 0.88 |
| 9 | incorreta | teste | 0.90 | 0.88 | 0.89 |
| 10 | incorreta | teste | 0.91 | 0.82 | 0.86 |
| 11 | incorreta | teste | 0.86 | 0.86 | 0.85 |

Acerto nas repetições de teste do PM_119: a) 75%, b) 100%, c) 100%.

## Decisão

Maior acurácia balanceada média: **b) calibradas**. Adotada no relatório automático: previsão da variante escolhida e explicação comparando também com a calibração do paciente. Ver abaixo a ressalva de sessão: o ganho vem das repetições da mesma sessão da calibração, então o protocolo é calibrar no início de CADA sessão.
