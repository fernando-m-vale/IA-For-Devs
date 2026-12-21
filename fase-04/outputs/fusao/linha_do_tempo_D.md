# Linha do tempo — D — controle

COMPOSIÇÕES para demonstração: cada paciente junta uma estadia real do MIMIC-IV Demo com gravações encenadas pelo autor e vídeos de outras pessoas (UR Fall, REHAB24-6). Não são pacientes reais nem casos clínicos.

Estadia 32604416 (paciente MIMIC 10005817, grupo teste da Etapa 4; 56 h). Critério: outra estadia estável (mesmo critério de B), de outro paciente MIMIC.

154 eventos simulados; abaixo, só os que mudam algo (horas de sinais vitais sem mudança de nível omitidas).

| t (h) | relógio | modalidade | evento | origem |
|---|---|---|---|---|
| 0.0 | 2132-12-15 09:29 | prescrição | prescrição histórico (antes da UTI): Potassium Chloride 20 mEq PO — mudança ≥3x | MIMIC-IV Demo hosp/prescriptions |
| 10.0 | 2132-12-15 19:29 | sinais vitais | sinais vitais: observação (NEWS2); NEWS2 9 | MIMIC-IV Demo chartevents, stay 32604416 |
| 12.0 | 2132-12-15 21:29 | sinais vitais | sinais vitais: nenhum (nenhuma camada); NEWS2 5 | MIMIC-IV Demo chartevents, stay 32604416 |
| 12.0 | 2132-12-15 21:29 | consulta | consulta consulta_01_controle: nível nenhum; regras: nenhuma | Etapa 3 (salvo): outputs/consultas/consulta_01_controle |
| 14.0 | 2132-12-15 23:29 | sinais vitais | sinais vitais: observação (NEWS2); NEWS2 9 | MIMIC-IV Demo chartevents, stay 32604416 |
| 15.0 | 2132-12-16 00:29 | sinais vitais | sinais vitais: nenhum (nenhuma camada); NEWS2 6 | MIMIC-IV Demo chartevents, stay 32604416 |
| 17.0 | 2132-12-16 02:29 | sinais vitais | sinais vitais: observação (NEWS2); NEWS2 7 | MIMIC-IV Demo chartevents, stay 32604416 |
| 18.0 | 2132-12-16 03:29 | sinais vitais | sinais vitais: nenhum (nenhuma camada); NEWS2 5 | MIMIC-IV Demo chartevents, stay 32604416 |
| 19.0 | 2132-12-16 04:29 | sinais vitais | sinais vitais: observação (NEWS2); NEWS2 7 | MIMIC-IV Demo chartevents, stay 32604416 |
| 20.0 | 2132-12-16 05:29 | sinais vitais | sinais vitais: nenhum (nenhuma camada); NEWS2 6 | MIMIC-IV Demo chartevents, stay 32604416 |
| 20.0 | 2132-12-16 05:29 | vídeo | vídeo PM_000: fisioterapia, 0 de 2 repetições avaliadas incorretas | Etapa 2 (salvo): previsões calibradas, vídeo PM_000 |
| 21.0 | 2132-12-16 06:29 | sinais vitais | sinais vitais: observação (NEWS2); NEWS2 8 | MIMIC-IV Demo chartevents, stay 32604416 |
| 22.0 | 2132-12-16 07:29 | sinais vitais | sinais vitais: nenhum (nenhuma camada); NEWS2 6 | MIMIC-IV Demo chartevents, stay 32604416 |
| 24.0 | 2132-12-16 09:29 | sinais vitais | sinais vitais: observação (NEWS2); NEWS2 7 | MIMIC-IV Demo chartevents, stay 32604416 |
| 25.0 | 2132-12-16 10:29 | sinais vitais | sinais vitais: nenhum (nenhuma camada); NEWS2 5 | MIMIC-IV Demo chartevents, stay 32604416 |
| 26.0 | 2132-12-16 11:29 | sinais vitais | sinais vitais: observação (z); NEWS2 2 | MIMIC-IV Demo chartevents, stay 32604416 |
| 27.0 | 2132-12-16 12:29 | sinais vitais | sinais vitais: nenhum (nenhuma camada); NEWS2 4 | MIMIC-IV Demo chartevents, stay 32604416 |
| 29.0 | 2132-12-16 14:29 | sinais vitais | sinais vitais: observação (NEWS2); NEWS2 7; SpO2 91% ALTERADA | MIMIC-IV Demo chartevents, stay 32604416 |
| 30.0 | 2132-12-16 15:29 | sinais vitais | sinais vitais: nenhum (nenhuma camada); NEWS2 2 | MIMIC-IV Demo chartevents, stay 32604416 |

