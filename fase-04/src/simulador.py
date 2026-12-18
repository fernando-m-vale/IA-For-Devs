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

def consulta_salva(gravacao: str, excluir_origem: str | None = None) -> dict:
    """`excluir_origem`: descarta os conceitos com essa origem (variante de robustez da Etapa 5b, por
    exemplo "complemento (local: coração)" = "acelerado" + coração tratado como palpitação)."""
    d = json.load(open(RAIZ / "outputs" / "consultas" / gravacao / "relatorio.json", encoding="utf-8"))
    return {"gravacao": gravacao, "duracao_s": d["duracao_s"], "alertas": d["alertas"],
            "conceitos": [c for c in d["conceitos_paciente"] if c["cui"] and not c["negado"]
                          and c["origem"] != excluir_origem],
            "sentimento": d["sentimento"]["geral"]["sentimento"], "aviso": d["aviso"]}


def consulta_ao_vivo(gravacao: str, refazer_stt: bool = True) -> dict:
    """Roda de novo o pipeline da Etapa 3 (Azure STT + TA4H + sentimento + medidas vocais).
    Chaves só via .env (python-dotenv, em consultas_azure); erros mostram código e mensagem.
    `refazer_stt=False` usa a transcrição em cache (teste do caminho sem rede)."""
    import math

    import consultas as cs
    import consultas_azure as az
    roteiros = cs.ler_roteiros()
    # cronometra cada serviço e conta as unidades cobradas (a gravação em si não é cronometrada:
    # é a duração do áudio)
    tempos, unidades = {}, {"áudio (s)": 0.0, "registros TA4H": 0, "registros sentimento": 0}
    originais = {k: getattr(az, k) for k in ["transcrever", "saude", "sentimento", "converter"]}

    def cron(nome, f, conta=None):
        def g(*a, **k):
            t0 = time.perf_counter()
            r = f(*a, **k)
            tempos[nome] = tempos.get(nome, 0.0) + time.perf_counter() - t0
            if conta:
                conta(a, r)
            return r
        return g

    def conta_texto(chave):
        def c(a, r):
            unidades[chave] += sum(max(1, math.ceil(len(t) / 1000)) for t in a[0])
        return c

    az.AO_VIVO = refazer_stt
    az.converter = cron("conversão m4a -> wav (local)", originais["converter"])
    az.transcrever = cron("Speech to Text", originais["transcrever"])
    az.saude = cron("Text Analytics for Health", originais["saude"], conta_texto("registros TA4H"))
    az.sentimento = cron("sentimento", originais["sentimento"], conta_texto("registros sentimento"))
    t0 = time.perf_counter()
    try:
        r = cs.processar(gravacao, roteiros, refazer=refazer_stt)
    finally:
        az.AO_VIVO = False
        for k, f in originais.items():
            setattr(az, k, f)
    total = time.perf_counter() - t0
    unidades["áudio (s)"] = r["duracao_s"]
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
    medida = {"tempos_s": {k: round(v, 2) for k, v in tempos.items()}, "processamento_total_s": round(total, 2),
              "gravacao_s": round(r["duracao_s"], 1), "unidades": unidades, "transcricao_refeita": refazer_stt,
              "turnos_paciente": [t["transcricao"] for t in r["turnos"] if t["papel"] == "P"]}
    return {"gravacao": gravacao, "duracao_s": r["duracao_s"], "alertas": al, "ao_vivo": True, "medida": medida,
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
        dados = (consulta_ao_vivo(c["gravacao"]) if azure_ao_vivo
                 else consulta_salva(c["gravacao"], c.get("excluir_origem")))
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


# ================================================================ execução (simulador + fusão + agrupamento + fluxo)

@dataclass
class Plano:
    """Um paciente numa execução. No relógio comum T (h), o evento de tempo t do paciente acontece em
    T = offset_h + max(0, t - de_h): o que vem antes de `de_h` roda de uma vez em T = offset_h
    (aquecimento dos detectores) e o resto segue a velocidade. `ate_h` corta o fim."""
    nome: str
    cfg: dict
    offset_h: float = 0.0
    de_h: float = 0.0
    ate_h: float | None = None


def executar_varios(planos: list[Plano], velocidade: float = 0.0, velocidade_pendente: float | None = None,
                    fluxo=None, loja=None, azure_ao_vivo: bool = False, saida=None, verbose: bool = False,
                    parar_em: float | None = None, ao_passo_extra=None, ao_notificar=None) -> dict[str, dict]:
    """Roda vários pacientes integrados num relógio comum. Cada alerta da fusão passa pelo
    agrupamento (fusao.Agrupador); só os NOVOS abrem fluxo (notificação). `loja`: LojaPainel."""
    from fusao import Agrupador, Fusao
    sims = {p.nome: Simulador(p.nome, p.cfg, azure_ao_vivo) for p in planos}
    fus = Fusao()

    def status(a):
        s = fluxo.situacao(a["fluxo"])
        return s["status"], s.get("t_confirmacao")

    agr = Agrupador(status if fluxo is not None else None)
    um = len(planos) == 1
    fila = []
    for k, p in enumerate(planos):
        for i, e in enumerate(sims[p.nome].eventos_brutos):
            if p.ate_h is not None and e.t > p.ate_h:
                continue
            fila.append((p.offset_h + max(0.0, e.t - p.de_h), i, k, e))
    fila.sort(key=lambda x: (x[0], x[1], x[2]))
    rel = Relogio(velocidade, velocidade_pendente)
    res = {p.nome: {"paciente": p.nome, "eventos": [], "alertas": [], "estadia": sims[p.nome].estadia} for p in planos}

    def txt_relogio(T):
        if um:
            return (sims[planos[0].nome].estadia.intime + pd.Timedelta(hours=T - planos[0].offset_h
                                                                       + planos[0].de_h)).strftime("%Y-%m-%d %H:%M")
        return f"demonstração +{int(T)}h{int(round(60 * (T % 1))):02d}"

    def passo(T):
        if fluxo is not None:
            fluxo.marcar_relogio(T, txt_relogio(T))
            fluxo.verificar_prazos(T)
        if ao_passo_extra:
            ao_passo_extra(T)

    kw = {"ao_passo": passo}
    if fluxo is not None:
        kw.update(proximo_prazo=fluxo.proximo_prazo, pendente=lambda: bool(fluxo.pendentes()))
    for T, _, k, e in fila:
        if parar_em is not None and T > parar_em:
            break
        rel.avancar_ate(T, **kw)
        e.recebido_em = time.perf_counter()
        sims[e.paciente].detectar(e)
        novos = fus.processar(e)
        res[e.paciente]["eventos"].append(e)
        if loja is not None:
            loja.evento(e, T, fus.estado(e.paciente))
        for a in novos:
            a["T"] = T
            for _ in range(2):        # se o alerta anterior mudar de estado no meio, decide de novo
                dec, ant, motivo = agr.decidir(a, T)
                a.update(decisao=dec, motivo_decisao=motivo, referencia=ant["id"] if ant else None)
                if dec == "novo":
                    if fluxo is not None:
                        a["fluxo"] = fluxo.abrir(a)
                        if ao_notificar:
                            ao_notificar(a, T)
                    break
                a["fluxo"] = ant.get("fluxo")
                if dec == "registrado" or fluxo.anexar(ant["fluxo"], T, {"alerta": a["id"], "nivel": a["nivel"],
                                                                         "motivos": a["motivos"]}):
                    break
            agr.registrar(a)
            res[e.paciente]["alertas"].append(a)
            if loja is not None:
                loja.alerta(a)
            if verbose:
                print(f"[{txt_relogio(T)} | {e.paciente} t={a['t']:.2f} h] {a['decisao'].upper()}: "
                      f"{a['nivel'].upper()} — " + " | ".join(a["motivos"]) + f" ({a['motivo_decisao']})", flush=True)
    # depois do último evento, o relógio continua até não haver fluxo pendente (no máximo 6 h)
    if fluxo is not None and parar_em is None:
        fim = rel.t + 6
        while fluxo.pendentes() and rel.t < fim:
            prox = fluxo.proximo_prazo()
            rel.avancar_ate(min(fim, prox if prox is not None else fim) + 1e-6, **kw)
    for nome, r in res.items():
        r["estado_final"] = fus.estado(nome)
        r["fusao"] = fus
        r["notificados"] = [a for a in r["alertas"] if a.get("decisao", "novo") == "novo"]
        if saida:
            salvar_execucao(r, saida)
    return res


def executar(nome: str, cfg: dict, velocidade: float = 0.0, velocidade_pendente: float | None = None,
             fluxo=None, azure_ao_vivo: bool = False, saida=None, verbose: bool = False, loja=None) -> dict:
    """Um paciente integrado, relógio = horas da própria estadia."""
    plano = Plano(nome, cfg)
    if loja is not None:
        loja.iniciar([plano], f"paciente {nome}", str(velocidade), "")
    return executar_varios([plano], velocidade, velocidade_pendente, fluxo, loja, azure_ao_vivo, saida,
                           verbose)[nome]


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
    ap.add_argument("--painel", action="store_true", help="grava o estado para o painel (exige --fluxo)")
    args = ap.parse_args()
    if args.painel and not args.fluxo:
        ap.error("--painel exige --fluxo")
    cfg = ler_config()["pacientes"][args.paciente]
    fluxo = None
    if args.fluxo:
        from fluxo_alerta import FluxoAlerta
        fluxo = FluxoAlerta(args.banco, execucao=args.execucao or f"exec{int(time.time())}")
        print(f"fluxo de alerta: {args.banco} (execução {fluxo.execucao}, processo {os.getpid()})", flush=True)
    loja = None
    if args.painel:
        from painel_dados import LojaPainel
        loja = LojaPainel(args.banco, fluxo.execucao)
    res = executar(args.paciente, cfg, args.velocidade, args.velocidade_pendente, fluxo, args.azure_ao_vivo,
                   saida=None if args.execucao else SAIDA / "execucoes", verbose=True, loja=loja)
    print(f"{args.paciente}: {len(res['eventos'])} eventos, {len(res['notificados'])} alertas notificados "
          f"({len(res['alertas'])} da fusão); nível final {res['estado_final']['nivel']}")
    if fluxo is not None:
        for a in res["notificados"]:
            tr = fluxo.trilha(a["fluxo"])
            print(f"fluxo {a['fluxo']}: {tr['status']}")
            for x in tr["auditoria"]:
                print("   ", x)


if __name__ == "__main__":
    main()
