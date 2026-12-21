# Reprodução de ponta a ponta

Gerado por `src/reproduzir.py` em 21/12/2026 16:09. Execução do zero iniciada em 18/12/2026 15:54, última etapa concluída em 21/12/2026 15:32. Tempo total das etapas, somando tentativas interrompidas: **8h40min53s de execução** (71h37min13s de relógio, dos quais 62h56min20s com o computador suspenso).

Tentativas interrompidas e retomadas com `--de N` (os scripts de pose e do TORGO são retomáveis: o que já estava pronto foi aproveitado):

- etapa 5 (pose: REHAB24-6, pessoa escolhida pelo mocap): ENCERRADO POR MIM (não era travamento) depois de 1h40min40s. 10 de 65 vídeos prontos em 28 min; o PM_012 levou 71 min para 754 quadros (5,7 s/quadro, contra ~0,15 s normais), provavelmente por disputa de CPU com outros processos da máquina (como na Etapa 2). Ele terminou às 17:41:49 e o PM_013 rodou em velocidade normal (36 s); encerrei o processo às 17:42 achando que estava travado. A retomada aproveitou os 12 vídeos prontos

Observações:

- etapa 6 (pose: REHAB24-6, todas as detecções nos quadros com > 1 pessoa): o computador entrou em suspensão às 20:39:12 de 18/12 e voltou às 11:35:32 de 21/12 (eventos Kernel-Power 42 e 507 do log do Windows); a extração parou e continuou sozinha. Esse intervalo (62h56min20s) foi descontado do tempo de execução

Do zero: o conteúdo anterior de `data/processed/` foi movido para `data/backup/processed_20261218_155435` antes de começar (nada foi apagado). Só `data/raw/` e os pesos do YOLOv8 foram reaproveitados.

| # | etapa | comando | tempo de execução | status |
|---|---|---|---|---|
| 0 | mover data/processed | `-` | 0min00s | ok |
| 1 | exploração: MIMIC-IV Demo | `python src/eda_mimic.py` | 0min03s | ok |
| 2 | exploração: UR Fall | `python src/eda_urfall.py` | 0min02s | ok |
| 3 | exploração: TORGO | `python src/eda_torgo.py` | 0min14s | ok |
| 4 | exploração: REHAB24-6 (inclui YOLOv8-pose num vídeo) | `python src/eda_rehab24.py` | 7min10s | ok |
| 5 | pose: REHAB24-6, pessoa escolhida pelo mocap | `python src/extrair_pose.py rehab` | 1h40min40s | ENCERRADO POR MIM (não era travamento) |
| 5 | pose: REHAB24-6, pessoa escolhida pelo mocap | `python src/extrair_pose.py rehab` | 2h44min25s | ok |
| 6 | pose: REHAB24-6, todas as detecções nos quadros com > 1 pessoa | `python src/extrair_pose.py rehab-multi` | 2h30min26s (relógio 65h26min46s) | ok |
| 7 | pose: UR Fall + objetos (cama, sofá, cadeira) | `python src/extrair_pose.py urfall` | 30min14s | ok |
| 8 | pose: UR Fall, todas as detecções nos quadros com > 1 pessoa | `python src/extrair_pose.py urfall-multi` | 0min48s | ok |
| 9 | qualidade da pose | `python src/avaliar_pose.py` | 0min13s | ok |
| 10 | repetições: seleção, medidas, classificação | `python src/classificar_repeticoes.py` | 22min02s | ok |
| 11 | repetições: calibração por paciente | `python src/calibracao.py` | 1min43s | ok |
| 12 | quedas: vídeo × acelerômetro | `python src/quedas.py` | 0min22s | ok |
| 13 | relatório de vídeo: PM_006 | `python src/relatorio_video.py --video PM_006 --render` | 1min24s | ok |
| 14 | relatório de vídeo: PM_101 | `python src/relatorio_video.py --video PM_101 --render` | 2min05s | ok |
| 15 | relatório de vídeo: PM_119 | `python src/relatorio_video.py --video PM_119` | 0min24s | ok |
| 16 | relatório de vídeo: fall-01 | `python src/relatorio_video.py --video fall-01 --render` | 1min05s | ok |
| 17 | TORGO: medidas acústicas | `python src/audio_torgo.py extrair` | 5min14s | ok |
| 18 | TORGO: classificadores | `python src/audio_torgo.py avaliar` | 18min37s | ok |
| 19 | consultas (Azure Speech + Language) | `python src/consultas.py` | 3min50s | ok |
| 20 | consultas, variante com lista de medicamentos | `python src/consultas.py --lista-medicamentos` | 2min53s | ok |
| 21 | anomalias: sinais vitais | `python src/anomalias_vitais.py` | 2min06s | ok |
| 22 | anomalias: prescrições | `python src/anomalias_prescricoes.py` | 0min18s | ok |
| 23 | fusão: escolha das estadias e gabarito | `python src/pacientes_integrados.py` | 3min24s | ok |
| 24 | fusão: avaliação, robustez de B, agrupamento | `python src/fusao_avaliacao.py` | 0min25s | ok |
| 25 | latências por modalidade | `python src/latencias.py` | 0min12s | ok |
| 26 | galeria de anomalias | `python src/galeria.py` | 0min33s | ok |

