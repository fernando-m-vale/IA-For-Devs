# Exploração dos dados: Fase 4

Etapa 1 do projeto (14/12/2026). Este documento responde às perguntas de exploração de cada
dataset. As tabelas completas geradas pelos scripts estão em `outputs/eda/*_tabelas.md` e os
dados por item em `outputs/eda/*.csv`. Os dados brutos ficam em `data/raw/`, fora do git.

## Download

| Dataset | O que foi baixado | Tamanho | Integridade | Script |
|---|---|---|---|---|
| MIMIC-IV Demo v2.2 | completo (34 tabelas + LICENSE/README) | 16 MB | SHA-256 de cada arquivo contra o `SHA256SUMS.txt` oficial | `src/download_mimic.py` |
| REHAB24-6 | `videos.zip` (130 vídeos) + `Segmentation.csv/.txt` + nomes de juntas e marcadores | 2,5 GB | MD5 publicado pelo Zenodo + CRC do zip | `src/download_rehab24.py` |
| UR Fall | câmera 0 (MP4), acelerômetro e sincronização das 70 sequências + rótulos por quadro | 96 MB | tamanho anunciado pelo servidor + abertura do vídeo com OpenCV | `src/download_urfall.py` |
| TORGO (HF `abnerh/TORGO-database`) | 4 parquets com áudio | 1,5 GB | SHA-256 (OID LFS) informado pela API do Hugging Face | `src/download_torgo.py` |
| **Total** | | **4,1 GB** | | |

Todos os scripts são idempotentes: o que já existe e passa na checagem não é baixado de novo.
Ao final, cada um imprime a licença e a citação exigida.

Ficaram de fora:

- REHAB24-6: os esqueletos 2D/3D de captura de movimento (~3 GB). O 2D pode ser incluído com
  `--com-esqueletos-2d` (693 MB) para medir o erro do YOLOv8-pose contra o ground truth.
- UR Fall: mapas de profundidade e câmera 1.

---

## 1. MIMIC-IV Demo: sinais vitais e prescrições

### 1.1 Sinais vitais (`icu/chartevents`)

itemids identificados em `icu/d_items`:

| Sinal | itemids | Observação |
|---|---|---|
| FC | 220045 | |
| FR | 220210, 224690 | 224690 = FR total em ventilação mecânica |
| SpO2 | 220277 | oximetria de pulso |
| PA sistólica | 220179 (não invasiva), 220050 (arterial) | |
| PA diastólica | 220180, 220051 | |
| PA média | 220181, 220052 | |
| Temperatura | 223761 (°F), 223762 (°C) | °F convertida para °C |

O `chartevents` também traz os **limites de alarme configurados para cada paciente**:
220046/220047 (FC alta/baixa), 223769/223770 (SpO2), 223751/223752 (PA não invasiva) e
220056/220058 (PA arterial).

140 estadias de UTI, 100 pacientes. Duração mediana de 52 h (IQR 28–118 h, máximo 20,5 dias).

| Sinal | Estadias com dado | Medições (total) | Medições por estadia (mediana) | Intervalo mediano (min) | % intervalos > 2 h (mediana) | Valores implausíveis |
|---|---|---|---|---|---|---|
| FC | 140/140 | 13.913 | 57 | 60 | 0 | 3 |
| FR | 140/140 | 14.050 | 57 | 60 | 0 | 48 |
| SpO2 | 140/140 | 13.540 | 56 | 60 | 0 | 3 |
| PAS | 139/140 | 13.601 | 54 | 60 | 0 | 1 |
| PAD | 139/140 | 13.601 | 54 | 60 | 0 | 0 |
| PAM | 139/140 | 13.606 | 57 | 60 | 0 | 35 |
| Temp | 139/140 | 3.767 | 16 | 240 | 87 | 3 |

![Intervalo mediano entre medições por estadia](../outputs/eda/mimic_intervalos_vitais.png)

**Leitura:**

- Os sinais são registrados **de hora em hora**, não em tempo contínuo: 93–94% das estadias têm
  intervalo mediano de 60 min. Lacunas acima de 2 h são raras, exceto na temperatura, medida a
  cada ~4 h.
- Há valores fisiologicamente impossíveis (por exemplo, FR = 0 ou PAM fora de 25–200 mmHg) em
  quantidade pequena. É preciso um filtro de artefatos antes da detecção de anomalias.

### 1.2 Candidatas ao simulador de tempo real

Critério: os 7 sinais presentes e FC registrada em ≥ 90% das horas da estadia. 115 das 140
estadias atendem. As 10 mais longas:

