# Linha do tempo — D — controle

COMPOSIÇÕES para demonstração: cada paciente junta uma estadia real do MIMIC-IV Demo com gravações encenadas pelo autor e vídeos de outras pessoas (UR Fall, REHAB24-6). Não são pacientes reais nem casos clínicos.

Estadia 38559363 (paciente MIMIC 10039708, grupo teste da Etapa 4; 44 h). Critério: outra estadia estável (mesmo critério de B).

64 eventos simulados; abaixo, só os que mudam algo (horas de sinais vitais sem mudança de nível omitidas).

| t (h) | relógio | modalidade | evento | origem |
|---|---|---|---|---|
| 1.3 | 2140-06-18 03:00 | prescrição | prescrição nova: Heparin 5000 UNIT SC — classe: anticoagulante | MIMIC-IV Demo hosp/prescriptions |
| 12.0 | 2140-06-18 13:41 | consulta | consulta consulta_01_controle: nível nenhum; regras: nenhuma | Etapa 3 (salvo): outputs/consultas/consulta_01_controle |
| 13.0 | 2140-06-18 14:41 | sinais vitais | sinais vitais: observação (z); NEWS2 6 | MIMIC-IV Demo chartevents, stay 38559363 |
| 14.0 | 2140-06-18 15:41 | sinais vitais | sinais vitais: nenhum (nenhuma camada); NEWS2 3 | MIMIC-IV Demo chartevents, stay 38559363 |
| 20.0 | 2140-06-18 21:41 | vídeo | vídeo PM_000: fisioterapia, 0 de 2 repetições avaliadas incorretas | Etapa 2 (salvo): previsões calibradas, vídeo PM_000 |
| 27.0 | 2140-06-19 04:41 | sinais vitais | sinais vitais: observação (z); NEWS2 0 | MIMIC-IV Demo chartevents, stay 38559363 |
| 28.0 | 2140-06-19 05:41 | sinais vitais | sinais vitais: nenhum (nenhuma camada); NEWS2 1 | MIMIC-IV Demo chartevents, stay 38559363 |
| 39.0 | 2140-06-19 16:41 | sinais vitais | sinais vitais: observação (z); NEWS2 3 | MIMIC-IV Demo chartevents, stay 38559363 |
| 40.0 | 2140-06-19 17:41 | sinais vitais | sinais vitais: nenhum (nenhuma camada); NEWS2 1 | MIMIC-IV Demo chartevents, stay 38559363 |

## Estado final (consultável a qualquer momento: `Fusao.estado(paciente)`)

```json
{
 "paciente": "D",
 "t": 44.0,
 "nivel": "nenhum",
 "evidencias": [
  {
   "id": "fisioterapia",
   "modalidade": "vídeo",
   "tipo": "fisioterapia",
   "nivel": "nenhum",
   "desde": 20.0,
   "ate": 44.0,
   "origem": "Etapa 2 (salvo): previsões calibradas, vídeo PM_000",
   "resumo": "PM_000: 0 de 2 repetições avaliadas previstas incorretas",
   "evento": "D-0037",
   "dados": {}
  }
 ],
 "medicamentos_ativos": [
  {
   "drug": "Heparin",
   "dose": "5000 UNIT",
   "via": "SC",
   "inicio": 1.3166666666666667,
   "fim": 116.31666666666666,
   "classe": "anticoagulante",
   "inserida": false,
   "evento": "D-0001"
  }
 ],
 "regras_ativas": [],
 "alertas": 0
}
```
