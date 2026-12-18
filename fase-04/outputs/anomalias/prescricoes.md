# Anomalias em prescrições (MIMIC-IV Demo)

Gerado por `src/anomalias_prescricoes.py`. Só prescrições `MAIN` (sem diluentes) com dose numérica > 0, unidade e via. Faixa típica por (medicamento, unidade, via) = percentis 2,5–97,5 das doses dos pacientes de referência (treino + validação), para grupos com ≥ 10 prescrições; alerta fora de [p2,5 ÷ 2; p97,5 × 2]. Mudança ≥ 3x contra a dose anterior do mesmo paciente (mesmo medicamento, unidade e via), exceto insulina (escala móvel). Casa decimal: razão entre 8 e 12,5 (ou o inverso) contra a dose anterior, ou contra a mediana do medicamento quando também fora da faixa.

Pacientes de teste: 25; 3698 prescrições; 189 faixas típicas; 83% das prescrições de teste têm faixa e 63% têm dose anterior do mesmo medicamento.

## Recall dos erros injetados (cada prescrição de teste avaliada com a dose multiplicada)

| erro | escopo | n | recall | fora da faixa | mudança ≥3x | casa decimal |
|---|---|---|---|---|---|---|
| 10x | todas | 3698 | 0.84 | 0.70 | 0.18 | 0.66 |
| 10x | com faixa típica | 3073 | 0.93 | 0.84 | 0.20 | 0.73 |
| 10x | com dose anterior | 2340 | 0.96 | 0.73 | 0.28 | 0.75 |
| 0,1x | todas | 3698 | 0.87 | 0.74 | 0.18 | 0.68 |
| 0,1x | com faixa típica | 3073 | 0.96 | 0.90 | 0.20 | 0.76 |
| 0,1x | com dose anterior | 2340 | 0.97 | 0.77 | 0.28 | 0.77 |
| 3x | todas | 3698 | 0.65 | 0.36 | 0.49 | 0.02 |
| 3x | com faixa típica | 3073 | 0.71 | 0.43 | 0.52 | 0.03 |
| 3x | com dose anterior | 2340 | 0.80 | 0.34 | 0.77 | 0.04 |

## Sinalizações nas prescrições originais (falsos alarmes, limite superior)

| prescrições originais (teste) | sinalizadas | % sinalizadas | % fora da faixa | % mudança ≥3x | % casa decimal |
|---|---|---|---|---|---|
| 3698 | 137 | 3.7 | 0.2 | 3.4 | 0.2 |

Medicamentos mais sinalizados:

| drug | sinalizações |
|---|---|
| Sodium Chloride 0.9%  Flush | 53 |
| Furosemide | 15 |
| Potassium Chloride | 9 |
| Propofol | 9 |
| PHENYLEPHrine | 6 |
| HYDROmorphone (Dilaudid) | 5 |
| Metoprolol Tartrate | 5 |
| Lisinopril | 4 |
| Cyanocobalamin | 4 |
| Nitroglycerin | 3 |
| Calcium Gluconate | 2 |
| Albumin 25% (12.5g / 50mL) | 2 |

Amostra de 25 sinalizações para revisão: `prescricoes_amostra_revisao.csv`.