| stay_id | Paciente | Unidade | Dias | Horas com FC | Medições de FC | Eventos fora da faixa* |
|---|---|---|---|---|---|---|
| 32359580 | 10007818 | MICU | 20,5 | 97% | 521 | 81 |
| 33281088 | 10039708 | MICU/SICU | 16,2 | 98% | 652 | 336 |
| 38383343 | 10003400 | CCU | 16,1 | 99% | 400 | 250 |
| 31316840 | 10005817 | MICU | 16,0 | 98% | 452 | 130 |
| 38197705 | 10021487 | TSICU | 15,7 | 97% | 405 | 141 |
| 37293400 | 10018081 | TSICU | 13,9 | 99% | 370 | 144 |
| 32391858 | 10027602 | SICU | 13,3 | 97% | 321 | 34 |
| 32128372 | 10003400 | MICU/SICU | 12,9 | 99% | 370 | 185 |
| 35479615 | 10002428 | SICU | 11,0 | 99% | 267 | 15 |
| 30932571 | 10035631 | MICU/SICU | 10,5 | 99% | 364 | 98 |

\* Medições com FC < 50 ou ≥ 120, FR < 8 ou ≥ 28, SpO2 < 90, PAS < 90 ou ≥ 180 ou Temp < 35 ou
≥ 38,5 °C. São faixas usuais de adulto, usadas só para medir quanto material de alerta cada
estadia oferece. Lista completa: `outputs/eda/mimic_candidatas_simulador.csv`.

![Sinais vitais da estadia mais longa](../outputs/eda/mimic_candidata_sinais.png)

### 1.3 Prescrições (`hosp/prescriptions`, `hosp/emar`)

- 18.087 prescrições, 250 internações, 598 medicamentos distintos.
- **Por paciente:** mediana de 109 prescrições (IQR 64–185, máximo 1.180).
- **Por internação:** mediana de 53.
- **Doses fora da análise:** 891 linhas têm a dose como faixa ("1-2", "5-10"), típica de uso "se
  necessário", e 9 não têm dose. Essas linhas ficaram fora da análise de mudança de dose.

**Mudanças de dose.** Agrupamos as prescrições por internação + medicamento + via + unidade e
comparamos a dose diária (`dose_val_rx` × `doses_per_24_hrs`) entre prescrições consecutivas:

- 8.988 cursos de tratamento; 3.302 com duas prescrições ou mais.
- **53% desses cursos têm ao menos uma mudança de dose**: 2.014 aumentos e 1.850 reduções.
- 95% das internações têm algum curso alterado.

| Medicamento | Cursos | Cursos com mudança | Mudanças |
|---|---|---|---|
| insulin | 91 | 78 | 564 |
| 0.9% sodium chloride | 166 | 126 | 292 |
| potassium chloride | 121 | 93 | 253 |
| metoprolol tartrate | 80 | 64 | 163 |
| 5% dextrose | 94 | 56 | 152 |
| furosemide | 95 | 60 | 137 |
| magnesium sulfate | 96 | 78 | 136 |

![Medicamentos mais prescritos](../outputs/eda/mimic_top_medicamentos.png)

**Administração (`hosp/emar`, 65 pacientes).** 35.835 registros: 23.105 "Administered",
2.486 "Not Given", 908 "Not Given per Sliding Scale" e 187 "Hold Dose".

**Leitura:** mudar a dose é a regra na UTI, não a exceção. Detectar uma alteração **inesperada**
exige contexto: o tamanho do salto em relação ao histórico do próprio medicamento, a via, se a
prescrição segue escala móvel (insulina, potássio) e o estado do paciente.

---

## 2. REHAB24-6: vídeos de fisioterapia

- 65 gravações de 10 pessoas e 1.072 repetições anotadas.
- 6 exercícios: Ex1 abdução de braço, Ex2 braços V–W, Ex3 flexão de braço na mesa, Ex4 abdução
  de perna, Ex5 avanço (lunge) e Ex6 agachamento.
- Duas câmeras sincronizadas filmam tudo: a horizontal (Camera17, 1920x1080) e a vertical
  (Camera18, 1080x1920), ambas a 30 FPS.

| Exercício | Corretas | Incorretas | % incorretas | Duração mediana da repetição (s) |
|---|---|---|---|---|
| Ex1 abdução de braço | 90 | 88 | 49 | 4,8 |
| Ex2 braços V–W | 94 | 114 | 55 | 4,8 |
| Ex3 flexão na mesa | 52 | 55 | 51 | 3,5 |
| Ex4 abdução de perna | 120 | 90 | 43 | 2,9 |
| Ex5 avanço (lunge) | 78 | 96 | 55 | 3,3 |
| Ex6 agachamento | 134 | 61 | 31 | 3,2 |
| **Total** | **568** | **504** | **47** | **3,7** |

