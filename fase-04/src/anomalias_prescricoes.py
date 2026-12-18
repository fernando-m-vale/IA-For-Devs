"""Anomalias em prescrições (MIMIC-IV Demo, hosp/prescriptions).

- Faixa típica de dose por (medicamento, unidade, via), aprendida nos pacientes de referência
  (treino + validação da separação por paciente de src/anomalias_vitais.py).
- Regras causais (src/anomalias.py, MonitorPrescricoes): dose fora da faixa; mudança >= 3x vs. a
  dose anterior do mesmo paciente; suspeita de casa decimal (~10x ou ~0,1x).
- Avaliação nos pacientes de teste: erros injetados (10x, 0,1x, 3x) em prescrições reais; recall
  por tipo e regra; taxa de sinalização nas prescrições originais, com amostra para revisão.

Saídas: outputs/anomalias/prescricoes*.{md,csv}. Uso: poetry run python src/anomalias_prescricoes.py
"""

import sys

import numpy as np
import pandas as pd

import anomalias as an
from anomalias_vitais import R, SAIDA, separar
from eda_style import md_tabela

ERROS = {"10x": 10.0, "0,1x": 0.1, "3x": 3.0}
AMOSTRA = 25
SEMENTE = 0


def carregar() -> pd.DataFrame:
    pr = pd.read_csv(R / "hosp/prescriptions.csv.gz", parse_dates=["starttime"],
                     usecols=["subject_id", "hadm_id", "pharmacy_id", "starttime", "drug_type", "drug",
                              "dose_val_rx", "dose_unit_rx", "route", "doses_per_24_hrs", "prod_strength"])
    n0 = len(pr)
    pr = pr[pr.drug_type == "MAIN"].copy()
    pr["dose"] = pd.to_numeric(pr.dose_val_rx, errors="coerce")
    ok = pr.dose.notna() & (pr.dose > 0) & pr.dose_unit_rx.notna() & pr.route.notna()
    print(f"prescrições: {n0} no total, {len(pr)} MAIN, {ok.sum()} com dose numérica > 0, unidade e via")
    pr = pr[ok].sort_values(["starttime", "pharmacy_id"]).reset_index(drop=True)
    pr["chave"] = [an.chave_rx(d, u, v) for d, u, v in zip(pr.drug, pr.dose_unit_rx, pr.route)]
    return pr


