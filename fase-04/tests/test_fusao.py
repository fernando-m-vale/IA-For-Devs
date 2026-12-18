"""Etapa 5: ajustes da Etapa 4, fusão multimodal, fluxo de alerta (LangGraph + SQLite) e simulador."""
import json
import subprocess
import sys
from pathlib import Path

import pytest

import anomalias as an
import fusao as fu
from simulador import Evento

RAIZ = Path(__file__).resolve().parents[1]
TEM_MIMIC = (RAIZ / "data" / "processed" / "pacientes_integrados.yaml").exists() and \
    (RAIZ / "data" / "processed" / "faixas_doses.joblib").exists() and (RAIZ / "data" / "raw" / "mimic-iv-demo").exists()


# ---------------------------------------------------------------- eventos sintéticos

def ev_vitais(t, nivel="nenhum", spo2=97.0, spo2_alterada=False, paciente="P"):
    est = {"NEWS2": 2 if nivel != "nenhum" else 0, "z": nivel == "alerta", "IF": False,
           "2 camadas": nivel == "alerta"}
    det = {"news2": 8, "nivel": "alto", "componentes": {}, "zmax": 5.5, "sinal_z": "SpO2", "floresta": 0.4,
           "estado": est, "nivel_vitais": nivel, "spo2": spo2, "spo2_alterada": spo2_alterada}
    return Evento(t, paciente, "sinais vitais", "medidas da hora", {"medidas": {}, "deteccao": det}, "teste",
                  id=f"v{t}")


def ev_rx(t, drug, via="IV", fim=None, sinalizada=False, alto=False, pid=1, paciente="P"):
    alertas = [{"regra": "casa decimal" if alto else "mudança ≥3x", "nível": "alto" if alto else "médio",
                "motivo": "x"}] if sinalizada else []
    return Evento(t, paciente, "prescrição", "nova",
                  {"drug": drug, "dose": 1.0, "unidade": "mg", "via": via, "t_ini": t, "t_fim": fim, "inserida": False,
                   "pharmacy_id": pid, "deteccao": {"alertas": alertas, "sinalizada": sinalizada, "excluida": None}},
                  "teste", id=f"rx{pid}")


def ev_consulta(t, cuis, nivel="nenhum", paciente="P"):
    conc = [{"texto": c, "categoria": "SymptomOrSign", "cui": c, "negado": False} for c in cuis]
    return Evento(t, paciente, "consulta", "consulta gravada",
                  {"gravacao": "teste", "alertas": {"nível": nivel, "disparos": [], "reforço vocal": None},
                   "conceitos": conc}, "teste", id=f"c{t}")


def ev_queda(t, sensores=("vídeo",), paciente="P"):
    return Evento(t, paciente, "vídeo", "queda", {"video": "fall-x", "sensores": list(sensores),
                                                  "nivel_etapa2": "urgente" if len(sensores) == 2 else "verificar"},
                  "teste", id=f"q{t}")


# ---------------------------------------------------------------- ajustes da Etapa 4

def test_prescricao_flush_e_infusao_fora_das_regras():
    faixas = {an.chave_rx("Sodium Chloride 0.9%  Flush", "mL", "IV"): an.FaixaDose(3, 10, 10, 50)}
    m = an.MonitorPrescricoes(faixas)
    assert m.avaliar(1, "Sodium Chloride 0.9%  Flush", "mL", "IV", 100)["excluida"] == "flush"
    assert m.avaliar(1, "Propofol", "mg", "IV DRIP", 1000)["excluida"] == "infusão contínua"
    antes = an.MonitorPrescricoes(faixas, excluir=False)
    assert antes.avaliar(1, "Sodium Chloride 0.9%  Flush", "mL", "IV", 100)["sinalizada"]


def test_nivel_vitais_duas_camadas_e_alerta():
    base = {"NEWS2": 0, "z": False, "IF": False, "2 camadas": False}
    assert an.nivel_vitais(base) == "nenhum"
    assert an.nivel_vitais(dict(base, z=True)) == "observação"
    assert an.nivel_vitais(dict(base, NEWS2=2, IF=True, **{"2 camadas": True})) == "alerta"


# ---------------------------------------------------------------- fusão

def test_r2_queda_com_anticoagulante_sobe_para_urgente():
    f = fu.Fusao()
    f.processar(ev_rx(0, "Heparin", via="SC", fim=48))
    a = f.processar(ev_queda(5))                       # um sensor = "verificar" na Etapa 2 -> alerta
    assert [x["nivel"] for x in a] == ["urgente"] and "R2 queda + anticoagulante" in a[0]["regras"]
    g = fu.Fusao()
    g.processar(ev_rx(0, "Heparin Flush (10 units/ml)", fim=48))    # flush não é anticoagulação
    assert [x["nivel"] for x in g.processar(ev_queda(5))] == ["alerta"]


def test_r1_cardiotoxico_so_enquanto_ativo():
    f = fu.Fusao()
    f.processar(ev_rx(0, "Trastuzumab", fim=100))
    a = f.processar(ev_consulta(30, [fu.PALPITACAO]))
    assert [x["nivel"] for x in a] == ["alerta"] and a[0]["regras"] == ["R1 sintoma cardíaco + cardiotóxico"]
    g = fu.Fusao()
    g.processar(ev_rx(0, "Trastuzumab", fim=10))      # já terminou quando a consulta acontece
    assert g.processar(ev_consulta(30, [fu.PALPITACAO])) == []