| subject_id | starttime | drug | dose_val_rx | dose_unit_rx | route | doses_per_24_hrs | motivos |
|---|---|---|---|---|---|---|---|
| 10003400 | 2137-01-01 08:00 | Sodium Chloride 0.9%  Flush | 10 | mL | IV | 1.0 | mudança ≥3x: 10 vs dose anterior 3 (×3.3) |
| 10003400 | 2137-02-24 16:00 | Sodium Chloride 0.9%  Flush | 3 | mL | IV | 3.0 | mudança ≥3x: 3 vs dose anterior 10 (×0.3) |
| 10003400 | 2137-03-05 08:00 | Potassium Chloride | 60 | mEq | IV | nan | mudança ≥3x: 60 vs dose anterior 20 (×3) |
| 10003400 | 2137-08-05 02:00 | Sodium Chloride 0.9%  Flush | 3 | mL | IV | 3.0 | mudança ≥3x: 3 vs dose anterior 10 (×0.3) |
| 10003400 | 2137-08-19 05:00 | PHENYLEPHrine | 240 | mg | IV DRIP | nan | mudança ≥3x: 240 vs dose anterior 60 (×4) |
| 10003400 | 2137-08-19 22:00 | Furosemide | 20 | mg | IV | 1.0 | mudança ≥3x: 20 vs dose anterior 120 (×0.17) |
| 10003400 | 2137-08-20 11:00 | Furosemide | 20 | mg | IV | 1.0 | mudança ≥3x: 20 vs dose anterior 100 (×0.2) |
| 10005817 | 2132-12-15 08:00 | Sodium Chloride 0.9%  Flush | 10 | mL | IV | 1.0 | mudança ≥3x: 10 vs dose anterior 3 (×3.3) |
| 10005817 | 2132-12-15 09:00 | Propofol | 200 | mg | IV DRIP | 0.0 | mudança ≥3x: 200 vs dose anterior 1000 (×0.2) |
| 10005817 | 2132-12-18 07:00 | Amiodarone | 600 | mg | IV | nan | mudança ≥3x: 600 vs dose anterior 150 (×4) |
| 10005817 | 2135-01-04 04:00 | Sodium Chloride 0.9%  Flush | 20 | mL | IV | nan | mudança ≥3x: 20 vs dose anterior 3 (×6.7) |
| 10005817 | 2135-01-18 12:00 | Furosemide | 120 | mg | IV | 1.0 | mudança ≥3x: 120 vs dose anterior 40 (×3) |
| 10010867 | 2148-03-08 13:00 | Acetaminophen | 325 | mg | PO/NG | nan | mudança ≥3x: 325 vs dose anterior 1000 (×0.33) |
| 10012552 | 2140-03-28 08:00 | Lisinopril | 20 | mg | PO/NG | 1.0 | mudança ≥3x: 20 vs dose anterior 5 (×4) |
| 10012552 | 2140-03-28 19:00 | Sodium Chloride 0.9%  Flush | 3 | mL | IV | 3.0 | mudança ≥3x: 3 vs dose anterior 10 (×0.3) |
| 10012853 | 2176-11-27 13:00 | Sodium Chloride 0.9%  Flush | 20 | mL | IV | nan | mudança ≥3x: 20 vs dose anterior 3 (×6.7) |
| 10018423 | 2167-05-05 08:00 | Sodium Chloride 0.9%  Flush | 10 | mL | IV | 1.0 | mudança ≥3x: 10 vs dose anterior 3 (×3.3) |
| 10020740 | 2150-06-03 21:00 | Sodium Chloride 0.9%  Flush | 3 | mL | IV | 3.0 | mudança ≥3x: 3 vs dose anterior 20 (×0.15) |
| 10020740 | 2150-06-03 21:00 | HYDROmorphone (Dilaudid) | 0.5 | mg | IV | nan | mudança ≥3x: 0.5 vs dose anterior 0.125 (×4) |
| 10021487 | 2116-12-15 15:00 | Propofol | 1000 | mg | IV DRIP | 0.0 | mudança ≥3x: 1000 vs dose anterior 200 (×5) |
| 10027445 | 2142-07-31 06:00 | Propofol | 1000 | mg | IV DRIP | nan | mudança ≥3x: 1000 vs dose anterior 200 (×5) |
| 10027445 | 2142-08-27 10:00 | Sertraline | 50 | mg | PO/NG | 1.0 | mudança ≥3x: 50 vs dose anterior 200 (×0.25) |
| 10038999 | 2131-05-31 19:00 | Sodium Chloride 0.9%  Flush | 3 | mL | IV | 3.0 | mudança ≥3x: 3 vs dose anterior 20 (×0.15) |
| 10039708 | 2140-02-01 15:00 | Propofol | 1000 | mg | IV DRIP | 0.0 | mudança ≥3x: 1000 vs dose anterior 200 (×5) |
| 10039708 | 2140-06-21 17:00 | Sodium Chloride 0.9%  Flush | 3 | mL | IV | 3.0 | mudança ≥3x: 3 vs dose anterior 10 (×0.3) |

## Exemplos de erros injetados sinalizados

| erro | medicamento | dose real | dose injetada | via | alertas |
|---|---|---|---|---|---|
| 10x | Vancomycin | 1000 mg | 10000 mg | IV | fora da faixa (médio): 10000 mg fora de 250–3000 (faixa típica 500–1500, n=141) | casa decimal (alto): 10000 vs dose anterior 1000 (×10) |
| 10x | Magnesium Sulfate | 2 gm | 20 gm | IV | fora da faixa (médio): 20 gm fora de 1–8 (faixa típica 2–4, n=278) | casa decimal (alto): 20 vs dose anterior 2 (×10) |
| 0,1x | Furosemide | 20 mg | 2 mg | IV | fora da faixa (médio): 2 mg fora de 5–400 (faixa típica 10–200, n=275) | casa decimal (alto): 2 vs dose anterior 20 (×0.1) |
| 0,1x | Ondansetron | 4 mg | 0.4 mg | IV | fora da faixa (médio): 0.4 mg fora de 2–18.4 (faixa típica 4–9.2, n=115) | casa decimal (alto): 0.4 vs mediana do medicamento 4 (×0.1) |
| 3x | Acetaminophen | 1000 mg | 3000 mg | PO | fora da faixa (médio): 3000 mg fora de 325–1300 (faixa típica 650–650, n=38) | mudança ≥3x (médio): 3000 vs dose anterior 1000 (×3) |
| 3x | Diazepam | 10 mg | 30 mg | PO/NG | fora da faixa (médio): 30 mg fora de 1–20 (faixa típica 2–10, n=12) | mudança ≥3x (médio): 30 vs dose anterior 10 (×3) |
