# Avaliação final consolidada — Tech Challenge Fase 4

Monitoramento multimodal de pacientes: vídeo, áudio, sinais vitais, prescrições, fusão e alerta.

Este documento só consolida resultados que já existem. Não há experimento novo. A única
medição nova é o tempo de processamento por modalidade no simulador (`src/latencias.py`).

## Como ler

- **Origem.** Todo número traz o arquivo de onde vem.
- **Conjunto.** Cada número traz o conjunto em que foi medido.
- **Tabelas geradas.** As tabelas das seções 1 e 2 são geradas por `src/avaliacao_final.py`, a
  partir de um registro que guarda o valor publicado e um extrator.
- **Conferência.** `src/reproduzir.py` regenera tudo a partir de `data/raw` e confere cada número
  publicado contra o regenerado. Resultado na seção 6.

**Marcas:**

| Marca | Significado |
|---|---|
| **OTIMISTA** | A validação vaza informação (KFold com a mesma pessoa no treino e no teste), ou a escolha foi feita na mesma validação em que é medida. |
| **PÓS-HOC** | Regra ou ajuste decidido depois de olhar o resultado nos mesmos dados. |
| **ENCENADO** | Gravações encenadas pelo autor ou pacientes integrados que são **composições**. Demonstração, sem valor clínico. |
| **SINTÉTICO** | Anomalias injetadas em dados reais. |
| **LIMITE** | Limite superior: os falsos alarmes são contados contra eventos reais não rotulados. |

Nenhum número desta avaliação foi revisado por profissional de saúde.

## 1. Números finais por modalidade

### 1.1 Vídeo: fisioterapia (REHAB24-6) e quedas (UR Fall)

<!-- tabela:video -->
| métrica | valor | conjunto | origem | marca |
|---|---|---|---|---|
| PCK@0.2 da pose (YOLOv8n-pose vs mocap), luz apagada / acesa (%) | **89.7 / 86.5** | REHAB24-6, 65 vídeos (sem treino: modelo pré-treinado) | `outputs/pose/qualidade_pose.md` | — |
| PCK@0.2 no exercício de perfil (Ex3), o pior caso (%) | **67.4** | REHAB24-6, 65 vídeos (sem treino: modelo pré-treinado) | `outputs/pose/qualidade_pose.md` | — |
| Seleção do paciente sem mocap: repetições com 100% dos quadros iguais à escolha do mocap (%) | **99.6** | REHAB24-6, 1.072 repetições | `outputs/video/classificacao_repeticoes.md` | — |
| Repetição incorreta: acurácia balanceada média dos 6 exercícios, medidas populacionais | **0.682** | REHAB24-6, LOSO por pessoa (sem as 3 repetições de calibração) | `outputs/video/calibracao.md` | — |
| Idem, com calibração por paciente (variante adotada) | **0.762** | REHAB24-6, LOSO por pessoa | `outputs/video/calibracao.md` | OTIMISTA: variante escolhida entre 3 na mesma LOSO; o ganho vem das repetições da MESMA sessão da calibração |
| Idem, calibradas, só repetições de OUTRA sessão da pessoa (n = 105) | **0.74** | REHAB24-6, LOSO por pessoa | `outputs/video/calibracao.md` | sem ganho fora da sessão (0.77 populacional) |
| AUC média, calibradas | **0.827** | REHAB24-6, LOSO por pessoa | `outputs/video/calibracao.md` | OTIMISTA |
| Ex1: acurácia balanceada com KFold aleatório × LOSO (RF, YOLO, populacional) | **0.92 × 0.73** | REHAB24-6 | `outputs/video/classificacao_repeticoes.md` | OTIMISTA: o KFold põe a mesma pessoa no treino e no teste; só a LOSO vale |
| Quedas detectadas pelo vídeo (pose + regra) | **29/30** | UR Fall, 70 sequências, CV 5 dobras | `outputs/video/quedas.md` | PÓS-HOC: limiares por CV, mas as 2 correções de desenho vieram da análise de erros nas mesmas sequências |
| Falsos alarmes do vídeo em atividades do dia a dia | **10/40** | UR Fall, CV 5 dobras | `outputs/video/quedas.md` | PÓS-HOC |
| Acelerômetro (SV > 2,5 g): quedas / falsos alarmes | **30/30 · 10/40** | UR Fall, 70 sequências | `outputs/video/quedas.md` | PÓS-HOC: limiar de 2,5 g fixado olhando a distribuição dos picos destas mesmas sequências (exploração, Etapa 1) |
| Nível urgente (vídeo E acelerômetro): quedas / falsos alarmes | **29/30 · 6/40** | UR Fall, CV 5 dobras | `outputs/video/quedas.md` | PÓS-HOC: os 6 falsos alarmes: pessoa de joelhos/deitada no chão |
| Nível verificar (vídeo OU acelerômetro): quedas / falsos alarmes | **30/30 · 14/40** | UR Fall, CV 5 dobras | `outputs/video/quedas.md` | PÓS-HOC |
<!-- /tabela -->

