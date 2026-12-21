# Linha do tempo — A — deterioração respiratória

COMPOSIÇÕES para demonstração: cada paciente junta uma estadia real do MIMIC-IV Demo com gravações encenadas pelo autor e vídeos de outras pessoas (UR Fall, REHAB24-6). Não são pacientes reais nem casos clínicos.

Estadia 33281088 (paciente MIMIC 10039708, grupo teste da Etapa 4; 387 h). Critério: primeira hora (>= 36) com sinais vitais em alerta (2 camadas) e SpO2 alterada: h* = 43; sem SpO2 alterada nas 8 h anteriores e sem alerta antes de h*. estadia de 387 h; simulada até h* + 24 h. Depois disso ela tem 14 alertas reais (fora da demonstração).

123 eventos simulados; abaixo, só os que mudam algo (horas de sinais vitais sem mudança de nível omitidas).

| t (h) | relógio | modalidade | evento | origem |
|---|---|---|---|---|
| 4.0 | 2140-01-23 22:08 | sinais vitais | sinais vitais: observação (NEWS2); NEWS2 7 | MIMIC-IV Demo chartevents, stay 33281088 |
| 5.0 | 2140-01-23 23:08 | sinais vitais | sinais vitais: nenhum (nenhuma camada); NEWS2 3 | MIMIC-IV Demo chartevents, stay 33281088 |
| 7.0 | 2140-01-24 01:08 | sinais vitais | sinais vitais: observação (NEWS2); NEWS2 8 | MIMIC-IV Demo chartevents, stay 33281088 |
| 11.0 | 2140-01-24 05:08 | sinais vitais | sinais vitais: nenhum (nenhuma camada); NEWS2 5 | MIMIC-IV Demo chartevents, stay 33281088 |
| 12.0 | 2140-01-24 06:08 | sinais vitais | sinais vitais: observação (NEWS2); NEWS2 8 | MIMIC-IV Demo chartevents, stay 33281088 |
| 14.0 | 2140-01-24 08:08 | sinais vitais | sinais vitais: nenhum (nenhuma camada); NEWS2 6 | MIMIC-IV Demo chartevents, stay 33281088 |
| 18.0 | 2140-01-24 12:08 | sinais vitais | sinais vitais: observação (NEWS2); NEWS2 7 | MIMIC-IV Demo chartevents, stay 33281088 |
| 19.0 | 2140-01-24 13:08 | sinais vitais | sinais vitais: nenhum (nenhuma camada); NEWS2 5 | MIMIC-IV Demo chartevents, stay 33281088 |
| 20.0 | 2140-01-24 14:08 | sinais vitais | sinais vitais: observação (NEWS2); NEWS2 7 | MIMIC-IV Demo chartevents, stay 33281088 |
| 21.0 | 2140-01-24 15:08 | sinais vitais | sinais vitais: nenhum (nenhuma camada); NEWS2 5 | MIMIC-IV Demo chartevents, stay 33281088 |
| 32.0 | 2140-01-25 02:08 | sinais vitais | sinais vitais: observação (NEWS2); NEWS2 7 | MIMIC-IV Demo chartevents, stay 33281088 |
| 33.0 | 2140-01-25 03:08 | sinais vitais | sinais vitais: nenhum (nenhuma camada); NEWS2 5 | MIMIC-IV Demo chartevents, stay 33281088 |
| 38.0 | 2140-01-25 08:08 | sinais vitais | sinais vitais: observação (NEWS2); NEWS2 8 | MIMIC-IV Demo chartevents, stay 33281088 |
| 39.0 | 2140-01-25 09:08 | consulta | consulta consulta_02_dispneia: nível alerta; regras: dispneia + febre; voz alterada | Etapa 3 (salvo): outputs/consultas/consulta_02_dispneia |
| 39.0 | 2140-01-25 09:08 | ALERTA | ALERTA (antes: observação): consulta: consulta_02_dispneia: nível alerta (dispneia + febre); sintomas: Tosse seca, falta de ar, febre; voz alterada | fusão |
| 40.0 | 2140-01-25 10:08 | sinais vitais | sinais vitais: nenhum (nenhuma camada); NEWS2 6 | MIMIC-IV Demo chartevents, stay 33281088 |
| 41.0 | 2140-01-25 11:08 | sinais vitais | sinais vitais: observação (NEWS2); NEWS2 10 | MIMIC-IV Demo chartevents, stay 33281088 |
| 42.0 | 2140-01-25 12:08 | sinais vitais | sinais vitais: nenhum (nenhuma camada); NEWS2 5 | MIMIC-IV Demo chartevents, stay 33281088 |
| 43.0 | 2140-01-25 13:08 | sinais vitais | sinais vitais: alerta (NEWS2, z); NEWS2 11; SpO2 90% ALTERADA | MIMIC-IV Demo chartevents, stay 33281088 |
| 43.0 | 2140-01-25 13:08 | ALERTA | URGENTE (antes: alerta): regra R3 dispneia + SpO2: dispneia relatada na consulta e SpO2 90% nos sinais vitais (sobe de alerta para urgente) | sinais vitais: 2 camada(s) em alarme (NEWS2, z); NEWS2 11 (alto), |z| 5.4 em SpO2 | consulta: consulta_02_dispneia: nível alerta (dispneia + febre); sintomas: Tosse seca, falta de ar, febre; voz alterada | fusão |
| 44.0 | 2140-01-25 14:08 | sinais vitais | sinais vitais: observação (NEWS2); NEWS2 10 | MIMIC-IV Demo chartevents, stay 33281088 |
| 46.0 | 2140-01-25 16:08 | sinais vitais | sinais vitais: nenhum (nenhuma camada); NEWS2 4 | MIMIC-IV Demo chartevents, stay 33281088 |
| 47.0 | 2140-01-25 17:08 | sinais vitais | sinais vitais: alerta (NEWS2, z); NEWS2 11; SpO2 89% ALTERADA | MIMIC-IV Demo chartevents, stay 33281088 |
| 47.0 | 2140-01-25 17:08 | ALERTA | URGENTE (antes: alerta): regra R3 dispneia + SpO2: dispneia relatada na consulta e SpO2 89% nos sinais vitais (sobe de alerta para urgente) | sinais vitais: 2 camada(s) em alarme (NEWS2, z); NEWS2 11 (alto), |z| 7.8 em FC | consulta: consulta_02_dispneia: nível alerta (dispneia + febre); sintomas: Tosse seca, falta de ar, febre; voz alterada | fusão |
| 48.0 | 2140-01-25 18:08 | sinais vitais | sinais vitais: observação (NEWS2); NEWS2 10; SpO2 91% ALTERADA | MIMIC-IV Demo chartevents, stay 33281088 |
| 48.9 | 2140-01-25 19:00 | prescrição | prescrição nova: Heparin 3900 UNIT IV — classe: anticoagulante | MIMIC-IV Demo hosp/prescriptions |
| 49.0 | 2140-01-25 19:08 | sinais vitais | sinais vitais: nenhum (nenhuma camada); NEWS2 6; SpO2 91% ALTERADA | MIMIC-IV Demo chartevents, stay 33281088 |
| 50.0 | 2140-01-25 20:08 | sinais vitais | sinais vitais: alerta (NEWS2, z); NEWS2 11; SpO2 85% ALTERADA | MIMIC-IV Demo chartevents, stay 33281088 |
| 51.0 | 2140-01-25 21:08 | sinais vitais | sinais vitais: nenhum (nenhuma camada); NEWS2 4 | MIMIC-IV Demo chartevents, stay 33281088 |
| 53.0 | 2140-01-25 23:08 | sinais vitais | sinais vitais: alerta (NEWS2, IF); NEWS2 12; SpO2 85% ALTERADA | MIMIC-IV Demo chartevents, stay 33281088 |
| 54.0 | 2140-01-26 00:08 | sinais vitais | sinais vitais: observação (NEWS2); NEWS2 7 | MIMIC-IV Demo chartevents, stay 33281088 |
| 55.0 | 2140-01-26 01:08 | sinais vitais | sinais vitais: nenhum (nenhuma camada); NEWS2 5 | MIMIC-IV Demo chartevents, stay 33281088 |
| 56.0 | 2140-01-26 02:08 | sinais vitais | sinais vitais: observação (NEWS2); NEWS2 7 | MIMIC-IV Demo chartevents, stay 33281088 |
| 58.0 | 2140-01-26 04:08 | sinais vitais | sinais vitais: nenhum (nenhuma camada); NEWS2 4 | MIMIC-IV Demo chartevents, stay 33281088 |
| 60.0 | 2140-01-26 06:08 | sinais vitais | sinais vitais: observação (NEWS2); NEWS2 8 | MIMIC-IV Demo chartevents, stay 33281088 |
| 61.0 | 2140-01-26 07:08 | sinais vitais | sinais vitais: nenhum (nenhuma camada); NEWS2 4 | MIMIC-IV Demo chartevents, stay 33281088 |
| 64.0 | 2140-01-26 10:08 | sinais vitais | sinais vitais: observação (NEWS2); NEWS2 10; SpO2 88% ALTERADA | MIMIC-IV Demo chartevents, stay 33281088 |

