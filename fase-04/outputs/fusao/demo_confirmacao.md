# Demonstração: confirmação de alerta a partir de outro processo

Gerado por `src/demo_fluxo.py`. Paciente integrado A (composição; ver `avaliacao.md`). O simulador roda num processo; cada confirmação é um processo NOVO da CLI `src/confirmar_alerta.py`; os dois só compartilham o banco SQLite do checkpoint do LangGraph (`data/processed/fluxo_alertas.sqlite`, fora do git). Velocidade: 2 h simuladas por segundo real; 1 min simulado por segundo enquanto há alerta pendente. Prazos: urgente 10 min simulados, alerta 30 min. Cadeia: enfermagem do leito → médico plantonista → coordenação médica. Política: confirmar o 1º e o 3º alertas; deixar o 2º sem resposta.

Execução `demo1797615735`; orquestrador: processo 56124; simulador: processo 55732 (o campo `processo` de cada registro da trilha diz quem o gravou).

## Saída do simulador (processo 55732)

```
fluxo de alerta: C:\Dev\IA-For-Devs\fase-04\data\processed\fluxo_alertas.sqlite (execução demo1797615735, processo 55732)
vitais: 93 de 88114 medidas implausíveis descartadas
[2140-01-25 09:08 | t=39.02 h] ALERTA ALERTA (A): consulta: consulta_02_dispneia: nível alerta (dispneia + febre); sintomas: Tosse seca, falta de ar, febre; voz alterada
[2140-01-25 13:08 | t=43.00 h] ALERTA URGENTE (A): regra R3 dispneia + SpO2: dispneia relatada na consulta e SpO2 90% nos sinais vitais (sobe de alerta para urgente) | sinais vitais: 2 camada(s) em alarme (NEWS2, z); NEWS2 11 (alto), |z| 5.4 em SpO2 | consulta: consulta_02_dispneia: nível alerta (dispneia + febre); sintomas: Tosse seca, falta de ar, febre; voz alterada
[2140-01-25 17:08 | t=47.00 h] ALERTA URGENTE (A): regra R3 dispneia + SpO2: dispneia relatada na consulta e SpO2 89% nos sinais vitais (sobe de alerta para urgente) | sinais vitais: 2 camada(s) em alarme (NEWS2, z); NEWS2 11 (alto), |z| 7.8 em FC | consulta: consulta_02_dispneia: nível alerta (dispneia + febre); sintomas: Tosse seca, falta de ar, febre; voz alterada
A: 123 eventos, 3 alertas; nível final observação
fluxo demo1797615735:A-alerta1: confirmado
    {'evento': 'alerta recebido; notificado', 't_sim_h': 39.0159, 'hora_real': '2026-12-18T14:42:46', 'processo': 55732, 'nivel': 'alerta', 'para': 'enfermagem do leito', 'prazo_sim_h': 39.5159, 'motivos': ['consulta: consulta_02_dispneia: nível alerta (dispneia + febre); sintomas: Tosse seca, falta de ar, febre; voz alterada']}
    {'evento': 'confirmado', 't_sim_h': 39.082527777777834, 'hora_real': '2026-12-18T14:42:50', 'processo': 10676, 'quem': 'Enf. Ana (leito 12)', 'conduta': 'avaliou à beira do leito; O2 por cateter 2 L/min; chamou o plantonista', 'nivel_da_cadeia': 'enfermagem do leito', 'registrado_pelo_processo': 10676}
fluxo demo1797615735:A-alerta2: sem resposta
    {'evento': 'alerta recebido; notificado', 't_sim_h': 43.0, 'hora_real': '2026-12-18T14:42:52', 'processo': 55732, 'nivel': 'urgente', 'para': 'enfermagem do leito', 'prazo_sim_h': 43.1667, 'motivos': ['regra R3 dispneia + SpO2: dispneia relatada na consulta e SpO2 90% nos sinais vitais (sobe de alerta para urgente)', 'sinais vitais: 2 camada(s) em alarme (NEWS2, z); NEWS2 11 (alto), |z| 5.4 em SpO2', 'consulta: consulta_02_dispneia: nível alerta (dispneia + febre); sintomas: Tosse seca, falta de ar, febre; voz alterada']}
    {'evento': 'prazo esgotado: escalonado', 't_sim_h': 43.1667, 'hora_real': '2026-12-18T14:43:03', 'processo': 55732, 'de': 'enfermagem do leito', 'para': 'médico plantonista', 'prazo_sim_h': 43.3333, 'verificado_por': 55732}
    {'evento': 'prazo esgotado: escalonado', 't_sim_h': 43.3333, 'hora_real': '2026-12-18T14:43:13', 'processo': 55732, 'de': 'médico plantonista', 'para': 'coordenação médica', 'prazo_sim_h': 43.5, 'verificado_por': 55732}
    {'evento': 'prazo esgotado no último nível: sem resposta', 't_sim_h': 43.5, 'hora_real': '2026-12-18T14:43:24', 'processo': 55732, 'de': 'coordenação médica', 'verificado_por': 55732}
fluxo demo1797615735:A-alerta3: confirmado
    {'evento': 'alerta recebido; notificado', 't_sim_h': 47.0, 'hora_real': '2026-12-18T14:43:26', 'processo': 55732, 'nivel': 'urgente', 'para': 'enfermagem do leito', 'prazo_sim_h': 47.1667, 'motivos': ['regra R3 dispneia + SpO2: dispneia relatada na consulta e SpO2 89% nos sinais vitais (sobe de alerta para urgente)', 'sinais vitais: 2 camada(s) em alarme (NEWS2, z); NEWS2 11 (alto), |z| 7.8 em FC', 'consulta: consulta_02_dispneia: nível alerta (dispneia + febre); sintomas: Tosse seca, falta de ar, febre; voz alterada']}
    {'evento': 'confirmado', 't_sim_h': 47.05000000000004, 'hora_real': '2026-12-18T14:43:29', 'processo': 53828, 'quem': 'Dr. Bruno (plantonista)', 'conduta': 'gasometria arterial, raio-x de tórax; ajuste de O2; reavaliar em 1 h', 'nivel_da_cadeia': 'enfermagem do leito', 'registrado_pelo_processo': 53828}
```

