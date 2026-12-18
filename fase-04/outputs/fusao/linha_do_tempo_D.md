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
 "medicamentos_ativos": [],
 "regras_ativas": [],
 "alertas": 0
}
```
