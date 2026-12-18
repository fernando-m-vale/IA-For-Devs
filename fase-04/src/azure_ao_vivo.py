"""Teste do --azure-ao-vivo COM rede (Etapa 5b): roda o paciente integrado B com a consulta 03
processada de novo no Azure (Speech to Text + Text Analytics for Health + sentimento), mede a
latência real de cada serviço e conta as unidades cobradas. Compara com o resultado salvo.

A transcrição ao vivo vai para data/processed/consultas/consulta_03_fadiga_stt_aovivo.json (não
altera a da Etapa 3). Chaves só pelo .env; erros mostram código e mensagem do serviço.
Uso: poetry run python src/azure_ao_vivo.py      (faz chamadas pagas ao Azure)
"""

import json
import sys

import simulador as sm


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    import consultas_azure as az
    cfg = sm.ler_config()["pacientes"]["B"]
    try:
        vivo = sm.executar("B", cfg, azure_ao_vivo=True)
    except az.ErroAzure as e:
        print(f"[ERRO] {e}")
        raise SystemExit(1)
    salvo = sm.executar("B", cfg)
    ev = next(e for e in vivo["eventos"] if e.modalidade == "consulta")
    d, m = ev.dados, ev.dados["medida"]
    sal = sm.consulta_salva("consulta_03_fadiga")
    cuis_v, cuis_s = {c["cui"] for c in d["conceitos"]}, {c["cui"] for c in sal["conceitos"]}
    alerta = lambda r: [(a["nivel"], round(a["t"], 3), a["regras"]) for a in r["notificados"]]  # noqa: E731
    servicos = sum(v for k, v in m["tempos_s"].items() if "local" not in k)
    linhas = [
        "# `--azure-ao-vivo` com rede: consulta 03 no paciente integrado B",
        "Gerado por `src/azure_ao_vivo.py` (uma execução). Áudio da consulta encenada pelo autor (consentimento "
        "registrado na Etapa 3). A transcrição ao vivo foi salva à parte e não substitui a da Etapa 3.",
        "## Latência real",
        "| etapa | segundos |", "|---|---|",
        f"| gravação (duração do áudio) | {m['gravacao_s']:.1f} |",
        *[f"| {k} | {v:.2f} |" for k, v in m["tempos_s"].items()],
        f"| processamento total (serviços + medidas vocais + regras) | {m['processamento_total_s']:.2f} |",
        f"| **do início da gravação ao resultado** | **{m['gravacao_s'] + m['processamento_total_s']:.1f}** |",
        f"Chamadas aos serviços somam {servicos:.1f} s. O Speech to Text levou "
        f"{m['tempos_s']['Speech to Text'] / m['gravacao_s']:.2f}× a duração do áudio (arquivo já gravado); numa "
        "consulta ao vivo a transcrição correria junto com a fala e sobraria o tempo do Language.",
        "## Unidades cobradas nesta execução",
        "| serviço | unidade | quantidade |", "|---|---|---|",
        f"| Speech to Text (tempo real, padrão) | segundos de áudio | {m['unidades']['áudio (s)']:.1f} |",
        f"| Text Analytics for Health | registros de texto (1.000 caracteres) | {m['unidades']['registros TA4H']} |",
        f"| Sentimento | registros de texto | {m['unidades']['registros sentimento']} |",
        "Preço: a página oficial de preços não mostrou os valores em dólar ao cliente de busca; não estimei em "
        "dinheiro. Franquias gratuitas mensais que encontrei: 5 h de áudio em tempo real no Speech (esta execução "
        f"usa {100 * m['gravacao_s'] / 18000:.1f}%) e 5.000 registros de texto para sentimento e outros recursos "
        "do Language; não confirmei a franquia do Text Analytics for Health. O tier do recurso não foi verificado.",
        "## Resultado ao vivo × salvo (Etapa 3)",
        f"- Nível da consulta: ao vivo **{d['alertas']['nível']}**, salvo **{sal['alertas']['nível']}**.",
        f"- CUIs só ao vivo: {sorted(cuis_v - cuis_s) or '—'}; só no salvo: {sorted(cuis_s - cuis_v) or '—'}.",
        f"- Alertas notificados em B: ao vivo {alerta(vivo)}; salvo {alerta(salvo)}.",
        "- Turnos do paciente transcritos ao vivo:",
        *[f"  - {t}" for t in m["turnos_paciente"]],
    ]
    (sm.SAIDA / "azure_ao_vivo.md").write_text("\n".join(linhas) + "\n", encoding="utf-8")
    json.dump(m, open(sm.SAIDA / "azure_ao_vivo.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("\n".join(linhas))


if __name__ == "__main__":
    main()
