"""Simulador da Etapa 5: reproduz a estadia de um paciente integrado hora a hora e emite eventos
das quatro modalidades, já passados pelos detectores incrementais da Etapa 4.

Eventos (em ordem de tempo simulado, t = horas desde a entrada na UTI):
  - sinais vitais: uma por hora, com o que foi medido naquela hora (MIMIC-IV Demo, chartevents)
                   + saída do MonitorVitais (NEWS2, z robusto, Isolation Forest; nível da Etapa 5)
  - prescrição:    prescrições reais da internação (hosp/prescriptions) e as INSERIDAS pela
                   composição, avaliadas pelo MonitorPrescricoes (com o ajuste de flush/infusão)
  - consulta:      resultado salvo da Etapa 3 (outputs/consultas/<gravação>/relatorio.json), ou
                   o pipeline do Azure ao vivo com --azure-ao-vivo
  - vídeo:         resultado salvo da Etapa 2 (queda: outputs/relatorios/fall-01; fisioterapia:
                   previsões calibradas do REHAB24-6)

Velocidade: segundos simulados por segundo real (0 = o mais rápido possível). Com o fluxo de
alerta ligado, `velocidade_pendente` (mais lenta) vale enquanto houver alerta aguardando
confirmação, para dar tempo de confirmar de outro processo.

Uso: poetry run python src/simulador.py --paciente A [--velocidade 0] [--fluxo] [--azure-ao-vivo]
"""

import argparse
import json
import os
import sys
import time
from dataclasses import asdict, dataclass, field
from functools import lru_cache

import numpy as np
import pandas as pd

import anomalias as an
from eda_style import RAIZ

R = RAIZ / "data" / "raw" / "mimic-iv-demo"
PROC = RAIZ / "data" / "processed"
SAIDA = RAIZ / "outputs" / "fusao"
CONFIG = PROC / "pacientes_integrados.yaml"
LIMIARES = RAIZ / "outputs" / "anomalias" / "vitais_limiares.json"


@dataclass
class Evento:
    t: float                 # horas simuladas desde a entrada na UTI
    paciente: str
    modalidade: str          # "sinais vitais" | "prescrição" | "consulta" | "vídeo"
    tipo: str
    dados: dict
    origem: str
    relogio: str = ""        # data e hora simuladas (intime + t)
    id: str = ""
    recebido_em: float = field(default=0.0, repr=False)   # perf_counter() quando foi emitido

    def json(self) -> dict:
        d = asdict(self)
        d.pop("recebido_em")
        return d


# ================================================================ dados (com cache por processo)

def ler_config(caminho=CONFIG) -> dict:
    import yaml
    return yaml.safe_load(open(caminho, encoding="utf-8"))


@lru_cache(maxsize=1)
def vitais_mimic():
    from anomalias_vitais import carregar, horas_por_estadia
    med, stays = carregar()
    return horas_por_estadia(med), stays


@lru_cache(maxsize=1)
def prescricoes_mimic() -> pd.DataFrame:
    pr = pd.read_csv(R / "hosp/prescriptions.csv.gz", parse_dates=["starttime", "stoptime"],
                     usecols=["subject_id", "hadm_id", "pharmacy_id", "starttime", "stoptime", "drug_type", "drug",
                              "dose_val_rx", "dose_unit_rx", "route"])
    pr = pr[pr.drug_type == "MAIN"].copy()
    pr["dose"] = pd.to_numeric(pr.dose_val_rx, errors="coerce")
    pr = pr[pr.dose.notna() & (pr.dose > 0) & pr.dose_unit_rx.notna() & pr.route.notna()]
    return pr.sort_values(["starttime", "pharmacy_id"]).reset_index(drop=True)


@lru_cache(maxsize=1)
def modelos():
    import joblib
    lim = json.load(open(LIMIARES, encoding="utf-8"))
    limiares = an.Limiares(news2_nivel=lim["news2_nivel"], z=lim["z"], floresta=lim["floresta"])
    return limiares, joblib.load(PROC / "mimic_floresta.joblib"), joblib.load(PROC / "faixas_doses.joblib")