**Leitura:**

- **O número honesto da fisioterapia** é a LOSO por pessoa: acurácia balanceada de 0,68 com
  medidas populacionais.
- **Calibração por paciente.** Três repetições corretas supervisionadas sobem para 0,76.
  - O ganho fica nas repetições da mesma sessão.
  - Em outra sessão da pessoa (n = 105), a calibrada não ajuda: 0,74 contra 0,77.
  - Protocolo: calibrar no início de **cada** sessão.
- **Quedas.** O acelerômetro sozinho já tem recall 30/30. O vídeo acrescenta especificidade: o
  nível urgente (os dois sensores) cai de 10 para 6 falsos alarmes em 40.
  - O 29/30 do vídeo é otimista, porque as duas correções de desenho vieram da análise de erros
    nas mesmas 70 sequências.

### 1.2 Áudio: disartria (TORGO) e consultas (Azure)

<!-- tabela:audio -->
| métrica | valor | conjunto | origem | marca |
|---|---|---|---|---|
| Disartria por fala (frases), RF com todas as medidas: acurácia balanceada | **0.696** | TORGO, 15 falantes (8 com disartria), LOSO por falante | `outputs/audio/deteccao_disartria.md` | — |
| Idem com KFold aleatório (mesmo falante no treino e no teste) | **0.961** | TORGO, KFold | `outputs/audio/deteccao_disartria.md` | OTIMISTA: vaza o falante |
| Subconjunto explicável (ritmo + variação de F0, LR, frases): acurácia balanceada por fala | **0.758** | TORGO, 15 falantes (8 com disartria), LOSO por falante | `outputs/audio/deteccao_disartria.md` | OTIMISTA: subconjuntos definidos antes, mas escolhidos entre 10 combinações na mesma LOSO |
| Idem, falantes classificados corretamente (média das falas) | **12/15** | TORGO, 15 falantes (8 com disartria), LOSO por falante | `outputs/audio/deteccao_disartria.md` | OTIMISTA: IC 95% de 12/15: 52–96% |
| WER da transcrição (Azure Speech to Text pt-BR) contra o roteiro | **0.080–0.200** | 6 gravações encenadas, 1 falante (o autor) | `outputs/consultas/resumo.md` | ENCENADO |
| Recall dos itens do gabarito nos turnos do paciente (TA4H) | **0.58–1.00** | 6 gravações encenadas, 1 falante (o autor) | `outputs/consultas/resumo.md` | ENCENADO |
| Alerta da consulta igual ao esperado no roteiro | **4/6** | 6 gravações encenadas, 1 falante (o autor) | `outputs/consultas/resumo.md` | ENCENADO: as 2 versões da consulta 03 (fadiga) não chegam ao alerta: o STT não transcreveu o trastuzumabe ("zamab", "tusababi"), e sem o medicamento a regra de cardiotoxicidade não dispara |
| Idem, variante com lista de medicamentos no Speech to Text | **5/6** | 6 gravações encenadas, 1 falante (o autor) | `outputs/consultas/variante_lista_medicamentos/resumo.md` | ENCENADO · OTIMISTA: a lista contém os nomes certos; a consulta 03 com voz alterada passa a dar alerta (trastuzumabe reconhecido); a versão normal continua sem alerta ("tusababi") |
| Sentimento igual ao esperado | **4/6** | 6 gravações encenadas, 1 falante (o autor) | `outputs/consultas/resumo.md` | ENCENADO |
| Voz alterada × normal (mesmo texto): taxa de fala, dispneia / fadiga | **-33% / -37%** | 2 pares de gravações | `outputs/consultas/resumo.md` | ENCENADO: voz alterada encenada pelo autor; sem rótulo clínico |
| Gravações sinalizadas pela voz (P(disartria) TORGO > 0,5): alteradas / normais | **2/2 · 0/4** | 6 gravações encenadas, 1 falante (o autor) | `outputs/consultas/resumo.md` | ENCENADO: modelo do TORGO (inglês, disartria) aplicado a fala em português: indicativo |
<!-- /tabela -->

**Leitura:**

- **TORGO.** O desempenho entre falantes (LOSO, 0,70 a 0,76) fica muito abaixo do KFold (0,96).
  O modelo aprende o falante.
  - O subconjunto de 4 medidas (ritmo + variação de F0) é o mais explicável e o de melhor LOSO.
  - Com 15 falantes, a incerteza é grande.
- **Consultas.**
  - O Speech to Text erra 8 a 20% das palavras.
  - O Text Analytics for Health acha 58 a 100% dos itens do gabarito.
  - Duas consultas não chegam ao alerta esperado: as duas versões da consulta 03 (fadiga). A causa
    foi medida na Etapa 3: o Speech to Text não transcreveu o trastuzumabe ("zamab" na versão com
    voz alterada, "tusababi" na normal). Sem o medicamento, a regra de cardiotoxicidade (inchaço e
    palpitação em uso de trastuzumabe) não dispara.
    - Com a lista de medicamentos no Speech to Text, o trastuzumabe é reconhecido na versão com voz
      alterada e o alerta sai (5/6, otimista: a lista contém os nomes certos). Na versão normal
      continua "tusababi".
    - Na fusão (1.5), o medicamento vem da prescrição, não da fala: no paciente B, a regra R1
      recupera esse alerta, inclusive sem o ajuste pós-hoc "acelerado" + coração
      (`outputs/fusao/robustez_b.csv`).

