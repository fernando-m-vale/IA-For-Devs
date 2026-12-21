# Linha do tempo — C — queda em uso de anticoagulante

COMPOSIÇÕES para demonstração: cada paciente junta uma estadia real do MIMIC-IV Demo com gravações encenadas pelo autor e vídeos de outras pessoas (UR Fall, REHAB24-6). Não são pacientes reais nem casos clínicos.

Estadia 36734659 (paciente MIMIC 10015860, grupo teste da Etapa 4; 15 h). Critério: anticoagulante real ativo (Heparin SC); queda 2 h após o início (mínimo 6 h): hora 6; sem alerta da fusão antes da queda.

42 eventos simulados; abaixo, só os que mudam algo (horas de sinais vitais sem mudança de nível omitidas).

| t (h) | relógio | modalidade | evento | origem |
|---|---|---|---|---|
| 1.5 | 2192-05-12 11:00 | prescrição | prescrição nova: Heparin 5000 UNIT SC — classe: anticoagulante | MIMIC-IV Demo hosp/prescriptions |
| 6.0 | 2192-05-12 15:31 | vídeo | vídeo fall-01: queda (vídeo + acelerômetro; Etapa 2: urgente) | Etapa 2 (salvo): outputs/relatorios/fall-01 |
| 6.0 | 2192-05-12 15:31 | ALERTA | URGENTE (antes: nenhum): vídeo: queda detectada por vídeo e acelerômetro (fall-01; nível da Etapa 2: urgente) | regra R2 queda + anticoagulante: queda com anticoagulante ativo (Heparin SC): risco de sangramento | fusão |

## Estado final (consultável a qualquer momento: `Fusao.estado(paciente)`)