def estadia(stay_id: int) -> pd.Series:
    _, stays = vitais_mimic()
    return stays.set_index("stay_id").loc[stay_id]


def prescricoes_da_estadia(stay_id: int) -> pd.DataFrame:
    """Prescrições da internação que se sobrepõem à estadia. t_ini/t_fim em horas desde a entrada."""
    st = estadia(stay_id)
    pr = prescricoes_mimic()
    pr = pr[(pr.hadm_id == st.hadm_id) & (pr.starttime <= st.outtime)].copy()
    pr["t_ini"] = (pr.starttime - st.intime).dt.total_seconds() / 3600
    pr["t_fim"] = (pr.stoptime - st.intime).dt.total_seconds() / 3600
    return pr


# ================================================================ resultados salvos das Etapas 2 e 3

def consulta_salva(gravacao: str) -> dict:
    d = json.load(open(RAIZ / "outputs" / "consultas" / gravacao / "relatorio.json", encoding="utf-8"))
    return {"gravacao": gravacao, "duracao_s": d["duracao_s"], "alertas": d["alertas"],
            "conceitos": [c for c in d["conceitos_paciente"] if c["cui"] and not c["negado"]],
            "sentimento": d["sentimento"]["geral"]["sentimento"], "aviso": d["aviso"]}


def consulta_ao_vivo(gravacao: str, refazer_stt: bool = True) -> dict:
    """Roda de novo o pipeline da Etapa 3 (Azure STT + TA4H + sentimento + medidas vocais).
    Chaves só via .env (python-dotenv, em consultas_azure); erros mostram código e mensagem.
    `refazer_stt=False` usa a transcrição em cache (teste do caminho sem rede)."""
    import consultas as cs
    roteiros = cs.ler_roteiros()
    r = cs.processar(gravacao, roteiros, refazer=refazer_stt)
    res = {gravacao: r}
    # referência vocal (par "_normal" ou média das gravações normais): transcrições do cache
    for k in [gravacao + "_normal", "consulta_01_controle", "consulta_02_dispneia_normal", "consulta_03_fadiga_normal"]:
        if k != gravacao and k in cs.GRAVACOES and k not in res:
            res[k] = cs.processar(k, roteiros, refazer=False)
    _, ref = cs.referencia(gravacao, res)
    comp = cs.comparar(r["acustica"]["geral"], ref) if ref else None
    conc_p = [c for d in r["ta4h_paciente"] for c in cs.conceitos(d)]
    conc_c = [c for d in r["ta4h_pares"] for c in cs.conceitos(d)] + conc_p
    al = cs.alertas(conc_p, conc_c, comp)
    return {"gravacao": gravacao, "duracao_s": r["duracao_s"], "alertas": al, "ao_vivo": True,
            "conceitos": [{k: c[k] for k in ["texto", "categoria", "cui", "origem", "negado", "sitios"]}
                          for c in conc_p if c["cui"] and not c["negado"]],
            "sentimento": r["sentimento_geral"]["sentimento"]}


def queda_salva(video: str) -> dict:
    d = json.load(open(RAIZ / "outputs" / "relatorios" / video / "relatorio.json", encoding="utf-8"))
    a = d["alarmes"]
    sensores = [s for s, k in [("vídeo", "video_s"), ("acelerômetro", "acelerometro_s")] if a.get(k) is not None]
    # níveis da Etapa 2: "verificar" = um sensor; "urgente" = vídeo E acelerômetro
    return {"video": video, "sensores": sensores, "nivel_etapa2": "urgente" if len(sensores) == 2 else "verificar",
            "atraso_s": a["video_ou_acc_s"], "pico_acelerometro_g": d.get("pico_acelerometro_g"),
            "dataset": d["dataset"]}


