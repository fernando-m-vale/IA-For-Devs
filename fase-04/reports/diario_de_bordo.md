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

## 2. Vídeo: extração de pose (15/12/2026)

Script `src/extrair_pose.py` (subcomandos `rehab`, `urfall`, `avaliar`) e avaliação em
`src/avaliar_pose.py`. Modelo: YOLOv8n-pose em CPU. O modelo final ainda não foi escolhido; esta
etapa só gera os keypoints e mede a qualidade deles. Tabelas completas em
`outputs/pose/qualidade_pose.md`.

### 2.1 O que foi feito

- **REHAB24-6:**
  - câmera horizontal (Camera17), só os trechos de repetição anotados, a 15 FPS (1 quadro a cada
    2): 64.485 quadros em 65 vídeos;
  - saída em `data/processed/rehab24_pose.parquet`: vídeo, repetição, exercício, rótulo
    (correto), luz, orientação, pessoa extra, quadro, 17 keypoints (x, y, conf), id da pessoa
    escolhida, nº de pessoas detectadas, método de seleção e as 12 articulações do mocap usadas
    como referência.
- **Mocap 2D (`2d_joints.zip`, 693 MB, baixado agora):**
  - um `.npy` por vídeo e câmera, a 30 e a 120 FPS;
  - as coordenadas **estão em pixels da câmera horizontal** (1920x1080), conferido sobrepondo o
    esqueleto do mocap ao quadro;
  - o índice do `.npy` é o número do quadro do vídeo: deslocar ±2 quadros muda o erro em menos
    de 2 px;
  - por isso o plano B (maior caixa mais central) só entra quando não há mocap válido, o que não
    aconteceu em nenhum quadro.
- **Seleção do paciente:**
  - em cada quadro, a detecção cujos keypoints ficam mais próximos do mocap, pela distância média
    nas 12 articulações equivalentes;
  - equivalências: ombro → `*Arm` (`*Shoulder` é a clavícula), cotovelo → `*ForeArm`,
    punho → `*Hand`, quadril → `*UpLeg`, joelho → `*Leg`, tornozelo → `*Foot`;
  - o rosto fica de fora, porque o mocap só tem o centro da cabeça.
- **Métricas:**
  - erro médio por articulação em pixels;
  - erro dividido pelo tronco do mocap (do meio dos ombros ao meio dos quadris; mediana 199 px);
  - PCK@0.2: fração de articulações com erro menor que 0,2 × tronco;
  - os 823 quadros de repetições com `mocap_erroneous = 1` ficaram fora das métricas.
- **UR Fall:**
  - metade RGB (direita) dos MP4 da câmera 0, todos os quadros, em
    `data/processed/urfall_pose.parquet` (11.936 quadros, com o rótulo dos autores por quadro);
  - pessoa escolhida pela maior caixa mais central;
  - YOLOv8n de detecção a 1 FPS, com as caixas de bed, chair e couch, em
    `data/processed/urfall_objetos.parquet` (782 caixas).
- **Retomada:**
  - cada vídeo vira um parquet em `data/processed/pose_partes/`, e o que já existe é pulado;
  - o log com ETA fica em `logs/extrair_pose.log`;
  - isso foi posto à prova: o computador reiniciou para uma atualização do Windows no meio da
    execução, e a retomada perdeu só o vídeo que estava em andamento.

### 2.2 Qualidade da pose (PCK@0.2, erro mediano)

| Exercício | Luz acesa | Luz apagada | Total |
|---|---|---|---|
| Ex1 | 91,6% · 18,5 px | 93,0% · 20,1 px | 92,2% · 19,2 px |
| Ex2 | 93,3% · 18,7 px | 95,2% · 19,9 px | 94,1% · 19,1 px |
| Ex3 | 68,2% · 34,6 px | 64,7% · 40,4 px | 67,4% · 35,7 px |
| Ex4 | 85,6% · 22,0 px | 84,5% · 24,4 px | 85,2% · 22,6 px |
| Ex5 | 82,1% · 24,1 px | 83,3% · 28,9 px | 82,2% · 24,7 px |
| Ex6 | 86,9% · 21,0 px | 91,4% · 22,2 px | 88,0% · 21,2 px |
| **Todos** | **86,5% · 21,0 px** | **89,7% · 22,2 px** | |

Leitura:

- **Luz apagada não piora a pose.** O PCK fica igual ou maior com a luz apagada, e o erro em
  pixels sobe só de 1 a 5 px. A sala apagada ainda tem luz de fundo, e o macacão preto do mocap
  contrasta com a parede. Não dá para extrapolar para um quarto escuro de verdade.
- **Ex3 (flexão na parede) é o pior, e é sempre filmado de perfil.** No dataset, exercício e
  orientação coincidem: todo o Ex3 é de perfil, e nenhum outro exercício é. Não dá para separar
  os dois efeitos. Por orientação: de frente 92,5%, meio-perfil 85,9%, perfil 67,4%. De perfil,
  um lado do corpo esconde o outro.
- **Os quadris têm o maior erro** (30 a 33 px; PCK de 71% a 79%). É um viés de definição: a
  articulação `UpLeg` do mocap fica acima do ponto que o COCO chama de quadril (dá para ver nos
  quadros de exemplo). Parte do erro de qualquer modelo COCO contra este mocap é esse
  deslocamento fixo.
- **Outras pessoas no quadro não atrapalham a seleção.**
  - 70,4% dos quadros têm mais de uma pessoa detectada.
  - Com a seleção pelo mocap, o PCK é igual entre "nenhuma pessoa extra" (87,3%) e "grande
    parte de uma pessoa extra" (86,7%).
  - Nenhum quadro tem erro acima de 1 tronco, o que seria o sinal de ter escolhido o operador.
    Só 0,11% passam de 0,5 tronco, concentrados no PM_027.
  - **Ressalva:** no uso real não haverá mocap. A seleção precisará de outro critério
    (rastreamento, maior caixa ou posição na cena), e este resultado é o teto dela.
- **Quadros sem paciente detectado: 0 de 64.485.**

### 2.3 UR Fall

| | Sequências | Quadros | Sem pessoa | Mais de 1 pessoa |
|---|---|---|---|---|
| Atividades normais (ADL) | 40 | 8.941 | 16,1% | 0,6% |
| Quedas | 30 | 2.995 | 7,3% | 6,2% |

- **A pessoa no chão some.** Pelo rótulo dos autores, não há pessoa detectada em 5,5% dos
  quadros "não deitado", 5,4% dos quadros "caindo" e **34,3% dos quadros "no chão"**. O
  YOLOv8n-pose falha justamente com a pessoa deitada, numa imagem de baixa resolução (320x240).
- **Consequência:** um detector de queda baseado só em keypoints perderia o estado final da
  queda. "A pessoa sumiu logo depois de um movimento rápido para baixo" precisa ser tratado como
  evidência de queda, e não como ausência de dados.
- Nas ADL vale o mesmo. Dos 1.437 quadros sem pessoa, 648 têm rótulo "deitado" (atividades como
  deitar na cama), 413 "não deitado" e 338 não têm rótulo. Por isso, o sumiço da pessoa sozinho
  não separa queda de deitar-se; é preciso olhar a velocidade da descida e a posição em relação
  a bed/couch.
- **Objetos:** chair aparece em 58 sequências, bed em 19 e couch em 18. Isso serve para
  distinguir "deitado na cama ou sofá" de "deitado no chão".

### 2.4 Tempo de processamento (CPU)

| Etapa | Quadros | Tempo de CPU | ms/quadro |
|---|---|---|---|
| REHAB24-6 (pose, 15 FPS) | 64.485 | 3,08 h | 172 |
| UR Fall (pose em todos os quadros + objetos a 1 FPS) | 11.936 | 0,47 h | 142 |

- **Antes da atualização do Windows:** 108 ms/quadro, como na estimativa da etapa 1 (98 ms).
- **Depois da atualização:** de 340 a 175 ms/quadro, porque a indexação de busca e o antivírus
  (`mc-fw-host`) disputaram a CPU.
- **Tempo de relógio total:** cerca de 3h45, com duas interrupções.
- **Para o produto:** a 15 FPS com 108 ms/quadro o processamento ficaria em cerca de 1,6x o tempo
  real numa CPU de notebook. Para monitorar ao vivo será preciso amostrar menos (5 a 8 FPS),
  usar uma resolução menor ou ter GPU.

### 2.5 Exemplos

Nos três quadros: esqueleto azul é a pessoa escolhida, cruzes laranja são o mocap, caixas cinza
são as outras detecções.

- `outputs/pose/exemplo_luz_acesa.jpg`: PM_028, Ex5, quadro típico do grupo (PCK 75%).
- `outputs/pose/exemplo_luz_apagada.jpg`: PM_003, Ex2 (PCK 92%).
- `outputs/pose/exemplo_operador_presente.jpg`: PM_119, Ex3, 3 pessoas detectadas; o paciente
  foi escolhido corretamente (PCK 92%).
- Figura: `outputs/pose/qualidade_pose_pck.png`.

### 2.6 Opções que estavam em aberto (resolvidas na Etapa 2b, seções 2.7 a 2.14)

- **Modelo de pose:**
  - manter o YOLOv8n-pose, já que 87% de PCK e 0% de perda no REHAB são suficientes para contar
    repetições e medir amplitude;
  - ou testar um modelo `s`/`m` só no Ex3 (perfil) e no UR Fall (pessoa deitada), onde o `n`
    falha.
- **Seleção sem mocap:** comparar "maior caixa central" e rastreamento (ByteTrack do
  ultralytics) contra a seleção pelo mocap, já que os dados para isso estão no parquet.
- **Classificação correto/incorreto:** atributos por repetição (ângulos articulares, amplitude,
  simetria), com validação deixando uma pessoa de fora por vez.
- **Queda:** sinais derivados da caixa (razão altura/largura, velocidade vertical do centro),
  mais o desaparecimento da pessoa, mais a sobreposição com bed/couch.

## Etapa 2b: classificação de repetições, quedas e relatório de vídeo (15/12/2026)

Scripts:

- `src/repeticoes.py`: funções puras (seleção, ângulos, medidas, z-score).
- `src/classificar_repeticoes.py`: pipeline do REHAB24-6.
- `src/quedas.py`: UR Fall.
- `src/privacidade.py`: borra os rostos.
- `src/relatorio_video.py`: relatório automático.

Tabelas completas em `outputs/video/classificacao_repeticoes.md` e `outputs/video/quedas.md`.

### 2.7 Por que foi preciso refazer parte da inferência

O pedido era usar só os parquets já extraídos. Mas o `rehab24_pose.parquet` da seção 2.1 guarda
apenas a pessoa escolhida pelo mocap em cada quadro, e as caixas e keypoints das outras pessoas
foram descartados na extração. Sem eles, não havia como aplicar uma regra de seleção sem mocap
nem medir a concordância dela com o mocap.

Refiz a inferência só onde ela muda algo: nos quadros com mais de uma pessoa, guardando todas as
detecções (`extrair_pose.py rehab-multi` e `urfall-multi`). Num quadro com uma pessoa só, qualquer
regra escolhe essa pessoa.

| | Quadros | Detecções | Tempo |
|---|---|---|---|
| REHAB24-6 | 44.864 (70% do total) | 95.650 | 2h20 (CPU disputada) |
| UR Fall | 237 | 555 | 2 min |

A inferência é determinística: as detecções refeitas coincidem com as originais em 100% dos
quadros conferidos.

**Lição para a próxima extração:** gravar todas as detecções desde o início. Custa pouco disco e
evita repetir horas de CPU.

### 2.8 Seleção do paciente sem mocap

**Regra:** a maior caixa mais central (área relativa × (1 − distância ao centro), normalizada
pela melhor caixa do quadro), mais o IoU com a caixa da pessoa escolhida no quadro anterior (até
10 quadros de distância a 15 FPS). Daqui em diante, tudo usa só a seleção por essa regra.

| Exercício | Quadros com > 1 pessoa | Mesma pessoa do mocap (quadros) | Repetições 100% iguais |
|---|---|---|---|
| Ex1 | 8.970 | 99,9% | 99,4% |
| Ex2 | 11.578 | 100% | 100% |
| Ex3 | 4.028 | 100% | 100% |
| Ex4 | 7.157 | 99,8% | 98,6% |
| Ex5 | 6.961 | 100% | 100% |
| Ex6 | 6.714 | 100% | 100% |
| **Todos** | **45.408** | **21 quadros diferentes (0,03%)** | **4 repetições com algum quadro diferente** |

Os 21 quadros diferentes estão no PM_005, PM_027, PM_032 e PM_041. No REHAB24-6 o paciente é
sempre a maior pessoa e a mais central, porque o operador fica na borda. Isso não vale para um
quarto de hospital com acompanhante, e a continuidade é a proteção para esse caso.

### 2.9 Medidas por repetição

São 59 medidas, as mesmas para todos os exercícios:

- **Por ângulo** (ombro, cotovelo, quadril, joelho e inclinação do tronco, cada um nos lados E e
  D): amplitude, mínimo, máximo, velocidade de pico e jerk adimensional (log10).
