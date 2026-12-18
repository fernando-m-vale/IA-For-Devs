"""Detectores de anomalias CAUSAIS e incrementais (reutilizáveis no simulador da Etapa 5).

Cada detector recebe uma hora (ou uma prescrição) de cada vez e só usa o que já viu.

Sinais vitais, por estadia (uma instância de MonitorVitais por estadia):
  - news2():          escore NEWS2 (faixas oficiais, escala 1 de SpO2) e nível baixo/médio/alto
  - ZRobusto:         desvio do próprio paciente (mediana/MAD de uma janela móvel de 24 h)
  - FlorestaIsolamento: Isolation Forest populacional (treinado fora; aqui só pontua)
  - MonitorVitais:    junta as três camadas; alarme = SUBIDA de estado (borda), não cada hora

Prescrições (uma instância de MonitorPrescricoes para o serviço inteiro):
  - dose fora da faixa típica do medicamento (por unidade e via)
  - mudança >= 3x em relação à dose anterior do mesmo paciente (mesmo medicamento, unidade e via)
  - suspeita de erro de casa decimal (razão ~10x ou ~0,1x)
"""

from collections import deque
from dataclasses import dataclass, field

import numpy as np

VITAIS = ["FC", "FR", "SpO2", "PAS", "PAD", "PAM", "Temp"]

# ================================================================ NEWS2


def _faixa(x, cortes, pontos):
    """cortes crescentes (limites superiores inclusivos); pontos tem len(cortes)+1 itens."""
    for c, p in zip(cortes, pontos):
        if x <= c:
            return p
    return pontos[-1]


def news2(fr=None, spo2=None, o2=None, pas=None, fc=None, alerta=None, temp=None) -> dict:
    """NEWS2 (Royal College of Physicians, 2017), escala 1 de SpO2. Parâmetro ausente = 0 pontos
    (e entra em 'ausentes'). Nível: baixo (0-4), médio (5-6 ou 3 num parâmetro), alto (>= 7)."""
    comp = {}
    if fr is not None:
        comp["FR"] = _faixa(round(fr), [8, 11, 20, 24], [3, 1, 0, 2, 3])
    if spo2 is not None:
        comp["SpO2"] = _faixa(round(spo2), [91, 93, 95], [3, 2, 1, 0])
    if o2 is not None:
        comp["O2"] = 2 if o2 else 0
    if pas is not None:
        comp["PAS"] = _faixa(round(pas), [90, 100, 110, 219], [3, 2, 1, 0, 3])
    if fc is not None:
        comp["FC"] = _faixa(round(fc), [40, 50, 90, 110, 130], [3, 1, 0, 1, 2, 3])
    if alerta is not None:
        comp["consciência"] = 0 if alerta else 3
    if temp is not None:
        comp["Temp"] = _faixa(round(temp, 1), [35.0, 36.0, 38.0, 39.0], [3, 1, 0, 1, 2])
    total = sum(comp.values())
    nivel = "alto" if total >= 7 else ("médio" if total >= 5 or 3 in comp.values() else "baixo")
    ausentes = [k for k in ["FR", "SpO2", "O2", "PAS", "FC", "consciência", "Temp"] if k not in comp]
    return {"escore": total, "nivel": nivel, "componentes": comp, "ausentes": ausentes}


NIVEL_ORD = {"baixo": 0, "médio": 1, "alto": 2}

# ================================================================ z-score robusto do próprio paciente

# piso do desvio robusto (unidades do sinal): evita z enorme quando o sinal ficou quase constante
PISO_MAD = {"FC": 3.0, "FR": 1.5, "SpO2": 1.0, "PAS": 5.0, "PAD": 3.0, "PAM": 4.0, "Temp": 0.2}


@dataclass
class ZRobusto:
    """z = (x - mediana) / max(1,4826*MAD, piso), contra as medidas das últimas `janela_h` horas
    do mesmo paciente (sem a hora atual). Só pontua com pelo menos `min_obs` medidas na janela."""
    janela_h: float = 24.0
    min_obs: int = 12
    sinais: tuple = ("FC", "FR", "SpO2", "PAS", "PAM", "Temp")
    hist: dict = field(default_factory=dict)

    def atualizar(self, t: float, medidas: dict) -> dict:
        """medidas: só os sinais MEDIDOS nesta hora. Devolve {sinal: z} dos que tinham referência."""
        zs = {}
        for s in self.sinais:
            h = self.hist.setdefault(s, deque())
            while h and h[0][0] <= t - self.janela_h:
                h.popleft()
            x = medidas.get(s)
            if x is None or not np.isfinite(x):
                continue
            if len(h) >= self.min_obs:
                v = np.fromiter((b for _, b in h), float)
                med = np.median(v)
                d = max(1.4826 * np.median(np.abs(v - med)), PISO_MAD[s])
                zs[s] = (x - med) / d
            h.append((t, x))
        return zs