def rodar(pr: pd.DataFrame, faixas: dict, injecoes: dict | None = None, excluir: bool = True) -> list[dict]:
    """Processa as prescrições em ordem de tempo. `injecoes`: {índice: fator} = avalia a prescrição
    com a dose multiplicada, SEM registrá-la como dose anterior (as demais seguem reais).
    `excluir`: aplica o ajuste da Etapa 5 (flush e infusão contínua fora das regras)."""
    mon = an.MonitorPrescricoes(faixas, excluir=excluir)
    out = []
    for i, r in enumerate(pr.itertuples()):
        if injecoes and i in injecoes:
            for fator in injecoes[i]:
                res = mon.avaliar(r.subject_id, r.drug, r.dose_unit_rx, r.route, r.dose * fator, registrar=False)
                out.append({"i": i, "fator": fator, **res})
        res = mon.avaliar(r.subject_id, r.drug, r.dose_unit_rx, r.route, r.dose)
        out.append({"i": i, "fator": 1.0, **res})
    return out


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    SAIDA.mkdir(parents=True, exist_ok=True)
    pr = carregar()
    stays = pd.read_csv(R / "icu/icustays.csv.gz")
    grupo_stay = separar(stays)
    pac_grupo = dict(zip(stays.subject_id, [grupo_stay[s] for s in stays.stay_id]))
    pr["grupo"] = pr.subject_id.map(pac_grupo).fillna("treino")
    ref = pr[pr.grupo != "teste"]
    faixas = an.faixas_tipicas(ref.chave, ref.dose.values)
    teste = pr[pr.grupo == "teste"].reset_index(drop=True)
    coberta = teste.chave.isin(faixas)
    print(f"faixas: {len(faixas)} (medicamento, unidade, via) com >= 10 prescrições de referência; "
          f"teste: {len(teste)} prescrições, {coberta.mean():.0%} com faixa")

    # avaliação: todas as prescrições de teste são avaliadas na ordem real; cada uma também é
    # avaliada com cada erro injetado (sem alterar o histórico)
    inj = {i: list(ERROS.values()) for i in range(len(teste))}
    import joblib
    PROC = SAIDA.parents[1] / "data" / "processed"
    joblib.dump(faixas, PROC / "faixas_doses.joblib")
    res_dep = pd.DataFrame(rodar(teste, faixas, inj, excluir=True))
    res = pd.DataFrame(rodar(teste, faixas, inj, excluir=False))
    res["regras"] = res.alertas.map(lambda a: sorted({x["regra"] for x in a}))
    res_dep["regras"] = res_dep.alertas.map(lambda a: sorted({x["regra"] for x in a}))
    vistos, tem_ant = set(), []
    for r in teste.itertuples():
        k = (r.subject_id, r.chave)
        tem_ant.append(k in vistos)
        vistos.add(k)
    teste["tem_anterior"] = tem_ant
    res["tem_anterior"] = res.i.map(teste.tem_anterior)
    res["coberta"] = res.i.map(coberta)
    nome_erro = {v: k for k, v in ERROS.items()}

    excl = res_dep[res_dep.fator == 1.0].set_index("i").excluida
    teste["excluida"] = teste.index.map(excl)
    res["excluida"] = res.i.map(excl)
    res_dep["coberta"], res_dep["tem_anterior"] = res.coberta.values, res.tem_anterior.values

    def tab_recall(res):
        linhas = []
        for fator, nome in nome_erro.items():
            g = res[res.fator == fator]
            for escopo, gg in [("todas", g), ("com faixa típica", g[g.coberta]), ("com dose anterior", g[g.tem_anterior]),
                               ("fora de flush/infusão", g[g.excluida.isna()])]:
                d = {"erro": nome, "escopo": escopo, "n": len(gg), "recall": gg.sinalizada.mean()}
                for regra in ["fora da faixa", "mudança ≥3x", "casa decimal"]:
                    d[regra] = gg.regras.map(lambda rr, regra=regra: regra in rr).mean()
                linhas.append(d)
        return pd.DataFrame(linhas)

    def taxa(res, versao):
        o = res[res.fator == 1.0]
        d = {"versão": versao, "prescrições avaliadas": int(o.excluida.isna().sum()) if versao.startswith("depois")
             else len(o), "fora das regras (flush/infusão)": int(o.excluida.notna().sum()) if versao.startswith("depois")
             else 0, "sinalizadas": int(o.sinalizada.sum()), "% das originais": 100 * o.sinalizada.mean()}
        for regra in ["fora da faixa", "mudança ≥3x", "casa decimal"]:
            d[f"% {regra}"] = 100 * o.regras.map(lambda rr, regra=regra: regra in rr).mean()
        return d

    antes_depois = pd.DataFrame([taxa(res, "antes (Etapa 4)"), taxa(res_dep, "depois (ajuste pós-hoc)")])
    tab_dep = tab_recall(res_dep)
    tab_dep.to_csv(SAIDA / "prescricoes_recall_ajuste.csv", index=False)
    antes_depois.to_csv(SAIDA / "prescricoes_antes_depois.csv", index=False)
    print(antes_depois.round(2).to_string(index=False))
    print(tab_dep.round(3).to_string(index=False))

    linhas = []
    for fator, nome in nome_erro.items():
        g = res[res.fator == fator]
        for escopo, gg in [("todas", g), ("com faixa típica", g[g.coberta]), ("com dose anterior", g[g.tem_anterior])]:
            d = {"erro": nome, "escopo": escopo, "n": len(gg), "recall": gg.sinalizada.mean()}
            for regra in ["fora da faixa", "mudança ≥3x", "casa decimal"]:
                d[regra] = gg.regras.map(lambda rr, regra=regra: regra in rr).mean()
            linhas.append(d)
    tab = pd.DataFrame(linhas)

    orig = res[res.fator == 1.0].copy()
    fa = {"prescrições originais (teste)": len(orig), "sinalizadas": int(orig.sinalizada.sum()),
          "% sinalizadas": 100 * orig.sinalizada.mean()}
    for regra in ["fora da faixa", "mudança ≥3x", "casa decimal"]:
        fa[f"% {regra}"] = 100 * orig.regras.map(lambda rr, regra=regra: regra in rr).mean()
    sinal = orig[orig.sinalizada].drop(columns=["chave", "tem_anterior", "excluida"]).merge(
        teste.drop(columns=["chave", "tem_anterior"]), left_on="i", right_index=True)
    sinal["motivos"] = sinal.alertas.map(lambda a: " | ".join(f"{x['regra']}: {x['motivo']}" for x in a))
    por_med = sinal.groupby("drug").size().sort_values(ascending=False).head(12)
    amostra = sinal.sample(min(AMOSTRA, len(sinal)), random_state=SEMENTE).sort_values(["subject_id", "starttime"])
    cols = ["subject_id", "starttime", "drug", "dose_val_rx", "dose_unit_rx", "route", "doses_per_24_hrs", "motivos",
            "excluida"]
    amostra[cols].to_csv(SAIDA / "prescricoes_amostra_revisao.csv", index=False)
    tab.to_csv(SAIDA / "prescricoes_recall.csv", index=False)

    # exemplos de injeções sinalizadas
    ex = []
    for fator, nome in nome_erro.items():
        g = res[(res.fator == fator) & res.sinalizada].drop(columns=["chave", "tem_anterior", "excluida"]).merge(
            teste, left_on="i", right_index=True)
        for r in g.sample(min(2, len(g)), random_state=SEMENTE).itertuples():
            ex.append({"erro": nome, "medicamento": r.drug, "dose real": f"{r.dose:g} {r.dose_unit_rx}",
                       "dose injetada": f"{r.dose * fator:g} {r.dose_unit_rx}", "via": r.route,
                       "alertas": " | ".join(f"{x['regra']} ({x['nível']}): {x['motivo']}" for x in r.alertas)})
    ex = pd.DataFrame(ex)
    print(tab.round(3).to_string(index=False))
    print(fa)
    print(por_med)

    partes = [
        "# Anomalias em prescrições (MIMIC-IV Demo)",
        "Gerado por `src/anomalias_prescricoes.py`. Só prescrições `MAIN` (sem diluentes) com dose numérica "
        "> 0, unidade e via. Faixa típica por (medicamento, unidade, via) = percentis 2,5–97,5 das doses dos "
        "pacientes de referência (treino + validação), para grupos com ≥ 10 prescrições; alerta fora de "
        "[p2,5 ÷ 2; p97,5 × 2]. Mudança ≥ 3x contra a dose anterior do mesmo paciente (mesmo medicamento, "
        "unidade e via), exceto insulina (escala móvel). Casa decimal: razão entre 8 e 12,5 (ou o inverso) "
        "contra a dose anterior, ou contra a mediana do medicamento quando também fora da faixa.",
        f"Pacientes de teste: {teste.subject_id.nunique()}; {len(teste)} prescrições; {len(faixas)} faixas "
        f"típicas; {coberta.mean():.0%} das prescrições de teste têm faixa e "
        f"{np.mean(tem_ant):.0%} têm dose anterior do mesmo medicamento.",
        "## Recall dos erros injetados (cada prescrição de teste avaliada com a dose multiplicada)",
        md_tabela(tab, floatfmt=".2f"),
        "## Sinalizações nas prescrições originais (falsos alarmes, limite superior)",
        md_tabela(pd.DataFrame([fa]), floatfmt=".1f"),
        "Medicamentos mais sinalizados:",
        md_tabela(por_med.to_frame("sinalizações"), index=True),
        f"Amostra de {len(amostra)} sinalizações para revisão: `prescricoes_amostra_revisao.csv`.",
        md_tabela(amostra[cols].assign(starttime=amostra.starttime.dt.strftime("%Y-%m-%d %H:%M"))),
        "## Exemplos de erros injetados sinalizados",
        md_tabela(ex),
        "## Ajuste da Etapa 5 (pós-hoc): flush e infusão contínua fora das regras",
        "Decidido DEPOIS de revisar a amostra acima (10 de 25 sinalizações eram flush de soro e 5 eram "
        "infusões `IV DRIP`, cujo campo de dose é o conteúdo da bolsa). Por ter sido escolhido olhando estes "
        "mesmos pacientes de teste, a queda da taxa é otimista. Coluna `excluida` da amostra: o que o ajuste "
        "tira. Infusões contínuas deveriam ser checadas pela TAXA (`inputevents`), o que fica fora daqui.",
        md_tabela(antes_depois, floatfmt=".1f"),
        "Recall dos erros injetados depois do ajuste (erros injetados em flush/infusão deixam de ser "
        "checados; o escopo `fora de flush/infusão` mostra o recall onde a regra continua valendo):",
        md_tabela(tab_dep, floatfmt=".2f"),
    ]
    (SAIDA / "prescricoes.md").write_text("\n\n".join(partes) + "\n", encoding="utf-8")
    return tab, fa, amostra, antes_depois


if __name__ == "__main__":
    main()
