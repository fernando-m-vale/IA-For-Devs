"""Etapa 5b: concorrência no fluxo, agrupamento de alertas, seleção, robustez de B e painel."""
import json
import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

import fusao as fu
from fluxo_alerta import AlertaNaoPendente, FluxoAlerta

RAIZ = Path(__file__).resolve().parents[1]
TEM_MIMIC = (RAIZ / "data" / "processed" / "faixas_doses.joblib").exists() and \
    (RAIZ / "data" / "raw" / "mimic-iv-demo").exists()


def alerta(i=1, nivel="urgente", t=10.0):
    return {"id": f"T-alerta{i}", "paciente": "T", "t": t, "relogio": "r", "nivel": nivel, "nivel_anterior": "nenhum",
            "motivos": ["teste"], "regras": [], "chave": "R3", "valores": {"SpO2": 90.0}}


# ---------------------------------------------------------------- concorrência

def disputar(fl, banco, tid, acoes):
    inicio = time.time() + 4.0
    procs = [subprocess.Popen([sys.executable, str(RAIZ / "tests" / "_disputa.py"), banco, tid, acao, str(inicio)],
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8")
             for acao in acoes]
    res = []
    for p in procs:
        out, err = p.communicate(timeout=120)
        assert p.returncode == 0, err
        res.append(json.loads(out.strip().splitlines()[-1]))
    return res, [x["evento"] for x in fl.trilha(tid)["auditoria"]]


@pytest.mark.parametrize("acoes", [["confirmar"] * 4, ["escalar"] * 4, ["confirmar", "escalar", "confirmar", "escalar"]])
def test_processos_disputando_o_mesmo_alerta(tmp_path, acoes):
    """Vários processos no mesmo instante sobre o mesmo alerta (escalonamento sempre da etapa 0).
    Garantias: no máximo UMA confirmação e UM escalonamento da etapa 0; nunca escalonamento depois
    de confirmação; trilha e tabela de controle coerentes com quem ganhou."""
    banco = str(tmp_path / "f.sqlite")
    fl = FluxoAlerta(banco, execucao="disputa")
    for rodada in range(2):
        tid = fl.abrir(alerta(rodada + 1))
        res, trilha = disputar(fl, banco, tid, acoes)
        conf = [r for r in res if r["ok"] and r["acao"] == "confirmar"]
        esc = [r for r in res if r["ok"] and r["acao"] == "escalar"]
        assert len(conf) <= 1 and len(esc) <= 1, res
        if "confirmar" in acoes:
            assert len(conf) == 1                       # alguém sempre confirma (pendente até alguém conseguir)
        else:
            assert len(esc) == 1
        assert trilha[0] == "alerta recebido; notificado"
        assert trilha.count("confirmado") == len(conf) and trilha.count("prazo esgotado: escalonado") == len(esc)
        if conf and esc:                                # os dois só se o escalonamento veio ANTES
            assert trilha.index("prazo esgotado: escalonado") < trilha.index("confirmado")
        s = fl.situacao(tid)
        assert s["status"] == fl.trilha(tid)["status"] == ("confirmado" if conf else "aguardando")
        assert s["escalonamento"] == len(esc)


def test_confirmar_alerta_ja_resolvido_nao_grava(tmp_path):
    fl = FluxoAlerta(str(tmp_path / "f.sqlite"), execucao="e")
    tid = fl.abrir(alerta())
    fl.confirmar(tid, "A", "x")
    n = len(fl.trilha(tid)["auditoria"])
    with pytest.raises(AlertaNaoPendente):
        fl.confirmar(tid, "B", "y")
    assert fl.escalar(tid, 11.0, 0) is False and fl.anexar(tid, 11.0, {"alerta": "z"}) is False
    assert len(fl.trilha(tid)["auditoria"]) == n


def test_anexar_em_alerta_pendente_nao_notifica(tmp_path):
    fl = FluxoAlerta(str(tmp_path / "f.sqlite"), execucao="e")
    tid = fl.abrir(alerta())
    assert fl.anexar(tid, 10.05, {"alerta": "T-alerta9"})
    tr = fl.trilha(tid)
    assert [x["evento"].split(" (")[0] for x in tr["auditoria"]] == ["alerta recebido; notificado", "evidência anexada"]
    assert len(fl.todos()) == 1 and fl.situacao(tid)["status"] == "aguardando"
    assert fl.verificar_prazos(fl.proximo_prazo()) == [tid]       # o fluxo segue escalonando normalmente


# ---------------------------------------------------------------- agrupamento (decisão de desenho)

def agrupador(status):
    g = fu.Agrupador(lambda a: status)
    ant = dict(alerta(1), decisao="novo")
    g.registrar(ant)
    return g


@pytest.mark.parametrize("status, novo, T, esperado", [
    (("aguardando", None), {}, 11.0, "anexado"),
    (("confirmado", 10.5), {}, 12.0, "registrado"),                      # confirmado há 1,5 h, sem piora
    (("confirmado", 10.5), {}, 12.6, "novo"),                            # confirmado há >= 2 h
    (("sem resposta", None), {}, 11.0, "novo"),                          # expirou sem resposta
    (("aguardando", None), {"valores": {"SpO2": 88.0}}, 11.0, "novo"),   # valor pior
    (("confirmado", 10.5), {"valores": {"SpO2": 92.0}}, 11.0, "registrado"),  # valor melhor não é piora
    (("aguardando", None), {"chave": "R1"}, 11.0, "novo"),               # outro motivo
])
def test_agrupamento(status, novo, T, esperado):
    a = dict(alerta(2, t=T), **novo)
    assert agrupador(status).decidir(a, T)[0] == esperado


def test_agrupamento_nivel_maior_e_sem_fluxo():
    g = agrupador(("aguardando", None))
    g.notificados["T"][0]["nivel"] = "alerta"
    assert g.decidir(alerta(2), 11.0)[0] == "novo"          # alerta -> urgente
    s = fu.Agrupador(None)
    s.registrar(dict(alerta(1), decisao="novo"))
    assert s.decidir(alerta(2), 11.0)[0] == "novo"           # sem fluxo: comportamento da Etapa 5a


# ---------------------------------------------------------------- seleção, robustez de B, painel (MIMIC)

def test_composicoes_usam_pacientes_mimic_distintos():
    import simulador as sm
    pac = sm.ler_config()["pacientes"]
    sub = [p["estadia"]["subject_id"] for p in pac.values()]
    assert len(set(sub)) == len(sub)
    assert pac["D"]["estadia"]["stay_id"] == 32604416


@pytest.mark.skipif(not TEM_MIMIC, reason="MIMIC-IV Demo ausente")
def test_b_alerta_sem_o_ajuste_acelerado_coracao():
    import copy

    import simulador as sm
    cfg = copy.deepcopy(sm.ler_config()["pacientes"]["B"])
    cfg["consultas"][0]["excluir_origem"] = "complemento (local: coração)"
    res = sm.executar("B", cfg)
    assert [a["nivel"] for a in res["alertas"]] == ["alerta"]
    assert "inchadas" in res["alertas"][0]["motivos"][0] and "acelerado" not in res["alertas"][0]["motivos"][0]


@pytest.fixture(scope="module")
def banco_painel(tmp_path_factory):
    if not TEM_MIMIC:
        pytest.skip("MIMIC-IV Demo ausente")
    import simulador as sm
    from painel_dados import LojaPainel
    banco = str(tmp_path_factory.mktemp("painel") / "p.sqlite")
    cfgs = sm.ler_config()["pacientes"]
    planos = [sm.Plano("C", cfgs["C"], 0, 2), sm.Plano("D", cfgs["D"], 0, 10, 14)]
    fl = FluxoAlerta(banco, execucao="teste")
    loja = LojaPainel(banco, "teste")
    loja.iniciar(planos, "teste", "0", "aviso")
    sm.executar_varios(planos, fluxo=fl, loja=loja, parar_em=4.05)
    return banco


def test_painel_dados(banco_painel):
    import painel_dados as d
    c = d.conectar(banco_painel)
    pac = {p["paciente"]: p for p in d.pacientes(c, "teste")}
    assert pac["C"]["nivel"] == "urgente" and pac["D"]["nivel"] in ("nenhum", "observação")
    assert [a["decisao"] for a in d.alertas(c, "teste")] == ["novo"]
    assert [x["estado"] for x in d.controle(c, "teste")] == ["aguardando"]
    assert d.relogio(c, "teste")["t_sim"] == pytest.approx(4.0, abs=0.06)
    assert {e["modalidade"] for e in d.eventos(c, "teste", "C")} >= {"sinais vitais", "prescrição", "vídeo"}


@pytest.mark.parametrize("vista", ["geral", "paciente", "pendentes", "auditoria"])
def test_painel_abre_sem_erro(banco_painel, vista, monkeypatch):
    from streamlit.testing.v1 import AppTest
    monkeypatch.setenv("PAINEL_BANCO", banco_painel)
    at = AppTest.from_file(str(RAIZ / "src" / "painel.py"), default_timeout=60)
    at.query_params["vista"] = vista
    at.query_params["p"] = "C"
    at.run()
    assert not at.exception
    texto = " ".join(m.value for m in at.markdown)
    assert "COMPOSIÇÃO" in texto


# ---------------------------------------------------------------- validade da reserva (Etapa 6)

def morrer_com_reserva(banco, tid, modo, validade):
    r = subprocess.run([sys.executable, str(RAIZ / "tests" / "_morre_com_reserva.py"), banco, tid, modo, str(validade)],
                       capture_output=True, text=True, encoding="utf-8", timeout=120)
    assert r.returncode == 0, r.stderr
    return int(r.stdout.split()[-1])


def test_reserva_de_processo_morto_vence_e_outro_confirma(tmp_path):
    banco = str(tmp_path / "f.sqlite")
    fl = FluxoAlerta(banco, execucao="e")
    tid = fl.abrir(alerta())
    morto = morrer_com_reserva(banco, tid, "antes", 2.0)
    assert fl.situacao(tid)["status"] == "ocupado" and fl.situacao(tid)["dono"] == morto
    with pytest.raises(AlertaNaoPendente):          # reserva ainda válida
        fl.confirmar(tid, "Enf. Ana", "avaliou")
    assert fl.pendentes() == []
    time.sleep(2.5)
    assert [p["fluxo"] for p in fl.pendentes()] == [tid]   # vencida: volta a contar como pendente
    tr = fl.confirmar(tid, "Enf. Ana", "avaliou")
    ev = [x["evento"] for x in tr["auditoria"]]
    assert ev == ["alerta recebido; notificado", "reserva vencida retomada", "confirmado"]
    assert tr["auditoria"][1]["dono_anterior"] == morto
    s = fl.situacao(tid)
    assert s["status"] == "confirmado" and s["dono"] == os.getpid()


def test_reserva_vencida_de_quem_ja_confirmou_no_grafo_so_sincroniza(tmp_path):
    banco = str(tmp_path / "f.sqlite")
    fl = FluxoAlerta(banco, execucao="e")
    tid = fl.abrir(alerta())
    morrer_com_reserva(banco, tid, "depois", 0.5)
    time.sleep(1.0)
    with pytest.raises(AlertaNaoPendente):          # o grafo já estava confirmado: nada é regravado
        fl.confirmar(tid, "Enf. Ana", "avaliou")
    assert fl.situacao(tid)["status"] == "confirmado"
    assert [x["evento"] for x in fl.trilha(tid)["auditoria"]].count("confirmado") == 1
    assert fl.escalar(tid, 10.5, 0) is False


def test_escalonamento_retoma_reserva_vencida(tmp_path):
    banco = str(tmp_path / "f.sqlite")
    fl = FluxoAlerta(banco, execucao="e")
    tid = fl.abrir(alerta())
    morrer_com_reserva(banco, tid, "antes", 0.5)
    time.sleep(1.0)
    assert fl.verificar_prazos(fl.situacao(tid)["prazo_sim_h"]) == [tid]
    assert fl.situacao(tid)["escalonamento"] == 1 and fl.situacao(tid)["status"] == "aguardando"