## Confirmações feitas pela CLI (cada uma em um processo novo)

Aos 35.1 s de demonstração, fluxo `demo1797615735:A-alerta1`:

```
[confirmar_alerta] processo 10676, banco C:\Dev\IA-For-Devs\fase-04\data\processed\fluxo_alertas.sqlite
fluxo demo1797615735:A-alerta1: confirmado (relógio simulado 2140-01-25 09:12, t = 39.082527777777834)
{"quem": "Enf. Ana (leito 12)", "conduta": "avaliou à beira do leito; O2 por cateter 2 L/min; chamou o plantonista", "quando_real": "2026-12-18T14:42:50", "quando_sim_h": 39.082527777777834, "quando_relogio": "2140-01-25 09:12", "processo": 10676}
```

Aos 74.1 s de demonstração, fluxo `demo1797615735:A-alerta3`:

```
[confirmar_alerta] processo 53828, banco C:\Dev\IA-For-Devs\fase-04\data\processed\fluxo_alertas.sqlite
fluxo demo1797615735:A-alerta3: confirmado (relógio simulado 2140-01-25 17:11, t = 47.05000000000004)
{"quem": "Dr. Bruno (plantonista)", "conduta": "gasometria arterial, raio-x de tórax; ajuste de O2; reavaliar em 1 h", "quando_real": "2026-12-18T14:43:29", "quando_sim_h": 47.05000000000004, "quando_relogio": "2140-01-25 17:11", "processo": 53828}
```

## Trilhas de auditoria lidas depois do fim do simulador (outro processo da CLI)

### `demo1797615735:A-alerta1`