- **Assimetria** E/D da amplitude de cada ângulo.
- **Posição:** altura máxima de cada punho acima do ombro e descida do quadril, em unidades de
  tronco.
- **Duração** da repetição.

**Pré-processamento:** keypoints com conf < 0,3 são interpolados, e a série passa por um filtro
Savitzky-Golay (7 quadros, grau 2).

**Descarte por baixa confiança: 0 repetições.** A fração de keypoints com conf < 0,3 tem mediana
0% e máximo 2,3% numa repetição, bem abaixo do limite de 25%. A luz do laboratório e o macacão de
mocap ajudam. Repetições com mocap errôneo saem de todas as comparações (11 do Ex3 e 4 do Ex6),
sobrando 1.057 repetições.

**Limitação encontrada:** 166 repetições (15%) têm alguma articulação com velocidade angular de
pico acima de 600°/s. Isso é fisicamente implausível nestes exercícios e indica salto ou troca E/D
do keypoint, que a suavização não remove. Exemplo: PM_039 rep 18, ombro E com 168° de amplitude e
pico de 1.257°/s num exercício do braço direito. Essas medidas continuam no modelo (o Random Forest
lida com elas), mas a explicação as marca como "provável artefato de keypoint".

### 2.10 Classificação correta × incorreta

Um modelo por exercício: Random Forest (300 árvores, `class_weight=balanced`) e regressão logística
como base. Probabilidades fora da dobra, agrupadas; limiar 0,5; a classe positiva é "incorreta".
São 8 ou 9 pessoas por exercício.

**Acurácia balanceada (Random Forest)**

| Exercício | KFold aleatório | LOSO (YOLO) | LOSO (mocap, teto) | Inflação do KFold |
|---|---|---|---|---|
| Ex1 | 0,92 | 0,73 | 0,75 | +0,19 |
| Ex2 | 0,82 | 0,59 | 0,67 | +0,23 |
| Ex3 | 0,95 | 0,83 | 0,87 | +0,12 |
| Ex4 | 0,86 | 0,73 | 0,77 | +0,13 |
| Ex5 | 0,85 | 0,57 | 0,52 | +0,28 |
| Ex6 | 0,90 | 0,69 | 0,72 | +0,21 |

AUC no LOSO (YOLO): 0,82 / 0,61 / 0,92 / 0,80 / 0,60 / 0,73.

Leitura:

- **O vazamento de pessoa infla o resultado em 0,12 a 0,28.** Com KFold aleatório, repetições da
  mesma pessoa ficam no treino e no teste, e o modelo aprende o jeito da pessoa. Só o LOSO
  responde à pergunta do produto: o modelo funciona num paciente novo?
- **A qualidade da pose não é o gargalo.** Trocar o YOLO pelo mocap melhora só de 0,02 a 0,08, e
  no Ex5 até piora. O que limita é generalizar com 8 ou 9 pessoas: cada pessoa tem o próprio
  "padrão correto".
- **Ex3 é o melhor exercício** (0,83), embora tenha a pior pose (de perfil). O erro típico da
  flexão na parede deve ser grosseiro (quadril e joelhos), e aparece mesmo com keypoints piores.
- **Ex2 e Ex5 ficam perto do acaso** (0,59 e 0,57). As medidas genéricas não capturam o que o
  fisioterapeuta avalia nesses exercícios.
- **Regressão logística:** fica próxima do Random Forest em Ex1, Ex2, Ex4 e Ex6, e bem pior em
  Ex3 (0,61) e Ex5 (0,46). Fica o Random Forest.
- **Luz (Random Forest, LOSO):** não tem efeito consistente. A luz apagada é pior no Ex1
  (0,72 × 0,73) e melhor no Ex6 (0,83 × 0,67). Os grupos com luz apagada são pequenos (20 a 78
  repetições).

**Medidas mais importantes** (permutation importance, queda da AUC no LOSO):

| Exercício | Medida principal | O que mede |
|---|---|---|
| Ex1 | `max_ombro_e` | o braço que não devia se mexer |
| Ex2 | `vel_tronco_e` | velocidade da inclinação do tronco |
| Ex3 | `min_quadril_d/e` | quadril que cede |
| Ex4 | `vel_ombro_e` | velocidade do ombro |
| Ex5 | `min_cotovelo_d` | ângulo do cotovelo |
| Ex6 | `desc_quadril` | profundidade do agachamento |

Nos exercícios de um lado, o modelo olha muito para o lado que deveria ficar parado. Isso é
compensação, um padrão clássico de erro.

### 2.11 Explicação por repetição

- **Cálculo:** z-score robusto (mediana e MAD) de cada medida, contra as repetições **corretas**
  do mesmo exercício e do mesmo lado (subtipo braço/perna D ou E), feitas por **outras** pessoas.
  A própria pessoa nunca entra na referência.
- **Texto:** as 3 maiores |z| viram frases, por exemplo "amplitude do ombro D 2,1 desvios abaixo
  do padrão".
- **Duas correções feitas no caminho, ambas registradas:**
  - **A média e o desvio-padrão davam z de até 225.** Poucos saltos de keypoint dominam essas
    estatísticas; troquei por mediana e MAD.
  - **A referência misturava os lados.** O Ex4 e o Ex5 têm perna D e E. Além disso, uma
    articulação quase parada nas repetições corretas tem MAD perto de zero e gera z enormes por
    simples tremor. Passei a calcular por lado e a usar como piso do desvio 25% do desvio-padrão
    da medida no exercício.
- **Resultado:** a mediana do maior |z| por repetição é 4,7; 17% das repetições têm algum desvio
  acima de 10 (o texto diz "mais de 10"). Desvios em articulações com velocidade implausível são
  marcados como artefato (2.9).

### 2.12 Quedas (UR Fall)

**Medidas por quadro** (a 30 FPS): altura e velocidade vertical do quadril, inclinação do tronco,
razão largura/altura da caixa, pessoa presente.

**Regra:** dispara quando a pessoa está "deitada" (caixa larga, tronco inclinado ou pessoa
perdida) há 0,5 s seguidos, depois de uma descida rápida nos 1,5 s anteriores, e a última posição
conhecida não está numa cama ou sofá.

**Limiares:** escolhidos por **validação cruzada estratificada de 5 dobras por sequência**. Cada
dobra escolhe numa grade de 36 combinações usando só as sequências de treino, e é avaliada nas de
teste. O relatório de uma sequência escolhe os limiares sem ela.

**Duas correções de desenho, a partir da análise de erros:**

- **Mapa da cena.** Antes, uma caixa de cama ou sofá detectada em qualquer quadro podia suprimir o
  alarme. Na fall-05, o YOLOv8n classificou o **corpo caído** como "couch" (conf 0,41), e a regra
  silenciou uma queda real. Agora os móveis vêm só dos quadros **antes** da primeira descida
  candidata (vy ≥ 0,3 alturas/s), sem caixas que coincidem com a pessoa (IoU > 0,5). Nada detectado
  durante ou depois da queda pode suprimir alarme.
- **Continuidade da seleção.** É a mesma regra do REHAB24-6 (IoU com a pessoa do quadro anterior).
  Na fall-13, a seleção quadro a quadro escolhia uma segunda pessoa sentada; a continuidade
  corrigiu 21 quadros.

| Detector | Quedas (antes → depois) | Falsos alarmes em ADL (antes → depois) |
|---|---|---|
| vídeo | 28 → 29/30 | 10 → 10/40 |
| acelerômetro (> 2,5 g) | 30/30 | 10/40 |
| **verificar** = qualquer sensor | 30 → 30/30 | 14 → 14/40 |
| **urgente** = os dois | 28 → 29/30 | 6 → 6/40 |

**O que mudou por sequência:**

- **fall-05:** agora é detectada.
- **adl-21:** virou falso alarme do vídeo. É o custo do mapa: a pessoa deita num sofá preto num
  quarto escuro, e o sofá só é detectado quando ela já está nele. O acelerômetro não disparou,
  então o nível urgente não muda.
- **adl-09:** deixou de ser falso alarme, porque os limiares da dobra mudaram.
- **fall-10:** o alarme saiu 0,17 s mais tarde.

**Erros restantes:**

- **Os 6 falsos alarmes do nível urgente** (adl-30, 31, 33, 35, 39 e 40): em todos a pessoa está
  de joelhos, de quatro ou deitada **no chão**, seja ao lado da cama ou pegando algo no chão. São
  atividades que os autores incluíram por parecerem queda, e que eles mesmos rotulam como
  "deitado".
- **A única queda perdida pelo vídeo** (fall-13): a gravação termina 12 quadros depois do primeiro
  "no chão", e a regra exige 15.

**Latência:**

- **Contra o primeiro quadro "no chão":** mediana de 0,03 s no vídeo (p90 0,31 s) e de 0,00 s no
  acelerômetro.
- **Rótulo "caindo":** tem exatamente 30 quadros (1 s) em todas as quedas. É uma marca
  convencional, não o início medido do movimento.
- **Rótulo "no chão":** coincide com o pico do acelerômetro. Provavelmente os autores o marcaram
  pelo impacto, o que favorece o acelerômetro na comparação de latência.

**Lição:** uma regra de contexto não pode silenciar um alarme a partir de algo detectado no mesmo
momento da emergência. O contexto (onde estão a cama e o sofá) é um **mapa da cena**, montado
antes, com a cena calma. Se o mapa estiver incompleto, o custo é um falso alarme (adl-21), não uma
queda ignorada (fall-05). Num sistema clínico esse é o lado certo do erro.

**Ressalva importante:** as duas correções vieram da análise de erros **nas mesmas 70 sequências**
em que foram avaliadas. Não há conjunto de teste separado, então o 29/30 do vídeo é otimista. Os
limiares numéricos foram escolhidos por validação cruzada, mas o desenho da regra não. A validação
honesta exigiria outro dataset de quedas, ou guardar sequências que nunca fossem olhadas.

**Fusão:** aqui é só OU / E por sequência. A fusão formal fica para a Etapa 5.

### 2.13 Privacidade

- `privacidade.borrar_rostos` borra a região do rosto de **todas** as pessoas detectadas, a partir
  dos keypoints de nariz, olhos e orelhas. Sem rosto confiável, a região é estimada pela ordem:
  1. pontos do rosto com confiança baixa (≥ 0,1);
  2. acima do meio dos ombros;
  3. pelo topo da caixa (em pé) ou pelas duas pontas da caixa (deitado).
- É aplicada a toda imagem e vídeo salvo em `outputs/`:
  - os 3 exemplos da seção 2.5;
  - o quadro da exploração (`outputs/eda/rehab24_pose_quadro.jpg`);
  - as miniaturas e MP4 dos relatórios;
  - a prancha de erros das quedas.
- Os 3 exemplos e o quadro da exploração foram gerados de novo com o rosto borrado. As versões
  antigas, sem borrão, **continuam no histórico do git** (commits até `c6ab9c5`). Reescrever o
  histórico não se justifica, porque as mesmas imagens são públicas no próprio dataset (REHAB24-6,
  CC BY-NC 4.0), com consentimento dos participantes.
- **Limitação:** com a pessoa deitada de costas para a câmera e sem keypoints de rosto, a
  estimativa pode errar o lugar da cabeça. Na fall-01 a cabeça fica na borda inferior, sem o rosto
  visível. Para produção, um detector de rosto dedicado é mais seguro que keypoints.

### 2.14 Relatório automático e testes

`src/relatorio_video.py --video <id> [--render]` gera, em `outputs/relatorios/<id>/`:

- `relatorio.json` e `relatorio.md`;
- `miniatura.jpg`, com rosto borrado;
- com `--render`, um `video.mp4`, fora do git.

**REHAB24-6:**

- **Por repetição:** o rótulo previsto, a probabilidade de incorreta, o rótulo do fisioterapeuta
  e os 3 maiores desvios. A previsão vem do modelo treinado **sem a pessoa do vídeo** (a mesma
  previsão fora da dobra do LOSO).
- **Miniatura:** a repetição com o maior desvio que não é artefato.
- **Vídeo:** repetições sinalizadas com borda e faixa vermelhas.

**UR Fall:** os alarmes do vídeo e do acelerômetro, os rótulos e as latências. O vídeo mostra o
esqueleto, o SV e o estado do alarme.

**Demonstrações geradas:**

- **PM_101** (Ex1, luz acesa, operador no quadro) e **PM_006** (Ex4, luz apagada, operador grande),
  ambos com vídeo. Estão entre os vídeos em que o modelo mais acerta (10/10 e 9/10).
- **PM_119** (Ex3), sem vídeo, como **caso de falha**: as 5 repetições corretas da pessoa 9 são
  previstas como incorretas (P de 0,55 a 0,72), porque o jeito dela difere do das outras pessoas.
- **fall-01**, com vídeo.

Os dois exemplos bons não representam o desempenho típico, que é a tabela 2.10 (acurácia
balanceada de cerca de 0,7 no LOSO).

**Testes** (`tests/`, 18, sem dados pesados), cobrindo:

- ângulos;
- medidas numa repetição sintética;
- interpolação de keypoint de baixa confiança;
- z-score excluindo a própria pessoa e as repetições incorretas;
- frases;
- seleção com continuidade e IoU;
- regra de queda (queda rápida, sentar devagar, pessoa que some, deitar na cama);
- mapa da cena;
- borrão de rosto.