## Estado final (consultável a qualquer momento: `Fusao.estado(paciente)`)

```json
{
 "paciente": "A",
 "t": 67.0,
 "nivel": "observação",
 "evidencias": [
  {
   "id": "vitais",
   "modalidade": "sinais vitais",
   "tipo": "estado das camadas",
   "nivel": "observação",
   "desde": 64.0,
   "ate": 69.0,
   "origem": "MIMIC-IV Demo chartevents, stay 33281088",
   "resumo": "1 camada(s) em alarme (NEWS2); NEWS2 7 (alto)",
   "evento": "A-0122",
   "dados": {
    "camadas": [
     "NEWS2"
    ],
    "news2": 7
   }
  }
 ],
 "medicamentos_ativos": [
  {
   "drug": "Heparin",
   "dose": "3900 UNIT",
   "via": "IV",
   "inicio": 48.86666666666667,
   "fim": 71.86666666666666,
   "classe": "anticoagulante",
   "inserida": false,
   "evento": "A-0101"
  },
  {
   "drug": "Acetaminophen",
   "dose": "500 mg",
   "via": "PO/NG",
   "inicio": 7.866666666666666,
   "fim": 819.8666666666667,
   "classe": null,
   "inserida": false,
   "evento": "A-0030"
  },
  {
   "drug": "Calcium Gluconate",
   "dose": "2 g",
   "via": "IV",
   "inicio": 1.8666666666666667,
   "fim": 188.86666666666667,
   "classe": null,
   "inserida": false,
   "evento": "A-0006"
  },
  {
   "drug": "Calcium Gluconate",
   "dose": "2 g",
   "via": "IV",
   "inicio": 1.8666666666666667,
   "fim": 188.86666666666667,
   "classe": null,
   "inserida": false,
   "evento": "A-0013"
  },
  {
   "drug": "Calcium Gluconate",
   "dose": "4 g",
   "via": "IV",
   "inicio": 1.8666666666666667,
   "fim": 188.86666666666667,
   "classe": null,
   "inserida": false,
   "evento": "A-0015"
  },
  {
   "drug": "CefePIME",
   "dose": "1 g",
   "via": "IV",
   "inicio": 18.866666666666667,
   "fim": 113.86666666666666,
   "classe": null,
   "inserida": false,
   "evento": "A-0058"
  },
  {
   "drug": "Dextrose 50%",
   "dose": "12.5 gm",
   "via": "IV",
   "inicio": 7.866666666666666,
   "fim": 819.8666666666667,
   "classe": null,
   "inserida": false,
   "evento": "A-0029"
  },
  {
   "drug": "FoLIC Acid",
   "dose": "1 mg",
   "via": "PO/NG",
   "inicio": 13.866666666666667,
   "fim": 819.8666666666667,
   "classe": null,
   "inserida": false,
   "evento": "A-0042"
  },
  {
   "drug": "Furosemide",
   "dose": "20 mg",
   "via": "IV",
   "inicio": 54.86666666666667,
   "fim": 77.86666666666666,
   "classe": null,
   "inserida": false,
   "evento": "A-0108"
  },
  {
   "drug": "Furosemide",
   "dose": "40 mg",
   "via": "IV",
   "inicio": 64.86666666666666,
   "fim": 87.86666666666666,
   "classe": null,
   "inserida": false,
   "evento": "A-0119"
  },
  {
   "drug": "Glucagon",
   "dose": "1 mg",
   "via": "IM",
   "inicio": 7.866666666666666,
   "fim": 819.8666666666667,
   "classe": null,
   "inserida": false,
   "evento": "A-0032"
  },
  {
   "drug": "Glucose Gel",
   "dose": "15 g",
   "via": "PO",
   "inicio": 7.866666666666666,
   "fim": 819.8666666666667,
   "classe": null,
   "inserida": false,
   "evento": "A-0031"
  },
  {
   "drug": "HYDROmorphone (Dilaudid)",
   "dose": "0.5 mg",
   "via": "IV",
   "inicio": 47.86666666666667,
   "fim": 70.86666666666666,
   "classe": null,
   "inserida": false,
   "evento": "A-0099"
  },
  {
   "drug": "Influenza Vaccine Quadrivalent",
   "dose": "0.5 mL",
   "via": "IM",
   "inicio": 1.8666666666666667,
   "fim": 376.8666666666667,
   "classe": null,
   "inserida": false,
   "evento": "A-0001"
  },
  {
   "drug": "Levothyroxine Sodium",
   "dose": "25 mcg",
   "via": "IV",
   "inicio": 37.86666666666667,
   "fim": 423.8666666666667,
   "classe": null,
   "inserida": false,
   "evento": "A-0085"
  },
  {
   "drug": "Lidocaine 1% (For PICC/Midline Insertions)",
   "dose": "5 mL",
   "via": "SC",
   "inicio": 19.866666666666667,
   "fim": 108.86666666666666,
   "classe": null,
   "inserida": false,
   "evento": "A-0060"
  },
  {
   "drug": "Magnesium Sulfate",
   "dose": "2 gm",
   "via": "IV",
   "inicio": 1.8666666666666667,
   "fim": 453.8666666666667,
   "classe": null,
   "inserida": false,
   "evento": "A-0003"
  },
  {
   "drug": "Magnesium Sulfate",
   "dose": "2 gm",
   "via": "IV",
   "inicio": 1.8666666666666667,
   "fim": 453.8666666666667,
   "classe": null,
   "inserida": false,
   "evento": "A-0004"
  },
  {
   "drug": "Magnesium Sulfate",
   "dose": "4 gm",
   "via": "IV",
   "inicio": 1.8666666666666667,
   "fim": 453.8666666666667,
   "classe": null,
   "inserida": false,
   "evento": "A-0014"
  },
  {
   "drug": "MetRONIDAZOLE (FLagyl)",
   "dose": "500 mg",
   "via": "IV",
   "inicio": 1.8666666666666667,
   "fim": 113.86666666666666,
   "classe": null,
   "inserida": false,
   "evento": "A-0007"
  },
  {
   "drug": "Multivitamins",
   "dose": "1 TAB",
   "via": "PO/NG",
   "inicio": 13.866666666666667,
   "fim": 207.86666666666667,
   "classe": null,
   "inserida": false,
   "evento": "A-0043"
  },
  {
   "drug": "NORepinephrine",
   "dose": "8 mg",
   "via": "IV DRIP",
   "inicio": 15.866666666666667,
   "fim": 136.86666666666667,
   "classe": null,
   "inserida": false,
   "evento": "A-0053"
  },
  {
   "drug": "Nicotine Patch",
   "dose": "14 mg",
   "via": "TD",
   "inicio": 13.866666666666667,
   "fim": 819.8666666666667,
   "classe": null,
   "inserida": false,
   "evento": "A-0046"
  },
  {
   "drug": "Ondansetron",
   "dose": "4 mg",
   "via": "IV",
   "inicio": 13.866666666666667,
   "fim": 423.8666666666667,
   "classe": null,
   "inserida": false,
   "evento": "A-0041"
  },
  {
   "drug": "Phosphorus",
   "dose": "500 mg",
   "via": "PO",
   "inicio": 43.86666666666667,
   "fim": 114.86666666666666,
   "classe": null,
   "inserida": false,
   "evento": "A-0094"
  },
  {
   "drug": "Potassium Chloride",
   "dose": "40 mEq",
   "via": "IV",
   "inicio": 1.8666666666666667,
   "fim": 453.8666666666667,
   "classe": null,
   "inserida": false,
   "evento": "A-0002"
  },
  {
   "drug": "Potassium Chloride",
   "dose": "60 mEq",
   "via": "IV",
   "inicio": 1.8666666666666667,
   "fim": 453.8666666666667,
   "classe": null,
   "inserida": false,
   "evento": "A-0008"
  },
  {
   "drug": "Potassium Chloride",
   "dose": "20 mEq",
   "via": "IV",
   "inicio":
```