def fisioterapia_salva(video: str) -> dict:
    p = pd.read_parquet(PROC / "rehab24_previsoes_calibradas.parquet")
    p = p[p.video_id == video]
    av = p[~p.calib & p.p_b.notna()]
    return {"video": video, "exercicio": int(p.exercise_id.iloc[0]), "repeticoes": len(p),
            "calibracao": int(p.calib.sum()), "avaliadas": len(av),
            "previstas_incorretas": int((av.p_b >= 0.5).sum()),
            "incorretas_fisioterapeuta": int((av.correctness == 0).sum()),
            "p_incorreta": [round(float(x), 3) for x in av.p_b]}


# ================================================================ eventos de um paciente integrado

def eventos_paciente(nome: str, cfg: dict, azure_ao_vivo: bool = False) -> tuple[list[Evento], pd.Series]:
    """Eventos BRUTOS (sem detectores), em ordem de tempo."""
    horas, _ = vitais_mimic()
    stay = int(cfg["estadia"]["stay_id"])
    st = estadia(stay)
    evs = []
    for h, med in sorted(horas[stay].items()):
        evs.append(Evento(float(h), nome, "sinais vitais", "medidas da hora", {"medidas": med},
                          f"MIMIC-IV Demo chartevents, stay {stay}"))

    pr = prescricoes_da_estadia(stay)
    for r in pr.itertuples():
        ativa_na_entrada = r.t_ini < 0
        if pd.notna(r.t_fim) and r.t_fim <= 0:
            tipo = "histórico (antes da UTI)"
        else:
            tipo = "ativa na entrada" if ativa_na_entrada else "nova"
        evs.append(Evento(max(0.0, float(r.t_ini)), nome, "prescrição", tipo,
                          {"drug": r.drug, "dose": float(r.dose), "unidade": r.dose_unit_rx, "via": r.route,
                           "t_ini": float(r.t_ini), "t_fim": None if pd.isna(r.t_fim) else float(r.t_fim),
                           "inserida": False, "pharmacy_id": int(r.pharmacy_id)},
                          "MIMIC-IV Demo hosp/prescriptions"))
    for k, x in enumerate(cfg.get("prescricoes_inseridas") or []):
        evs.append(Evento(float(x["hora"]), nome, "prescrição", "nova",
                          {"drug": x["drug"], "dose": float(x["dose"]), "unidade": x["unidade"], "via": x["via"],
                           "t_ini": float(x["hora"]), "t_fim": float(x["hora"]) + float(x.get("duracao_h", 504)),
                           "inserida": True, "pharmacy_id": -1 - k},
                          "INSERIDA pela composição (não existe no MIMIC)"))

    for c in cfg.get("consultas") or []:
        dados = consulta_ao_vivo(c["gravacao"]) if azure_ao_vivo else consulta_salva(c["gravacao"])
        # o resultado fica disponível ao fim da gravação
        evs.append(Evento(float(c["hora"]) + dados["duracao_s"] / 3600, nome, "consulta", "consulta gravada", dados,
                          ("Azure ao vivo: " if azure_ao_vivo else "Etapa 3 (salvo): ")
                          + f"outputs/consultas/{c['gravacao']}"))
    for v in cfg.get("videos") or []:
        if v["tipo"] == "queda":
            dados = queda_salva(v["fonte"])
            evs.append(Evento(float(v["hora"]) + dados["atraso_s"] / 3600, nome, "vídeo", "queda", dados,
                              f"Etapa 2 (salvo): outputs/relatorios/{v['fonte']}"))
        else:
            dados = fisioterapia_salva(v["fonte"])
            evs.append(Evento(float(v["hora"]), nome, "vídeo", "fisioterapia", dados,
                              f"Etapa 2 (salvo): previsões calibradas, vídeo {v['fonte']}"))
    ordem = {"prescrição": 0, "sinais vitais": 1, "consulta": 2, "vídeo": 3}
    if cfg.get("ate_h") is not None:
        evs = [e for e in evs if e.t <= float(cfg["ate_h"])]
    evs.sort(key=lambda e: (e.t, ordem[e.modalidade]))
    for i, e in enumerate(evs):
        e.id = f"{nome}-{i:04d}"
        e.relogio = (st.intime + pd.Timedelta(hours=e.t)).strftime("%Y-%m-%d %H:%M")
    return evs, st