# ================================================================ Isolation Forest

class FlorestaIsolamento:
    """Isolation Forest sobre os 7 sinais (último valor conhecido, com validade limitada).
    Treinado em estadias de treino; na monitoração só pontua a hora atual (sem estado)."""

    def __init__(self, n_arvores: int = 200, semente: int = 0):
        from sklearn.ensemble import IsolationForest
        self.modelo = IsolationForest(n_estimators=n_arvores, random_state=semente)
        self.mediana = None

    def treinar(self, X: np.ndarray):
        self.mediana = np.nanmedian(X, axis=0)
        self.modelo.fit(self._imputar(X))
        return self

    def _imputar(self, X):
        X = np.array(X, dtype=float, copy=True)
        i = np.where(~np.isfinite(X))
        X[i] = self.mediana[i[1]]
        return X

    def pontuar(self, X: np.ndarray) -> np.ndarray:
        """Quanto maior, mais anômalo (= -score_samples)."""
        return -self.modelo.score_samples(self._imputar(np.atleast_2d(X)))


# ================================================================ monitor de uma estadia

VALIDADE_H = {"FC": 4, "FR": 4, "SpO2": 4, "PAS": 4, "PAD": 4, "PAM": 4, "Temp": 8, "alerta": 8, "o2": 12}


@dataclass
class Limiares:
    news2_nivel: str = "médio"      # alarme quando o nível SOBE para este ou acima
    z: float = 4.0                  # alarme quando max|z| >= z
    floresta: float | None = None   # alarme quando a pontuação >= limiar


class MonitorVitais:
    """Processa uma estadia hora a hora. Em cada hora, `atualizar` recebe só o que foi medido
    naquela hora e devolve o estado das camadas e os alarmes (bordas de subida)."""

    def __init__(self, limiares: Limiares, floresta: FlorestaIsolamento | None = None):
        self.lim, self.floresta = limiares, floresta
        self.z = ZRobusto()
        self.ultimo: dict = {}
        self.estado_ant = {"NEWS2": 0, "z": False, "IF": False, "2 camadas": False}

    def _vigente(self, t: float, k: str):
        if k not in self.ultimo:
            return None
        tk, v = self.ultimo[k]
        return v if t - tk <= VALIDADE_H[k] else None

    def atualizar(self, t: float, medidas: dict) -> dict:
        for k, v in medidas.items():
            if v is not None and (isinstance(v, bool) or np.isfinite(v)):
                self.ultimo[k] = (t, v)
        g = {k: self._vigente(t, k) for k in VITAIS + ["alerta", "o2"]}
        n2 = news2(fr=g["FR"], spo2=g["SpO2"], o2=g["o2"], pas=g["PAS"], fc=g["FC"], alerta=g["alerta"],
                   temp=g["Temp"])
        zs = self.z.atualizar(t, {k: medidas[k] for k in VITAIS if medidas.get(k) is not None})
        zmax = max((abs(v) for v in zs.values()), default=np.nan)
        pont = np.nan
        if self.floresta is not None:
            x = np.array([[np.nan if g[k] is None else g[k] for k in VITAIS]])
            pont = float(self.floresta.pontuar(x)[0])
        nivel = NIVEL_ORD[n2["nivel"]]
        est = {
            "NEWS2": nivel if nivel >= NIVEL_ORD[self.lim.news2_nivel] else 0,
            "z": bool(np.isfinite(zmax) and zmax >= self.lim.z),
            "IF": bool(self.lim.floresta is not None and np.isfinite(pont) and pont >= self.lim.floresta),
        }
        est["2 camadas"] = sum([est["NEWS2"] > 0, est["z"], est["IF"]]) >= 2
        alarmes = {
            "NEWS2": est["NEWS2"] > self.estado_ant["NEWS2"],
            "z": est["z"] and not self.estado_ant["z"],
            "IF": est["IF"] and not self.estado_ant["IF"],
            "2 camadas": est["2 camadas"] and not self.estado_ant["2 camadas"],
        }
        alarmes["qualquer"] = alarmes["NEWS2"] or alarmes["z"] or alarmes["IF"]
        self.estado_ant = est
        spo2 = g["SpO2"]
        spo2_alterada = bool((spo2 is not None and n2["componentes"].get("SpO2", 0) == 3)
                             or (est["z"] and zs.get("SpO2") is not None and abs(zs["SpO2"]) >= self.lim.z))
        motivo_z = max(zs, key=lambda k: abs(zs[k])) if zs else None
        return {"t": t, "news2": n2["escore"], "nivel": n2["nivel"], "componentes": n2["componentes"],
                "ausentes": n2["ausentes"], "z": zs, "zmax": zmax, "sinal_z": motivo_z,
                "floresta": pont, "estado": est, "alarmes": alarmes, "nivel_vitais": nivel_vitais(est),
                "spo2": spo2, "spo2_alterada": spo2_alterada}


