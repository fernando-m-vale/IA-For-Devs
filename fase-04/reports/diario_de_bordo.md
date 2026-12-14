# Diário de bordo: Tech Challenge Fase 4 (monitoramento multimodal)

Enunciado: [docs/IADT - Fase 4 - Tech challenge.pdf](../docs/IADT%20-%20Fase%204%20-%20Tech%20challenge.pdf).
Prazo de entrega: **19/01/2027**.

## 0. Escopo e decisões iniciais (14/12/2026)

### 0.1 Requisitos do enunciado e onde cada um entra

| Requisito | Dados | Implementação planejada |
|---|---|---|
| Vídeo: sessões de fisioterapia, movimentos fora do padrão | REHAB24-6 | YOLOv8-pose (keypoints) + métricas de ângulo/amplitude por repetição |
| Anomalias: movimentação do paciente na internação | UR Fall | YOLOv8-pose/detecção + regras e modelo de anomalia sobre a trajetória |
| Áudio: alterações vocais (fadiga, disartria) | TORGO | librosa + Praat (parselmouth): jitter, shimmer, HNR, taxa de fala |
| Áudio: transcrição, termos críticos e sentimento | Consultas em português (plano B, ver 0.3) | Azure Speech to Text + Azure Text Analytics |
| Anomalias: sinais vitais e prescrições | MIMIC-IV Demo | Detecção própria (ver 0.5) |
| Alertas à equipe médica | saída de todos os módulos | fusão das pontuações por paciente + relatório automático |

### 0.2 Datasets escolhidos

Os quatro somam cerca de 6 GB; vamos baixar só subconjuntos. Todos são de uso
acadêmico, o que cobre um trabalho de pós-graduação; os dados brutos não entram
no repositório (`data/raw/` está no `.gitignore`).

| Dataset | Conteúdo | Link | Licença |
|---|---|---|---|
| REHAB24-6 | 65 gravações de exercícios de reabilitação (6 exercícios, 10 pessoas), vídeo RGB + esqueletos 2D/3D, repetições rotuladas como corretas/incorretas | https://zenodo.org/records/13305826 | CC BY-NC 4.0 (licença registrada no Zenodo; conferida em 14/12/2026): uso não comercial para pesquisa acadêmica ou sem fins lucrativos; exige citar o artigo (Černek et al., SISAP 2024) |
| MIMIC-IV Clinical Database Demo v2.2 | 100 pacientes de UTI: sinais vitais (`chartevents`), prescrições (`prescriptions`, `emar`), exames; sem notas em texto livre | https://physionet.org/content/mimic-iv-demo/2.2/ | Open Data Commons Open Database License (ODbL) v1.0, acesso aberto sem credenciamento |
| UR Fall Detection | 70 sequências (30 quedas + 40 atividades do dia a dia), RGB/profundidade + acelerômetro | https://fenix.ur.edu.pl/~mkepski/ds/uf.html | CC BY-NC-SA 4.0; exige citar Kwolek e Kępski (2014). Espelhos de terceiros com outra licença não valem |
| TORGO | Fala de pessoas com disartria (paralisia cerebral, ELA) e de controles, em inglês | https://www.cs.toronto.edu/~complingweb/data/TORGO/torgo.html | Uso gratuito para fins acadêmicos sem fins lucrativos, com citação (Rudzicz et al., LRE 2012); fora disso, licença LDC (LDC2012S02) |

O enunciado sugere PhysioNet e AudioSet. O MIMIC-IV Demo é do PhysioNet;
o AudioSet foi descartado porque traz trechos genéricos do YouTube, sem
rótulos clínicos de fala.

### 0.3 Plano B para o áudio: consultas em português

O TORGO serve para os marcadores acústicos de disartria, mas está em inglês e
não tem diálogo de consulta. Para demonstrar o Azure Speech to Text (pt-BR) e o
Text Analytics (termos críticos, sentimento) num contexto realista, gravaremos
consultas simuladas em português, com roteiro escrito pela equipe e sem dados de
pacientes reais. Elas também servem de reserva se a análise acústica do TORGO
não render resultados claros.

### 0.4 YOLOv8-pose em vez de OpenPose

O enunciado cita o OpenPose para análise postural. Usamos o YOLOv8-pose
(`yolov8n-pose.pt`, 17 keypoints no formato COCO):

- O OpenPose depende de Caffe/CUDA e de compilação nativa, difícil de instalar
  no Windows e lento sem GPU. O YOLOv8-pose instala com `pip` (ultralytics).