class Simulador:
    """Emite os eventos de um paciente integrado com os detectores incrementais da Etapa 4."""

    def __init__(self, nome: str, cfg: dict, azure_ao_vivo: bool = False):
        self.nome, self.cfg = nome, cfg
        self.eventos_brutos, self.estadia = eventos_paciente(nome, cfg, azure_ao_vivo)
        limiares, floresta, faixas = modelos()
        self.mon_vitais = an.MonitorVitais(limiares, floresta)
        self.mon_rx = an.MonitorPrescricoes(faixas)

    def detectar(self, e: Evento) -> Evento:
        if e.modalidade == "sinais vitais":
            r = self.mon_vitais.atualizar(e.t, e.dados["medidas"])
            e.dados["deteccao"] = {k: r[k] for k in ["news2", "nivel", "componentes", "zmax", "sinal_z", "floresta",
                                                     "estado", "nivel_vitais", "spo2", "spo2_alterada"]}
            e.dados["deteccao"]["zmax"] = None if not np.isfinite(r["zmax"]) else float(r["zmax"])
        elif e.modalidade == "prescrição":
            d = e.dados
            r = self.mon_rx.avaliar(self.nome, d["drug"], d["unidade"], d["via"], d["dose"])
            d["deteccao"] = {"alertas": r["alertas"], "sinalizada": r["sinalizada"], "excluida": r["excluida"]}
        return e

    def eventos(self):
        for e in self.eventos_brutos:
            e.recebido_em = time.perf_counter()
            yield self.detectar(e)


# ================================================================ relógio simulado

class Relogio:
    """t simulado (h). avancar_ate(t) espera em tempo real conforme a velocidade (segundos
    simulados por segundo real) e chama ao_passo(t) a cada passo; com velocidade 0 só chama
    ao_passo nos prazos pedidos por proximo_prazo() (escalonamento) e no destino."""

    def __init__(self, velocidade: float = 0.0, velocidade_pendente: float | None = None, passo_real_s: float = 0.25):
        self.t, self.vel, self.vel_pend, self.passo = 0.0, velocidade, velocidade_pendente, passo_real_s

    def avancar_ate(self, alvo: float, ao_passo=None, proximo_prazo=None, pendente=None):
        while self.t < alvo:
            pend = bool(pendente and pendente())
            vel = self.vel_pend if (pend and self.vel_pend) else self.vel
            if vel <= 0:
                prox = proximo_prazo() if proximo_prazo else None
                self.t = prox if (prox is not None and self.t < prox < alvo) else alvo
            else:
                time.sleep(self.passo)
                self.t = min(alvo, self.t + self.passo * vel / 3600)
            if ao_passo:
                ao_passo(self.t)


# ================================================================ execução (simulador + fusão + fluxo)