def test_r3_dispneia_e_spo2_sobe_um_nivel_e_alerta_so_na_subida():
    f = fu.Fusao()
    assert [x["nivel"] for x in f.processar(ev_consulta(10, [fu.DISPNEIA], nivel="alerta"))] == ["alerta"]
    assert f.processar(ev_vitais(11, "observação")) == []                 # mesmo nível: sem alerta novo
    a = f.processar(ev_vitais(12, "observação", spo2=89, spo2_alterada=True))
    assert [x["nivel"] for x in a] == ["urgente"] and "R3 dispneia + SpO2" in a[0]["regras"]
    assert f.processar(ev_vitais(13, "observação", spo2=88, spo2_alterada=True)) == []   # continua urgente
    st = f.estado("P")
    assert st["nivel"] == "urgente" and {e["id"] for e in st["evidencias"]} >= {"consulta", "spo2", "vitais"}


def test_observacao_nao_gera_alerta_e_evidencia_expira():
    f = fu.Fusao()
    assert f.processar(ev_vitais(1, "observação")) == []
    assert f.estado("P")["nivel"] == "observação"
    for t in range(2, 6):
        f.processar(ev_vitais(t, "nenhum"))
    assert f.estado("P")["nivel"] == "nenhum" and f.estado("P")["evidencias"] == []


# ---------------------------------------------------------------- fluxo de alerta

ALERTA = {"id": "T-alerta1", "paciente": "T", "t": 10.0, "relogio": "r", "nivel": "urgente",
          "nivel_anterior": "nenhum", "motivos": ["teste"], "regras": []}


def test_fluxo_escalona_sem_confirmacao(tmp_path):
    from fluxo_alerta import CADEIA, FluxoAlerta
    fl = FluxoAlerta(str(tmp_path / "f.sqlite"), execucao="e1")
    tid = fl.abrir(ALERTA)
    assert fl.proximo_prazo() == pytest.approx(10 + 10 / 60)
    assert fl.verificar_prazos(10.1) == []
    for k in range(len(CADEIA)):
        assert fl.verificar_prazos(fl.proximo_prazo()) == [tid]
    tr = fl.trilha(tid)
    assert tr["status"] == "sem resposta" and fl.pendentes() == []
    assert [x["evento"] for x in tr["auditoria"]][-1] == "prazo esgotado no último nível: sem resposta"


def test_fluxo_confirmado_por_outro_processo(tmp_path):
    from fluxo_alerta import FluxoAlerta
    banco = str(tmp_path / "f.sqlite")
    fl = FluxoAlerta(banco, execucao="e2")
    tid = fl.abrir(ALERTA)
    r = subprocess.run([sys.executable, str(RAIZ / "src" / "confirmar_alerta.py"), "--banco", banco, "--fluxo", tid,
                        "--quem", "Enf. Teste", "--conduta", "avaliou"], capture_output=True, text=True,
                       encoding="utf-8", cwd=RAIZ / "src")
    assert r.returncode == 0, r.stderr
    tr = FluxoAlerta(banco).trilha(tid)          # nova conexão: lê o que o outro processo gravou
    assert tr["status"] == "confirmado" and tr["confirmacao"]["quem"] == "Enf. Teste"
    import os
    assert tr["auditoria"][-1]["processo"] != os.getpid()
    with pytest.raises(ValueError):
        fl.confirmar(tid, "x", "y")              # não está mais aguardando


def test_relogio_velocidade_zero_para_nos_prazos():
    from simulador import Relogio
    rel, vistos = Relogio(0), []
    prazos = [2.5, 3.2]
    rel.avancar_ate(4.0, ao_passo=vistos.append, proximo_prazo=lambda: prazos[0] if prazos else None)
    assert vistos[0] == 2.5 and vistos[-1] == 4.0


# ---------------------------------------------------------------- pacientes integrados (precisam do MIMIC)

@pytest.mark.skipif(not TEM_MIMIC, reason="MIMIC-IV Demo e saídas da Etapa 4 ausentes")
def test_paciente_d_controle_nao_gera_alerta():
    import simulador as sm
    cfg = sm.ler_config()["pacientes"]["D"]
    res = sm.executar("D", cfg)
    assert res["alertas"] == []
    mods = {e.modalidade for e in res["eventos"]}
    assert mods == {"sinais vitais", "prescrição", "consulta", "vídeo"}


@pytest.mark.skipif(not TEM_MIMIC, reason="MIMIC-IV Demo e saídas da Etapa 4 ausentes")
@pytest.mark.parametrize("nome", ["A", "B", "C"])
def test_gabarito_dos_pacientes_integrados(nome):
    import simulador as sm
    cfg = sm.ler_config()["pacientes"][nome]
    res = sm.executar(nome, cfg)
    for item in cfg["gabarito"]["alertas"]:
        assert any(a["nivel"] == item["nivel"] and item["de_h"] - 1e-9 <= a["t"] <= item["ate_h"]
                   and item["regra"].split(" ")[0] in " ".join(a["motivos"]) for a in res["alertas"]), item


@pytest.mark.skipif(not (RAIZ / "data" / "processed" / "consultas").exists(), reason="cache do Azure ausente")
def test_caminho_azure_ao_vivo_com_transcricao_em_cache():
    """Mesmo caminho do --azure-ao-vivo, sem rede: transcrição e Language em cache."""
    import simulador as sm
    vivo = sm.consulta_ao_vivo("consulta_02_dispneia", refazer_stt=False)
    salvo = sm.consulta_salva("consulta_02_dispneia")
    assert vivo["alertas"]["nível"] == salvo["alertas"]["nível"] == "alerta"
    assert {c["cui"] for c in vivo["conceitos"]} == {c["cui"] for c in salvo["conceitos"]}