### 1.3 Sinais vitais (MIMIC-IV Demo)

<!-- tabela:vitais -->
| métrica | valor | conjunto | origem | marca |
|---|---|---|---|---|
| Recall, alerta = 2 camadas (NEWS2 alto, \|z\| ≥ 5, Isolation Forest ≥ p97,5) | **0.67** | MIMIC-IV Demo, teste: 40 estadias (25 pacientes), 113 injeções | `outputs/anomalias/sinais_vitais.md` | SINTÉTICO · PÓS-HOC: '2 camadas = alerta' foi decidido na Etapa 5, depois de ver estas tabelas; limiares de cada camada vêm da validação |
| Falsos alarmes por paciente-dia, 2 camadas | **1.10** | MIMIC-IV Demo, teste: 40 estadias (25 pacientes), 113 injeções | `outputs/anomalias/sinais_vitais.md` | LIMITE · PÓS-HOC |
| Fração das mesmas janelas com alarme SEM injeção (acaso), 2 camadas | **0.28** | MIMIC-IV Demo, teste: 40 estadias (25 pacientes), 113 injeções | `outputs/anomalias/sinais_vitais.md` | o recall acima do acaso é o que conta |
| Recall / falsos alarmes por paciente-dia, qualquer camada (= observação) | **0.90 / 3.46** | MIMIC-IV Demo, teste: 40 estadias (25 pacientes), 113 injeções | `outputs/anomalias/sinais_vitais.md` | SINTÉTICO · LIMITE |
| Recall por tipo, 2 camadas: queda de SpO2 (n = 24): recall / acaso / acima do acaso | **0.92 / 0.04 / +0.88** | MIMIC-IV Demo, teste: 40 estadias (25 pacientes), 113 injeções | `outputs/anomalias/vitais_deteccoes_teste.csv` | SINTÉTICO |
| Recall por tipo, 2 camadas: taquicardia (n = 23): recall / acaso / acima do acaso | **0.70 / 0.17 / +0.52** | MIMIC-IV Demo, teste: 40 estadias (25 pacientes), 113 injeções | `outputs/anomalias/vitais_deteccoes_teste.csv` | SINTÉTICO |
| Recall por tipo, 2 camadas: hipotensão (n = 23): recall / acaso / acima do acaso | **0.48 / 0.26 / +0.22** | MIMIC-IV Demo, teste: 40 estadias (25 pacientes), 113 injeções | `outputs/anomalias/vitais_deteccoes_teste.csv` | SINTÉTICO: pouco acima do acaso: a PA dessas estadias já oscila muito |
| Recall por tipo, 2 camadas: febre (n = 22): recall / acaso / acima do acaso | **0.50 / 0.32 / +0.18** | MIMIC-IV Demo, teste: 40 estadias (25 pacientes), 113 injeções | `outputs/anomalias/vitais_deteccoes_teste.csv` | SINTÉTICO: pouco acima do acaso |
| Recall por tipo, 2 camadas: deriva lenta da PA (n = 21): recall / acaso / acima do acaso | **0.76 / 0.67 / +0.10** | MIMIC-IV Demo, teste: 40 estadias (25 pacientes), 113 injeções | `outputs/anomalias/vitais_deteccoes_teste.csv` | SINTÉTICO: NÃO detectada acima do acaso (16/21 contra 14/21): os alarmes caem sobre uma piora real já existente (exemplo_deriva_pa.png) |
| Avaliação em dados reais: alarmes de 2 camadas seguidos de vasopressor/antibiótico em 6 h, razão sobre a taxa basal | **1.02** | MIMIC-IV Demo, 74 estadias | `outputs/anomalias/sinais_vitais.md` | exploratória: sem sinal de antecipação nos dados reais |
<!-- /tabela -->

**Leitura:**

- **Limiares.** Os de cada camada foram escolhidos na validação, separada por paciente.
- **Critério de 2 camadas.** "2 camadas = alerta, 1 = observação" é pós-hoc.
- **Sinal sobre o acaso.** No total, o recall de 0,67 fica bem acima do acaso (0,28) nas mesmas
  janelas. Por tipo, o excesso vem das mudanças bruscas (queda de SpO2 +0,88, taquicardia +0,52).
  Hipotensão (+0,22) e febre (+0,18) ficam pouco acima.
- **Deriva lenta da PA: não é detectada acima do acaso** (+0,10; 16 de 21 janelas com alarme contra
  14 de 21 sem injeção). O recall de 0,76 engana: os alarmes caem sobre uma piora real já existente
  nessas estadias (`outputs/anomalias/exemplo_deriva_pa.png`).