Rodar com `poetry run pytest`.

### 2.15 Opções para a próxima etapa (nada decidido)

- **Repetições:**
  - incluir o lado (subtipo) como medida, ou espelhar E/D para que o lado ativo seja sempre o
    mesmo;
  - medidas específicas para Ex2 e Ex5;
  - filtrar saltos de keypoint antes das medidas (limite de velocidade, troca E/D por
    continuidade);
  - normalizar por pessoa usando as primeiras repetições como linha de base, já que o gargalo é a
    variação entre pessoas.
- **Quedas:**
  - usar o tempo de permanência no chão em vez de 0,5 s fixos;
  - montar o mapa da cena também em vídeos sem ninguém (calibração da câmera ao instalar);
  - validar num segundo dataset antes de afirmar qualquer número.
- **Produto:** os níveis "verificar" e "urgente" podem virar a interface do alerta, com o vídeo
  confirmando o acelerômetro.

### 2.16 Calibração por paciente (15/12/2026)

O script é o `src/calibracao.py`, e as tabelas estão em `outputs/video/calibracao.md`. Não houve
nova inferência. O ponto de partida veio da seção 2.10: o gargalo é a variação entre pessoas, não a
pose. Daí a ideia de comparar cada paciente com ele mesmo.

**Desenho do experimento:**

- **Calibração:** as 3 primeiras repetições **corretas** da pessoa no exercício, em ordem temporal,
  simulando a 1ª sessão supervisionada. Elas saem do teste, e no treino as repetições de calibração
  das outras pessoas também ficam de fora.
- **Medidas calibradas:** o desvio robusto em relação à mediana da calibração,
  (x − mediana) / max(1,4826 × MAD, piso), com piso de 25% do desvio-padrão da medida no treino da
  dobra.
- **Variantes:** a) só as medidas populacionais (as atuais), b) só as calibradas, c) ambas. As três
  usam o **mesmo conjunto de teste**, LOSO por pessoa e Random Forest balanceado.
- **Fora do experimento**, por terem menos de 3 repetições corretas no exercício: a pessoa 8 no
  Ex2, a 5 no Ex3 e a 3 no Ex5. São 1.004 repetições no total, das quais 860 de teste.

**Acurácia balanceada (recall da classe incorreta)**

| Exercício | a) populacionais | b) calibradas | c) ambas |
|---|---|---|---|
| Ex1 | 0,72 (0,84) | 0,82 (0,80) | 0,81 (0,77) |
| Ex2 | 0,62 (0,78) | 0,59 (0,78) | 0,64 (0,79) |
| Ex3 | 0,87 (0,82) | 0,96 (0,93) | 0,94 (0,88) |
| Ex4 | 0,70 (0,66) | 0,73 (0,69) | 0,71 (0,66) |
| Ex5 | 0,51 (0,64) | 0,69 (0,81) | 0,67 (0,84) |
| Ex6 | 0,67 (0,56) | 0,79 (0,75) | 0,74 (0,74) |
| **Média** | **0,68 (0,72)** | **0,76 (0,79)** | **0,75 (0,78)** |

AUC média: 0,75 com a), 0,83 com b) e 0,82 com c).

**PM_119** (pessoa 9, Ex3), o caso de falha da seção 2.14:

- com a): as duas repetições corretas de teste saem como incorretas (P = 0,67 e 0,61), e o acerto é
  de 75%;
- com b): P = 0,06 e 0,05, e o acerto é de **100%**, com as 6 incorretas ainda detectadas
  (P de 0,82 a 0,92).

**Viés de sessão.** No dataset as corretas vêm antes das incorretas, então as medidas calibradas
podem estar captando apenas a distância das primeiras repetições. Fiz dois testes:

| Repetições de teste | n | a) | b) |
|---|---|---|---|
| mesmo vídeo da calibração (mesma sessão) | 749 | 0,67 | **0,75** |
| outros vídeos da pessoa (outra sessão) | 105 | **0,77** | 0,74 |

| Corretas de teste | n | Falso alarme a) | Falso alarme b) |
|---|---|---|---|
| logo após a calibração (posições 4–6) | 99 | 38% | **15%** |
| posteriores, sem incorretas antes | 58 | 38% | 31% |
| depois de um bloco de incorretas | 249 | 34% | 33% |

**Leitura:**

- **O ganho vem das repetições da mesma sessão da calibração.** Em outra sessão (n = 105, só as
  pessoas com mais de um vídeo no exercício) as medidas calibradas não ajudam e ficam até um pouco
  abaixo.
- **A queda do falso alarme nas corretas se concentra logo após a calibração.** Parte do ganho pode
  ser proximidade no tempo (postura, posição em relação à câmera, aquecimento), e não técnica.
- **Ainda assim, a calibração nunca fica pior que o modelo populacional na mesma sessão**, e ajuda
  muito nos exercícios em que este falhava (Ex5: de 0,51 para 0,69; Ex6: de 0,67 para 0,79).

**Decisão:** adotada a variante b), porque melhorou a média, como combinado. O protocolo, porém,
segue o que os dados sustentam: **calibrar no início de cada sessão**, com 3 repetições
supervisionadas, e não uma vez para sempre.

**No relatório automático:**

- as 3 repetições de calibração aparecem como "referência do paciente", sem previsão;
- as demais usam a probabilidade calibrada, e a probabilidade populacional também é mostrada para
  comparação;
- a explicação ganha uma coluna de comparação com o próprio paciente, por exemplo "amplitude do
  joelho D 42° maior que nas suas repetições de referência" ou "descida do quadril 62% menor que
  nas suas repetições de referência".

**Regras das frases calibradas:**

- **Porcentagem** só quando a referência é ≥ 20° (ou ≥ 20°/s). Abaixo disso, a articulação está
  quase parada, a porcentagem explode ("1161% maior"), e a frase passa a usar graus.
- **Ângulos mínimo e máximo:** sempre em graus.
- **Jerk e assimetria:** sem frase calibrada.
- **Velocidade implausível:** a articulação é marcada como provável artefato de keypoint.

**Demonstrações refeitas:** com calibração, PM_101 (7 avaliadas) e PM_006 (10 avaliadas) ficam em
100% de concordância nas repetições avaliadas, e PM_119 também (8 avaliadas). No PM_006 a
calibração vem de outro vídeo da mesma pessoa, ou seja, é um caso de outra sessão.

**Ressalvas:**

- 3 repetições de calibração dão um MAD muito instável, e por isso o piso pesa bastante.
- O teste de "outra sessão" tem só 105 repetições.
- Como no resto da seção, são 8 ou 9 pessoas por exercício. A confirmação exige um protocolo com
  sessões em dias diferentes e uma ordem de corretas e incorretas embaralhada.

## 3. Áudio — TORGO (15/12/2026)

Script `src/audio_torgo.py` (subcomandos `extrair` e `avaliar`), testes em `tests/test_audio.py`.
Tabelas completas em `outputs/audio/deteccao_disartria.md`; figuras `torgo_falantes.png` e
`torgo_importancia.png`. Esta etapa não depende das gravações em português.

### 3.1 Unidade de análise e microfone

- **Unidade:** a fala (utterance). O mesmo índice de arquivo nos dois microfones é a mesma fala
  (`FC01_1_arrayMic_0066` = `FC01_1_headMic_0066`): 7.477 pares, 0 transcrições divergentes.
- **Um microfone por fala:** `arrayMic` se houver, senão `headMic`. Resultado: 9.075 falas
  únicas (8.697 do `arrayMic`, 378 do `headMic`). 47 sem fala detectada foram descartadas.
- **Palavras isoladas × frases:** 6.751 palavras e 2.277 frases (≥ 2 palavras), avaliadas em
  separado. Em palavras, as medidas de ritmo não entram; só a duração da fala.
- **Composição:** 15 falantes, 8 com disartria (4 graves, 1 moderado-grave, 1 moderado, 2 leves).
  Quase todos têm ≥ 99% das falas no `arrayMic`. A exceção é M05, o único moderado-grave, com
  349 de 460 falas no `headMic`.

### 3.2 Detecção de fala (mudou em relação à exploração)

Na exploração (seção 1) o silêncio era cortado 30 dB abaixo do pico, com `headMic`. No `arrayMic`
a distância entre o ruído de fundo e o pico é de só ~28 dB. Com isso, aquele critério marcava o
áudio inteiro como fala ("chair" ficava com 3,6 s). Troquei por um limiar adaptativo ao microfone:

- fala = energia (janela de 25 ms, passo de 10 ms) ≥ ruído de fundo (percentil 10) + 12 dB;
- filtro de mediana de 50 ms, para fechar buracos e eliminar estalos;
- trechos de fala com menos de 60 ms são descartados;
- pausa = silêncio interno ≥ 150 ms (antes eram 100 ms; abaixo disso entram as oclusões das
  plosivas).

Assim os dois microfones concordam: "chair" fica com 0,50 s no `arrayMic` e 0,36 s no `headMic`.
Numa frase longa, a taxa fica em 3,9 e 4,2 sílabas/s. Os números da seção 1 não são diretamente
comparáveis com os desta seção.

### 3.3 Medidas por fala

- **Ritmo** (só frases): taxa de fala (sílabas estimadas da transcrição ÷ duração da fala),
  proporção de pausas e duração média das pausas.
- **Duração** da fala, do início ao fim do trecho de fala.
- **F0** (Praat, 75–500 Hz): mediana em Hz e variação em semitons (desvio-padrão em torno da
  mediana do próprio áudio).
- **Intensidade** (Praat): média e desvio em dB.
- **Qualidade vocal** (Praat): jitter local, shimmer local e HNR.
- **MFCC 1–13:** média e desvio de cada um (librosa).

Medianas nas frases, típico × grave:

| Medida | Típico | Grave |
|---|---|---|
| taxa de fala (sílabas/s) | 4,7 | 1,7 |
| pausas (proporção da fala) | 0 | 20% |
| duração média das pausas | 0 | 0,43 s |
| variação de F0 (semitons) | 3,0 | 4,2 |

Os leves e o moderado ficam perto dos típicos (taxa de 4,1–4,3 sílabas/s).

### 3.4 Classificação: LOSO por falante × KFold

Os modelos são:

- regressão logística (imputação + padronização, classes balanceadas);
- Random Forest (300 árvores, balanceada).

A classe positiva é disartria, com limiar 0,5. Na LOSO, cada falante é avaliado por um modelo que
nunca ouviu a voz dele.

**Por fala** (acurácia balanceada / AUC / recall da disartria):

| Tipo | Modelo | KFold aleatório | LOSO por falante |
|---|---|---|---|
| palavras | LR | 0,85 / 0,92 / 0,81 | 0,62 / 0,62 / 0,57 |
| palavras | RF | 0,92 / 0,98 / 0,88 | 0,64 / 0,68 / 0,63 |
| frases | LR | 0,93 / 0,98 / 0,92 | 0,64 / 0,65 / 0,59 |
| frases | RF | 0,96 / 1,00 / 0,94 | 0,70 / 0,72 / 0,64 |

**Por falante** (média das probabilidades das falas; o voto da maioria deu os mesmos acertos):

| Tipo | Modelo | KFold: acertos | LOSO: acertos | LOSO: AUC |
|---|---|---|---|---|
| palavras | LR | 14/15 | 10/15 | 0,75 |
| palavras | RF | 15/15 | 10/15 | 0,77 |
| frases | LR | 15/15 | 11/15 | 0,75 |
| frases | RF | 15/15 | 10/15 | 0,79 |

A lição é a mesma do vídeo, e aqui mais forte. Com falas do mesmo falante no treino e no teste, o
modelo reconhece a voz (MFCC, nível de gravação) e acerta quase tudo. Contra um falante novo, cai
para 0,64–0,70 por fala. O número que vale é o da LOSO.

### 3.5 Importância e subconjunto explicável

**Correção de método.** A primeira versão embaralhava cada medida só dentro da dobra de teste,
como no vídeo, e todas as importâncias deram ~0. Na LOSO do TORGO cada dobra é um falante só, com
rótulo constante, e embaralhar entre as falas dele mantém a distribuição do falante. Agora o
embaralhamento é feito no conjunto inteiro, e cada modelo de dobra prevê as suas falas com os
valores embaralhados. No vídeo o método antigo era válido, porque cada pessoa tem repetições
corretas e incorretas.

**Importância por grupo** (RF, LOSO; queda da AUC por fala):

| Grupo | Palavras | Frases |
|---|---|---|
| MFCC | 0,071 | 0,088 |
| ritmo | — | 0,068 |
| intensidade | 0,075 | 0,028 |
| duração | 0,068 | 0,011 |
| qualidade vocal | 0,006 | 0,007 |
| F0 | −0,018 | −0,001 |

As medidas individuais mais importantes nas frases foram:

- taxa de fala (0,035);
- desvio do MFCC1 (0,029);
- média do MFCC12 (0,023);
- intensidade média (0,022);
- duração média das pausas (0,013).

**Subconjuntos (LOSO, frases)**, definidos antes de rodar:

| Conjunto | Medidas | Melhor modelo | Por fala: acur. bal. / AUC | Falantes: acertos / AUC |
|---|---|---|---|---|
| completo (com MFCC) | 37 | RF | 0,70 / 0,72 | 10/15 / 0,79 |
| sem MFCC (prosódia + voz) | 11 | LR | 0,71 / 0,75 | 12/15 / 0,88 |
| **ritmo + variação de F0** | **4** | **LR** | **0,76 / 0,79** | **12/15 / 0,91** |
| ritmo + F0 var. + qualidade vocal | 7 | LR | 0,73 / 0,80 | 13/15 / 0,86 |
| só MFCC | 26 | RF | 0,67 / 0,70 | 12/15 / 0,68 |

O subconjunto pequeno não só chega perto do modelo completo: contra falantes novos, ele é
**melhor**. MFCC e intensidade ajudam a reconhecer o falante e a gravação; isso funciona no KFold
e atrapalha na LOSO.

Nas palavras, o melhor foi "sem MFCC" com LR (13/15, AUC 0,88). "Duração + variação de F0" dá
13/15 e AUC 0,84.

**Decisão:** para as consultas em português vai a **regressão logística com taxa de fala,
proporção de pausas, duração média das pausas e variação de F0 em semitons**, aplicada a frases.

- Não usa MFCC, que dependem da língua e do microfone.
- Não usa intensidade absoluta, que depende do ganho e da distância do microfone. No TORGO, os
  falantes graves têm intensidade mediana de 70–77 dB, contra 62–68 dB dos típicos, e isso pode
  vir da gravação e não da fala.
- Não usa F0 em Hz, que depende do sexo.
- Cada medida tem leitura direta para a equipe, por exemplo "fala 60% mais lenta, com pausas de
  0,4 s".

### 3.6 Quem o modelo acerta e quem erra (frases, LR com 4 medidas, LOSO)

| Falante | Classe | P média | | Falante | Classe | P média |
|---|---|---|---|---|---|---|
| FC01 | típico | 0,33 | | F04 | leve | 0,50 (limite) |
| FC02 | típico | 0,36 | | M03 | leve | 0,25 |
| FC03 | típico | 0,42 | | F03 | moderado | 0,41 |
| MC01 | típico | 0,39 | | M05 | moderado-grave | 0,94 |
| MC02 | típico | 0,24 | | F01 | grave | 0,84 |
| MC03 | típico | 0,21 | | M01 | grave | 0,89 |
| MC04 | típico | 0,24 | | M02 | grave | 0,88 |
| | | | | M04 | grave | 0,92 |

- Nenhum típico passa de 0,5, ou seja, não há falso alarme por falante. Com o modelo completo,
  FC03 chegava a 0,90 na LR e a 0,57 na RF.
- Os 5 falantes graves ou moderado-graves são detectados com folga (0,84–0,94).
- Os 3 leves e moderados **não** são detectados, porque o ritmo deles é quase o dos típicos
  (4,1–4,3 × 4,7 sílabas/s). O detector serve para alteração marcada da fala, não para triagem
  de disartria leve.

### 3.7 Ressalvas

- **Só 15 falantes.** 12/15 acertos tem intervalo de confiança de 95% (Clopper-Pearson) de
  52–96%. Os subconjuntos foram definidos antes, mas a escolha entre 5 conjuntos × 2 modelos foi
  feita na mesma LOSO, o que dá algum otimismo.
- **Língua.** A taxa de fala em sílabas/s muda entre inglês e português, e a contagem de sílabas
  aqui é uma heurística do inglês. Para as consultas:
  - contar as sílabas pela transcrição do Azure Speech (pt-BR) ou por detecção de núcleos
    silábicos;
  - recalibrar o limiar numa referência de fala típica em português.

  Como no vídeo (seção 2.16), comparar o paciente com ele mesmo é a saída mais robusta: a
  primeira consulta vira a referência.
- **Microfone e gravação.** Jitter, shimmer, HNR e intensidade dependem do microfone e da
  gravação, e o HNR mediano varia de 5 a 17 dB entre os falantes. A qualidade vocal contribuiu
  pouco (importância 0,006–0,007) e ficou fora do subconjunto, embora o conjunto de 7 medidas
  tenha acertado 13/15.
- **Severidade.** O rótulo é do falante (Frenchay), não da fala: falas boas de um falante grave
  contam como disartria.
- **Detector de fala.** O limiar adaptativo supõe que ao menos 10% do áudio é silêncio. Isso vale
  no TORGO, em que as falas são gravadas com margem. Em consultas contínuas, aplicar por trecho.

### 3.8 Testes

`tests/test_audio.py` tem 6 testes:

- detector de fala com ruído alto;
- estalo curto ignorado;
- medidas de duração, pausa, taxa e F0 num sinal sintético;
- contagem de sílabas;
- agregação por falante;
- LOSO sem o falante de teste no treino.

Total do projeto: 26 testes passando.

### 3.9 Consultas gravadas: pipeline de áudio (18/12/2026)

Scripts `src/consultas.py` (pipeline, regras e relatórios) e `src/consultas_azure.py` (chamadas ao
Azure, com cache). Testes em `tests/test_consultas.py`. Roteiros e gabarito em
`reports/roteiros_consultas.md`; resumo em `outputs/consultas/resumo.md`, relatórios por gravação
em `outputs/consultas/<gravação>/relatorio.{json,md}`.

**Origem das gravações:**

- O autor gravou as 6 consultas encenadas, lendo **os dois papéis** (médico e paciente).
- Não há separação de falantes, e nem faria sentido: é a mesma voz.
- A voz do autor foi enviada ao Azure (Speech to Text) **com o seu consentimento**.
- Os áudios ficam em `data/raw/consultas/`, fora do git, assim como os WAV convertidos e as
  respostas brutas do Azure (cache em `data/processed/consultas/`).
- As transcrições entram nos relatórios: são a leitura de um roteiro fictício.
- As chaves vêm só do `.env`. Em erro, o código mostra o código e a mensagem do serviço, com as
  chaves mascaradas.

**Etapas:**

1. **Conversão:** `.m4a` → WAV 16 kHz mono com PyAV (dependência nova `av`, que dispensa o
   ffmpeg no sistema).
2. **Speech to Text pt-BR:** reconhecimento contínuo, saída detalhada, timestamps por palavra.
3. **Turnos:** a transcrição é alinhada ao roteiro com alinhamento de Levenshtein sobre palavras
   normalizadas: minúsculas, sem pontuação, sem as anotações `[respira]` e com números por extenso
   viram algarismos ("oitocentos e cinquenta" = "850", "três" = "3").
   - Cada palavra transcrita herda o turno da palavra do roteiro com que foi alinhada; as
     inserções herdam o turno anterior.
   - As palavras com tempo (forma léxica) dão as janelas de áudio do paciente.
   - O texto de exibição, com pontuação e algarismos, dá o texto de cada turno.
4. **Text Analytics for Health (pt):**
   - nos turnos do paciente;
   - em pares pergunta do médico + resposta do paciente, para avaliar a negação e os itens ditos
     pelo médico.
5. **Sentimento (pt-BR):** por turno do paciente e geral (os turnos do paciente juntos).
6. **Medidas acústicas só nas janelas do paciente:** as 4 do modelo do TORGO, com o mesmo
   detector de fala (ruído de fundo estimado na gravação inteira) e sílabas por grupos vocálicos
   em português. A intensidade e a F0 mediana entram como extras, porque o gabarito as menciona.
7. **Alertas por regra sobre conceitos UMLS** e relatório por gravação.

### 3.10 Transcrição: WER contra o roteiro

| Gravação | Duração | WER | WER do paciente |
|---|---|---|---|
| 01 controle | 52 s | 9,0% | 9,0% |
| 02 dispneia | 57 s | 9,0% | 9,1% |
| 02 dispneia normal | 44 s | 8,0% | 10,6% |
| 03 fadiga | 58 s | 12,7% | 13,5% |
| 03 fadiga normal | 43 s | 10,0% | 9,5% |
| 04 dor torácica | 31 s | 20,0% | 24,7% |

A voz alterada quase não piora a transcrição (9,0% × 8,0%; 12,7% × 10,0%). A consulta 4, lida
rápida e atropelada, é a pior.

O que realmente importa são os **nomes de medicamento**: 5 de 7 saíram errados.

| Roteiro | Transcrição |
|---|---|
| trastuzumabe | "zamab", "tusababi" |
| ondansetrona | "dancetrona" |
| metformina | "mediformina" |
| AAS | "AS" |
| salbutamol | "Sabotamol" |

Outros erros com efeito clínico:

- "Estou suando frio" → "Está sendo frio";
- "infarto" → "enfarte" e "farto".

### 3.11 Entidades (TA4H) contra o gabarito

O que o TA4H devolve em português:

- **Normaliza para UMLS** os termos clínicos: falta de ar → C0013404, febre, tosse seca,
  metformina, trastuzumabe, diabetes.
- **Não normaliza** as expressões coloquiais: "suando frio", "coração meio acelerado",
  "inchadas", "peso em cima".
- **Normaliza errado** o "AAS", que vira "AASS protein".
- **"Dor no peito"** vem como Pain + local do corpo Chest, ligados por uma relação, e não como o
  conceito "dor torácica".

Precisão e recall, sem e com a lista de medicamentos (seção 3.14). O escopo `paciente` cobre só
os turnos do paciente e os itens ditos por ele.

| Gravação | Precisão (paciente) | Recall (paciente) | Recall (consulta inteira) |
|---|---|---|---|
| 01 controle | 0,75 | 1,00 | 0,91 |
| 02 dispneia | 0,64 → 0,73 | 0,78 → 0,89 | 0,82 → 0,91 |
| 03 fadiga | 0,62 | 0,75 | 0,73 → 0,82 |
| 04 dor torácica | 0,54 → 0,62 | 0,58 → 0,67 | 0,69 → 0,77 |

- **O que faltou:** quase sempre o efeito de um erro de transcrição (ondansetrona, AAS, sudorese,
  infarto) ou uma expressão vaga ("quando o enjoo vem", que deveria ser "se necessário").
- **O que sobrou** (baixa a precisão): "dormindo bem", "comendo normal" e "Está bem", marcados
  como sintomas, além de qualificadores.
- **Gabarito:** acrescentei itens que estão no roteiro mas não na lista do gabarito (distensão
  muscular, hipertensão via "pressão", saturação, raio-x, quimioterapia). Estão marcados no
  código como `acrescentado=True`, para não punir uma extração correta.

**Negação:**

