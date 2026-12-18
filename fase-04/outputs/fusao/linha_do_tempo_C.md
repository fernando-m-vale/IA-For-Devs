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
