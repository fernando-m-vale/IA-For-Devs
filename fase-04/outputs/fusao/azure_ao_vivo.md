# `--azure-ao-vivo` com rede: consulta 03 no paciente integrado B
Gerado por `src/azure_ao_vivo.py` (uma execução). Áudio da consulta encenada pelo autor (consentimento registrado na Etapa 3). A transcrição ao vivo foi salva à parte e não substitui a da Etapa 3.
## Latência real
| etapa | segundos |
|---|---|
| gravação (duração do áudio) | 57.6 |
| conversão m4a -> wav (local) | 0.03 |
| Speech to Text | 26.66 |
| Text Analytics for Health | 13.15 |
| sentimento | 1.47 |
| processamento total (serviços + medidas vocais + regras) | 42.64 |
| **do início da gravação ao resultado** | **100.2** |
Chamadas aos serviços somam 41.3 s. O Speech to Text levou 0.46× a duração do áudio (arquivo já gravado); numa consulta ao vivo a transcrição correria junto com a fala e sobraria o tempo do Language.
## Unidades cobradas nesta execução
| serviço | unidade | quantidade |
|---|---|---|
| Speech to Text (tempo real, padrão) | segundos de áudio | 57.6 |
| Text Analytics for Health | registros de texto (1.000 caracteres) | 8 |
| Sentimento | registros de texto | 5 |
Preço: a página oficial de preços não mostrou os valores em dólar ao cliente de busca; não estimei em dinheiro. Franquias gratuitas mensais que encontrei: 5 h de áudio em tempo real no Speech (esta execução usa 0.3%) e 5.000 registros de texto para sentimento e outros recursos do Language; não confirmei a franquia do Text Analytics for Health. O tier do recurso não foi verificado.
## Resultado ao vivo × salvo (Etapa 3)
- Nível da consulta: ao vivo **observação**, salvo **observação**.
- CUIs só ao vivo: —; só no salvo: —.
- Alertas notificados em B: ao vivo [('alerta', 30.016, ['R1 sintoma cardíaco + cardiotóxico'])]; salvo [('alerta', 30.016, ['R1 sintoma cardíaco + cardiotóxico'])].
- Turnos do paciente transcritos ao vivo:
  - Muito cansada, doutora? Um cansaço que não passa nem dormindo. Faz uns dias que mal consigo sair da cama.
  - Pouco. Tem enjoo quase todo dia. Tomando um dancetrona 8 miligramas quando o enjoo vem? Mas ajuda a pouco. Acho que perdi uns 3 kg.
  - Fiz sim, mas a do coração meio acelerado. Principalmente à noite. E as pernas estão um pouco inchadas.
  - Está bem? Só queria voltar a ter um pouco mais de energia.
