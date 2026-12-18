# Escolha das estadias dos pacientes integrados

Gerado por `src/pacientes_integrados.py`.

COMPOSIÇÕES para demonstração: cada paciente junta uma estadia real do MIMIC-IV Demo com gravações encenadas pelo autor e vídeos de outras pessoas (UR Fall, REHAB24-6). Não são pacientes reais nem casos clínicos.

Cada estadia candidata (teste, depois validação) foi simulada só com os dados reais pelo simulador e pela fusão; `alertas_reais` = alertas (nível alerta ou urgente) que a fusão gera sem consulta e sem vídeo. Entre as que atendem ao critério, a mais curta.

## Escolhidas

| paciente | stay_id | grupo | horas | critério |
|---|---|---|---|---|
| A | 33281088 | teste | 387.0 | primeira hora (>= 36) com sinais vitais em alerta (2 camadas) e SpO2 alterada: h* = 43; sem SpO2 alterada nas 8 h anteriores e sem alerta antes de h* |
| B | 35065627 | teste | 41.0 | estadia estável: nenhum alerta da fusão com os dados reais (sinais vitais e prescrições), >= 36 h |
| C | 36734659 | teste | 15.0 | anticoagulante real ativo (Heparin SC); queda 2 h após o início (mínimo 6 h): hora 6; sem alerta da fusão antes da queda |
| D | 32604416 | teste | 56.0 | outra estadia estável (mesmo critério de B), de outro paciente MIMIC |

## Candidatas (74)

Estáveis (nenhum alerta real, >= 36 h): 6; atendem A: 1; atendem C: 34.