- Roda na CPU: no teste do ambiente, uma imagem levou 92 ms (ver 0.7), o que
  permite processar os vídeos localmente.
- O mesmo pacote cobre o outro item do enunciado (YOLOv8 para detecção de
  objetos e áreas críticas).
- Os 17 keypoints COCO são os mesmos do modelo COCO de 18 pontos do OpenPose,
  menos o pescoço (que pode ser calculado como o ponto médio dos ombros). Por
  isso a análise de ângulos articulares não muda.

### 0.5 Detecção de anomalias própria (sem Azure Anomaly Detector)

O Azure Anomaly Detector será aposentado em 01/10/2026 e não aceita novos
recursos, então não pode ser a base do projeto. A detecção de anomalias em
sinais vitais, prescrições e movimentação será implementada localmente
(scikit-learn e estatística: limites clínicos, z-score móvel, Isolation Forest).
A integração com a nuvem continua com o Azure Speech e o Azure Language (Text
Analytics), que estão ativos.

### 0.6 Ambiente

- Máquina local apenas com CPU. O torch instalado pelo PyPI no Windows já é a
  versão CPU (2.15.0+cpu).
- Poetry com `package-mode = false` e `.venv` dentro de `fase-04/`
  (`poetry.toml`).
- **Python `>=3.12,<3.13`, não `>=3.10,<3.13` como planejado.** Na resolução
  das dependências: o matplotlib 3.11 (e outras versões atuais da pilha
  científica) exige Python ≥ 3.11, e o librosa 1.0 exige ≥ 3.12. Em vez de
  fixar versões antigas, fixamos o Python em 3.12. Ultralytics e
  azure-cognitiveservices-speech funcionam no 3.12.
- A máquina não tinha Python 3.12; ele foi instalado com `uv python install 3.12`.
- Se houver outro venv ativo no terminal (por exemplo, o da fase 2), o Poetry
  tenta usá-lo e recusa o Python 3.13. Basta desativá-lo antes (`deactivate`).
- Segredos ficam no `.env` (fora do repo); o modelo é o `.env.example`.

### 0.7 Teste do ambiente (`src/smoke_test.py`)

Todas as dependências importam no Python 3.12.13. O `yolov8n-pose.pt` (6,5 MB)
foi baixado para `models/` (fora do repo) e rodado em CPU sobre a imagem de
exemplo do ultralytics (`bus.jpg`):

| Etapa | Tempo |
|---|---|
| Imports (primeira execução, inclui compilação de `.pyc`) | 47,8 s |
| Carga do modelo | 1,8 s |
| Inferência de uma imagem (após aquecimento) | 92 ms |

Resultado: 4 pessoas detectadas, 17 keypoints por pessoa.

Disco: 457 GB livres em C:, folga de sobra para os subconjuntos.

### 0.8 Recursos Azure (14/12/2026)

**Configuração**

- Recursos Azure AI Speech e Azure AI Language criados na região
  **canadacentral**, ambos no plano gratuito **F0**.
- A conta Azure for Students tem uma política de regiões permitidas que
  bloqueou a criação em **Brazil South**; escolhemos canadacentral entre as
  regiões liberadas.
- Orçamento de **US$ 5** na assinatura, com alerta, para evitar gasto se algum
  recurso sair do F0 por engano.
- As chaves ficam no `fase-04/.env`, que está no `.gitignore` (linha 10) e não
  aparece no `git status`. O código só as carrega com python-dotenv, e o teste
  mascara qualquer valor de chave que apareça em mensagens de erro.

**Impacto (LGPD)**

Os áudios e textos enviados ao Azure são processados fora do Brasil. Para
este projeto isso é aceitável, porque só vão para a nuvem dados públicos
(datasets acadêmicos) ou encenados (consultas simuladas, ver 0.3), sem dados
de pacientes reais. Num hospital em produção, o processamento em Brazil South
(ou outra região com garantia adequada de transferência internacional) e um
contrato de tratamento de dados com o provedor seriam requisitos da LGPD para
dados de saúde, que são dados pessoais sensíveis.

**Teste de conexão (`src/azure_check.py`)**: os três serviços funcionaram.

| Teste | Resultado |
|---|---|
| Speech: TTS (`pt-BR-FranciscaNeural`) → WAV → STT pt-BR | Original: "Paciente relata falta de ar e cansaço há três dias". Reconhecido: "Paciente relata falta de ar e cansaço há 3 dias." TTS em 1,5 s, STT em 1,8 s |
| Language: sentimento (`pt`) | "Estou muito preocupado, a dor piorou e não consigo dormir direito." → negativo (confiança 1,00) |
| Language: Text Analytics for Health (`pt`) | 5 entidades e 3 relações em 6,1 s (detalhes abaixo) |