- Consulta 1, nos pares pergunta-resposta: formigamento, fraqueza, febre e perda de peso são
  encontrados, mas **nenhum** sai como negado. O "não" vem na resposta ("Não, fica só nas
  costas", "Nada disso"), e o TA4H só nega dentro da mesma frase. "Irradiação para a perna" e
  "alteração urinária" (transcrita como "alteração paulinar") nem viram entidade.
- Consulta 2: "Dor no peito, não" sai negado na versão ofegante. Na versão normal, o Azure pontuou
  "Dor no peito? Não, mas…", e o TA4H **não** negou. A negação depende da pontuação devolvida pela
  transcrição.
- Consequência: as regras usam só os sintomas dos turnos do paciente. Os sintomas perguntados
  pelo médico ficam fora, porque o TA4H não os marcaria como negados.

### 3.12 Sentimento

| Gravação | Esperado | Geral | neg / neu / pos | Confere |
|---|---|---|---|---|
| 01 controle | neutro ou levemente positivo | misto | 0,50 / 0,06 / 0,44 | não |
| 02 dispneia | negativo | negativo | 0,91 / 0,09 / 0,00 | sim |
| 03 fadiga | negativo | negativo | 0,97 / 0,03 / 0,00 | sim |
| 04 dor torácica | muito negativo | negativo | 0,99 / 0,01 / 0,00 | sim |

- Na consulta 1, os três primeiros turnos do paciente saem "mistos", porque relatar dor conta como
  negativo. Só o "Combinado, doutor. Obrigado." sai positivo.
- A versão normal da consulta 3 sai mista, porque o último turno ("Só queria voltar a ter um pouco
  de energia") é lido como positivo.
- O sentimento mede o tom do texto, não a gravidade: serve de contexto, não de critério de alerta.

### 3.13 Medidas vocais do paciente

**Pares** (mesmo texto, mesmo microfone, voz alterada × normal):

| Medida | 02 dispneia × normal | 03 fadiga × normal |
|---|---|---|
| taxa de fala (sílabas/s) | 3,49 × 5,25 (−33%) | 3,81 × 6,04 (−37%) |
| proporção de pausas | 0,22 × 0,05 (+333%) | 0,18 × 0,08 (+132%) |
| pausa média (s) | 0,39 × 0,25 (+54%) | 0,51 × 0,29 (+77%) |
| variação de F0 (semitons) | 2,46 × 2,88 (−15%) | 3,05 × 3,27 (−7%) |
| F0 mediana (extra) | −10% | −25% |
| intensidade (extra) | −10,5 dB | −9,1 dB |

- **Dispneia:** como o roteiro previa, mais pausas e fala mais lenta.
- **Fadiga:** fala mais lenta e voz mais baixa. A variação de F0 ("voz monótona") caiu só 7%,
  abaixo do limiar de 20%.
- **Regra de "alterado":** pelo menos 2 das 4 medidas fora do limiar, com limiares definidos
  antes de rodar:
  - taxa ±15%;
  - proporção de pausas ±0,05;
  - pausa média ±0,10 s;
  - variação de F0 ±20%.

  Os dois pares saem alterados em 3 medidas.
- **Gravações sem par:** a referência é a média das outras gravações normais do autor, com outro
  texto.
  - A consulta 1 sai sem alteração.
  - A consulta 4 tem taxa de fala 22% maior (6,8 × 5,5 sílabas/s), mas é só 1 medida, então sai
    sem alteração.
  - O tom "mais agudo" do roteiro não apareceu: a F0 ficou 3% abaixo da referência.
- **Modelo do TORGO** (demonstração): P(disartria) média nos turnos de 0,67 (dispneia) e 0,65
  (fadiga), contra 0,10–0,23 nas gravações normais e 0,07 na consulta 4. Ele separa "lento e com
  pausas" de "normal", mas:
  - foi treinado em inglês, com outra contagem de sílabas;
  - a fala em português normal fica em 5,2–6,0 sílabas/s (no TORGO típico, 4,7);
  - o que ele detecta aqui é a alteração encenada, não disartria.

### 3.14 Alertas

As regras operam sobre CUIs:

- **dor torácica** = Pain (C0030193) com local Chest (C0817096) pela relação do TA4H, ou o CUI
  de dor torácica;
- **urgente** = dor torácica + irradiação (braço, mandíbula ou queixo na mesma fala) ou sudorese;
- **alerta** = dispneia (C0013404) + febre (C0015967);
- **alerta** = palpitação (C0030252) ou edema/inchaço com trastuzumabe (C0728747) em uso;
- **reforço** = sinal vocal alterado (se não houver outra regra, vira "observação").

Os sintomas vêm só dos turnos do paciente e sem os negados. Os medicamentos em uso vêm de qualquer
turno: na consulta 3 quem diz "trastuzumabe" é a médica, e a paciente confirma.

Um **complemento local** dá código UMLS só às entidades que o TA4H **detectou** mas não normalizou:

- "suando" → sudorese;
- "coração acelerado" → palpitação;
- "inchadas" → inchaço;
- "queixo";
- "cansada" → fadiga.

Ele não procura nada no texto livre, e o relatório indica a origem de cada conceito (TA4H ou
complemento).

| Gravação | Esperado | Sem lista | Com lista de medicamentos | Motivo |
|---|---|---|---|---|
| 01 controle | nenhum | **nenhum** | **nenhum** | — |
| 02 dispneia | alerta | **alerta** | **alerta** | falta de ar + febre; reforço vocal (taxa −33%, pausas 0,22 × 0,05, pausa média 0,39 × 0,25 s) |
| 03 fadiga | alerta | observação | **alerta** | com lista: "inchadas, meio acelerado em uso de trastuzumabe"; reforço vocal |
| 04 dor torácica | urgente | **urgente** | **urgente** | dor + local peito; irradiação: braço |

- **Consulta 3 sem lista:** a palpitação e o inchaço foram detectados, mas o Azure transcreveu
  "trastuzumabe" como "zamab". Sem o medicamento, a regra de cardiotoxicidade não dispara, e sobra
  só o reforço vocal ("observação").
- **Variante com lista de frases** (phrase list do Azure Speech): 40 medicamentos comuns, que
  incluem os 7 dos roteiros. Com ela, trastuzumabe, metformina e salbutamol passam a ser
  reconhecidos; ondansetrona e AAS continuam errados. O WER cai pouco (por exemplo, 20,0% →
  18,9% na consulta 4), mas a consulta 3 passa a disparar o alerta.

  A variante é **otimista**, porque a lista contém os nomes certos. Num serviço real, ela viria
  do formulário do hospital ou da prescrição do paciente (os registros que a Fase 3 já usa).
  Recomendação: usar a prescrição do paciente como lista de frases.
- **Consulta 4:** a sudorese se perdeu na transcrição ("Está sendo frio"); a irradiação para o
  braço bastou para o nível urgente.
- **Versões `_normal`:** a 02 normal dá alerta pelo texto. A 03 normal não dá alerta em nenhuma
  das duas versões, porque o trastuzumabe virou "tusababi" até com a lista.

### 3.15 Ressalvas

- **Demonstração, sem valor clínico:** são 4 consultas encenadas, de um único falante que leu um
  roteiro.
- **Ajustes feitos depois de olhar os resultados**, como na lição das quedas (seção 2.12):
  - o complemento "acelerado" com local coração → palpitação;
  - a variante com lista de medicamentos.

  O resultado principal é o sem lista, e as duas versões estão nos relatórios.
- **Referências da voz:** as consultas 1 e 4 não têm par, então a referência tem outro texto.
  Os pares (mesmo texto) são a comparação limpa.
- **Contagem de sílabas:** a heurística de grupos vocálicos subconta hiatos ("dia" = 1). O
  efeito é o mesmo nas duas gravações de um par, mas não na comparação com o TORGO.
- **Regras simples:** não cobrem casos como febre sem dispneia ou dor torácica sem irradiação nem
  sudorese.

### 3.16 Testes

`tests/test_consultas.py` (14 testes):

- números por extenso, tokens e WER;
- turnos por alinhamento e sílabas;
- casamento com o gabarito;
- regras: dor torácica com irradiação; dor no peito negada; dor sem local peito; dispneia +
  febre; cardiotoxicidade só com trastuzumabe; sinal vocal sozinho vira "observação";
- limiares da voz e leitura dos roteiros.

Total do projeto: 40 testes passando.

## 4. Anomalias: sinais vitais e prescrições (MIMIC-IV Demo, 18/12/2026)

Scripts:

- `src/anomalias.py`: detectores **causais e incrementais**, reutilizáveis no simulador da
  Etapa 5. `MonitorVitais` recebe uma hora por vez e `MonitorPrescricoes`, uma prescrição por vez;
  nenhum dos dois olha adiante.
- `src/anomalias_vitais.py` e `src/anomalias_prescricoes.py`: avaliação.

Testes em `tests/test_anomalias.py`. Saídas em `outputs/anomalias/`: `sinais_vitais.md`,
`prescricoes.md`, tabelas `.csv` e figuras `exemplo_*.png`.

### 4.1 Séries horárias e separação

- **Série horária:** a hora *h* de uma estadia recebe o último valor medido em (*h*−1, *h*] desde a
  entrada na UTI.
- **Último valor válido:** o NEWS2 e a Isolation Forest usam o último valor com validade limitada
  (4 h para FC, FR, SpO2 e PA; 8 h para temperatura e consciência; 12 h para o dispositivo de O2).
  O z robusto usa só medidas reais.
- **Medidas implausíveis:** 93 de 88.114, descartadas.
- **Separação por paciente** (semente 0):

  | Grupo | Pacientes | Estadias | Uso |
  |---|---|---|---|
  | treino | 50 | 66 | Isolation Forest |
  | validação | 25 | 34 | limiares |
  | teste | 25 | 40 | avaliação |

  A mesma separação vale para as prescrições.

### 4.2 Camadas

**1. NEWS2** (faixas oficiais do RCP 2017, escala 1 de SpO2):

- **Nível:** baixo (0–4), médio (5–6 ou 3 pontos num parâmetro), alto (≥ 7).
- **Consciência:** o enunciado supunha que ela faltava no demo, mas **o GCS está no
  `chartevents`**. Usei "alerta" = olhos 4, verbal 5 e motor 6; qualquer outro valor vale 3 pontos.
- **O2 suplementar:** dispositivo de O2 registrado, fluxo de O2 > 0 ou FiO2 > 21%.
- **Cobertura e limitação de UTI:** os 7 componentes existem em 94–99% das horas. Mas o
  paciente está "não alerta" em **57% das horas** (sedação, intubação: verbal "No Response-ETT") e
  em O2 suplementar em **74%**. O NEWS2 foi feito para enfermaria; na UTI, 5 dos pontos são
  crônicos. A consciência "nova" do NEWS2 não se distingue da sedação.

**2. z robusto do próprio paciente:**

- (x − mediana) ÷ max(1,4826·MAD, piso), contra as medidas das últimas 24 h da mesma estadia;
- pisos: FC 3, FR 1,5, SpO2 1, PAS 5, PAM 4 e temperatura 0,2;
- aquecimento de pelo menos 12 medidas na janela;
- sinais: FC, FR, SpO2, PAS, PAM e temperatura.

**3. Isolation Forest** (200 árvores) sobre os 7 sinais (último valor válido, mediana do treino
nos ausentes), treinada nas 4.429 horas das estadias de treino.

**Alarme = borda de subida.** Cada camada tem um estado (NEWS2 no nível do limiar ou acima,
|z| ≥ limiar, pontuação ≥ limiar). O alarme é a hora em que o estado **liga**, ou em que o NEWS2
sobe de nível, e não cada hora em alarme. Isso evita um alarme por hora num paciente
persistentemente grave. Em troca, uma piora **dentro** do nível "alto" não gera alarme novo: na
estadia real da figura `exemplo_real.png`, a PAS cai de ~100 para 66 mmHg em 30 h sem novo alarme
do NEWS2. No painel da Etapa 5, o estado deve continuar visível, e não só o alarme.

**Combinações:** "qualquer" (OU das três) e "2 camadas" (duas ou mais em alarme ao mesmo tempo).

**Equivalência:** a avaliação aplica os limiares às pontuações por hora em lote. Um teste garante
que o resultado é idêntico ao do monitor incremental hora a hora.

### 4.3 Avaliação A: anomalias injetadas

As anomalias são injetadas nas medidas reais (só nas horas com medida do sinal), uma de cada tipo
por estadia, em hora sorteada depois de 36 h:

| Tipo | Alteração | Duração |
|---|---|---|
| queda súbita de SpO2 | −10 pontos (mínimo 70) | 3 h |
| taquicardia | FC +40 | 4 h |
| hipotensão | PAS −35, PAM −25, PAD −20 | 4 h |
| deriva lenta da PA | PAS −1,5 mmHg/h (−36 ao fim), PAM e PAD proporcionais | 24 h |
| febre | temperatura +1,8 °C | 8 h |

**Métricas:**

- **detecção:** um alarme entre o início e o fim da anomalia;
- **atraso:** horas entre o início e o alarme;
- **acaso:** a mesma janela na estadia **sem** injeção (com que frequência a camada já
  dispararia ali de qualquer jeito);
- **falsos alarmes:** todos os alarmes nas estadias de teste sem injeção, por paciente-dia. É um
  limite superior, porque inclui pioras reais.

**Limiares escolhidos na validação** (111 injeções), pela regra de maior recall com ≤ 1 falso
alarme por paciente-dia:

- **|z| ≥ 5:** recall 0,52 com 0,90 falso alarme/dia; com 4, seriam 1,66/dia.
- **Isolation Forest ≥ percentil 97,5** do treino: recall 0,46 com 0,59/dia.
- **NEWS2:** **nenhum nível** atende ao critério (médio 3,7/dia; alto 2,5/dia). Pela regra, ficou
  o de menor taxa, o **"alto"**.

**Teste** (113 injeções em 40 estadias):

| Camada | Recall | Acaso | Recall − acaso | Falsos alarmes / paciente-dia | Atraso mediano (h) |
|---|---|---|---|---|---|
| NEWS2 (alto) | 0,62 | 0,50 | 0,12 | 2,33 | 1,0 |
| z robusto (\|z\| ≥ 5) | 0,56 | 0,27 | 0,28 | 0,96 | 0,0 |
| Isolation Forest (p97,5) | 0,39 | 0,19 | 0,20 | 0,56 | 3,0 |
| qualquer camada | 0,90 | 0,62 | 0,28 | 3,46 | 0,5 |
| **2 camadas** | **0,67** | **0,28** | **0,39** | **1,10** | **1,0** |

Recall − acaso por tipo:

| Tipo (n) | NEWS2 | z | IF | 2 camadas |
|---|---|---|---|---|
| queda de SpO2 (24) | 0,33 | 0,66 | 0,25 | **0,88** |
| taquicardia (23) | 0,09 | 0,61 | 0,13 | 0,53 |
| hipotensão (23) | 0,05 | 0,13 | 0,17 | 0,22 |
| febre (22) | 0,10 | 0,00 | 0,37 | 0,18 |
| deriva lenta da PA (21) | 0,05 | −0,05 | 0,09 | 0,09 |

- **Taxa de fundo.** O "acaso" mostra o problema da UTI: o NEWS2 já dispara em metade das
  janelas sem anomalia nenhuma. O recall bruto engana, e por isso a tabela traz o excesso sobre o
  acaso.
- **"2 camadas" é o melhor compromisso:** dá o maior excesso sobre o acaso (0,39) com 1,1 falso
  alarme por paciente-dia.
- **Mudanças bruscas de um sinal** (queda de SpO2, taquicardia): o z robusto do próprio paciente
  é o detector certo, com atraso mediano de 0 h.
- **Hipotensão:** é detectada pouco acima do acaso. A PA dessas estadias já oscila muito, e
  −35 mmHg nem sempre se destaca.
- **Febre:** quem mais detecta é a Isolation Forest. O z tem só ~6 medidas de temperatura por dia
  na janela, e a febre de 8 h cai em 1 ou 2 medidas.
- **Deriva lenta: nenhuma camada detecta acima do acaso.** A janela de 24 h do z robusto se
  adapta à deriva, e o resultado chega a ficar abaixo do acaso. Detectar deriva exigiria uma
  referência mais longa ou fixa (por exemplo, a mediana das primeiras 24 h) ou um teste de
  tendência (CUSUM). Fica como opção.

### 4.4 Avaliação B (exploratória): alarmes em dados reais

**Desfechos** (de `inputevents`):

- início de vasopressor sem vasopressor nas 6 h anteriores (norepinefrina, epinefrina, fenilefrina,
  vasopressina, dopamina);
- primeiro uso de cada antibiótico IV na estadia.

**Comparação:** a fração de alarmes seguidos de um início nas 6 h seguintes contra a fração de todas
as horas seguidas de um início (taxa basal).

**Amostras:** NEWS2 e z usam as 140 estadias; a Isolation Forest e as combinações, só as 74 fora do
treino.

| Camada | Desfecho | Alarmes | Seguidos em 6 h | % após alarme | % basal | Razão |
|---|---|---|---|---|---|---|
| NEWS2 | vasopressor | 1.211 | 36 | 3,0 | 2,4 | 1,24 |
| NEWS2 | antibiótico | 1.211 | 112 | 9,2 | 7,7 | 1,20 |
| z | vasopressor | 454 | 19 | 4,2 | 2,4 | 1,74 |
| z | antibiótico | 454 | 27 | 6,0 | 7,7 | 0,77 |
| IF | vasopressor | 185 | 1 | 0,5 | 2,1 | 0,26 |
| IF | antibiótico | 185 | 16 | 8,6 | 7,3 | 1,18 |
| 2 camadas | qualquer um | 325 | 30 | 9,2 | 9,1 | 1,02 |

**Leitura:**

- O sinal é fraco: as razões ficam entre 0,8 e 1,7, com poucos eventos (19 inícios de
  vasopressor após alarme do z).
- Com essa amostra, não dá para afirmar que os alarmes antecipam tratamento.
- Há três confusões:
  - o tratamento começa por motivos que os sinais vitais não mostram;
  - o vasopressor muitas vezes já está correndo quando o alarme dispara;
  - o próprio tratamento muda os sinais.
- É uma avaliação exploratória, como o enunciado pede, e só um conjunto maior (o MIMIC-IV
  completo, com credenciamento) permitiria uma conclusão.

### 4.5 Prescrições

- **Base:** só prescrições `MAIN`, ou seja, sem os diluentes da prescrição (`BASE`). Ficam as que
  têm dose numérica > 0, unidade e via: 12.961 de 18.087.
- **Faixa típica:** por (medicamento, unidade, via), com os percentis 2,5–97,5 dos pacientes de
  treino e validação. São 189 grupos com ≥ 10 prescrições.

Regras do `MonitorPrescricoes` (causal, na ordem do tempo):

- **fora da faixa** (nível médio): dose < p2,5 ÷ 2 ou > p97,5 × 2;
- **mudança ≥ 3x** (nível médio): contra a dose anterior do mesmo paciente, mesmo medicamento,
  unidade e via, **exceto insulina** (escala móvel por glicemia);
- **casa decimal** (nível alto): razão entre 8 e 12,5 (ou o inverso) contra a dose anterior, ou
  contra a mediana do medicamento quando também está fora da faixa.

**Avaliação.** São 3.698 prescrições dos 25 pacientes de teste; 83% têm faixa típica e 63% têm dose
anterior. Cada prescrição é avaliada também com a dose multiplicada por 10, 0,1 e 3, sem alterar o
histórico.

| Erro | Todas | Com faixa típica | Com dose anterior |
|---|---|---|---|
| 10x | 0,85 | 0,93 | 0,96 |
| 0,1x | 0,87 | 0,96 | 0,97 |
| 3x | 0,65 | 0,71 | 0,80 |

- Nos erros de 10x, a regra de casa decimal identifica o tipo em 73% dos casos com faixa típica.
- **Os erros que escapam** caem em três casos:
  - o medicamento não tem faixa típica e não há dose anterior;
  - a faixa típica é larga (insulina, com doses de 0,5 a 135 UI);
  - no 3x, a nova dose ainda cabe na faixa e é a primeira do paciente.

**Prescrições originais.** 137 de 3.698 (3,7%) são sinalizadas, quase todas pela regra de 3x
(3,4%); fora da faixa, 0,16%, e casa decimal, 0,22%.

**Amostra revisada:** 25 sinalizações sorteadas, em `prescricoes_amostra_revisao.csv`. A revisão é
minha, não clínica:

| Categoria | Casos | O que é |
|---|---|---|
| "Sodium Chloride 0.9% Flush" | 10 | 3, 10 e 20 mL: volume de lavagem de cateter, não dose |
| infusão contínua (`IV DRIP`: propofol, fenilefrina) | 5 | o campo de dose é o conteúdo da bolsa (200 × 1.000 mg), não a taxa |
| ajustes clínicos plausíveis | 10 | furosemida 120 → 20 mg; potássio 20 → 60 mEq; lisinopril 5 → 20 mg; amiodarona 150 → 600 mg (ataque e manutenção); paracetamol; hidromorfona 0,125 → 0,5 mg; sertralina 200 → 50 mg |

- Nenhuma parece erro de prescrição.
- **Observação feita depois de ver os dados** (não aplicada à regra): excluir os flushes e as
  infusões contínuas baixaria a sinalização das originais de 3,7% para 1,9% (62 de 3.292). Na
  Etapa 5 vale tratá-los à parte: infusões pela taxa (`inputevents`), e flush fora da checagem.

### 4.6 Ressalvas

- O demo tem 100 pacientes; teste com 25. As injeções são sintéticas e isoladas (por exemplo, a
  febre não sobe a FC junto), e caem em estadias que já têm pioras reais.
- O NEWS2 não foi validado para UTI, e a consciência derivada do GCS confunde sedação com alteração
  aguda.
- A Isolation Forest é populacional: pacientes com sinais basais fora do comum disparam mais.
- Nas prescrições, a "dose" do MIMIC mistura dose por administração, volume e conteúdo de bolsa;
  a frequência (`doses_per_24_hrs`) não entra na regra.

### 4.7 Testes

`tests/test_anomalias.py` (9 testes):

- faixas oficiais do NEWS2 e nível por parâmetro único;
- aquecimento, piso e janela do z robusto;
- alarme só na subida;
- equivalência lote × incremental (com Isolation Forest);
- injeção restrita à janela;
- casa decimal, mudança ≥ 3x, registro do histórico e exceção da insulina.

Total do projeto: 49 testes passando.


## 5. Fusão multimodal e fluxo de alerta (Etapa 5a, 18/12/2026)

Ainda sem interface. Nesta etapa entram:

- um simulador que reproduz uma estadia hora a hora;
- a fusão das quatro modalidades por paciente;
- um fluxo de alerta com confirmação e escalonamento, persistido em SQLite.

Os pacientes usados aqui são **composições**: uma estadia real do MIMIC-IV Demo mais gravações e
vídeos de outras pessoas. Não são pacientes reais.

Arquivos:

- `src/simulador.py`, `src/fusao.py`, `src/fluxo_alerta.py`;
- `src/confirmar_alerta.py` (CLI separada);
- `src/pacientes_integrados.py` (escolha das estadias e gabarito);
- `src/fusao_avaliacao.py`, `src/demo_fluxo.py`;
- `data/processed/pacientes_integrados.yaml` (versionado, apesar da pasta);
- saídas em `outputs/fusao/`.

### 5.1 Ajustes da Etapa 4 (PÓS-HOC)

Os dois ajustes foram decididos **depois** de ver os resultados de teste da Etapa 4. Por isso as
melhoras abaixo são otimistas.

**Prescrições.** Flush e infusão contínua (`IV DRIP`) saem das regras de dose. Função
`excluida_rx`, em `src/anomalias.py`. Motivo: na amostra revisada, 10 de 25 sinalizações eram
flush de soro e 5 eram bolsas de infusão.

| Prescrições de teste (3.698) | Avaliadas | Sinalizadas | % |
|---|---|---|---|
| antes (Etapa 4) | 3.698 | 137 | 3,7% |
| depois | 3.292 (406 fora das regras) | 62 | 1,9% das avaliadas (1,7% de todas) |

- Recall dos erros injetados onde a regra continua valendo: 10x 0,84; 0,1x 0,87; 3x 0,64. Antes,
  sobre todas: 0,85; 0,87; 0,65.
- Erros injetados em flush ou infusão deixam de ser checados. Por isso o recall sobre todas as
  prescrições cai para 0,75 / 0,78 / 0,57.
- Infusões deveriam ser checadas pela taxa (`inputevents`). Isso não foi feito.
- Tabelas: `outputs/anomalias/prescricoes.md` (seção do ajuste), `prescricoes_antes_depois.csv` e
  `prescricoes_recall_ajuste.csv`.

**Sinais vitais.** O critério de alerta passa a ser "2 camadas" (estado com pelo menos duas de
NEWS2, z robusto e Isolation Forest). Uma camada vira "observação". Função `nivel_vitais`.

- Na tabela de teste da Etapa 4, "2 camadas" teve o maior recall acima do acaso (0,39), com 1,10
  falso alarme por paciente-dia.
- Escolher olhando o teste é exatamente o que torna o ajuste pós-hoc.

### 5.2 Simulador

`Simulador(paciente, cfg)` produz os eventos em ordem de tempo simulado (t = horas desde a entrada
na UTI), já passados pelos detectores incrementais da Etapa 4, sem reimplementar nada:

| Modalidade | Fonte | Detector |
|---|---|---|
| sinais vitais | `chartevents`, uma por hora | `MonitorVitais` (NEWS2, z, Isolation Forest, `nivel_vitais`) |
| prescrição | `prescriptions` da internação, mais as inseridas pela composição | `MonitorPrescricoes` (com o ajuste) |
| consulta | `outputs/consultas/<gravação>/relatorio.json` da Etapa 3 | regras da Etapa 3 (nível + CUIs não negados) |
| vídeo | `outputs/relatorios/fall-01` (queda) e previsões calibradas do REHAB24-6 (fisioterapia) | Etapa 2 |

- **Prescrições.** As anteriores à UTI entram como histórico (alimentam a regra de 3x, mas não
  viram evidência). As ativas na entrada aparecem em t = 0.
- **Consulta.** O resultado fica disponível no fim da gravação, cerca de 1 min depois do início.
- **`--azure-ao-vivo`.** Roda o pipeline da Etapa 3 de novo (STT, TA4H, sentimento e medidas
  vocais), com as chaves lidas do `.env`.
- **Relógio.** `--velocidade` = segundos simulados por segundo real (0 = máximo).
  `--velocidade-pendente` vale enquanto houver alerta aguardando confirmação, para dar tempo de
  confirmar de outro processo.
- **Prazos com velocidade 0.** O relógio para exatamente em cada prazo de escalonamento, em vez de
  pular para o próximo evento.

### 5.3 Pacientes integrados e escolha das estadias

Critérios aplicados por `src/pacientes_integrados.py`:

- cada estadia candidata (teste primeiro, depois validação) é simulada só com dados reais;
- entre as que atendem ao critério, fica a mais curta;
- tabela completa em `outputs/fusao/escolha_estadias.md`.

| Paciente | Estadia (grupo) | Critério | Composição |
|---|---|---|---|
| A deterioração respiratória | 33281088 (teste), simulada até 67 h | primeira hora ≥ 36 com sinais vitais em alerta e SpO2 alterada (h* = 43), sem SpO2 alterada nas 8 h anteriores e sem alerta antes | consulta 02 (dispneia) em h* − 4 |
| B cardiotoxicidade | 35065627 (teste), 41 h | estável: nenhum alerta da fusão com os dados reais | trastuzumabe 420 mg IV **inserido** na hora 4; consulta 03 na hora 30 |
| C queda | 36734659 (teste), 15 h | heparina SC real ativa (início 1,5 h); sem alerta antes da queda | fall-01 na hora 6 |
| D controle | 32604416 (teste), 56 h (*Etapa 5b*; era 38559363) | estável (mesmo critério de B), de outro paciente MIMIC | consulta 01 na hora 12; fisioterapia PM_000 (todas as repetições corretas) na hora 20 |

- **Critérios exigentes.** Das 74 estadias de teste e validação, só **1** atende ao critério de A e
  só 6 são estáveis.
- **Janela de A.** A estadia tem 387 h e mais 14 alertas reais depois da janela simulada.
- **PM_000.** Tem 5 repetições: 3 são de calibração e só 2 são avaliadas.
- **Gabarito.** Foi escrito no YAML antes de rodar a fusão, com nível, regra e janela de horário de
  cada alerta esperado.

### 5.4 Fusão (`src/fusao.py`)

**Estado por paciente.** Nível atual, evidências ativas (modalidade, horário, origem, validade,
evento de origem), medicamentos ativos com classe (anticoagulante, cardiotóxico) e regras
cruzadas valendo. O estado pode ser consultado a qualquer momento com `Fusao.estado(paciente)`.

**Níveis.** nenhum < observação < alerta < urgente. Um **alerta novo só sai quando o nível sobe
para alerta ou urgente**.

| Evidência | Nível | Validade |
|---|---|---|
| sinais vitais | 2 camadas = alerta; 1 = observação; maior nível das últimas 2 h (histerese) | 2 h |
| SpO2 alterada | NEWS2 de SpO2 = 3 (SpO2 ≤ 91%) ou z de SpO2 acima do limiar | 2 h |
| prescrição sinalizada | casa decimal = alerta; demais = observação | 24 h |
| consulta | nível da Etapa 3 + CUIs dos sintomas | 24 h |
| queda | níveis da Etapa 2: um sensor ("verificar") = alerta; vídeo E acelerômetro = urgente | 24 h |
| fisioterapia | ≥ metade das repetições incorretas = observação | 24 h |

**Regras cruzadas:**

- **R1:** palpitação ou edema na consulta, com trastuzumabe ou antraciclina **ativos** na
  prescrição → alerta.
- **R2:** queda com anticoagulante ativo → urgente. Heparina de flush, de priming de CRRT e de IABP
  não conta.
- **R3:** dispneia na consulta com SpO2 alterada → um nível acima do maior dos dois.

O que a fusão acrescenta, caso a caso:

- **B.** Na Etapa 3, a consulta 03 sozinha ficou em "observação": o STT transcreveu trastuzumabe
  como "zamab". Aqui o medicamento vem da prescrição, que foi **inserida** pela composição; é ela
  que faz R1 disparar.
- **C.** fall-01 foi detectada por vídeo **e** acelerômetro, então já seria urgente pela Etapa 2.
  R2 acrescenta o motivo (risco de sangramento), não o nível. A subida a partir de "verificar"
  (um sensor) está coberta por teste.

### 5.5 Fluxo de alerta (`src/fluxo_alerta.py`)

LangGraph 1.3.5, com `SqliteSaver` (langgraph-checkpoint-sqlite 3.2.0) em
`data/processed/fluxo_alertas.sqlite` (fora do git). Um thread por alerta:

`receber → aguardar (interrupt) → confirmar → FIM`, ou `aguardar → escalonar → aguardar …`

- **Prazos** em minutos simulados: urgente 10, alerta 30. A cadeia é enfermagem do leito → médico
  plantonista → coordenação médica. Esgotado o último nível, o fluxo termina "sem resposta".
- **Nó `aguardar`.** Não tem efeitos antes do `interrupt`, porque o nó é reexecutado do início
  quando o fluxo é retomado.
- **Trilha de auditoria.** Fica no próprio estado (reducer de lista), salva a cada checkpoint. Cada
  registro guarda o evento, o horário simulado e o real, o PID do processo que o gravou, quem e a
  conduta.
- **Relógio compartilhado.** Uma tabela `relogio` no mesmo banco guarda o relógio simulado, para a
  CLI registrar o "quando" simulado da confirmação.
- **Confirmação por outro processo.** `src/confirmar_alerta.py --fluxo <id> --quem … --conduta …`
  abre o mesmo SQLite e retoma o thread com `Command(resume=…)`. `--listar` mostra os pendentes e
  `--trilha` mostra a auditoria.

### 5.6 Avaliação: gabarito × obtido

`src/fusao_avaliacao.py`, velocidade máxima, sem fluxo. Arquivos: `outputs/fusao/avaliacao.md`,
`linha_do_tempo_<P>.md` e `linhas_do_tempo.png`.

| Paciente | Previsto | Obtido | Latência desde o evento de origem |
|---|---|---|---|
| A | alerta (consulta: dispneia + febre), 39–39,1 h | alerta em 39,016 h | 57 s (duração da gravação) |
| A | urgente (R3), 43–44 h | urgente em 43 h | 0 h (resolução horária) |
| A | — | **urgente em 47 h (não previsto)** | — |
| B | alerta (R1), 30–30,1 h | alerta em 30,016 h | 58 s |
| C | urgente (R2), 6–6,1 h | urgente em 6,001 h | 1 s (do início da queda no vídeo ao alarme) |
| D | nenhum alerta | nenhum alerta | — |

- **Resultado.** 4 de 4 alertas previstos saíram no nível e na janela certos, com a regra certa.
  D não gerou alerta (também há teste para isso).
- **Processamento.** Do evento ao alerta, menos de 20 ms em tempo real.
- **Alerta não previsto em A.** Na hora 46 a SpO2 tinha se recuperado e o nível caiu para alerta.
  Na hora 47 a SpO2 caiu de novo para 89%, e o nível voltou a subir.
  - É uma nova dessaturação **real**, e a regra "alerta novo quando o nível sobe" faz o que diz.
  - O gabarito não a previa.
  - Um período refratário (não repetir o mesmo motivo por X horas) evitaria a repetição. Não foi
    aplicado, porque seria mudar a regra depois de ver o resultado. Fica para decisão.

### 5.7 Demonstração da confirmação em outro processo

`src/demo_fluxo.py`, registrada em `outputs/fusao/demo_confirmacao.md`. O orquestrador inicia o
simulador de A como **processo separado** (2 h simuladas por segundo; 1 min simulado por segundo
com alerta pendente) e observa o banco.

- **Alerta 1** (alerta, t = 39,02 h). Confirmado por um processo **novo** da CLI ("Enf. Ana"), 4 min
  simulados depois.
- **Alerta 2** (urgente, t = 43 h). Sem confirmação:
  - escalonado para o plantonista em 43,17 h;
  - para a coordenação em 43,33 h;
  - "sem resposta" em 43,5 h.
- **Alerta 3** (urgente, t = 47 h). Confirmado por outro processo da CLI ("Dr. Bruno"), 3 min
  simulados depois.
- **Depois do simulador.** Outros processos da CLI leram as três trilhas do banco depois que o
  simulador terminou. Os PIDs nos registros mostram quem gravou cada passo: o simulador nos passos
  de recebimento e escalonamento, a CLI nas confirmações.

### 5.8 Ressalvas

- **Gabarito.** Os pacientes são composições e o gabarito foi escrito por mim, conhecendo as
  regras. A avaliação confere a implementação, não a validade clínica.
- **Concorrência.**
  - Simulador e CLI podem retomar o mesmo thread ao mesmo tempo: prazo vencendo no instante da
    confirmação.
  - O simulador confere o estado logo antes de escalonar, mas não há trava. Fica uma janela pequena
    de corrida; o SQLite está em modo WAL.
  - *Resolvido na Etapa 5b (5.12): reserva atômica na tabela `controle`.*
- **PID no Windows.** O `Popen` devolve o PID do lançador do venv, não o do interpretador. O
  relatório usa o PID impresso pelo próprio simulador.
- **`--azure-ao-vivo`.** Foi testado sem rede: mesmo caminho de código, com a transcrição e os
  resultados do Language em cache. A chamada real ao Azure não foi refeita nesta etapa.
- **Arbitrários.** Prazos, cadeia e validades das evidências foram escolhidos por mim, sem
  referência clínica.

### 5.9 Testes

`tests/test_fusao.py` (14 testes):

- ajustes da Etapa 4: flush e infusão fora das regras; `nivel_vitais`;
- regras R1, R2 e R3;
- alerta só na subida; observação não gera alerta; evidência expira;
- fluxo: escalonamento até "sem resposta";
- fluxo: confirmação por **outro processo** (subprocesso da CLI);
- relógio parando nos prazos;
- D sem alerta e gabarito de A, B e C com o MIMIC;
- caminho `--azure-ao-vivo` com cache.

Total do projeto: 63 testes passando.

## 5b. Correções da fusão e painel de alertas (Etapa 5b, 18/12/2026)

### 5.10 Pacientes MIMIC distintos entre as composições

- **Problema.** D (estadia 38559363) era do mesmo paciente MIMIC de A (subject 10039708).
- **Correção.** `src/pacientes_integrados.py` agora exige que cada composição use um `subject_id`
  ainda não usado.
- **Resultado.** D passou para a próxima estadia estável de teste: **32604416** (subject
  10005817, 56 h). A, B e C não mudaram.
- **Avaliação refeita.**
  - Os mesmos 4 de 4 alertas previstos.
  - D: 154 eventos e nenhum alerta.
  - O alerta não previsto de A às 47 h continua.

### 5.11 Robustez de B (R1 sem o ajuste pós-hoc)

- **Variante.** A consulta 03 foi rodada sem o conceito vindo do ajuste "acelerado" + coração =
  palpitação (origem "complemento (local: coração)").
  - Arquivo: `outputs/fusao/robustez_b.csv`.
  - Seção "Robustez de B" em `avaliacao.md`.
- **Resultado.** O alerta **se mantém**: alerta em 30,016 h pela R1.
  - Sustentado só por "inchadas" (edema, C0038999), que vem do Text Analytics for Health sem
    ajuste.
  - Motivo: "sintoma cardíaco na consulta (inchadas) com Trastuzumab [inserido] ativo".
- **Ressalva.** O alerta de B depende agora de um único termo da consulta. Se o TA4H não marcasse
  "inchadas", não haveria alerta.

### 5.12 Concorrência no fluxo de alerta

Correção da ressalva de 5.8.

- **Tabela `controle`.** Fica no mesmo SQLite do checkpoint, com uma linha por fluxo: estado, etapa
  da cadeia, destinatário, prazo, dono.
- **Reserva.** Confirmar, escalonar e anexar começam por uma reserva atômica:
  1. `BEGIN IMMEDIATE`;
  2. confere `estado = 'aguardando'` e, no escalonamento, que a etapa ainda é a esperada;
  3. marca `ocupado` com o PID do processo;
  4. `COMMIT`.
- **Depois da reserva.** Só o processo que reservou retoma o grafo do LangGraph. Ao terminar, ele
  copia o estado do grafo para `controle` e libera.
- **Quem perde a corrida não grava nada.**
  - A CLI responde "NÃO CONFIRMADO" com código de saída 2.
  - O painel mostra o aviso.
  - O simulador segue adiante.
- **Teste.** Quatro processos independentes (`tests/_disputa.py`) partem no mesmo instante sobre o
  mesmo alerta.
  - Três combinações: só confirmações, só escalonamentos e mistas. Duas rodadas cada.
  - Garantias verificadas:
    - no máximo uma confirmação;
    - no máximo um escalonamento da etapa 0;
    - nunca escalonamento depois de confirmação;
    - trilha e tabela de controle coerentes.
  - Na versão mista, confirmar e escalonar podem ter sucesso juntos, na ordem "escalona → confirma":
    a confirmação chega com o alerta ainda pendente no plantonista. Isso está correto. A primeira
    versão do teste exigia um único vencedor e estava errada nesse ponto.
- **Ressalva.** Se um processo morrer entre a reserva e a liberação, o fluxo fica `ocupado`. Não
  há expiração da reserva, e a liberação teria de ser manual.

### 5.13 Agrupamento de alertas (decisão de desenho)

`fusao.Agrupador`. Cada alerta tem uma **chave**: as regras no nível do alerta ou, sem regra, as
modalidades das evidências nesse nível. Tem também os **valores** de referência: SpO2 e NEWS2.

| Situação do alerta anterior com a mesma chave | Decisão |
|---|---|
| nenhum | **novo** (notifica) |
| piora: nível maior, ou SpO2 menor / NEWS2 maior | **novo** |
| pendente (aguardando ou ocupado) | **anexado**: evidência na trilha do pendente, sem notificar |
| confirmado há < 2 h simuladas, sem piora | **registrado**: sem notificar |
| expirado sem resposta | **novo** |
| confirmado há ≥ 2 h | **novo** |

- **Testes próprios.** Os 8 casos da tabela, mais "sem fluxo" (comportamento da 5a). Também há
  testes de `anexar` no fluxo.
- **Efeito nos 4 pacientes: nenhum.** Rodado em dois cenários ("ninguém responde" e "confirma em
  5 min"; `outputs/fusao/agrupamento.csv`), todos os alertas saem como **novo**.
  - O alerta de A às 47 h continua: "piora em relação a A-alerta2: SpO2 90 → 89".
  - Os outros motivos não se repetem nesses pacientes.

### 5.14 `--azure-ao-vivo` com rede (consulta 03, paciente B)

`src/azure_ao_vivo.py`. Arquivos: `outputs/fusao/azure_ao_vivo.md` e `.json`.

- **Uma execução real**, com a transcrição refeita. O cache da Etapa 3 não foi sobrescrito: o
  arquivo próprio é `_stt_aovivo.json`.
- **Latência:**

  | Etapa | Tempo |
  |---|---|
  | gravação | 57,6 s |
  | conversão | 0,03 s |
  | transcrição (Speech) | 26,7 s (0,46× a duração do áudio) |
  | Text Analytics for Health | 13,2 s |
  | sentimento | 1,5 s |
  | processamento total | 42,6 s |
  | do início da gravação ao resultado | 100,2 s |

- **Consumo:** 57,6 s de áudio, 8 registros de TA4H e 5 registros de sentimento.
- **Preço.** As páginas oficiais de preço mostraram "$-" na consulta, por isso não registrei valor
  em dólar.
  - O nível gratuito do Speech encontrado é de 5 h/mês; esta execução usou 0,3%.
  - O nível gratuito do TA4H e o tier do recurso não foram verificados.
- **Resultado igual ao salvo.** Os mesmos conceitos e o mesmo nível (observação). Em B, o mesmo
  alerta R1 em 30,016 h.

### 5.15 Painel (`src/painel.py`, Streamlit)

- **Origem dos dados.** O simulador grava as tabelas `painel_*` (`src/painel_dados.py`) no mesmo
  SQLite do fluxo.
  - O painel só lê, com conexão somente leitura, e se atualiza a cada 2 s (`st.fragment`).
  - A única escrita é a confirmação, que chama `confirmar_alerta.confirmar`, **a mesma função da
    CLI**.
- **Visão geral.**
  - Um cartão por paciente com o **nível atual** (estado da fusão, não só o último alarme).
  - O selo "COMPOSIÇÃO — não é paciente real" aparece em todas as vistas.
  - Contagem de alertas notificados e pendentes.
- **Paciente.**
  - Linha do tempo: modalidades × tempo, cor pelo nível, losangos nos eventos marcados e linhas
    verticais nos alertas.
  - Evidências ativas, com modalidade, origem e validade.
  - Medicamentos ativos, com os inseridos marcados.
- **Alertas pendentes.**
  - Motivos e evidências anexadas.
  - Quem está sendo chamado e a posição na cadeia (1/3, 2/3, 3/3).
  - Contagem do prazo em minutos simulados.
  - Formulário de confirmação (quem + conduta).
- **Auditoria.** A trilha completa de cada fluxo, com o PID de quem gravou cada passo.
- **Prints.** `outputs/fusao/painel/` (`src/prints_painel.py`, Playwright com o Edge instalado).

### 5.16 Demonstração para o vídeo (`src/demo_painel.py`)

Sobe o painel e roda os 4 pacientes num relógio comum. Cada um entra com um deslocamento e um
recorte da estadia, para os alertas caírem próximos.

| Demonstração | Evento |
|---|---|
| +4h | C urgente (queda com heparina) |
| +5h | A alerta (consulta com dispneia) |
| +5h15 | B alerta (R1) |
| +9h | A urgente (R3), deixado sem resposta de propósito para mostrar o escalonamento |
| +13h | A urgente de novo (piora) |

- **Alertas simultâneos.** Entre +5h e +5h30 há três pendentes ao mesmo tempo.
- **Velocidade.** 450 s simulados por segundo real; 60 com alerta pendente, para dar tempo de
  confirmar no painel.
- **Duração.** Cerca de 5 min ao todo.
- **Confirmação automática.** O que não for confirmado no painel em 25 s é confirmado por um
  processo da CLI. `--auto-confirmar 0` desliga isso.
- **Passo a passo.** No README.

### 5.17 Testes

`tests/test_painel_fluxo.py`, com 20 testes:

- disputa entre processos (3 combinações);
- alerta já resolvido não grava;
- `anexar`;
- agrupamento (9 casos);
- pacientes MIMIC distintos;
- robustez de B;
- dados do painel;
- as 4 vistas do painel com o AppTest do Streamlit.

Total do projeto: 83 testes passando.

## 6. Avaliação final consolidada (Etapa 6, 18 a 21/12/2026)

Nesta etapa não há experimento novo. Houve uma correção no fluxo de alerta e uma medição de tempo
de processamento. O resto consolida, confere e reproduz o que já existia.

### 6.1 Correção: reserva de alerta com prazo de validade

- **Problema.** Ressalva de 5.12: se um processo morresse com o alerta reservado (`ocupado`), o
  fluxo ficava preso.
- **Agora.** A reserva grava `reservado_ate` (relógio real), que vale 30 s
  (`FluxoAlerta(validade_reserva_s=...)`).
  - **Retomada.** Uma reserva vencida pode ser retomada por outro processo, na mesma transação
    `BEGIN IMMEDIATE`.
  - **Prazos.** `pendentes()` conta as reservas vencidas, então o escalonamento por prazo continua
    mesmo se o dono morreu.
- **Na retomada, o grafo do LangGraph é conferido.**
  - **O processo morto já tinha retomado o grafo** (confirmou ou escalonou, mas não atualizou o
    controle): o controle é sincronizado com o grafo e a operação nova é recusada. Nada é gravado
    duas vezes.
  - **Senão:** a trilha ganha o registro "reserva vencida retomada", com o PID do dono anterior,
    e a operação segue.
- **Bancos da Etapa 5b.** Ganham a coluna nova por `ALTER TABLE`.
- **Testes** (`tests/_morre_com_reserva.py`, um processo que reserva e morre com `os._exit`):
  - antes do prazo, outro processo não consegue confirmar;
  - depois do prazo, outro processo confirma, e a trilha fica `recebido → reserva vencida retomada
    → confirmado`;
  - processo que morreu depois de confirmar no grafo: só sincroniza, sem segunda confirmação;
  - o escalonamento por prazo retoma uma reserva vencida.
- **Ressalva.** Uma operação legítima com mais de 30 s poderia ser retomada no meio. As operações
  medidas levam cerca de 10 ms (6.3), mas falta renovar a reserva (heartbeat).

### 6.2 `reports/avaliacao_final.md`

- **Registro.** Os números finais ficam num registro único, `src/avaliacao_final.py`. Cada número
  tem:
  - valor publicado e arquivo de origem;
  - conjunto (validação ou teste, LOSO, CV, composições);
  - marca: OTIMISTA, PÓS-HOC, ENCENADO, SINTÉTICO ou LIMITE;
  - tolerância e um extrator que relê o valor nos arquivos.
- **Tabelas.** As do relatório são geradas desse registro (`--escrever`), para nunca divergirem da
  conferência.
- **Marcas explícitas** (antes estavam espalhadas no diário):
  - quedas 29/30 com correções vistas nos mesmos dados;
  - limiar de 2,5 g do acelerômetro fixado na exploração. Este foi achado agora: o registro
    dizia "da literatura", mas o diário (1.3) mostra que o limiar veio da distribuição destes
    mesmos picos;
  - critério de 2 camadas;
  - exclusão de flush e infusão;
  - complemento "acelerado" + coração;
  - escolhas na mesma LOSO;
  - KFold que vaza pessoa ou falante.

### 6.3 Latência ponta a ponta (`src/latencias.py`, só medição)

Medida nos 4 pacientes integrados (`outputs/final/latencias.csv`):

| Etapa | Mediana |
|---|---|
| Detecção de sinais vitais | 19 ms por hora de dados (p95 39 ms) |
| Detecção de prescrição | 0,006 ms |
| Fusão | 0,07 a 0,17 ms por evento |
| Abrir o fluxo de alerta | 10 ms |

Com os números das etapas anteriores, a tabela por modalidade (avaliação final, seção 2) mostra
onde está o atraso:

- **Não está no software de detecção nem na fusão.**
- **Está no dado e no hardware:**
  - sinais vitais por hora;
  - consulta avaliada só no fim (100 s ao vivo, sendo 42,6 s no Azure);
  - pose a 142 a 246 ms/quadro na CPU (depende da carga da máquina), mais lenta que o tempo real.

### 6.4 Matriz de requisitos

Seção 3 da avaliação final. O que **não** está coberto:

- vídeo de cirurgia;
- movimentação além de quedas (imobilidade, agitação, saída do leito);
- evolução clínica em texto (o MIMIC Demo não tem notas);
- o vídeo de até 15 min, que está preparado mas não gravado.

O que é **parcial**:

- voz sem rótulo clínico de fadiga ou dispneia;
- "tempo real" com relógio simulado;
- o relatório técnico, hoje repartido entre diário, avaliação final e galeria.

### 6.5 Limitações consolidadas

Seção 4 da avaliação final: 15 limitações em ordem de prioridade, cada uma com causa e correção.
As três primeiras limitam o que se pode afirmar:

1. pacientes integrados e consultas são composições ou encenações;
2. a revisão não é clínica;
3. há números pós-hoc ou otimistas.

### 6.6 Galeria (`src/galeria.py`, `outputs/galeria/`)

18 exemplos, de 2 a 3 por modalidade, cada um com legenda e origem:

- repetições de fisioterapia com esqueleto (PM_006, PM_101, PM_119);
- quedas com 4 quadros e rosto borrado (fall-01; fall-05, a que a v1 perdia) e a prancha dos
  erros que sobraram;
- cartões de consulta: trecho transcrito, conceitos do TA4H com CUI e negação, regras, voz e
  sentimento;
- 3 figuras de sinais vitais;
- 2 erros de casa decimal injetados e 1 sinalização real (amiodarona, não revisada);
- linhas do tempo de B e de C, e o painel de A com alerta pendente.

`fusao_avaliacao.figura` passou a aceitar um único paciente.

### 6.7 Reprodução do zero (`src/reproduzir.py`)

Rodei `python src/reproduzir.py --do-zero` em 18/12 às 15:54; a última etapa terminou em 21/12 às 15:32.

- 26 de 26 etapas concluídas; **48/48 números conferem** com `reports/avaliacao_final.md`.
- **8h40min53s de execução**, somando uma tentativa interrompida, ou 7h00min13s sem ela. No relógio foram
  71h37min13s: o computador ficou suspenso por 62h56min20s, de sexta às 20:39 a segunda às 11:35, segundo o log de
  energia do Windows, e esse intervalo foi descontado.
- Na etapa 5, o vídeo PM_012 levou 71 min (5,7 s/quadro contra ~0,15 s normais), provavelmente por disputa de CPU,
  como na Etapa 2. Encerrei o processo achando que estava travado; ele já tinha se recuperado. A retomada com `--de 5`
  aproveitou os vídeos prontos. Para não depender de memória, o `reproduzir.py` passou a guardar o registro das
  etapas em `logs/reproducao/registro.json`, e o tempo total soma também as tentativas interrompidas.
- Diferenças nas saídas versionadas:
  - tempos de execução (pose 246 ms/quadro contra 172 na Etapa 2): publiquei o valor da reprodução, que é o dos
    arquivos;
  - ruído a partir da 7ª casa decimal no AUC das florestas e nas importâncias por permutação (paralelismo);
  - um turno da consulta 02 com sentimento negativo 0,81 → 0,76 (Azure);
  - o estado final da fusão, que agora lista todos os medicamentos ativos. As saídas versionadas eram de antes da
    mudança da Etapa 5b; os alertas não mudaram.
- Aprendizado: rodar processamento longo com a suspensão bloqueada. Usei um script com `SetThreadExecutionState`
  que vale só enquanto o processo existe, sem mexer nas configurações de energia.

### 6.8 Testes

`pytest`: **102 passed** em 64 s, com os dados regenerados pela reprodução. Os testes novos desta etapa são 3 da
reserva com prazo (`test_painel_fluxo.py`) e 16 de `test_avaliacao_final.py` (comparação com tolerância, leitura das
tabelas, completude do registro de números, marcadores e ordem das etapas da reprodução).

### 6.9 Correções na avaliação final (21/12/2026, sem experimento novo)

1. **Deriva lenta.** A tabela de sinais vitais passou a trazer, por tipo, o recall, o acaso e o recall acima do acaso,
   calculados de `vitais_deteccoes_teste.csv` (Etapa 4).
   - A deriva lenta da PA fica em +0,10 (16 de 21 janelas com alarme, contra 14 de 21 sem injeção): **não é detectada
     acima do acaso**. O recall de 0,76 vinha de alarmes sobre uma piora real já existente.
   - A limitação 8, a latência dos sinais vitais (seção 2) e a legenda da galeria foram reescritas.
   - O excesso por tipo publicado aqui difere em 0,01 da tabela 4.3 do diário em dois casos (deriva 0,10 × 0,09;
     taquicardia 0,52 × 0,53). Aqui ele é calculado das contagens, e não da diferença dos valores arredondados.
2. **Consulta 03.** A causa registrada ("as regras não cobrem fadiga isolada") estava errada. A causa medida na Etapa
   3 é que o STT não transcreveu o trastuzumabe ("zamab"; "tusababi" na versão normal).
   - Com a lista de medicamentos, a versão com voz alterada dá alerta (5/6, número novo no registro, marcado
     otimista).
   - A leitura de 1.2 agora remete a 1.5: no paciente B, a prescrição recupera o alerta, inclusive sem o ajuste
     pós-hoc (`robustez_b.csv`).
   - A linha "fusão" da matriz e a legenda da galeria registram isso.
3. **Prescrições.** O resultado ajustado mostra os dois denominadores: 62/3.698 = 1,7% (todas) e 62/3.292 = 1,9%
   (as que continuam checadas).

A conferência (`reproduzir.py --so-conferir`) deu **53/53**. A legenda da galeria deixou de passar a nota por
`capitalize()`, que punha em minúsculas o "B" e o "R1".