![Repetições por exercício](../outputs/eda/rehab24_repeticoes.png)

**Por câmera.** As duas câmeras veem todas as repetições; o que muda é o ângulo. A Camera17 vê
499 repetições de frente, 466 em meio-perfil e 107 de perfil. A Camera18 vê o inverso: 499 de
perfil, 466 em meio-perfil e 107 de frente (as 107 são as flexões).

**Condições que afetam a pose:**

- 308 repetições com luz apagada.
- **269 repetições com outra pessoa visível na Camera17** (nível ≥ 2), contra 8 na Camera18.
- 15 com erro no dado de captura de movimento.

**Vídeos.** Cada câmera tem 65 vídeos, 186.490 quadros e 1,7 h de gravação. A duração mediana é
de 94 s (de 35 a 192 s).

### 2.1 Custo do YOLOv8n-pose em CPU

Rodamos o modelo num vídeo inteiro de duração mediana da câmera horizontal (PM_108, Ex3,
2.829 quadros em 1920x1080):

| Medida | Valor |
|---|---|
| Tempo total | 276,6 s (vídeo de 94 s) |
| ms/quadro, tempo de parede (decodificação + modelo) | **97,8** |
| ms/quadro, só o modelo | 81,0 (mediana), p95 114,4 |
| Velocidade em relação ao tempo real | 0,34x (~10 FPS) |
| Quadros com mais de 1 pessoa detectada | 100% (o operador aparece na borda do quadro) |

**Estimativa para o dataset** (linear, com 97,8 ms/quadro):

| Escopo | Quadros | Horas de CPU |
|---|---|---|
| Dataset inteiro (2 câmeras) | 372.980 | 10,1 |
| Só câmera horizontal | 186.490 | 5,1 |
| Só trechos de repetição, câmera horizontal | 128.447 | 3,5 |
| Idem, 1 a cada 2 quadros (15 FPS) | 64.223 | 1,7 |

![Quadro com o esqueleto](../outputs/eda/rehab24_pose_quadro.jpg)

![ms por quadro ao longo do vídeo](../outputs/eda/rehab24_pose_ms_quadro.png)

**Leitura:**

- No quadro inspecionado, o esqueleto encaixa bem mesmo de perfil. O PM_108 foi gravado com luz
  acesa; o efeito das 308 repetições com luz apagada ainda precisa ser medido.
- Em todos os quadros desse vídeo apareceu uma segunda "pessoa": o operador na borda. Escolher a
  detecção de maior confiança funcionou aqui, mas não é garantido. Será preciso escolher o
  paciente por posição, tamanho da caixa ou rastreamento.
- Em CPU, o modelo roda a ~1/3 do tempo real. Para a demonstração ao vivo, será preciso pular
  quadros ou reduzir a resolução de entrada.

---

## 3. UR Fall: câmera 0 + acelerômetro

- 70 sequências: 30 quedas e 40 atividades do dia a dia (ADLs).
- Vídeos a 30 FPS. Acelerômetro a ~48 Hz, com o vetor resultante (SV) e Ax/Ay/Az em g.
- Cada MP4 tem **dois quadros lado a lado**: mapa de profundidade à esquerda e RGB à direita,
  320x240 cada. Para o YOLOv8-pose usamos só a metade direita.

| Tipo | Sequências | Duração total | Duração mediana (s) | Mín–máx (s) | Pico de SV mediano (g) | Pico de SV mín–máx (g) |
|---|---|---|---|---|---|---|
| Queda | 30 | 1,7 min | 3,1 | 1,8–7,2 | 7,84 | 2,92–11,40 |
| ADL | 40 | 5,0 min | 7,7 | 2,3–13,5 | 1,67 | 1,37–4,58 |

![Acelerômetro: queda x atividade normal](../outputs/eda/urfall_acelerometro_queda_vs_adl.png)

![Pico de aceleração por sequência](../outputs/eda/urfall_pico_sv.png)

**Rótulos por quadro (`urfall-cam0-*.csv`, publicados pelos autores).** Cobrem as 70 sequências:

- 7.452 quadros "não deitado", 1.719 "caindo" e 2.373 "no chão".
- As ADLs também têm quadros "caindo" e "no chão" (819 e 1.470): são atividades como deitar,
  sentar no chão ou agachar, os casos difíceis para um detector de queda.

**Leitura:**

- Um limiar fixo de 2,5 g no acelerômetro pega as 30 quedas, mas dispara em 10 das 40 ADLs.
- O vídeo (postura deitada e tempo no chão) é o complemento natural para separar esses casos.
- As sequências são curtas (1,7 min de quedas no total): servem bem para demonstrar o alerta, mas
  são pouco material para treinar um modelo.