Entidades do Text Analytics for Health:

| Texto | Categoria | Normalização |
|---|---|---|
| falta de ar | SymptomOrSign | Dyspnea (UMLS C0013404) |
| cansaço | SymptomOrSign | Fatigue (UMLS C0015672) |
| três dias | Time | – |
| losartana | MedicationName | – |
| 50 mg | Dosage | – |

Relações: TimeOfCondition (falta de ar → três dias), TimeOfCondition
(cansaço → três dias) e DosageOfMedication (losartana → 50 mg).

Observações para as próximas etapas:

- O STT escreve números por extenso como algarismos ("três" virou "3"). A busca
  por termos críticos deve normalizar números antes de comparar.
- Os sintomas em português foram ligados a conceitos UMLS, mas "losartana" não
  recebeu código (o nome em inglês é losartan). Para analisar prescrições,
  vamos precisar de um dicionário próprio de medicamentos em português ou de
  uma tradução antes da normalização.

## 1. Dados (14/12/2026)

Detalhes, tabelas e figuras: [exploracao_dados.md](exploracao_dados.md). Scripts:
`src/download_<dataset>.py` (idempotentes, com checagem de integridade) e
`src/eda_<dataset>.py`.

### 1.1 O que foi baixado (4,1 GB em `data/raw/`, fora do git)

| Dataset | Subconjunto | Tamanho | Integridade |
|---|---|---|---|
| MIMIC-IV Demo v2.2 | completo | 16 MB | SHA-256 oficial |
| REHAB24-6 | vídeos das 2 câmeras + anotações (sem esqueletos de mocap) | 2,5 GB | MD5 do Zenodo |
| UR Fall | câmera 0, acelerômetro, sincronização, rótulos por quadro | 96 MB | tamanho + leitura do vídeo |
| TORGO (HF) | completo (4 parquets) | 1,5 GB | SHA-256 (OID LFS) |

Incidentes:

- **Zenodo:** a API respondeu 500 e depois bloqueou a rede por "tráfego incomum" (403) após
  algumas tentativas. Esperamos e fizemos uma única requisição. O script de download fixa a
  lista de arquivos e os MD5 para não depender mais da API.
- **Licença do REHAB24-6:** no Zenodo ela é CC BY-NC 4.0. A seção 0.2 foi corrigida.
- **UR Fall:** além do pedido (vídeo, acelerômetro e sincronização), baixamos os rótulos por
  quadro publicados pelos autores (`urfall-cam0-{falls,adls}.csv`, 1 MB). Eles são o gabarito
  para avaliar a detecção de queda pelo vídeo. Não são mapas de profundidade.

### 1.2 Resumo dos números

- **MIMIC:**
  - 140 estadias de UTI (100 pacientes), duração mediana de 52 h.
  - Sinais vitais **horários** (intervalo mediano de 60 min em 93–94% das estadias); temperatura
    a cada ~4 h.
  - 115 estadias têm os 7 sinais e FC em ≥ 90% das horas. A mais longa (32359580) tem 20,5 dias.
  - Prescrições: mediana de 109 por paciente. 53% dos cursos com 2 prescrições ou mais têm
    mudança de dose; insulina e potássio lideram, por seguirem escala móvel.
- **REHAB24-6:**
  - 1.072 repetições (47% incorretas). Ex6 é o mais desbalanceado (31% incorretas).
  - 2 câmeras com 1,7 h cada, em 1080p a 30 FPS.
  - Outra pessoa aparece na Camera17 em 269 repetições; luz apagada em 308.
  - **YOLOv8n-pose em CPU: 97,8 ms/quadro**, cerca de 1/3 do tempo real.
- **UR Fall:**
  - 30 quedas (1,7 min no total) e 40 ADLs (5 min).
  - Vídeo RGB de 320x240, lado a lado com a profundidade.
  - Um limiar de 2,5 g no acelerômetro pega as 30 quedas, mas também 10 das 40 ADLs.
- **TORGO:**
  - 15 falantes, só 8 com disartria; severidade por falante.
  - 93% das falas duplicadas nos dois microfones (6,5 h reais no `headMic`).
  - Taxa de fala e pausas separam as classes graves (1,4–1,8 vs. 3,0 sílabas/s; pausas de
    0,16–0,19 vs. 0,02).
  - F0 média confundida pelo sexo; jitter e shimmer não separam em fala corrida.