def nivel_vitais(estado: dict) -> str:
    """Ajuste registrado na Etapa 5 (pós-hoc em relação à Etapa 4): o critério de ALERTA de sinais
    vitais é o estado "2 camadas" (melhor recall acima do acaso com ~1 falso alarme/paciente-dia);
    uma camada só vira "observação"."""
    if estado["2 camadas"]:
        return "alerta"
    if estado["NEWS2"] > 0 or estado["z"] or estado["IF"]:
        return "observação"
    return "nenhum"


# ================================================================ prescrições

ESCALA_MOVEL = ("insulin",)   # dose ajustada por glicemia a cada aplicação: fora da regra de 3x
DECIMAL = (8.0, 12.5)          # razão compatível com erro de casa decimal (10x ou 0,1x)


VIAS_INFUSAO = ("IV DRIP",)    # infusão contínua: o campo de dose é o conteúdo da bolsa, não a taxa


def excluida_rx(drug: str, via: str) -> str | None:
    """Ajuste registrado na Etapa 5 (pós-hoc, decidido DEPOIS de revisar a amostra da Etapa 4):
    flush (volume de lavagem de cateter) e infusão contínua ficam fora das regras de dose."""
    if "flush" in str(drug).lower():
        return "flush"
    if str(via).strip().upper() in VIAS_INFUSAO:
        return "infusão contínua"
    return None


def chave_rx(drug: str, unidade: str, via: str) -> tuple:
    return (str(drug).strip().lower(), str(unidade).strip(), str(via).strip())


def _decimal(r: float) -> bool:
    return DECIMAL[0] <= r <= DECIMAL[1] or 1 / DECIMAL[1] <= r <= 1 / DECIMAL[0]


@dataclass
class FaixaDose:
    p_baixo: float
    p_alto: float
    mediana: float
    n: int

    def limites(self, margem: float) -> tuple[float, float]:
        return self.p_baixo / margem, self.p_alto * margem


def faixas_tipicas(chaves, doses, min_n: int = 10, q=(0.025, 0.975)) -> dict:
    """Faixa típica por (medicamento, unidade, via): percentis 2,5 e 97,5 das doses de referência."""
    import pandas as pd
    d = pd.DataFrame({"k": list(chaves), "dose": doses})
    out = {}
    for k, g in d.groupby("k"):
        if len(g) >= min_n:
            out[k] = FaixaDose(float(g.dose.quantile(q[0])), float(g.dose.quantile(q[1])),
                               float(g.dose.median()), len(g))
    return out


class MonitorPrescricoes:
    """Avalia cada prescrição nova, na ordem do tempo, contra a faixa típica e o histórico do
    próprio paciente (só prescrições anteriores)."""

    def __init__(self, faixas: dict, margem: float = 2.0, fator_mudanca: float = 3.0, excluir: bool = True):
        self.faixas, self.margem, self.fator, self.excluir = faixas, margem, fator_mudanca, excluir
        self.anterior: dict = {}

    def avaliar(self, paciente, drug: str, unidade: str, via: str, dose: float, registrar: bool = True) -> dict:
        k = chave_rx(drug, unidade, via)
        motivo = excluida_rx(drug, via) if self.excluir else None
        if motivo:
            return {"chave": k, "alertas": [], "sinalizada": False, "excluida": motivo}
        alertas = []
        fx = self.faixas.get(k)
        if fx is not None:
            lo, hi = fx.limites(self.margem)
            if dose < lo or dose > hi:
                alertas.append({"regra": "fora da faixa", "nível": "médio",
                                "motivo": f"{dose:g} {unidade} fora de {lo:g}–{hi:g} (faixa típica "
                                          f"{fx.p_baixo:g}–{fx.p_alto:g}, n={fx.n})"})
        ant = self.anterior.get((paciente, k))
        if ant is not None and ant > 0:
            r = dose / ant
            if _decimal(r):
                alertas.append({"regra": "casa decimal", "nível": "alto",
                                "motivo": f"{dose:g} vs dose anterior {ant:g} (×{r:.2g})"})
            elif (r >= self.fator or r <= 1 / self.fator) and not k[0].startswith(ESCALA_MOVEL):
                alertas.append({"regra": "mudança ≥3x", "nível": "médio",
                                "motivo": f"{dose:g} vs dose anterior {ant:g} (×{r:.2g})"})
        if fx is not None and not any(a["regra"] == "casa decimal" for a in alertas) and fx.mediana > 0:
            r = dose / fx.mediana
            if _decimal(r) and any(a["regra"] == "fora da faixa" for a in alertas):
                alertas.append({"regra": "casa decimal", "nível": "alto",
                                "motivo": f"{dose:g} vs mediana do medicamento {fx.mediana:g} (×{r:.2g})"})
        if registrar:
            self.anterior[(paciente, k)] = dose
        return {"chave": k, "alertas": alertas, "sinalizada": bool(alertas), "excluida": None}
