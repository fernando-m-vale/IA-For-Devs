# Galeria de anomalias detectadas

Gerado por `src/galeria.py`. Exemplos escolhidos para ilustrar; os números de desempenho estão em `reports/avaliacao_final.md`. Pacientes integrados e consultas são COMPOSIÇÕES / encenações, sem valor clínico. Rostos borrados em todos os quadros.

## Vídeo: fisioterapia

### PM_006, Ex4, repetição 9: prevista incorreta (P = 0.81); fisioterapeuta: incorreta

![PM_006, Ex4, repetição 9: prevista incorreta (P = 0.81); fisioterapeuta: incorreta](fisio_PM_006.jpg)

Maiores desvios: amplitude da inclinação do tronco D 24° maior que nas suas repetições de referência; ângulo máximo da inclinação do tronco D 24° acima das suas repetições de referência; ângulo máximo da inclinação do tronco E 24° acima das suas repetições de referência. Acerto típico do relatório (10/10 repetições iguais ao fisioterapeuta). Esqueleto azul = paciente escolhido; rosto borrado.

Origem: `outputs/relatorios/PM_006/` (`src/relatorio_video.py`; modelo sem a pessoa do vídeo, LOSO, calibração por paciente)

### PM_101, Ex1, repetição 5: prevista correta (P = 0.27); fisioterapeuta: correta

![PM_101, Ex1, repetição 5: prevista correta (P = 0.27); fisioterapeuta: correta](fisio_PM_101.jpg)

Maiores desvios: velocidade de pico da inclinação do tronco D 2°/s maior que nas suas repetições de referência; amplitude da inclinação do tronco D 1° maior que nas suas repetições de referência; ângulo mínimo do ombro D 5° abaixo das suas repetições de referência. Operador no quadro; a seleção do paciente sem mocap acompanha a pessoa certa. Esqueleto azul = paciente escolhido; rosto borrado.

Origem: `outputs/relatorios/PM_101/` (`src/relatorio_video.py`; modelo sem a pessoa do vídeo, LOSO, calibração por paciente)

### PM_119, Ex3, repetição 6: prevista incorreta (P = 0.87); fisioterapeuta: incorreta

![PM_119, Ex3, repetição 6: prevista incorreta (P = 0.87); fisioterapeuta: incorreta](fisio_PM_119.jpg)

Maiores desvios: amplitude do joelho D 42° maior que nas suas repetições de referência; ângulo mínimo do joelho E 41° abaixo das suas repetições de referência; ângulo máximo do joelho E 9° abaixo das suas repetições de referência. Caso de falha da versão populacional (corretas previstas como incorretas), corrigido pela calibração por paciente. Esqueleto azul = paciente escolhido; rosto borrado.

Origem: `outputs/relatorios/PM_119/` (`src/relatorio_video.py`; modelo sem a pessoa do vídeo, LOSO, calibração por paciente)

## Vídeo: quedas

### fall-01: alarme do vídeo em 3.90 s, acelerômetro em 3.71 s ("no chão" em 3.74 s)

![fall-01: alarme do vídeo em 3.90 s, acelerômetro em 3.71 s ("no chão" em 3.74 s)](queda_fall-01.jpg)

Quatro quadros: antes, durante, no alarme e 1 s depois. Queda usada no paciente C da fusão. Nível urgente (vídeo E acelerômetro). Limiares escolhidos sem esta sequência; rostos borrados.

Origem: `data/raw/urfall` + `src/quedas.py` (v2) + `src/relatorio_video.py`

### fall-05: alarme do vídeo em 3.71 s, acelerômetro em 3.60 s ("no chão" em 3.60 s)

![fall-05: alarme do vídeo em 3.71 s, acelerômetro em 3.60 s ("no chão" em 3.60 s)](queda_fall-05.jpg)

Quatro quadros: antes, durante, no alarme e 1 s depois. Queda que a v1 perdia (o corpo caído foi classificado como "couch"); detectada depois do mapa da cena. Nível urgente (vídeo E acelerômetro). Limiares escolhidos sem esta sequência; rostos borrados.

Origem: `data/raw/urfall` + `src/quedas.py` (v2) + `src/relatorio_video.py`

### Os erros que sobraram: 6 falsos alarmes do nível urgente e a única queda perdida pelo vídeo

![Os erros que sobraram: 6 falsos alarmes do nível urgente e a única queda perdida pelo vídeo](queda_falsos_alarmes.jpg)

Nos falsos alarmes a pessoa está de joelhos, de quatro ou deitada no chão (atividades que os autores rotulam como "deitado"); a fall-13 termina 0,4 s depois de chegar ao chão.

Origem: `outputs/video/quedas_erros.jpg` (`src/quedas.py`)

## Áudio: consulta

### consulta_02_dispneia: nível alerta

![consulta_02_dispneia: nível alerta](consulta_02_dispneia.png)