def executar(nome: str, cfg: dict, velocidade: float = 0.0, velocidade_pendente: float | None = None,
             fluxo=None, azure_ao_vivo: bool = False, saida=None, verbose: bool = False) -> dict:
    """Roda um paciente integrado. `fluxo`: FluxoAlerta (ou None); cada alerta da fusão abre um fluxo."""
    from fusao import Fusao
    sim = Simulador(nome, cfg, azure_ao_vivo)
    fus = Fusao()
    rel = Relogio(velocidade, velocidade_pendente)
    linha, alertas = [], []

    def passo(t):
        if fluxo is not None:
            fluxo.marcar_relogio(t, (sim.estadia.intime + pd.Timedelta(hours=t)).strftime("%Y-%m-%d %H:%M"))
            fluxo.verificar_prazos(t)

    kw = {}
    if fluxo is not None:
        kw = {"ao_passo": passo, "proximo_prazo": fluxo.proximo_prazo, "pendente": lambda: bool(fluxo.pendentes())}
    for e in sim.eventos():
        rel.avancar_ate(e.t, **kw)
        novos = fus.processar(e)
        linha.append(e)
        for a in novos:
            if fluxo is not None:
                a["fluxo"] = fluxo.abrir(a)
            alertas.append(a)
            if verbose:
                print(f"[{e.relogio} | t={a['t']:.2f} h] ALERTA {a['nivel'].upper()} ({nome}): "
                      + " | ".join(a["motivos"]), flush=True)
    # depois do último evento, o relógio continua até não haver fluxo pendente (no máximo 6 h)
    if fluxo is not None:
        fim = rel.t + 6
        while fluxo.pendentes() and rel.t < fim:
            prox = fluxo.proximo_prazo()
            rel.avancar_ate(min(fim, prox if prox is not None else fim) + 1e-6, **kw)
    res = {"paciente": nome, "eventos": linha, "alertas": alertas, "estado_final": fus.estado(nome),
           "fusao": fus, "estadia": sim.estadia}
    if saida:
        salvar_execucao(res, saida)
    return res


def salvar_execucao(res: dict, saida) -> None:
    saida.mkdir(parents=True, exist_ok=True)
    nome = res["paciente"]
    with open(saida / f"eventos_{nome}.jsonl", "w", encoding="utf-8") as f:
        for e in res["eventos"]:
            f.write(json.dumps(e.json(), ensure_ascii=False, default=_js) + "\n")
    json.dump({"alertas": res["alertas"], "estado_final": res["estado_final"]},
              open(saida / f"alertas_{nome}.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=_js)


def _js(x):
    if isinstance(x, (np.integer,)):
        return int(x)
    if isinstance(x, (np.floating,)):
        return None if not np.isfinite(x) else float(x)
    if isinstance(x, (np.bool_,)):
        return bool(x)
    if isinstance(x, (set, tuple)):
        return list(x)
    return str(x)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--paciente", required=True, choices=["A", "B", "C", "D"])
    ap.add_argument("--velocidade", type=float, default=0.0, help="segundos simulados por segundo real (0 = máximo)")
    ap.add_argument("--velocidade-pendente", type=float, default=None,
                    help="velocidade enquanto houver alerta aguardando confirmação")
    ap.add_argument("--fluxo", action="store_true", help="abre o fluxo de alerta (LangGraph + SQLite) a cada alerta")
    ap.add_argument("--banco", default=str(PROC / "fluxo_alertas.sqlite"))
    ap.add_argument("--execucao", default=None, help="identificador da execução (prefixo dos fluxos)")
    ap.add_argument("--azure-ao-vivo", action="store_true", help="roda o pipeline da Etapa 3 no Azure em vez do salvo")
    args = ap.parse_args()
    cfg = ler_config()["pacientes"][args.paciente]
    fluxo = None
    if args.fluxo:
        from fluxo_alerta import FluxoAlerta
        fluxo = FluxoAlerta(args.banco, execucao=args.execucao or f"exec{int(time.time())}")
        print(f"fluxo de alerta: {args.banco} (execução {fluxo.execucao}, processo {os.getpid()})", flush=True)
    res = executar(args.paciente, cfg, args.velocidade, args.velocidade_pendente, fluxo, args.azure_ao_vivo,
                   saida=SAIDA / "execucoes", verbose=True)
    print(f"{args.paciente}: {len(res['eventos'])} eventos, {len(res['alertas'])} alertas; nível final "
          f"{res['estado_final']['nivel']}")
    if fluxo is not None:
        for a in res["alertas"]:
            tr = fluxo.trilha(a["fluxo"])
            print(f"fluxo {a['fluxo']}: {tr['status']}")
            for x in tr["auditoria"]:
                print("   ", x)


if __name__ == "__main__":
    main()