```json
{
 "paciente": "C",
 "t": 15.0,
 "nivel": "urgente",
 "evidencias": [
  {
   "id": "queda",
   "modalidade": "vídeo",
   "tipo": "queda",
   "nivel": "urgente",
   "desde": 6.001029722222222,
   "ate": 30.00102972222222,
   "origem": "Etapa 2 (salvo): outputs/relatorios/fall-01",
   "resumo": "queda detectada por vídeo e acelerômetro (fall-01; nível da Etapa 2: urgente)",
   "evento": "C-0028",
   "dados": {
    "sensores": [
     "vídeo",
     "acelerômetro"
    ]
   }
  }
 ],
 "medicamentos_ativos": [
  {
   "drug": "Heparin",
   "dose": "5000 UNIT",
   "via": "SC",
   "inicio": 1.4833333333333334,
   "fim": 373.48333333333335,
   "classe": "anticoagulante",
   "inserida": false,
   "evento": "C-0008"
  },
  {
   "drug": "Acetaminophen",
   "dose": "650 mg",
   "via": "PO/NG",
   "inicio": 13.483333333333333,
   "fim": 95.48333333333333,
   "classe": null,
   "inserida": false,
   "evento": "C-0039"
  },
  {
   "drug": "Atorvastatin",
   "dose": "20 mg",
   "via": "PO/NG",
   "inicio": 1.4833333333333334,
   "fim": 373.48333333333335,
   "classe": null,
   "inserida": false,
   "evento": "C-0020"
  },
  {
   "drug": "Bisacodyl",
   "dose": "10 mg",
   "via": "PR",
   "inicio": 1.4833333333333334,
   "fim": 361.48333333333335,
   "classe": null,
   "inserida": false,
   "evento": "C-0004"
  },
  {
   "drug": "Bisacodyl",
   "dose": "10 mg",
   "via": "PO",
   "inicio": 1.4833333333333334,
   "fim": 361.48333333333335,
   "classe": null,
   "inserida": false,
   "evento": "C-0013"
  },
  {
   "drug": "Calcitriol",
   "dose": "0.25 mcg",
   "via": "PO",
   "inicio": 1.4833333333333334,
   "fim": 373.48333333333335,
   "classe": null,
   "inserida": false,
   "evento": "C-0002"
  },
  {
   "drug": "Calcium Carbonate",
   "dose": "500 mg",
   "via": "PO/NG",
   "inicio": 1.4833333333333334,
   "fim": 48.483333333333334,
   "classe": null,
   "inserida": false,
   "evento": "C-0018"
  },
  {
   "drug": "Calcium Gluconate",
   "dose": "2 g",
   "via": "IV",
   "inicio": 1.4833333333333334,
   "fim": 15.483333333333333,
   "classe": null,
   "inserida": false,
   "evento": "C-0006"
  },
  {
   "drug": "Calcium Gluconate",
   "dose": "2 g",
   "via": "IV",
   "inicio": 1.4833333333333334,
   "fim": 15.483333333333333,
   "classe": null,
   "inserida": false,
   "evento": "C-0015"
  },
  {
   "drug": "Calcium Gluconate",
   "dose": "4 g",
   "via": "IV",
   "inicio": 1.4833333333333334,
   "fim": 15.483333333333333,
   "classe": null,
   "inserida": false,
   "evento": "C-0017"
  },
  {
   "drug": "Clindamycin",
   "dose": "600 mg",
   "via": "IV",
   "inicio": 6.483333333333333,
   "fim": 148.48333333333332,
   "classe": null,
   "inserida": false,
   "evento": "C-0029"
  },
  {
   "drug": "Dextrose 50%",
   "dose": "12.5 gm",
   "via": "IV",
   "inicio": 1.4833333333333334,
   "fim": 373.48333333333335,
   "classe": null,
   "inserida": false,
   "evento": "C-0005"
  },
  {
   "drug": "Docusate Sodium",
   "dose": "100 mg",
   "via": "PO",
   "inicio": 1.4833333333333334,
   "fim": 15.483333333333333,
   "classe": null,
   "inserida": false,
   "evento": "C-0019"
  },
  {
   "drug": "Glucagon",
   "dose": "1 mg",
   "via": "IM",
   "inicio": 1.4833333333333334,
   "fim": 373.48333333333335,
   "classe": null,
   "inserida": false,
   "evento": "C-0014"
  },
  {
   "drug": "Glucose Gel",
   "dose": "15 g",
   "via": "PO",
   "inicio": 1.4833333333333334,
   "fim": 373.48333333333335,
   "classe": null,
   "inserida": false,
   "evento": "C-0010"
  },
  {
   "drug": "Insulin",
   "dose": "10 UNIT",
   "via": "SC",
   "inicio": 2.4833333333333334,
   "fim": 15.483333333333333,
   "classe": null,
   "inserida": false,
   "evento": "C-0022"
  },
  {
   "drug": "Insulin",
   "dose": "10 UNIT",
   "via": "SC",
   "inicio": 6.483333333333333,
   "fim": 15.483333333333333,
   "classe": null,
   "inserida": false,
   "evento": "C-0030"
  },
  {
   "drug": "Magnesium Sulfate",
   "dose": "2 gm",
   "via": "IV",
   "inicio": 1.4833333333333334,
   "fim": 15.483333333333333,
   "classe": null,
   "inserida": false,
   "evento": "C-0001"
  },
  {
   "drug": "Magnesium Sulfate",
   "dose": "4 gm",
   "via": "IV",
   "inicio": 1.4833333333333334,
   "fim": 15.483333333333333,
   "classe": null,
   "inserida": false,
   "evento": "C-0009"
  },
  {
   "drug": "Magnesium Sulfate",
   "dose": "2 gm",
   "via": "IV",
   "inicio": 1.4833333333333334,
   "fim": 15.483333333333333,
   "classe": null,
   "inserida": false,
   "evento": "C-0016"
  },
  {
   "drug": "OxyCODONE (Immediate Release)",
   "dose": "2.5 mg",
   "via": "PO/NG",
   "inicio": 13.483333333333333,
   "fim": 15.483333333333333,
   "classe": null,
   "inserida": false,
   "evento": "C-0038"
  },
  {
   "drug": "Senna",
   "dose": "8.6 mg",
   "via": "PO",
   "inicio": 1.4833333333333334,
   "fim": 361.48333333333335,
   "classe": null,
   "inserida": false,
   "evento": "C-0003"
  },
  {
   "drug": "Sodium Bicarbonate",
   "dose": "1300 mg",
   "via": "PO/NG",
   "inicio": 1.4833333333333334,
   "fim": 15.483333333333333,
   "classe": null,
   "inserida": false,
   "evento": "C-0011"
  },
  {
   "drug": "Vitamin D",
   "dose": "2000 UNIT",
   "via": "PO/NG",
   "inicio": 1.4833333333333334,
   "fim": 373.48333333333335,
   "classe": null,
   "inserida": false,
   "evento": "C-0012"
  }
 ],
 "regras_ativas": [
  {
   "regra": "R2 queda + anticoagulante",
   "nivel": "urgente",
   "motivo": "queda com anticoagulante ativo (Heparin SC): risco de sangramento"
  }
 ],
 "alertas": 1
}
```