```
[confirmar_alerta] processo 48452, banco C:\Dev\IA-For-Devs\fase-04\data\processed\fluxo_alertas.sqlite
fluxo demo1797615735:A-alerta1: confirmado
{"evento": "alerta recebido; notificado", "t_sim_h": 39.0159, "hora_real": "2026-12-18T14:42:46", "processo": 55732, "nivel": "alerta", "para": "enfermagem do leito", "prazo_sim_h": 39.5159, "motivos": ["consulta: consulta_02_dispneia: nível alerta (dispneia + febre); sintomas: Tosse seca, falta de ar, febre; voz alterada"]}
{"evento": "confirmado", "t_sim_h": 39.082527777777834, "hora_real": "2026-12-18T14:42:50", "processo": 10676, "quem": "Enf. Ana (leito 12)", "conduta": "avaliou à beira do leito; O2 por cateter 2 L/min; chamou o plantonista", "nivel_da_cadeia": "enfermagem do leito", "registrado_pelo_processo": 10676}
```

### `demo1797615735:A-alerta2`

```
[confirmar_alerta] processo 56860, banco C:\Dev\IA-For-Devs\fase-04\data\processed\fluxo_alertas.sqlite
fluxo demo1797615735:A-alerta2: sem resposta
{"evento": "alerta recebido; notificado", "t_sim_h": 43.0, "hora_real": "2026-12-18T14:42:52", "processo": 55732, "nivel": "urgente", "para": "enfermagem do leito", "prazo_sim_h": 43.1667, "motivos": ["regra R3 dispneia + SpO2: dispneia relatada na consulta e SpO2 90% nos sinais vitais (sobe de alerta para urgente)", "sinais vitais: 2 camada(s) em alarme (NEWS2, z); NEWS2 11 (alto), |z| 5.4 em SpO2", "consulta: consulta_02_dispneia: nível alerta (dispneia + febre); sintomas: Tosse seca, falta de ar, febre; voz alterada"]}
{"evento": "prazo esgotado: escalonado", "t_sim_h": 43.1667, "hora_real": "2026-12-18T14:43:03", "processo": 55732, "de": "enfermagem do leito", "para": "médico plantonista", "prazo_sim_h": 43.3333, "verificado_por": 55732}
{"evento": "prazo esgotado: escalonado", "t_sim_h": 43.3333, "hora_real": "2026-12-18T14:43:13", "processo": 55732, "de": "médico plantonista", "para": "coordenação médica", "prazo_sim_h": 43.5, "verificado_por": 55732}
{"evento": "prazo esgotado no último nível: sem resposta", "t_sim_h": 43.5, "hora_real": "2026-12-18T14:43:24", "processo": 55732, "de": "coordenação médica", "verificado_por": 55732}
```

### `demo1797615735:A-alerta3`

```
[confirmar_alerta] processo 40676, banco C:\Dev\IA-For-Devs\fase-04\data\processed\fluxo_alertas.sqlite
fluxo demo1797615735:A-alerta3: confirmado
{"evento": "alerta recebido; notificado", "t_sim_h": 47.0, "hora_real": "2026-12-18T14:43:26", "processo": 55732, "nivel": "urgente", "para": "enfermagem do leito", "prazo_sim_h": 47.1667, "motivos": ["regra R3 dispneia + SpO2: dispneia relatada na consulta e SpO2 89% nos sinais vitais (sobe de alerta para urgente)", "sinais vitais: 2 camada(s) em alarme (NEWS2, z); NEWS2 11 (alto), |z| 7.8 em FC", "consulta: consulta_02_dispneia: nível alerta (dispneia + febre); sintomas: Tosse seca, falta de ar, febre; voz alterada"]}
{"evento": "confirmado", "t_sim_h": 47.05000000000004, "hora_real": "2026-12-18T14:43:29", "processo": 53828, "quem": "Dr. Bruno (plantonista)", "conduta": "gasometria arterial, raio-x de tórax; ajuste de O2; reavaliar em 1 h", "nivel_da_cadeia": "enfermagem do leito", "registrado_pelo_processo": 53828}
```
