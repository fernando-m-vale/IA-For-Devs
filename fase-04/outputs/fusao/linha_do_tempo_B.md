# Linha do tempo — B — cardiotoxicidade

COMPOSIÇÕES para demonstração: cada paciente junta uma estadia real do MIMIC-IV Demo com gravações encenadas pelo autor e vídeos de outras pessoas (UR Fall, REHAB24-6). Não são pacientes reais nem casos clínicos.

Estadia 35065627 (paciente MIMIC 10021487, grupo teste da Etapa 4; 41 h). Critério: estadia estável: nenhum alerta da fusão com os dados reais (sinais vitais e prescrições), >= 36 h.

91 eventos simulados; abaixo, só os que mudam algo (horas de sinais vitais sem mudança de nível omitidas).

| t (h) | relógio | modalidade | evento | origem |
|---|---|---|---|---|
| 0.0 | 2117-03-07 23:06 | prescrição | prescrição histórico (antes da UTI): Heparin 5000 UNIT SC — classe: anticoagulante | MIMIC-IV Demo hosp/prescriptions |
| 3.0 | 2117-03-08 02:06 | sinais vitais | sinais vitais: observação (NEWS2); NEWS2 7 | MIMIC-IV Demo chartevents, stay 35065627 |
| 4.0 | 2117-03-08 03:06 | prescrição | prescrição nova: Trastuzumab 420 mg IV [INSERIDA] — classe: cardiotóxico (trastuzumabe/antraciclina) | INSERIDA pela composição (não existe no MIMIC) |
| 4.0 | 2117-03-08 03:06 | sinais vitais | sinais vitais: nenhum (nenhuma camada); NEWS2 6 | MIMIC-IV Demo chartevents, stay 35065627 |
| 6.0 | 2117-03-08 05:06 | sinais vitais | sinais vitais: observação (NEWS2); NEWS2 8; SpO2 91% ALTERADA | MIMIC-IV Demo chartevents, stay 35065627 |
| 7.0 | 2117-03-08 06:06 | sinais vitais | sinais vitais: nenhum (nenhuma camada); NEWS2 4 | MIMIC-IV Demo chartevents, stay 35065627 |
| 8.9 | 2117-03-08 08:00 | prescrição | prescrição nova: Heparin 5000 UNIT SC — classe: anticoagulante | MIMIC-IV Demo hosp/prescriptions |
| 12.0 | 2117-03-08 11:06 | sinais vitais | sinais vitais: nenhum (nenhuma camada); NEWS2 5; SpO2 91% ALTERADA | MIMIC-IV Demo chartevents, stay 35065627 |
| 30.0 | 2117-03-09 05:07 | consulta | consulta consulta_03_fadiga: nível observação; regras: nenhuma; voz alterada | Etapa 3 (salvo): outputs/consultas/consulta_03_fadiga |
| 30.0 | 2117-03-09 05:07 | ALERTA | ALERTA (antes: nenhum): regra R1 sintoma cardíaco + cardiotóxico: sintoma cardíaco na consulta (inchadas, meio acelerado) com Trastuzumab [inserido] ativo | fusão |

## Estado final (consultável a qualquer momento: `Fusao.estado(paciente)`)

