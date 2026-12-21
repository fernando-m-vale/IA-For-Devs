# Tech Challenge — Fase 4

Monitoramento multimodal de pacientes (vídeo, áudio e texto) com detecção de anomalias e serviços Azure.

Enunciado: [docs/](docs/). Decisões e histórico: [reports/diario_de_bordo.md](reports/diario_de_bordo.md).

## Ambiente

```bash
poetry env use 3.12
poetry install
cp .env.example .env   # preencher as chaves Azure
```

## Etapa 5: painel de alertas (demonstração para o vídeo)

Os pacientes do painel são **composições**: uma estadia real do MIMIC-IV Demo mais consultas
encenadas pelo autor e vídeos de outras pessoas. Não são pacientes reais.

**Pré-requisitos.** Rode uma vez, nesta ordem, para gerar o que a demonstração lê:

```bash
poetry run python src/anomalias_vitais.py         # limiares e Isolation Forest (Etapa 4)
poetry run python src/anomalias_prescricoes.py    # faixas de dose
poetry run python src/consultas.py                # resultados das consultas (Etapa 3; usa o Azure)
```

Os resultados de vídeo da Etapa 2 (`outputs/relatorios/fall-01` e as previsões calibradas do
REHAB24-6) também precisam existir. A escolha dos pacientes já está versionada em
`data/processed/pacientes_integrados.yaml`; para refazê-la, use `src/pacientes_integrados.py`.

**Passo a passo do vídeo (cerca de 5 min):**

1. `poetry run python src/demo_painel.py`
   - sobe o painel em <http://localhost:8501> e começa a simulação dos 4 pacientes num relógio
     comum.
2. Abra o painel no navegador.
   - A **Visão geral** mostra o nível atual de cada paciente.
   - O selo "COMPOSIÇÃO" fica sempre visível.
3. **Demonstração +4h:** C cai com heparina ativa → **URGENTE**.
4. **+5h e +5h15:** A (dispneia + febre) e B (trastuzumabe + palpitação/edema) → **ALERTA**.
   - Fica com três alertas pendentes ao mesmo tempo.
   - Em **Alertas pendentes**, confirme um deles (quem + conduta).
   - O que você não confirmar em 25 s reais é confirmado por um processo separado da CLI.
5. **+9h:** A, SpO2 90% → **URGENTE**.
   - Este alerta fica sem resposta de propósito.
   - Mostre a contagem do prazo e o escalonamento: enfermagem → plantonista → coordenação.
6. **+13h:** A, SpO2 89% → **URGENTE** de novo.
   - É uma piora em relação ao alerta anterior, por isso o agrupamento abre um alerta novo.
7. Na aba **Auditoria**, mostre as trilhas.
   - O PID de cada passo mostra que processo gravou: simulador, CLI ou painel.

**Opções:**

| Comando | O que faz |
|---|---|
| `--auto-confirmar 0` | só confirmações pelo painel |
| `--velocidade 600` | mais rápido (padrão 450 s simulados por segundo; 60 com alerta pendente) |
| `--sem-painel` | só a simulação; o painel pode ser aberto à parte com `poetry run streamlit run src/painel.py` |
| `poetry run python src/confirmar_alerta.py --listar` | lista os alertas pendentes; `--fluxo ID --quem ... --conduta ...` confirma pelo terminal |

O estado fica em `data/processed/fluxo_alertas.sqlite` (fora do git). O painel só lê esse banco;
a única escrita do painel é a confirmação, que usa a mesma função da CLI.

## Etapa 6: avaliação final e reprodução

- **[reports/avaliacao_final.md](reports/avaliacao_final.md)** reúne:
  - os números finais por modalidade, com origem, conjunto e marca (otimista, pós-hoc,
    encenado, sintético);
  - a latência ponta a ponta;
  - a matriz de requisitos do enunciado;
  - as limitações priorizadas.
- **[outputs/galeria/galeria.md](outputs/galeria/galeria.md)** mostra exemplos de anomalias
  detectadas em cada modalidade.

Para regenerar tudo a partir de `data/raw` e conferir os números publicados:

```bash
poetry run python src/reproduzir.py --do-zero   # move data/processed para data/backup/ antes de começar
poetry run python src/reproduzir.py --so-conferir   # só a conferência, sem rodar nada
```

**Pré-requisitos:**

- os datasets em `data/raw/` (scripts `src/download_*.py`);
- as gravações das consultas;
- o `.env` com as chaves do Azure: as consultas chamam o Speech e o Language de novo.

O tempo por etapa e o resultado da conferência ficam em
[outputs/final/reproducao.md](outputs/final/reproducao.md).