| stay_id | grupo | horas | alertas_reais | primeiro_alerta | horas_alerta_vitais | horas_spo2 | rx_sinalizadas | anticoag | A_h | C_h | estavel |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 30864406 | teste | 11 | 0 | — | 0 | 0 | 0 | 1 | nan | nan | False |
| 36734659 | teste | 15 | 0 | — | 0 | 0 | 0 | 1 | nan | 6 | False |
| 32496174 | teste | 16 | 0 | — | 0 | 0 | 0 | 1 | nan | 6 | False |
| 39623478 | teste | 17 | 0 | — | 0 | 0 | 0 | 1 | nan | 6 | False |
| 37323533 | teste | 21 | 0 | — | 0 | 0 | 0 | 0 | nan | nan | False |
| 32145159 | teste | 24 | 0 | — | 0 | 0 | 0 | 1 | nan | 6 | False |
| 38229329 | teste | 26 | 2 | 5 h (alerta) | 4 | 11 | 0 | 0 | nan | nan | False |
| 35679826 | teste | 27 | 0 | — | 0 | 1 | 0 | 0 | nan | nan | False |
| 36084484 | teste | 29 | 0 | — | 0 | 0 | 0 | 1 | nan | 6 | False |
| 30665396 | teste | 30 | 1 | 20 h (alerta) | 1 | 1 | 0 | 1 | nan | nan | False |
| 36091287 | teste | 30 | 1 | 13 h (alerta) | 1 | 3 | 0 | 1 | nan | nan | False |
| 34324099 | teste | 31 | 0 | — | 0 | 2 | 1 | 0 | nan | nan | False |
| 38587181 | teste | 33 | 0 | — | 0 | 0 | 0 | 1 | nan | nan | False |
| 33683112 | teste | 34 | 1 | 14 h (alerta) | 1 | 22 | 0 | 2 | nan | 9 | False |
| 36427705 | teste | 35 | 0 | — | 0 | 0 | 0 | 0 | nan | nan | False |
| 35065627 | teste | 41 | 0 | — | 0 | 2 | 0 | 1 | nan | 11 | True |
| 38559363 | teste | 44 | 0 | — | 0 | 0 | 0 | 1 | nan | 6 | True |
| 32604416 | teste | 56 | 0 | — | 0 | 1 | 0 | 0 | nan | nan | True |
| 31248398 | teste | 63 | 1 | 16 h (alerta) | 1 | 6 | 0 | 1 | nan | nan | False |
| 32374504 | teste | 64 | 1 | 34 h (alerta) | 1 | 0 | 0 | 1 | nan | 6 | False |
| 34577403 | teste | 70 | 3 | 19 h (alerta) | 3 | 4 | 0 | 1 | nan | 6 | False |
| 33383124 | teste | 75 | 1 | 36 h (alerta) | 1 | 0 | 1 | 0 | nan | nan | False |
| 35889503 | teste | 75 | 4 | 36 h (alerta) | 7 | 0 | 0 | 2 | nan | 6 | False |
| 38540883 | teste | 76 | 2 | 72 h (alerta) | 2 | 0 | 0 | 0 | nan | nan | False |
| 32314488 | teste | 78 | 7 | 16 h (alerta) | 13 | 0 | 0 | 1 | nan | 6 | False |
| 30425410 | teste | 79 | 1 | 54 h (alerta) | 2 | 0 | 1 | 1 | nan | 6 | False |
| 31338022 | teste | 90 | 7 | 17 h (alerta) | 10 | 16 | 0 | 1 | nan | nan | False |
| 34499716 | teste | 90 | 0 | — | 0 | 0 | 0 | 1 | nan | 8 | True |
| 35044342 | teste | 110 | 6 | 71 h (alerta) | 10 | 0 | 0 | 1 | nan | 6 | False |
| 37057036 | teste | 117 | 8 | 20 h (alerta) | 11 | 1 | 0 | 0 | nan | nan | False |
| 31077365 | teste | 123 | 8 | 1 h (alerta) | 14 | 7 | 1 | 1 | nan | nan | False |
| 35026312 | teste | 182 | 3 | 17 h (alerta) | 3 | 1 | 1 | 1 | nan | 6 | False |
| 39711498 | teste | 212 | 7 | 26 h (alerta) | 14 | 5 | 1 | 1 | nan | 6 | False |
| 39880770 | teste | 224 | 12 | 16 h (alerta) | 20 | 4 | 0 | 2 | nan | nan | False |
| 34531557 | teste | 247 | 8 | 34 h (alerta) | 20 | 9 | 0 | 3 | nan | 30 | False |
| 32128372 | teste | 309 | 11 | 4 h (alerta) | 13 | 15 | 2 | 2 | nan | nan | False |
| 38197705 | teste | 376 | 22 | 17 h (alerta) | 43 | 8 | 1 | 1 | nan | nan | False |
| 31316840 | teste | 381 | 18 | 20 h (alerta) | 30 | 21 | 3 | 1 | nan | 6 | False |
| 38383343 | teste | 383 | 21 | 16 h (alerta) | 43 | 5 | 9 | 2 | nan | nan | False |
| 33281088 | teste | 387 | 18 | 43 h (alerta) | 29 | 18 | 4 | 1 | 43 | nan | False |
| 33652203 | validação | 4 | 0 | — | 0 | 0 | 0 | 1 | nan | nan | False |
| 39553978 | validação | 8 | 0 | — | 0 | 0 | 0 | 1 | nan | nan | False |
| 32554129 | validação | 19 | 0 | — | 0 | 0 | 0 | 0 | nan | nan | False |
| 34592300 | validação | 23 | 0 | — | 0 | 2 | 0 | 0 | nan | nan | False |
| 37507305 | validação | 25 | 0 | — | 0 | 0 | 0 | 1 | nan | 6 | False |
| 37067082 | validação | 26 | 0 | — | 0 | 1 | 1 | 1 | nan | 15 | False |
| 35636875 | validação | 29 | 0 | — | 0 | 0 | 0 | 1 | nan | 7 | False |
| 39268883 | validação | 31 | 0 | — | 0 | 1 | 0 | 1 | nan | nan | False |
| 30585761 | validação | 34 | 0 | — | 0 | 1 | 1 | 1 | nan | 6 | False |
| 36558922 | validação | 36 | 0 | — | 0 | 1 | 0 | 0 | nan | nan | True |
| 30458995 | validação | 42 | 2 | 17 h (alerta) | 2 | 1 | 0 | 0 | nan | nan | False |
| 30913302 | validação | 45 | 3 | 21 h (alerta) | 4 | 1 | 0 | 1 | nan | 6 | False |
| 35446858 | validação | 46 | 1 | 17 h (alerta) | 1 | 0 | 0 | 1 | nan | nan | False |
| 32453351 | validação | 47 | 0 | — | 0 | 1 | 1 | 1 | nan | 14 | True |
| 35514836 | validação | 47 | 2 | 19 h (alerta) | 2 | 3 | 1 | 1 | nan | 6 | False |
| 34807493 | validação | 48 | 3 | 1 h (alerta) | 5 | 3 | 0 | 1 | nan | nan | False |
| 33244906 | validação | 52 | 1 | 52 h (alerta) | 1 | 0 | 0 | 2 | nan | 6 | False |
| 35727289 | validação | 69 | 2 | 14 h (alerta) | 2 | 0 | 0 | 0 | nan | nan | False |
| 35214014 | validação | 73 | 2 | 1 h (alerta) | 3 | 5 | 0 | 0 | nan | nan | False |
| 38430513 | validação | 84 | 3 | 51 h (alerta) | 13 | 0 | 0 | 0 | nan | nan | False |
| 34107647 | validação | 86 | 2 | 44 h (alerta) | 2 | 6 | 1 | 1 | nan | 6 | False |
| 39061571 | validação | 115 | 10 | 10 h (alerta) | 21 | 2 | 2 | 2 | nan | nan | False |
| 31959184 | validação | 119 | 6 | 2 h (alerta) | 7 | 11 | 5 | 2 | nan | nan | False |
| 33987268 | validação | 119 | 4 | 3 h (alerta) | 5 | 2 | 1 | 1 | nan | nan | False |
| 37509585 | validação | 130 | 1 | 88 h (alerta) | 1 | 1 | 1 | 1 | nan | 65 | False |
| 36107367 | validação | 156 | 4 | 52 h (alerta) | 5 | 6 | 0 | 1 | nan | 41 | False |
| 38875437 | validação | 168 | 3 | 19 h (alerta) | 7 | 10 | 1 | 2 | nan | 6 | False |
| 34578020 | validação | 171 | 5 | 17 h (alerta) | 6 | 2 | 4 | 1 | nan | nan | False |
| 31269608 | validação | 183 | 2 | 82 h (alerta) | 2 | 2 | 5 | 0 | nan | nan | False |
| 39635619 | validação | 198 | 17 | 5 h (alerta) | 33 | 3 | 1 | 1 | nan | nan | False |
| 30757476 | validação | 217 | 11 | 18 h (alerta) | 17 | 3 | 1 | 1 | nan | 6 | False |
| 35479615 | validação | 263 | 5 | 36 h (alerta) | 6 | 3 | 0 | 5 | nan | 7 | False |
| 32391858 | validação | 318 | 9 | 14 h (alerta) | 9 | 0 | 1 | 4 | nan | nan | False |
| 32359580 | validação | 489 | 16 | 9.22528 h (alerta) | 27 | 6 | 6 | 2 | nan | 6 | False |