- **Falsos alarmes.** São 1,1 por paciente-dia. É limite superior, mas ainda é alto para uma UTI.
- **Dados reais.** Os alarmes não antecipam vasopressor nem antibiótico (razão 1,02).

### 1.4 Prescrições (MIMIC-IV Demo)

<!-- tabela:rx -->
| métrica | valor | conjunto | origem | marca |
|---|---|---|---|---|
| Recall de erro de casa decimal injetado (10x / 0,1x), todas as prescrições | **0.84 / 0.87** | MIMIC-IV Demo, 25 pacientes de teste, 3.698 prescrições | `outputs/anomalias/prescricoes.md` | SINTÉTICO |
| Recall de dose triplicada (3x), todas | **0.65** | MIMIC-IV Demo, 25 pacientes de teste, 3.698 prescrições | `outputs/anomalias/prescricoes.md` | SINTÉTICO |
| Prescrições originais sinalizadas (Etapa 4) | **137 (3.7%)** | MIMIC-IV Demo, 25 pacientes de teste, 3.698 prescrições | `outputs/anomalias/prescricoes.md` | LIMITE |
| Idem depois de excluir flush e infusão contínua: sobre todas / sobre as que continuam checadas | **62/3698 = 1.7% · 62/3292 = 1.9%** | MIMIC-IV Demo, 25 pacientes de teste, 3.698 prescrições | `outputs/anomalias/prescricoes.md` | PÓS-HOC · LIMITE: exclusão decidida revendo a amostra destes mesmos pacientes de teste |
| Recall 10x depois da exclusão: todas / fora de flush e infusão | **0.75 / 0.84** | MIMIC-IV Demo, 25 pacientes de teste, 3.698 prescrições | `outputs/anomalias/prescricoes.md` | SINTÉTICO · PÓS-HOC: erros em flush e infusão deixam de ser checados |
<!-- /tabela -->

**Leitura:**

- **Erros de casa decimal:** a regra pega 84 a 87% em todas as prescrições e 93 a 96% quando o
  medicamento tem faixa típica (`prescricoes.md`).
- **Ajuste de flush e infusão.** Tira 406 prescrições da checagem e reduz as sinalizações de 137 para 62. São dois
  denominadores:
  - 62/3.698 = 1,7% sobre todas as prescrições, o que compara com os 3,7% de antes;
  - 62/3.292 = 1,9% sobre as que continuam checadas, que é a taxa real da regra.

  O ajuste é pós-hoc.

### 1.5 Fusão e alerta (pacientes integrados)

<!-- tabela:fusao -->
| métrica | valor | conjunto | origem | marca |
|---|---|---|---|---|
| Alertas previstos no gabarito encontrados no nível, janela e regra certos | **4/4** | 4 composições (estadia real do MIMIC + consulta encenada / vídeo de outra pessoa); gabarito escrito antes | `outputs/fusao/avaliacao.md` | ENCENADO: confere a implementação das regras, não a validade clínica |
| Alertas não previstos | **1** | 4 composições (estadia real do MIMIC + consulta encenada / vídeo de outra pessoa); gabarito escrito antes | `outputs/fusao/avaliacao.md` | ENCENADO: A, 47 h: nova dessaturação real (SpO2 89%) |
| Alertas no paciente controle (D) | **0** | 4 composições (estadia real do MIMIC + consulta encenada / vídeo de outra pessoa); gabarito escrito antes | `outputs/fusao/avaliacao.md` | ENCENADO |
| Robustez de B: alerta R1 sem o ajuste pós-hoc "acelerado" + coração | **mantido (30.016 h)** | paciente B | `outputs/fusao/robustez_b.csv` | sustentado só por "inchadas". A prescrição de trastuzumabe (inserida pela composição) recupera o alerta que a consulta 03 sozinha perdia no STT |
| Agrupamento: alertas anexados ou registrados sem notificar, nos 4 pacientes | **0** | 4 composições (estadia real do MIMIC + consulta encenada / vídeo de outra pessoa); gabarito escrito antes | `outputs/fusao/agrupamento.csv` | todos os alertas são 'novo'; A-alerta3 é piora (SpO2 90 -> 89) |
<!-- /tabela -->

**Leitura:**

- **O que a avaliação confere.** As regras de fusão disparam como escrito, no paciente e no
  horário previstos antes de rodar.
- **O que ela não confere.** Não diz se os alertas seriam clinicamente úteis.
- **Fluxo de alerta** (LangGraph + SQLite), coberto por testes com processos separados:
  - confirmação por outro processo;
  - escalonamento por prazo;
  - disputa entre processos;
  - reserva vencida de processo morto.

## 2. Latência ponta a ponta por modalidade