---

## 4. TORGO: fala com disartria (inglês)

- 16.552 áudios, 13,7 h e 15 falantes, com palavras curtas e frases restritas.
- **93% das falas estão gravadas nos dois microfones** (`arrayMic` e `headMic`). As horas brutas
  quase dobram a fala real: só no `headMic` são 7.855 áudios e 6,5 h.

| Severidade (por falante) | Falantes | Áudios | Horas (2 microfones) | Horas (`headMic`) | Duração mediana (s) | p90 (s) |
|---|---|---|---|---|---|---|
| typical (controle) | 7 | 10.978 | 8,22 | 3,65 | 2,40 | 4,35 |
| mild | 2 | 1.483 | 1,32 | 0,56 | 2,85 | 5,10 |
| moderate | 1 | 1.087 | 0,83 | 0,43 | 1,95 | 4,80 |
| moderate-severe | 1 | 587 | 0,75 | 0,62 | 3,17 | 10,21 |
| severe | 4 | 2.417 | 2,56 | 1,26 | 2,56 | 8,10 |

Tabela por falante: `outputs/eda/torgo_tabelas.md`.

![Horas por falante](../outputs/eda/torgo_horas_por_falante.png)

![Duração por severidade](../outputs/eda/torgo_duracao.png)

### 4.1 Medidas acústicas (amostra de 50 áudios por classe)

Amostra: só `headMic`, frases de 3 palavras ou mais, repartidas entre os falantes da classe.
Processar os 250 áudios levou cerca de 10 s.

| Severidade | Falantes | Taxa de fala (sílabas/s) | Proporção de pausas | F0 média (Hz) | Variação de F0 (Hz) | Variação de F0 (semitons) | Jitter (%) | Shimmer (%) |
|---|---|---|---|---|---|---|---|---|
| typical | 7 | 3,00 | 0,02 | 155 | 30,6 | 3,1 | 2,28 | 9,58 |
| mild | 2 | 3,84 | 0,06 | 186 | 27,7 | 2,7 | 2,20 | 7,20 |
| moderate | 1 | 2,65 | 0,04 | 208 | 36,8 | 3,4 | 1,87 | 8,62 |
| moderate-severe | 1 | 1,36 | 0,19 | 131 | 37,6 | 3,6 | 1,38 | 6,31 |
| severe | 4 | 1,80 | 0,16 | 188 | 43,8 | 4,1 | 1,95 | 7,62 |

Como cada medida foi calculada:

- **Taxa de fala:** sílabas estimadas a partir da transcrição ÷ duração da fala, depois de cortar
  o silêncio do início e do fim (30 dB abaixo do pico).
- **Proporção de pausas:** silêncios internos de 100 ms ou mais ÷ duração da fala.
- **F0, jitter e shimmer:** calculados pelo Praat (via parselmouth), com F0 entre 75 e 500 Hz.

![Medidas acústicas por severidade](../outputs/eda/torgo_medidas_acusticas.png)

**Leitura:**

- **Taxa de fala e proporção de pausas separam claramente as classes graves.** As classes
  moderate-severe e severe falam a metade da velocidade dos controles e têm cerca de 8 vezes mais
  pausas.
- A variação de F0 em semitons cresce com a severidade, mas pouco.
- **A F0 média reflete o sexo, não a doença.** Dentro das classes aparecem duas nuvens, e as
  classes moderate (só mulher) e moderate-severe (só homem) têm um único falante cada.
- **Jitter e shimmer não separam as classes**: os controles têm os valores mais altos. Em fala
  corrida (frases), essas medidas são pouco confiáveis; elas são definidas para vogal sustentada.
- **A severidade é um atributo do falante.** Com só 8 falantes com disartria, qualquer modelo
  precisa ser avaliado separando falantes entre treino e teste. Caso contrário, ele aprende a
  reconhecer a voz da pessoa, não a disartria.

---

## Fontes e licenças

| Dataset | Licença | Citação |
|---|---|---|
| MIMIC-IV Demo v2.2 | ODbL 1.0 | Johnson et al. (2023), doi:10.13026/dp1f-ex47; Goldberger et al. (2000) |
| REHAB24-6 | CC BY-NC 4.0 | Černek, Sedmidubsky, Budikova (SISAP 2024), doi:10.5281/zenodo.13305826 |
| UR Fall | CC BY-NC-SA 4.0 | Kwolek, Kepski (2014), Comput. Methods Programs Biomed. 117(3) |
| TORGO | uso acadêmico sem fins lucrativos (outros usos: LDC2012S02) | Rudzicz, Namasivayam, Wolff (2012), Lang. Resour. Eval. 46(4) |
