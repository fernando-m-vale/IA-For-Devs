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
| REHAB24-6 | 65 gravações de exercícios de reabilitação (6 exercícios, 10 pessoas), vídeo RGB + esqueletos 2D/3D, repetições rotuladas como corretas/incorretas | https://zenodo.org/records/13305826 | Uso não comercial para pesquisa acadêmica ou sem fins lucrativos; exige citar o artigo (Černek et al., SISAP 2024) |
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