<!-- tabela:latencia -->
| métrica | valor | conjunto | origem | marca |
|---|---|---|---|---|
| Pose: tempo por quadro na CPU, REHAB24-6 / UR Fall (ms) | **246.1 / 150.8** | CPU de notebook | `outputs/pose/qualidade_pose.md` | medido na reprodução do zero, com a máquina disputada; na Etapa 2 foram 172.1 / 141.9 |
| Queda: alarme do vídeo depois do primeiro quadro "no chão", mediana / p90 (s) | **0.03 / 0.31** | UR Fall, 29 quedas detectadas | `outputs/video/quedas.md` | PÓS-HOC: tempo do vídeo, sem contar o processamento da pose |
| Queda: alarme do acelerômetro depois de "no chão", mediana (s) | **-0.00** | UR Fall, 30 quedas | `outputs/video/quedas.md` | o rótulo "no chão" coincide com o pico do acelerômetro |
| Consulta ao vivo: gravação / processamento no Azure / do início da gravação ao resultado (s) | **57.6 / 42.6 / 100.2** | consulta 03, 1 execução com rede | `outputs/fusao/azure_ao_vivo.json` | não reexecutado no reproduzir.py (chamada paga ao Azure ao vivo; ver tolerância) |
| Consulta ao vivo: Speech to Text / Text Analytics for Health / sentimento (s) | **26.66 / 13.15 / 1.47** | consulta 03, 1 execução | `outputs/fusao/azure_ao_vivo.json` | — |
| Sinais vitais: detecção por hora de dados (NEWS2 + z + Isolation Forest), mediana / p95 (ms) | **26.417 / 33.317** | 4 composições, 179 horas | `outputs/final/latencias.csv` | mais a espera da hora fechar: resolução de 1 h |
| Prescrição: detecção por prescrição, mediana (ms) | **0.008** | 4 composições, 226 prescrições | `outputs/final/latencias.csv` | — |
| Fusão: processamento por evento, mediana, sinais vitais / consulta / vídeo (ms) | **0.068 / 0.201 / 0.088** | 4 composições | `outputs/final/latencias.csv` | — |
| Notificação: abrir o fluxo (LangGraph + checkpoint SQLite), mediana (ms) | **11.781** | 5 alertas | `outputs/final/latencias.csv` | — |
<!-- /tabela -->

Resumo do evento ao alerta:

| Modalidade | Do evento ao alerta | Gargalo | Origem |
|---|---|---|---|
| Vídeo, queda | 0,03 s (mediana) depois do primeiro quadro "no chão"; p90 0,31 s, no tempo do vídeo. Na fusão (paciente C): urgente 1 s depois do início da queda | A pose custa 142 ms/quadro na CPU, cerca de 4× mais lenta que os 30 FPS da câmera. Ao vivo, precisa de 5 a 8 FPS ou GPU | `outputs/video/quedas.md`, `outputs/fusao/avaliacao.md`, `outputs/pose/qualidade_pose.md` |
| Acelerômetro, queda | No impacto (−0,00 s); limiar de SV, processamento desprezível | — | `outputs/video/quedas.md` |
| Vídeo, fisioterapia | Relatório depois da sessão; 246 ms/quadro a 15 FPS na reprodução (3,7× o tempo real; 172 ms na Etapa 2, com a máquina menos carregada) | CPU | `outputs/pose/qualidade_pose.md` |
| Consulta salva | Alerta ao fim da gravação: 57 a 58 s depois do início (duração do áudio); fusão em 0,17 ms | Duração da consulta | `outputs/fusao/avaliacao.md`, `outputs/final/latencias.csv` |
| Consulta ao vivo (Azure) | **100,2 s** do início da gravação: 57,6 s de gravação mais 42,6 s de processamento (Speech 26,7 s, TA4H 13,2 s, sentimento 1,5 s). Uma execução | Speech to Text em lote (0,46× a duração do áudio) | `outputs/fusao/azure_ao_vivo.json` |
| Sinais vitais | Até 1 h de espera pela hora fechar (resolução horária) e 26 ms de detecção. Atraso mediano de detecção: 0 h (queda de SpO2) a 3 h (febre); a deriva lenta da PA não é detectada acima do acaso | Resolução do dado; deriva lenta | `outputs/anomalias/sinais_vitais.md`, `outputs/final/latencias.csv` |
| Prescrição | No registro da prescrição: 0,008 ms | — | `outputs/final/latencias.csv` |
| Fusão e notificação | Fusão em 0,07 a 0,20 ms por evento; abrir o fluxo em 12 ms. Escalonamento por degrau: 10 min (urgente) ou 30 min (alerta) **simulados** | Prazos da cadeia (arbitrários) | `outputs/final/latencias.csv`, `src/fluxo_alerta.py` |

Os tempos de processamento foram medidos numa CPU de notebook e variam com a carga. A
conferência só exige a mesma ordem de grandeza (tolerância ×3).

## 3. Matriz de requisitos

Itens do enunciado (`docs/IADT - Fase 4 - Tech challenge.pdf`). Status: **coberto**, **parcial**
ou **não coberto**.