```json
{
 "paciente": "B",
 "t": 41.0,
 "nivel": "alerta",
 "evidencias": [
  {
   "id": "consulta",
   "modalidade": "consulta",
   "tipo": "áudio",
   "nivel": "observação",
   "desde": 30.016,
   "ate": 54.016,
   "origem": "Etapa 3 (salvo): outputs/consultas/consulta_03_fadiga",
   "resumo": "consulta_03_fadiga: nível observação (nenhuma regra da Etapa 3); sintomas: cansada, cansaço, enjoo, inchadas, mal, meio acelerado; voz alterada",
   "evento": "B-0076",
   "dados": {
    "cuis": [
     "C0015672",
     "C0018787",
     "C0027497",
     "C0030252",
     "C0038999",
     "C3273341"
    ],
    "sintomas": [
     "cansada",
     "cansaço",
     "enjoo",
     "inchadas",
     "mal",
     "meio acelerado"
    ],
    "textos_por_cui": {
     "C0015672": [
      "cansada",
      "cansaço"
     ],
     "C3273341": [
      "mal"
     ],
     "C0027497": [
      "enjoo",
      "enjoo"
     ],
     "C0018787": [
      "coração"
     ],
     "C0030252": [
      "meio acelerado"
     ],
     "C0038999": [
      "inchadas"
     ]
    }
   }
  }
 ],
 "medicamentos_ativos": [
  {
   "drug": "Trastuzumab",
   "dose": "420 mg",
   "via": "IV",
   "inicio": 4.0,
   "fim": 508.0,
   "classe": "cardiotóxico (trastuzumabe/antraciclina)",
   "inserida": true,
   "evento": "B-0030"
  },
  {
   "drug": "Heparin",
   "dose": "5000 UNIT",
   "via": "SC",
   "inicio": 8.894166666666667,
   "fim": 129.89416666666668,
   "classe": "anticoagulante",
   "inserida": false,
   "evento": "B-0038"
  },
  {
   "drug": "Albumin 25% (12.5g / 50mL)",
   "dose": "25 g",
   "via": "IV",
   "inicio": 34.89416666666666,
   "fim": 42.89416666666666,
   "classe": null,
   "inserida": false,
   "evento": "B-0082"
  },
  {
   "drug": "Calcium Gluconate",
   "dose": "4 g",
   "via": "IV",
   "inicio": 10.894166666666667,
   "fim": 42.89416666666666,
   "classe": null,
   "inserida": false,
   "evento": "B-0041"
  },
  {
   "drug": "Calcium Gluconate",
   "dose": "2 g",
   "via": "IV",
   "inicio": 10.894166666666667,
   "fim": 42.89416666666666,
   "classe": null,
   "inserida": false,
   "evento": "B-0042"
  },
  {
   "drug": "Calcium Gluconate",
   "dose": "2 g",
   "via": "IV",
   "inicio": 10.894166666666667,
   "fim": 42.89416666666666,
   "classe": null,
   "inserida": false,
   "evento": "B-0044"
  },
  {
   "drug": "Dextrose 50%",
   "dose": "12.5 gm",
   "via": "IV",
   "inicio": 0.8941666666666667,
   "fim": 446.89416666666665,
   "classe": null,
   "inserida": false,
   "evento": "B-0026"
  },
  {
   "drug": "Famotidine",
   "dose": "20 mg",
   "via": "IV",
   "inicio": 0.8941666666666667,
   "fim": 129.89416666666668,
   "classe": null,
   "inserida": false,
   "evento": "B-0023"
  },
  {
   "drug": "Furosemide",
   "dose": "20 mg",
   "via": "IV",
   "inicio": 38.89416666666666,
   "fim": 42.89416666666666,
   "classe": null,
   "inserida": false,
   "evento": "B-0087"
  },
  {
   "drug": "Glucagon",
   "dose": "1 mg",
   "via": "IM",
   "inicio": 0.8941666666666667,
   "fim": 446.89416666666665,
   "classe": null,
   "inserida": false,
   "evento": "B-0024"
  },
  {
   "drug": "Magnesium Sulfate",
   "dose": "4 gm",
   "via": "IV",
   "inicio": 10.894166666666667,
   "fim": 42.89416666666666,
   "classe": null,
   "inserida": false,
   "evento": "B-0043"
  },
  {
   "drug": "Magnesium Sulfate",
   "dose": "2 gm",
   "via": "IV",
   "inicio": 10.894166666666667,
   "fim": 42.89416666666666,
   "classe": null,
   "inserida": false,
   "evento": "B-0046"
  },
  {
   "drug": "Magnesium Sulfate",
   "dose": "2 gm",
   "via": "IV",
   "inicio": 10.894166666666667,
   "fim": 42.89416666666666,
   "classe": null,
   "inserida": false,
   "evento": "B-0049"
  },
  {
   "drug": "Potassium Chloride",
   "dose": "20 mEq",
   "via": "IV",
   "inicio": 10.894166666666667,
   "fim": 42.89416666666666,
   "classe": null,
   "inserida": false,
   "evento": "B-0045"
  },
  {
   "drug": "Potassium Chloride",
   "dose": "40 mEq",
   "via": "IV",
   "inicio": 10.894166666666667,
   "fim": 42.89416666666666,
   "classe": null,
   "inserida": false,
   "evento": "B-0047"
  },
  {
   "drug": "Potassium Chloride",
   "dose": "60 mEq",
   "via": "IV",
   "inicio": 10.894166666666667,
   "fim": 42.89416666666666,
   "classe": null,
   "inserida": false,
   "evento": "B-0048"
  },
  {
   "drug": "Potassium Phosphate",
   "dose": "30 mmol",
   "via": "IV",
   "inicio": 17.894166666666667,
   "fim": 42.89416666666666,
   "classe": null,
   "inserida": false,
   "evento": "B-0060"
  },
  {
   "drug": "Potassium Phosphate",
   "dose": "15 mmol",
   "via": "IV",
   "inicio": 17.894166666666667,
   "fim": 42.89416666666666,
   "classe": null,
   "inserida": false,
   "evento": "B-0062"
  },
  {
   "drug": "Sodium Chloride 0.9%  Flush",
   "dose": "3 mL",
   "via": "IV",
   "inicio": 0.8941666666666667,
   "fim": 476.89416666666665,
   "classe": null,
   "inserida": false,
   "evento": "B-0022"
  },
  {
   "drug": "Sodium Chloride 0.9%  Flush",
   "dose": "3 mL",
   "via": "IV",
   "inicio": 0.8941666666666667,
   "fim": 42.89416666666666,
   "classe": null,
   "inserida": false,
   "evento": "B-0025"
  },
  {
   "drug": "Sodium Chloride 0.9%  Flush",
   "dose": "10 mL",
   "via": "IV",
   "inicio": 15.894166666666667,
   "fim": 54.89416666666666,
   "classe": null,
   "inserida": false,
   "evento": "B-0055"
  }
 ],
 "regras_ativas": [
  {
   "regra": "R1 sintoma cardíaco + cardiotóxico",
   "nivel": "alerta",
   "motivo": "sintoma cardíaco na consulta (inchadas, meio acelerado) com Trastuzumab [inserido] ativo"
  }
 ],
 "alertas": 1
}
```