## Conferência com `reports/avaliacao_final.md`

**53/53** números publicados conferem com os regenerados, dentro da tolerância de cada um (ver `src/avaliacao_final.py`).

Tolerâncias: `exato` = determinístico (sementes fixas); `±x` = diferença absoluta; `×3` = tempos de execução, só a ordem de grandeza; `azure` = serviço gerenciado (o modelo pode mudar entre execuções).

| tabela | métrica | publicado | regenerado | tolerância | confere |
|---|---|---|---|---|---|
| video | PCK@0.2 da pose (YOLOv8n-pose vs mocap), luz apagada / acesa (%) | 89.7 / 86.5 | 89.7 / 86.5 | ±0.5 | sim |
| video | PCK@0.2 no exercício de perfil (Ex3), o pior caso (%) | 67.4 | 67.4 | ±0.5 | sim |
| video | Seleção do paciente sem mocap: repetições com 100% dos quadros iguais à escolha do mocap (%) | 99.6 | 99.6 | ±0.5 | sim |
| video | Repetição incorreta: acurácia balanceada média dos 6 exercícios, medidas populacionais | 0.682 | 0.682 | ±0.02 | sim |
| video | Idem, com calibração por paciente (variante adotada) | 0.762 | 0.762 | ±0.02 | sim |
| video | Idem, calibradas, só repetições de OUTRA sessão da pessoa (n = 105) | 0.74 | 0.74 | ±0.03 | sim |
| video | AUC média, calibradas | 0.827 | 0.827 | ±0.02 | sim |
| video | Ex1: acurácia balanceada com KFold aleatório × LOSO (RF, YOLO, populacional) | 0.92 × 0.73 | 0.92 × 0.73 | ±0.02 | sim |
| video | Quedas detectadas pelo vídeo (pose + regra) | 29/30 | 29/30 | exato | sim |
| video | Falsos alarmes do vídeo em atividades do dia a dia | 10/40 | 10/40 | exato | sim |
| video | Acelerômetro (SV > 2,5 g): quedas / falsos alarmes | 30/30 · 10/40 | 30/30 · 10/40 | exato | sim |
| video | Nível urgente (vídeo E acelerômetro): quedas / falsos alarmes | 29/30 · 6/40 | 29/30 · 6/40 | exato | sim |
| video | Nível verificar (vídeo OU acelerômetro): quedas / falsos alarmes | 30/30 · 14/40 | 30/30 · 14/40 | exato | sim |
| audio | Disartria por fala (frases), RF com todas as medidas: acurácia balanceada | 0.696 | 0.696 | ±0.01 | sim |
| audio | Idem com KFold aleatório (mesmo falante no treino e no teste) | 0.961 | 0.961 | ±0.01 | sim |
| audio | Subconjunto explicável (ritmo + variação de F0, LR, frases): acurácia balanceada por fala | 0.758 | 0.758 | ±0.01 | sim |
| audio | Idem, falantes classificados corretamente (média das falas) | 12/15 | 12/15 | exato | sim |
| audio | WER da transcrição (Azure Speech to Text pt-BR) contra o roteiro | 0.080–0.200 | 0.080–0.200 | azure ±0.05 | sim |
| audio | Recall dos itens do gabarito nos turnos do paciente (TA4H) | 0.58–1.00 | 0.58–1.00 | azure ±0.15 | sim |
| audio | Alerta da consulta igual ao esperado no roteiro | 4/6 | 4/6 | azure ±0 | sim |
| audio | Idem, variante com lista de medicamentos no Speech to Text | 5/6 | 5/6 | azure ±0 | sim |
| audio | Sentimento igual ao esperado | 4/6 | 4/6 | azure ±1 | sim |
| audio | Voz alterada × normal (mesmo texto): taxa de fala, dispneia / fadiga | -33% / -37% | -33% / -37% | ±3 | sim |
| audio | Gravações sinalizadas pela voz (P(disartria) TORGO > 0,5): alteradas / normais | 2/2 · 0/4 | 2/2 · 0/4 | exato | sim |
| vitais | Recall, alerta = 2 camadas (NEWS2 alto, \|z\| ≥ 5, Isolation Forest ≥ p97,5) | 0.67 | 0.67 | ±0.01 | sim |
| vitais | Falsos alarmes por paciente-dia, 2 camadas | 1.10 | 1.10 | ±0.05 | sim |
| vitais | Fração das mesmas janelas com alarme SEM injeção (acaso), 2 camadas | 0.28 | 0.28 | ±0.01 | sim |
| vitais | Recall / falsos alarmes por paciente-dia, qualquer camada (= observação) | 0.90 / 3.46 | 0.90 / 3.46 | ±0.05 | sim |
| vitais | Recall por tipo, 2 camadas: queda de SpO2 (n = 24): recall / acaso / acima do acaso | 0.92 / 0.04 / +0.88 | 0.92 / 0.04 / +0.88 | ±0.01 | sim |
| vitais | Recall por tipo, 2 camadas: taquicardia (n = 23): recall / acaso / acima do acaso | 0.70 / 0.17 / +0.52 | 0.70 / 0.17 / +0.52 | ±0.01 | sim |
| vitais | Recall por tipo, 2 camadas: hipotensão (n = 23): recall / acaso / acima do acaso | 0.48 / 0.26 / +0.22 | 0.48 / 0.26 / +0.22 | ±0.01 | sim |
| vitais | Recall por tipo, 2 camadas: febre (n = 22): recall / acaso / acima do acaso | 0.50 / 0.32 / +0.18 | 0.50 / 0.32 / +0.18 | ±0.01 | sim |
| vitais | Recall por tipo, 2 camadas: deriva lenta da PA (n = 21): recall / acaso / acima do acaso | 0.76 / 0.67 / +0.10 | 0.76 / 0.67 / +0.10 | ±0.01 | sim |
| vitais | Avaliação em dados reais: alarmes de 2 camadas seguidos de vasopressor/antibiótico em 6 h, razão sobre a taxa basal | 1.02 | 1.02 | ±0.02 | sim |
| rx | Recall de erro de casa decimal injetado (10x / 0,1x), todas as prescrições | 0.84 / 0.87 | 0.84 / 0.87 | ±0.01 | sim |
| rx | Recall de dose triplicada (3x), todas | 0.65 | 0.65 | ±0.01 | sim |
| rx | Prescrições originais sinalizadas (Etapa 4) | 137 (3.7%) | 137 (3.7%) | exato | sim |
| rx | Idem depois de excluir flush e infusão contínua: sobre todas / sobre as que continuam checadas | 62/3698 = 1.7% · 62/3292 = 1.9% | 62/3698 = 1.7% · 62/3292 = 1.9% | exato | sim |
| rx | Recall 10x depois da exclusão: todas / fora de flush e infusão | 0.75 / 0.84 | 0.75 / 0.84 | ±0.01 | sim |
| fusao | Alertas previstos no gabarito encontrados no nível, janela e regra certos | 4/4 | 4/4 | exato | sim |
| fusao | Alertas não previstos | 1 | 1 | exato | sim |
| fusao | Alertas no paciente controle (D) | 0 | 0 | exato | sim |
| fusao | Robustez de B: alerta R1 sem o ajuste pós-hoc "acelerado" + coração | mantido (30.016 h) | mantido (30.016 h) | exato | sim |
| fusao | Agrupamento: alertas anexados ou registrados sem notificar, nos 4 pacientes | 0 | 0 | exato | sim |
| latencia | Pose: tempo por quadro na CPU, REHAB24-6 / UR Fall (ms) | 246.1 / 150.8 | 246.1 / 150.8 | ×3 | sim |
| latencia | Queda: alarme do vídeo depois do primeiro quadro "no chão", mediana / p90 (s) | 0.03 / 0.31 | 0.03 / 0.31 | ±0.05 | sim |
| latencia | Queda: alarme do acelerômetro depois de "no chão", mediana (s) | -0.00 | -0.00 | ±0.05 | sim |
| latencia | Consulta ao vivo: gravação / processamento no Azure / do início da gravação ao resultado (s) | 57.6 / 42.6 / 100.2 | 57.6 / 42.6 / 100.2 | ×3 | sim |
| latencia | Consulta ao vivo: Speech to Text / Text Analytics for Health / sentimento (s) | 26.66 / 13.15 / 1.47 | 26.66 / 13.15 / 1.47 | ×3 | sim |
| latencia | Sinais vitais: detecção por hora de dados (NEWS2 + z + Isolation Forest), mediana / p95 (ms) | 26.417 / 33.317 | 26.417 / 33.317 | ×3 | sim |
| latencia | Prescrição: detecção por prescrição, mediana (ms) | 0.008 | 0.008 | ×3 | sim |
| latencia | Fusão: processamento por evento, mediana, sinais vitais / consulta / vídeo (ms) | 0.068 / 0.201 / 0.088 | 0.068 / 0.201 / 0.088 | ×3 | sim |
| latencia | Notificação: abrir o fluxo (LangGraph + checkpoint SQLite), mediana (ms) | 11.781 | 11.781 | ×3 | sim |