| Requisito do enunciado | Status | O que foi feito | Evidência | Limitação |
|---|---|---|---|---|
| **Vídeo:** processar vídeos clínicos (fisioterapia ou cirurgia) | parcial | Fisioterapia: REHAB24-6, 65 vídeos | `src/extrair_pose.py`, `outputs/pose/qualidade_pose.md` | **Cirurgia não coberta.** São vídeos de laboratório, não clínicos |
| **Vídeo:** movimentos fora do padrão com OpenPose (postura) | coberto, com troca | **YOLOv8-pose** no lugar do OpenPose (mesmos 17 pontos, roda na CPU). Repetição correta × incorreta com explicação por medida | `outputs/video/classificacao_repeticoes.md`, `calibracao.md`; `tests/test_repeticoes.py` | OpenPose não usado (diário 0.4). Generalização entre pessoas: 0,68 de acurácia balanceada (LOSO) |
| **Vídeo:** YOLOv8 para objetos e áreas críticas | coberto | YOLOv8n detecta cama, sofá e cadeira para o **mapa da cena**, usado na regra de queda | `outputs/video/quedas.md`, `tests/test_quedas_privacidade.py` | Só 3 classes de móvel. Sem áreas críticas de procedimento (campo cirúrgico, instrumental) |
| **Vídeo:** relatórios automáticos de desvios | coberto | Relatório por vídeo: JSON, Markdown, miniatura e MP4, com desvios em linguagem clara | `outputs/relatorios/PM_006`, `PM_101`, `PM_119`, `fall-01`; galeria | Explicação por z-score, não validada por fisioterapeuta |
| **Áudio:** processar áudios de consultas | coberto | 6 consultas encenadas em pt-BR | `outputs/consultas/resumo.md`, `tests/test_consultas.py` | **Encenadas** por 1 falante, sem valor clínico |
| **Áudio:** alterações vocais (cansaço, dificuldade respiratória) | parcial | Disartria no TORGO. Taxa de fala, pausas e F0 nas consultas, comparadas com a referência do paciente | `outputs/audio/deteccao_disartria.md`, `outputs/consultas/resumo_voz.csv` | **Sem rótulo clínico de fadiga ou dispneia vocal.** TORGO em inglês, 15 falantes |
| **Áudio:** Azure Speech to Text | coberto | Transcrição pt-BR com tempos por palavra; WER contra o roteiro. Execução ao vivo medida | `outputs/consultas/resumo.md`, `outputs/fusao/azure_ao_vivo.md` | Transcrição em lote, não em fluxo contínuo. Região canadacentral (LGPD) |
| **Áudio:** termos críticos e sentimento com Azure Text Analytics | coberto | Text Analytics for Health (conceitos UMLS, negação) e sentimento por turno | `outputs/consultas/resumo_entidades.csv`, `resumo_sentimento.csv`; galeria | A negação não atravessa turnos. Sentimento confere em 4/6 |
| **Anomalias:** séries de sinais vitais (FC, PA, SpO2) | coberto | NEWS2, z robusto do próprio paciente e Isolation Forest, causais e incrementais | `outputs/anomalias/sinais_vitais.md`, `tests/test_anomalias.py` | Avaliação com anomalias **sintéticas**. NEWS2 não validado para UTI. Resolução horária |
| **Anomalias:** evolução de prescrições | coberto | Faixa típica, mudança ≥ 3x e casa decimal | `outputs/anomalias/prescricoes.md` | Infusões não checadas pela taxa. Exclusão de flush pós-hoc |
| **Anomalias:** padrões de movimentação na internação | **parcial** | **Só quedas** (UR Fall: vídeo e acelerômetro) | `outputs/video/quedas.md` | Sem imobilidade, agitação ou saída do leito. UR Fall não é internação |
| **Anomalias:** evolução clínica (desafio) | **não coberto** | — | — | O MIMIC-IV Demo não tem notas clínicas |
| **Alertas** automáticos à equipe com base nas anomalias | coberto | Fusão com níveis e regras cruzadas. Fluxo LangGraph com confirmação, cadeia de escalonamento e auditoria. Painel Streamlit | `src/fusao.py`, `src/fluxo_alerta.py`, `src/painel.py`, `outputs/fusao/`, `tests/test_fusao.py`, `tests/test_painel_fluxo.py` | Relógio **simulado**. Pacientes são **composições**. Prazos e cadeia arbitrários |
| **Objetivo:** fusão de texto, áudio e vídeo | coberto | Simulador com 4 pacientes integrados, evidências com validade, regras R1 a R3, agrupamento. A fusão recupera o que uma modalidade perde: no paciente B, a prescrição de trastuzumabe completa a consulta 03, cujo STT não transcreveu o medicamento, e R1 dispara (também sem o ajuste pós-hoc) | `outputs/fusao/avaliacao.md`, `linhas_do_tempo.png`, `robustez_b.csv` | Composições, não pacientes reais. A prescrição de B foi inserida pela composição |
| **Objetivo:** nuvem para ampliar processamento | coberto | Azure AI Speech e Language (F0) | `src/consultas_azure.py`, `src/azure_check.py` | Só áudio e texto vão à nuvem. A pose roda local |
| **Objetivo:** detecção em tempo real | parcial | Detectores causais e incrementais; simulador com relógio; latências medidas (seção 2) | `outputs/final/latencias.csv` | Pose mais lenta que o tempo real na CPU. Vitais por hora. Consulta só ao fim da gravação |
| **Entregável:** código-fonte completo | coberto | `src/`, `tests/` (102 testes) e reprodução de ponta a ponta | `src/reproduzir.py`, `outputs/final/reproducao.md` | Dados brutos fora do git (licenças). É preciso baixá-los |
| **Entregável:** relatório técnico (fluxo multimodal, modelos, resultados, exemplos) | parcial | Este documento (resultados, limitações), diário de bordo (fluxo, modelos, decisões), galeria (exemplos) | `reports/avaliacao_final.md`, `reports/diario_de_bordo.md`, `outputs/galeria/galeria.md` | O fluxo multimodal está no diário e no código, falta um relatório técnico único e enxuto |
| **Entregável:** vídeo de até 15 min (áudio e vídeo, anomalias, Azure, fluxo do alerta) | **não coberto** (preparado) | Roteiro de demonstração: `src/demo_painel.py` (4 pacientes em cerca de 4,5 min) e passo a passo no README | `README.md`, `outputs/fusao/painel/` | Gravação e upload pendentes (YouTube ou Vimeo) |