## Estado final (consultável a qualquer momento: `Fusao.estado(paciente)`)

```json
{
 "paciente": "D",
 "t": 56.0,
 "nivel": "nenhum",
 "evidencias": [],
 "medicamentos_ativos": [
  {
   "drug": "Acetaminophen",
   "dose": "650 mg",
   "via": "PR",
   "inicio": -0.4836111111111111,
   "fim": 56.51638888888889,
   "classe": null,
   "inserida": false,
   "evento": "D-0056"
  },
  {
   "drug": "Acetaminophen",
   "dose": "650 mg",
   "via": "PO",
   "inicio": -0.4836111111111111,
   "fim": 56.51638888888889,
   "classe": null,
   "inserida": false,
   "evento": "D-0060"
  },
  {
   "drug": "Acetaminophen IV",
   "dose": "1000 mg",
   "via": "IV",
   "inicio": 5.516388888888889,
   "fim": 56.51638888888889,
   "classe": null,
   "inserida": false,
   "evento": "D-0067"
  },
  {
   "drug": "Albumin 5% (12.5g / 250mL)",
   "dose": "12.5 g",
   "via": "IV",
   "inicio": 50.51638888888889,
   "fim": 56.51638888888889,
   "classe": null,
   "inserida": false,
   "evento": "D-0147"
  },
  {
   "drug": "Aspirin EC",
   "dose": "81 mg",
   "via": "PO",
   "inicio": -1.4836111111111112,
   "fim": 56.51638888888889,
   "classe": null,
   "inserida": false,
   "evento": "D-0040"
  },
  {
   "drug": "Atorvastatin",
   "dose": "80 mg",
   "via": "PO/NG",
   "inicio": -1.4836111111111112,
   "fim": 56.51638888888889,
   "classe": null,
   "inserida": false,
   "evento": "D-0044"
  },
  {
   "drug": "Calcium Gluconate",
   "dose": "2 g",
   "via": "IV",
   "inicio": -0.4836111111111111,
   "fim": 56.51638888888889,
   "classe": null,
   "inserida": false,
   "evento": "D-0047"
  },
  {
   "drug": "Ciprofloxacin HCl",
   "dose": "500 mg",
   "via": "PO/NG",
   "inicio": -0.4836111111111111,
   "fim": 56.51638888888889,
   "classe": null,
   "inserida": false,
   "evento": "D-0049"
  },
  {
   "drug": "Dextrose 50%",
   "dose": "12.5 gm",
   "via": "IV",
   "inicio": 27.51638888888889,
   "fim": 56.51638888888889,
   "classe": null,
   "inserida": false,
   "evento": "D-0115"
  },
  {
   "drug": "Docusate Sodium",
   "dose": "100 mg",
   "via": "PO/NG",
   "inicio": 10.516388888888889,
   "fim": 56.51638888888889,
   "classe": null,
   "inserida": false,
   "evento": "D-0080"
  },
  {
   "drug": "Docusate Sodium",
   "dose": "100 mg",
   "via": "PO/NG",
   "inicio": 10.516388888888889,
   "fim": 56.51638888888889,
   "classe": null,
   "inserida": false,
   "evento": "D-0081"
  },
  {
   "drug": "Furosemide",
   "dose": "40 mg",
   "via": "IV",
   "inicio": 28.51638888888889,
   "fim": 56.51638888888889,
   "classe": null,
   "inserida": false,
   "evento": "D-0119"
  },
  {
   "drug": "GlipiZIDE XL",
   "dose": "5 mg",
   "via": "PO",
   "inicio": 27.51638888888889,
   "fim": 56.51638888888889,
   "classe": null,
   "inserida": false,
   "evento": "D-0116"
  },
  {
   "drug": "Glucagon",
   "dose": "1 mg",
   "via": "IM",
   "inicio": 27.51638888888889,
   "fim": 56.51638888888889,
   "classe": null,
   "inserida": false,
   "evento": "D-0113"
  },
  {
   "drug": "Glucose Gel",
   "dose": "15 g",
   "via": "PO",
   "inicio": 27.51638888888889,
   "fim": 56.51638888888889,
   "classe": null,
   "inserida": false,
   "evento": "D-0117"
  },
  {
   "drug": "Insulin",
   "dose": "30 UNIT",
   "via": "SC",
   "inicio": 22.51638888888889,
   "fim": 56.51638888888889,
   "classe": null,
   "inserida": false,
   "evento": "D-0101"
  },
  {
   "drug": "Insulin",
   "dose": "20 UNIT",
   "via": "SC",
   "inicio": 46.51638888888889,
   "fim": 95.51638888888888,
   "classe": null,
   "inserida": false,
   "evento": "D-0140"
  },
  {
   "drug": "Magnesium Sulfate",
   "dose": "2 gm",
   "via": "IV",
   "inicio": -0.4836111111111111,
   "fim": 56.51638888888889,
   "classe": null,
   "inserida": false,
   "evento": "D-0045"
  },
  {
   "drug": "Milk of Magnesia",
   "dose": "30 mL",
   "via": "PO",
   "inicio": -1.4836111111111112,
   "fim": 56.51638888888889,
   "classe": null,
   "inserida": false,
   "evento": "D-0039"
  },
  {
   "drug": "Milk of Magnesia",
   "dose": "30 mL",
   "via": "PO",
   "inicio": 46.51638888888889,
   "fim": 129.51638888888888,
   "classe": null,
   "inserida": false,
   "evento": "D-0141"
  },
  {
   "drug": "Ondansetron",
   "dose": "4 mg",
   "via": "IV",
   "inicio": 9.516388888888889,
   "fim": 56.51638888888889,
   "classe": null,
   "inserida": false,
   "evento": "D-0076"
  },
  {
   "drug": "Polyethylene Glycol",
   "dose": "17 g",
   "via": "PO/NG",
   "inicio": -0.4836111111111111,
   "fim": 56.51638888888889,
   "classe": null,
   "inserida": false,
   "evento": "D-0046"
  },
  {
   "drug": "Potassium Chloride",
   "dose": "20 mEq",
   "via": "IV",
   "inicio": -0.4836111111111111,
   "fim": 56.51638888888889,
   "classe": null,
   "inserida": false,
   "evento": "D-0051"
  },
  {
   "drug": "Potassium Chloride",
   "dose": "20 mEq",
   "via": "PO",
   "inicio": 47.51638888888889,
   "fim": 56.51638888888889,
   "classe": null,
   "inserida": false,
   "evento": "D-0143"
  },
  {
   "drug": "QUEtiapine Fumarate",
   "dose": "50 mg",
   "via": "PO/NG",
   "inicio": 12.516388888888889,
   "fim": 56.51638888888889,
   "classe": null,
   "inserida": false,
   "evento": "D-0087"
  },
  {
   "drug": "Ranitidine",
   "dose": "150 mg",
   "via": "PO/NG",
   "inicio": 10.516388888888889,
   "fim": 56.51638888888889,
   "classe": null,
   "inserida": false,
   "evento": "D-0079"
  },
  {
   "drug": "Ranitidine",
   "dose": "150 mg",
   "via": "PO/NG",
   "inicio": 10.516388888888889,
   "fim": 56.51638888888889,
   "classe": null,
   "inserida": false,
   "evento": "D-0082"
  },
  {
   "drug": "Sodium Chloride 0.9%  Flush",
   "dose": "3 mL",
   "via": "IV",
   "inicio": -1.4836111111111112,
   "fim": 56.51638888888889,
   "classe": null,
   "inserida": false,
   "evento": "D-0038"
  },
  {
   "drug": "Sodium Chloride 0.9%  Flush",
   "dose": "10 mL",
   "via": "IV",
   "inicio": -1.4836111111111112,
   "fim": 56.51638888888889,
   "classe": null,
   "inserida": false,
   "evento": "D-0041"
  },
  {
   "drug": "Sodium Chloride Nasal",
   "dose": "2 SPRY",
   "via": "NU"
```
