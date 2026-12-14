## MIMIC-IV Demo: sinais vitais

### itemids usados (icu/d_items)

| sinal | itemid | rótulo | medições |
|---|---|---|---|
| FC | 220045 | Heart Rate | 13913 |
| FR | 220210 | Respiratory Rate | 13913 |
| FR | 224690 | Respiratory Rate (Total) | 1331 |
| SpO2 | 220277 | O2 saturation pulseoxymetry | 13540 |
| PAS | 220179 | Non Invasive Blood Pressure systolic | 8347 |
| PAS | 220050 | Arterial Blood Pressure systolic | 5525 |
| PAD | 220180 | Non Invasive Blood Pressure diastolic | 8349 |
| PAD | 220051 | Arterial Blood Pressure diastolic | 5524 |
| PAM | 220181 | Non Invasive Blood Pressure mean | 8342 |
| PAM | 220052 | Arterial Blood Pressure mean | 5560 |
| Temp | 223761 | Temperature Fahrenheit | 3379 |
| Temp | 223762 | Temperature Celsius | 391 |

### Medições por sinal vital (resumo das estadias de UTI)

140 estadias de UTI, 100 pacientes; duração mediana 52 h (IQR 28–118 h, máx. 20.5 dias).

| sinal | estadias com dado | medições (total) | medições/estadia (mediana) | intervalo mediano (min) | % intervalos > 2 h (mediana) | valores implausíveis |
|---|---|---|---|---|---|---|
| FC | 140/140 | 13913 | 57.0 | 60.0 | 0.0 | 3 |
| FR | 140/140 | 14050 | 57.0 | 60.0 | 0.0 | 48 |
| SpO2 | 140/140 | 13540 | 56.0 | 60.0 | 0.0 | 3 |
| PAS | 139/140 | 13601 | 54.0 | 60.0 | 0.0 | 1 |
| PAD | 139/140 | 13601 | 54.0 | 60.0 | 0.0 | 0 |
| PAM | 139/140 | 13606 | 57.0 | 60.0 | 0.0 | 35 |
| Temp | 139/140 | 3767 | 16.0 | 240.0 | 87.0 | 3 |

### Candidatas ao simulador de tempo real

Critério: os 7 sinais presentes e FC registrada em ≥ 90% das horas da estadia. 115 de 140 estadias atendem; as 10 mais longas:

| stay_id | subject_id | unidade | duração (dias) | cobertura FC/h (%) | sinais presentes | medições FC | % lacunas >2h FC | % lacunas >2h PAS | eventos fora da faixa |
|---|---|---|---|---|---|---|---|---|---|
| 32359580 | 10007818 | Medical Intensive Care Unit (MICU) | 20.5 | 97.0 | 7 | 521 | 0.4 | 0.4 | 81 |
| 33281088 | 10039708 | Medical/Surgical Intensive Care Unit (MICU/SICU) | 16.2 | 98.2 | 7 | 652 | 0.0 | 0.3 | 336 |
| 38383343 | 10003400 | Coronary Care Unit (CCU) | 16.1 | 98.7 | 7 | 400 | 0.0 | 0.0 | 250 |
| 31316840 | 10005817 | Medical Intensive Care Unit (MICU) | 16.0 | 98.2 | 7 | 452 | 0.4 | 0.9 | 130 |
| 38197705 | 10021487 | Trauma SICU (TSICU) | 15.7 | 97.1 | 7 | 405 | 0.5 | 0.5 | 141 |
| 37293400 | 10018081 | Trauma SICU (TSICU) | 13.9 | 98.5 | 7 | 370 | 0.3 | 0.3 | 144 |
| 32391858 | 10027602 | Surgical Intensive Care Unit (SICU) | 13.3 | 96.6 | 7 | 321 | 1.2 | 1.4 | 34 |
| 32128372 | 10003400 | Medical/Surgical Intensive Care Unit (MICU/SICU) | 12.9 | 98.7 | 7 | 370 | 0.3 | 0.9 | 185 |
| 35479615 | 10002428 | Surgical Intensive Care Unit (SICU) | 11.0 | 99.2 | 7 | 267 | 0.0 | 0.0 | 15 |
| 30932571 | 10035631 | Medical/Surgical Intensive Care Unit (MICU/SICU) | 10.5 | 99.2 | 7 | 364 | 0.0 | 0.0 | 98 |

“Eventos fora da faixa”: medições com FC < 50 ou ≥ 120, FR < 8 ou ≥ 28, SpO2 < 90, PAS < 90 ou ≥ 180, Temp < 35 ou ≥ 38,5 °C (faixas usuais de adulto, só para indicar quanto material de alerta cada estadia oferece).

## MIMIC-IV Demo: prescrições (hosp/prescriptions)

18,087 prescrições, 100 pacientes, 250 internações, 598 medicamentos distintos. Por paciente: mediana 109 (IQR 64–185, máx. 1180). Por internação: mediana 53, máx. 348. 9 linhas sem dose e 891 com dose em faixa (ex.: “1-2”, “5-10”, típicas de uso “se necessário”); estas ficam fora da análise de mudança de dose abaixo.

### Mudanças de dose ao longo da internação

Agrupando por internação + medicamento + via + unidade e comparando a dose diária (`dose_val_rx` × `doses_per_24_hrs`) entre prescrições consecutivas: 8,988 cursos de tratamento, 3,302 com ≥ 2 prescrições; destes, 53% têm ao menos uma mudança de dose (2014 aumentos, 1850 reduções; 95% das internações com algum curso alterado).

Medicamentos com mais mudanças de dose:

| droga | cursos | cursos_com_mudanca | mudancas |
|---|---|---|---|
| insulin | 91 | 78 | 564 |
| 0.9% sodium chloride | 166 | 126 | 292 |
| potassium chloride | 121 | 93 | 253 |
| metoprolol tartrate | 80 | 64 | 163 |
| 5% dextrose | 94 | 56 | 152 |
| iso-osmotic dextrose | 62 | 51 | 146 |
| sodium chloride 0.9%  flush | 114 | 73 | 142 |
| bag | 105 | 79 | 138 |
| furosemide | 95 | 60 | 137 |
| magnesium sulfate | 96 | 78 | 136 |

### Medicamentos mais frequentes

| droga | prescrições | pacientes |
|---|---|---|
| insulin | 915 | 64 |
| 0.9% sodium chloride | 810 | 94 |
| potassium chloride | 610 | 82 |
| sodium chloride 0.9%  flush | 585 | 98 |
| furosemide | 510 | 54 |
| 5% dextrose | 492 | 78 |
| bag | 454 | 82 |
| magnesium sulfate | 402 | 82 |
| metoprolol tartrate | 371 | 54 |
| acetaminophen | 344 | 82 |
| hydromorphone (dilaudid) | 326 | 44 |
| iso-osmotic dextrose | 313 | 62 |
| sodium chloride 0.9% | 296 | 47 |
| heparin | 287 | 85 |
| vancomycin | 272 | 51 |

### Administrações (hosp/emar)

35,835 registros de administração em 65 pacientes. Eventos mais comuns:

| evento | registros |
|---|---|
| Administered | 23105 |
| Flushed | 2848 |
| Not Given | 2486 |
| Confirmed | 2090 |
| Not Flushed | 1138 |
| Not Given per Sliding Scale | 908 |
| Started | 550 |
| Assessed | 456 |

“Not Given” e “Hold Dose” indicam dose prescrita e não administrada: sinal possível para “alteração inesperada no tratamento”.