## 4. Limitações consolidadas

Em ordem de prioridade: o quanto cada uma limita o que se pode afirmar.

| # | Limitação | Causa | Correção proposta |
|---|---|---|---|
| 1 | **Pacientes integrados são composições e as consultas são encenadas.** A avaliação da fusão (4/4) confere a implementação, não a utilidade clínica | Não há dataset público com vídeo, voz, sinais vitais e prescrições do mesmo paciente | Estudo com dados pareados reais (piloto num leito, com consentimento). Até lá, apresentar a fusão como demonstração de arquitetura |
| 2 | **Revisão não clínica.** Gabaritos, regras R1 a R3, níveis, prazos da cadeia e a amostra de falsos alarmes de prescrição foram definidos e revistos pelo autor, que não é profissional de saúde | Projeto acadêmico sem equipe clínica | Revisão por médico, enfermeiro e farmacêutico de regras, prazos e amostras sinalizadas, com concordância medida |
| 3 | **Números pós-hoc e otimistas:** quedas 29/30 (correções vistas nos mesmos dados), limiar de 2,5 g do acelerômetro (fixado na exploração), critério de 2 camadas, exclusão de flush e infusão, "acelerado" + coração = palpitação, calibração e subconjunto do TORGO escolhidos na mesma LOSO | Datasets pequenos e sem conjunto guardado | Separar um conjunto nunca olhado antes de ajustar. Validar quedas num segundo dataset (por exemplo, Le2i ou CAUCAFall). Pré-registrar regras antes de rodar |
| 4 | **Generalização entre pessoas:** repetições com 0,68 de acurácia balanceada (LOSO); TORGO com 0,70 por fala e 15 falantes | Variação entre pessoas maior que a diferença correta × incorreta; poucos indivíduos | Calibração no início de cada sessão (já adotada); mais pessoas; medidas específicas por exercício |
| 5 | **Voz sem rótulo clínico.** "Fadiga" e "dispneia" na voz são encenadas; o modelo de disartria é do TORGO (inglês) | Não há dados públicos pt-BR com rótulo clínico de fadiga ou dispneia | Coleta rotulada em pt-BR; usar a voz só como reforço, comparada com a referência do próprio paciente (já assim) |
| 6 | **Negação entre turnos.** "Febre?" / "Não." não sai como negado; depende da pontuação do STT | O TA4H só nega dentro da mesma frase | Juntar pergunta e resposta numa frase antes do TA4H, ou uma regra própria de negação por par de turnos; testar com o gabarito |
| 7 | **NEWS2 em UTI:** 1,1 falso alarme por paciente-dia; consciência derivada do GCS confunde sedação | O NEWS2 foi feito para enfermaria | Escore próprio de UTI ou limiares por paciente; marcar sedação (RASS ou propofol ativo) |
| 8 | **Deriva lenta:** a deriva lenta da PA não é detectada acima do acaso; os alarmes caem sobre uma piora real já existente (`exemplo_deriva_pa.png`) | O z robusto usa a janela recente do próprio paciente e se adapta à deriva | Referência fixa da admissão, ou CUSUM ou tendência |
| 9 | **Tempo real:** pose a 142–246 ms/quadro na CPU (depende da carga da máquina); sinais vitais com resolução horária; consulta avaliada só ao fim da gravação (100 s ao vivo) | Hardware; dado horário do MIMIC; Speech em lote | GPU ou 5 a 8 FPS; monitor em alta frequência; Speech em fluxo contínuo com regras por turno |
| 10 | **Região Azure e LGPD:** os recursos estão em canadacentral; dado de saúde é sensível | Política da conta de estudante bloqueou Brazil South | Brazil South, contrato de operador (DPA), pseudonimização antes do envio, retenção zero |
| 11 | **Cobertura do enunciado:** movimentação só por quedas; sem cirurgia; sem evolução clínica (notas) | Escolha de datasets; o MIMIC Demo não tem notas | Imobilidade ou saída do leito com o mesmo pipeline de pose; MIMIC-IV-Note (credenciado) para a evolução |
| 12 | **Prescrições:** a dose do MIMIC mistura dose, volume e conteúdo da bolsa; infusão sem taxa; frequência ignorada | Formato de `prescriptions` | Checar infusões por `inputevents` (taxa); dose diária com `doses_per_24_hrs` |
| 13 | **Fluxo de alerta:** SQLite numa máquina; a reserva vale 30 s fixos (operação mais longa poderia ser retomada por outro processo); prazos simulados | Protótipo | Fila ou banco com transação distribuída e renovação da reserva (heartbeat); prazos definidos pela equipe clínica |
| 14 | **Custo e latência do Azure** medidos numa única execução; preços não verificados (a página mostrou "$-") | n = 1; página de preços | Repetir N vezes; calculadora com o tier contratado |
| 15 | **Privacidade nas imagens:** o borrão de rosto por keypoints pode errar com a pessoa de costas ou deitada; imagens antigas sem borrão no histórico do git (públicas no dataset) | Sem detector de rosto dedicado | Detector de rosto dedicado; não guardar quadros brutos |