### 1.3 Decisões que os números sugerem (opções; nada decidido ainda)

**Vídeo de fisioterapia (REHAB24-6)**

- Escopo do processamento com YOLOv8-pose em CPU:
  - (a) só câmera horizontal, só trechos de repetição, 15 FPS: ~1,7 h;
  - (b) câmera horizontal inteira a 30 FPS: ~5,1 h;
  - (c) as duas câmeras: ~10,1 h, o que permite comparar vistas (frente × perfil);
  - (d) só alguns exercícios (por exemplo, Ex1 e Ex6, mais fáceis de descrever por ângulos).
- Como definir "padrão anômalo":
  - (a) regras por exercício (amplitude e ângulos articulares contra a faixa das repetições
    corretas);
  - (b) classificador supervisionado correta/incorreta, que é viável porque o rótulo está quase
    balanceado, validado deixando uma pessoa de fora por vez;
  - (c) anomalia não supervisionada treinada só com repetições corretas (distância à trajetória
    de referência, Isolation Forest).
- Seleção do paciente no quadro: maior caixa, caixa mais central, rastreamento (ByteTrack do
  ultralytics) ou preferir a Camera18, onde o operador aparece em só 8 repetições.
- Medir a confiança dos keypoints com luz apagada (308 repetições) antes de usar esses trechos.
- Opcional: baixar `2d_joints.zip` (693 MB) para medir o erro do YOLOv8-pose contra o mocap.

**Movimentação na internação (UR Fall)**

- (a) Regras sobre a pose: postura horizontal, queda rápida do quadril, tempo no chão.
- (b) Fusão de vídeo e acelerômetro: o pico de SV dispara o alerta e a pose confirma ou descarta.
  Isso resolveria as 10 ADLs com pico ≥ 2,5 g.
- (c) Classificador por quadro, usando os rótulos publicados como gabarito.
- Em qualquer opção: recortar a metade RGB e avaliar contra os rótulos por quadro, com atenção
  às ADLs de deitar e agachar.

**Sinais vitais (MIMIC)**

- O "tempo real" será a reprodução acelerada de dados horários. Opções de simulador:
  - (a) uma estadia longa (32359580, 20,5 dias);
  - (b) várias estadias em paralelo, como um painel de UTI;
  - (c) interpolar para minutos, rotulando o resultado como sintético.
- Detecção:
  - (a) limiares clínicos fixos, no estilo de um escore de alerta precoce (tipo NEWS2);
  - (b) os limites de alarme do próprio paciente, registrados no `chartevents`;
  - (c) estatística por paciente (z-score robusto móvel, mudança de nível);
  - (d) multivariado (Isolation Forest sobre os 7 sinais).
  - As opções podem ser combinadas. A temperatura tem frequência própria (~4 h).
- Filtrar artefatos (valores implausíveis) antes da detecção.

**Prescrições (MIMIC)**

- Mudar a dose é comum (53% dos cursos), então "inesperada" precisa de critério:
  - (a) salto da dose diária acima de X% do histórico do próprio curso, tratando à parte os
    medicamentos de escala móvel (insulina, potássio);
  - (b) anomalia estatística da razão dose nova/dose anterior, por medicamento;
  - (c) sequências de "Not Given" e "Hold Dose" no `emar`;
  - (d) cruzar com os sinais vitais (por exemplo, betabloqueador com bradicardia).
- As 891 doses em faixa ("1-2") ficaram fora da análise; decidir se usamos o valor máximo ou o
  ponto médio da faixa.

**Áudio (TORGO)**

- Atributos:
  - (a) taxa de fala, pausas e variação de F0 em semitons, que separaram as classes;
  - (b) F0 normalizada por sexo ou por falante;
  - (c) descartar jitter e shimmer, ou medi-los só em vogais isoladas.
- Modelo: classificador binário (disartria × controle) ou por severidade, sempre com validação
  deixando um falante de fora por vez. Avaliar por áudio, sem separar falantes, superestimaria o
  resultado.
- Usar só o `headMic`, para evitar falas duplicadas.
- A taxa de fala usa a transcrição em inglês. Nas consultas em português (plano B), estimar as
  sílabas pela transcrição do Azure STT ou por detecção de núcleos silábicos no sinal.

**Fusão multimodal**

- Os datasets vêm de pessoas diferentes. Opções:
  - (a) "paciente de demonstração" que combina uma estadia do MIMIC, um vídeo e um áudio,
    declarado como composição;
  - (b) fusão só no nível dos alertas (painel único por leito), sem sugerir correlação clínica
    entre as fontes.