Trecho, conceitos extraídos e alerta. Usada no paciente A. Consulta encenada pelo autor, sem valor clínico.

Origem: `outputs/consultas/consulta_02_dispneia/relatorio.json` (`src/consultas.py`)

### consulta_04_dor_toracica: nível urgente

![consulta_04_dor_toracica: nível urgente](consulta_04_dor_toracica.png)

Trecho, conceitos extraídos e alerta. Única consulta urgente. Consulta encenada pelo autor, sem valor clínico.

Origem: `outputs/consultas/consulta_04_dor_toracica/relatorio.json` (`src/consultas.py`)

### consulta_03_fadiga: nível observação

![consulta_03_fadiga: nível observação](consulta_03_fadiga.png)

Trecho, conceitos extraídos e alerta. Fica em observação porque o STT transcreveu o trastuzumabe como "zamab"; no paciente B, a prescrição completa a informação e a regra R1 dispara. Consulta encenada pelo autor, sem valor clínico.

Origem: `outputs/consultas/consulta_03_fadiga/relatorio.json` (`src/consultas.py`)

## Sinais vitais

### Alarmes em dados reais de uma estadia de teste

![Alarmes em dados reais de uma estadia de teste](vitais_real.png)

NEWS2, z robusto e Isolation Forest sobre os sinais vitais horários reais; marcas nos alarmes (borda de subida).

Origem: `outputs/anomalias/exemplo_real.png` (`src/anomalias_vitais.py`, MIMIC-IV Demo)

### Hipotensão injetada detectada

![Hipotensão injetada detectada](vitais_hipotensao.png)

Anomalia sintética numa estadia de teste: as três camadas e o momento do alarme.

Origem: `outputs/anomalias/exemplo_hipotensao.png` (`src/anomalias_vitais.py`, MIMIC-IV Demo)

### Deriva lenta da PA injetada

![Deriva lenta da PA injetada](vitais_deriva_pa.png)

Não detectada acima do acaso (2 camadas: 16/21 janelas com alarme contra 14/21 sem injeção). Os alarmes caem sobre uma piora real já existente; o z robusto acompanha a deriva.

Origem: `outputs/anomalias/exemplo_deriva_pa.png` (`src/anomalias_vitais.py`, MIMIC-IV Demo)

## Prescrição

### Casa decimal: Vancomycin 1000 mg → 10000 mg

![Casa decimal: Vancomycin 1000 mg → 10000 mg](prescricao_vancomycin.png)

Erro INJETADO numa prescrição real de teste; sinalizado pela faixa típica e pela regra de casa decimal (contra a dose anterior ou a mediana do medicamento).

Origem: `outputs/anomalias/prescricoes.md` (`src/anomalias_prescricoes.py`)

### Casa decimal: Ondansetron 4 mg → 0.4 mg

![Casa decimal: Ondansetron 4 mg → 0.4 mg](prescricao_ondansetron.png)

Erro INJETADO numa prescrição real de teste; sinalizado pela faixa típica e pela regra de casa decimal (contra a dose anterior ou a mediana do medicamento).

Origem: `outputs/anomalias/prescricoes.md` (`src/anomalias_prescricoes.py`)

### Sinalização real: Amiodarone 600 vs dose anterior 150 (×4)

![Sinalização real: Amiodarone 600 vs dose anterior 150 (×4)](prescricao_real_amiodarona.png)

Prescrição original (não injetada) sinalizada pela mudança ≥ 3x; mostra o tipo de alarme que precisa de revisão humana.

Origem: `outputs/anomalias/prescricoes_amostra_revisao.csv`

## Fusão

### Linha do tempo do paciente B (B — cardiotoxicidade)

![Linha do tempo do paciente B (B — cardiotoxicidade)](fusao_linha_do_tempo_B.png)

Consulta com edema/palpitação + trastuzumabe inserido ativo → regra r1 (alerta). Composição: estadia real do MIMIC-IV Demo + consulta/vídeo de outras pessoas.

Origem: `src/fusao_avaliacao.py` (função `figura`) sobre `data/processed/pacientes_integrados.yaml`

### Linha do tempo do paciente C (C — queda em uso de anticoagulante)

![Linha do tempo do paciente C (C — queda em uso de anticoagulante)](fusao_linha_do_tempo_C.png)

Queda no vídeo + heparina sc real ativa → regra r2 (urgente). Composição: estadia real do MIMIC-IV Demo + consulta/vídeo de outras pessoas.

Origem: `src/fusao_avaliacao.py` (função `figura`) sobre `data/processed/pacientes_integrados.yaml`

### Painel: paciente A com alerta urgente pendente

![Painel: paciente A com alerta urgente pendente](fusao_painel_A.png)

R3 (dispneia na consulta + SpO2 90%) chamando o médico plantonista (2/3 da cadeia), com prazo, motivos, evidências e formulário de confirmação.

Origem: `outputs/fusao/painel/` (`src/painel.py`)