## 5. Galeria de anomalias detectadas

`outputs/galeria/galeria.md` reúne 18 exemplos, cada um com legenda e origem:

- 3 repetições de fisioterapia;
- 3 quedas (2 faixas de quadros com rosto borrado e a prancha de erros);
- 3 consultas (trecho, conceitos e alerta);
- 3 de sinais vitais;
- 3 de prescrição (2 de casa decimal e 1 sinalização real);
- 3 de fusão (linhas do tempo de B e C e o painel de A).

## 6. Reprodutibilidade

<!-- reproducao -->
Comando: `python src/reproduzir.py --do-zero` (detalhes em `outputs/final/reproducao.md`, logs em
`logs/reproducao/`). Ele move `data/processed/` para `data/backup/` (nada é apagado), roda as 26 etapas em ordem a
partir de `data/raw/` e no fim confere cada número das tabelas da seção 1 com o valor regenerado
(`outputs/final/conferencia.csv`).

Execução do zero: começou em 18/12/2026 às 15:54 e a última etapa terminou em 21/12/2026 às 15:32.

| medida | valor |
|---|---|
| etapas | 26 de 26 concluídas |
| tempo de execução, somando a tentativa interrompida | **8h40min53s** |
| tempo de execução sem a tentativa interrompida | 7h00min13s |
| tempo de relógio | 71h37min13s, dos quais 62h56min20s com o computador suspenso (descontados) |
| etapas mais longas | pose REHAB24-6 (2h44min, mais 1h40min da tentativa interrompida); pose com > 1 pessoa (2h30min); pose UR Fall (30 min); repetições (22 min); classificadores TORGO (19 min) |
| conferência | **48/48 números conferem** na reprodução; **53/53** depois das correções de 21/12 (só a conferência, com `--so-conferir`: o recall por tipo virou 5 linhas e entrou a variante com lista de medicamentos) |

Tolerâncias usadas na conferência:

- `exato` para o que é determinístico (sementes fixas);
- `azure ±x` para os números que dependem dos serviços do Azure;
- `×3` (só a ordem de grandeza) para os tempos de execução.

Na reprodução, os 43 números que não são tempo conferiram idênticos, inclusive os do Azure. Os 5 tempos que mudaram foram publicados com o valor da reprodução, porque é ele que está nos arquivos versionados. Na
Etapa 2, com a máquina menos carregada, a pose levou 172 ms por quadro; na reprodução, 246.

Dois incidentes, registrados no relatório da reprodução:

1. **Etapa 5, encerrada por engano.** Um vídeo (PM_012) levou 71 min com a CPU disputada por outros processos. Achei
   que o processo estava travado e o encerrei; ele já tinha se recuperado. A retomada com `--de 5` aproveitou os
   vídeos prontos. O tempo da tentativa entra no total.
2. **Etapa 6, computador suspenso.** O computador ficou suspenso de 18/12 às 20:39 a 21/12 às 11:35 (log de energia
   do Windows). A extração continuou sozinha, e esse intervalo foi descontado.

O que mudou nas saídas versionadas, além dos tempos:

- ruído a partir da 7ª casa decimal no AUC das florestas aleatórias (TORGO) e nas importâncias por permutação, por
  causa da ordem das somas em paralelo;
- o sentimento de um turno da consulta 02 (negativo 0,81 → 0,76), pelo Azure;
- o estado final dos pacientes da fusão, que agora lista todos os medicamentos ativos. Os arquivos versionados eram
  de antes dessa mudança, feita na Etapa 5b. Os alertas, os níveis e os horários não mudaram.

Ficaram fora da reprodução, por serem chamadas ao vivo ou demonstrações: `azure_ao_vivo.py`, `demo_fluxo.py`, o
painel e os prints. Os números da consulta ao vivo vêm da execução registrada em `outputs/consultas/`.
<!-- /reproducao -->
