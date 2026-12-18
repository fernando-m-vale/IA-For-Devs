# Fusão multimodal: gabarito × obtido

COMPOSIÇÕES para demonstração: cada paciente junta uma estadia real do MIMIC-IV Demo com gravações encenadas pelo autor e vídeos de outras pessoas (UR Fall, REHAB24-6). Não são pacientes reais nem casos clínicos.

Gerado por `src/fusao_avaliacao.py`: os 4 pacientes integrados rodam no simulador na velocidade máxima (sem fluxo de confirmação) e os alertas da fusão são comparados com o gabarito escrito ANTES, em `data/processed/pacientes_integrados.yaml` (nível e janela de horário). `latência` = do evento de origem ao alerta, em tempo simulado; sinais vitais têm resolução de 1 h (a hora h agrega as medidas de (h-1, h]). `processamento` = tempo real entre o simulador emitir o evento e a fusão emitir o alerta.

Alertas previstos: 4; encontrados no nível e na janela: 4; alertas não previstos: 1.

| paciente | previsto | janela (h) | obtido | regra confere | confere | evento de origem | latência | processamento (ms) |
|---|---|---|---|---|---|---|---|---|
| A | alerta (consulta (dispneia + febre)) | 39–39.1 | alerta em t = 39.016 h | sim | sim | início da gravação da consulta | 57 s | 0.1 |
| A | urgente (R3 dispneia + SpO2) | 43–44 | urgente em t = 43.000 h | sim | sim | primeira hora com SpO2 alterada (dado real) | 0 h (resolução de 1 h) | 12.5 |
| A | — (não previsto) |  | urgente em t = 47.000 h | — | não | sinais vitais | — | 14.1 |
| B | alerta (R1 sintoma cardíaco + cardiotóxico) | 30–30.1 | alerta em t = 30.016 h | sim | sim | início da gravação da consulta | 58 s | 0.1 |
| C | urgente (R2 queda + anticoagulante) | 6–6.1 | urgente em t = 6.001 h | sim | sim | início da queda no vídeo (rótulo) | 1 s | 0.1 |
| D | nenhum alerta | estadia inteira | nenhum alerta | — | sim |  | — | nan |

## Motivos de cada alerta obtido

| paciente | obtido | motivos |
|---|---|---|
| A | alerta em t = 39.016 h | consulta: consulta_02_dispneia: nível alerta (dispneia + febre); sintomas: Tosse seca, falta de ar, febre; voz alterada |
| A | urgente em t = 43.000 h | regra R3 dispneia + SpO2: dispneia relatada na consulta e SpO2 90% nos sinais vitais (sobe de alerta para urgente) | sinais vitais: 2 camada(s) em alarme (NEWS2, z); NEWS2 11 (alto), |z| 5.4 em SpO2 | consulta: consulta_02_dispneia: nível alerta (dispneia + febre); sintomas: Tosse seca, falta de ar, febre; voz alterada |
| A | urgente em t = 47.000 h | regra R3 dispneia + SpO2: dispneia relatada na consulta e SpO2 89% nos sinais vitais (sobe de alerta para urgente) | sinais vitais: 2 camada(s) em alarme (NEWS2, z); NEWS2 11 (alto), |z| 7.8 em FC | consulta: consulta_02_dispneia: nível alerta (dispneia + febre); sintomas: Tosse seca, falta de ar, febre; voz alterada |
| B | alerta em t = 30.016 h | regra R1 sintoma cardíaco + cardiotóxico: sintoma cardíaco na consulta (inchadas, meio acelerado) com Trastuzumab [inserido] ativo |
| C | urgente em t = 6.001 h | vídeo: queda detectada por vídeo e acelerômetro (fall-01; nível da Etapa 2: urgente) | regra R2 queda + anticoagulante: queda com anticoagulante ativo (Heparin SC): risco de sangramento |

## Linhas do tempo

![linhas do tempo](linhas_do_tempo.png)

Detalhe por paciente: [A](linha_do_tempo_A.md), [B](linha_do_tempo_B.md), [C](linha_do_tempo_C.md), [D](linha_do_tempo_D.md). Escolha das estadias: [escolha_estadias.md](escolha_estadias.md).
