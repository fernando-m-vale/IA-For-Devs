"""Testes das funções de repetição (sem dados pesados)."""

import numpy as np
import pandas as pd
import pytest

import repeticoes as rp


def test_angulo_reto_e_raso():
    a = np.array([[1.0, 0.0]])
    b = np.array([[0.0, 0.0]])
    assert rp.angulo(a, b, np.array([[0.0, 1.0]]))[0] == pytest.approx(90.0)
    assert rp.angulo(a, b, np.array([[-1.0, 0.0]]))[0] == pytest.approx(180.0, abs=0.01)


def test_inclinacao_tronco():
    quadril = np.array([[0.0, 0.0], [0.0, 0.0]])
    ombro = np.array([[0.0, -1.0], [1.0, 0.0]])  # em pé (y para cima é negativo); deitado
    np.testing.assert_allclose(rp.inclinacao(ombro, quadril), [0.0, 90.0], atol=1e-6)


def _esqueleto(n=30, amp_graus=90.0):
    """Pessoa parada de frente levantando o braço E em abdução de 0 a amp_graus."""
    base = {"ombro_e": (60, 100), "ombro_d": (40, 100), "cotovelo_d": (40, 130), "punho_d": (40, 160),
            "quadril_e": (58, 160), "quadril_d": (42, 160), "joelho_e": (58, 210), "joelho_d": (42, 210),
            "tornozelo_e": (58, 260), "tornozelo_d": (42, 260)}
    xy = np.zeros((n, 12, 2))
    th = np.radians(amp_graus * np.sin(np.linspace(0, np.pi, n)))
    for i, k in enumerate(rp.CORPO):
        if k in base:
            xy[:, i] = base[k]
    o = np.array(base["ombro_e"], float)
    xy[:, rp.CORPO.index("cotovelo_e")] = o + 30 * np.c_[np.sin(th), np.cos(th)]
    xy[:, rp.CORPO.index("punho_e")] = o + 60 * np.c_[np.sin(th), np.cos(th)]
    return xy, np.ones((n, 12))


def test_medidas_amplitude_do_ombro():
    xy, conf = _esqueleto(amp_graus=90.0)
    m = rp.medidas(xy, conf)
    assert m["amp_ombro_e"] == pytest.approx(90.0, abs=3)
    assert m["amp_ombro_d"] == pytest.approx(0.0, abs=1)
    assert m["assim_ombro"] > 1.5  # um lado mexe, o outro não
    assert m["duracao_s"] == pytest.approx(30 / rp.FPS)


def test_baixa_confianca_e_interpolada():
    xy, conf = _esqueleto()
    xy2 = xy.copy()
    xy2[10, rp.CORPO.index("cotovelo_e")] = [500, 500]  # ponto absurdo...
    conf2 = conf.copy()
    conf2[10, rp.CORPO.index("cotovelo_e")] = 0.05     # ...com confiança baixa
    assert rp.medidas(xy2, conf2)["amp_ombro_e"] == pytest.approx(rp.medidas(xy, conf)["amp_ombro_e"], abs=3)


def test_zscore_exclui_a_propria_pessoa():
    # pessoa A tem valores enormes; se entrasse na própria referência, o z dela seria pequeno
    X = pd.DataFrame({"amp_ombro_d": [100.0, 102.0, 98.0, 101.0, 500.0, 520.0]})
    pessoa = pd.Series(["B", "B", "C", "C", "A", "A"])
    correto = pd.Series([1, 1, 1, 1, 1, 1])
    Z = rp.zscores(X, pessoa, correto)
    assert (Z.loc[pessoa == "A", "amp_ombro_d"] > 50).all()
    # referência de B = repetições corretas de C e de A (todas menos as de B)
    ref = X.loc[2:5, "amp_ombro_d"]
    sd = max(1.4826 * (ref - ref.median()).abs().median(), 0.05 * ref.abs().median())
    assert Z.loc[0, "amp_ombro_d"] == pytest.approx((100 - ref.median()) / sd)


def test_zscore_ignora_repeticoes_incorretas_na_referencia():
    X = pd.DataFrame({"m": [10.0, 11.0, 50.0, 10.0]})
    pessoa = pd.Series(["A", "B", "B", "C"])
    correto = pd.Series([1, 1, 0, 1])
    Z = rp.zscores(X, pessoa, correto)
    # referência de A: B correta (11) e C (10); a incorreta (50) fica fora
    assert abs(Z.loc[0, "m"]) < 2


def test_frase_limita_desvios_extremos():
    assert rp.frase("vel_ombro_e", 225.0).startswith("velocidade de pico do ombro E mais de 10 desvios acima")


def test_frase_legivel():
    assert rp.frase("amp_ombro_d", -2.13) == "amplitude do ombro D 2,1 desvios abaixo do padrão"
    assert rp.frase("assim_joelho", 3.0).startswith("assimetria E/D do joelho 3,0 desvios acima")


def test_selecao_continuidade_prefere_mesma_pessoa():
    # duas pessoas: paciente no centro (menor) e operador grande na borda
    paciente = np.array([800, 300, 1100, 1000.0])
    operador = np.array([0, 0, 500, 1080.0])
    caixas = np.stack([operador, paciente])
    sem_hist = rp.escolher(caixas, caixas, None)
    com_hist = rp.escolher(caixas, caixas, paciente)
    assert com_hist == 1
    assert sem_hist in (0, 1)
    escolha = rp.selecionar_video([0, 2, 4], {2: (caixas, caixas), 4: (caixas, caixas)}, {0: paciente})
    assert escolha == {0: 0, 2: 1, 4: 1}


def test_iou():
    a = np.array([0, 0, 10, 10.0])
    assert rp.iou(a, a) == pytest.approx(1.0)
    assert rp.iou(a, np.array([20, 20, 30, 30.0])) == 0.0
    assert rp.iou(a, np.array([5, 0, 15, 10.0])) == pytest.approx(50 / 150)


def test_frase_calibrada_percentual_e_graus():
    assert rp.frase_calibrada("amp_ombro_d", 70.0, 100.0) == \
        "amplitude do ombro D 30% menor que nas suas repetições de referência"
    assert rp.frase_calibrada("min_joelho_e", 95.0, 80.0) == \
        "ângulo mínimo do joelho E 15° acima das suas repetições de referência"
    assert rp.frase_calibrada("jerk_ombro_d", 5.0, 4.0) is None
    # referência pequena (articulação quase parada): graus, não %
    assert rp.frase_calibrada("amp_ombro_e", 46.0, 4.0) == \
        "amplitude do ombro E 42° maior que nas suas repetições de referência"


def test_desvios_calibrados_ordena_pelo_desvio_robusto():
    x = pd.Series({"amp_ombro_d": 70.0, "amp_ombro_e": 101.0, "jerk_ombro_d": 99.0})
    med = pd.Series({"amp_ombro_d": 100.0, "amp_ombro_e": 100.0, "jerk_ombro_d": 1.0})
    mad = pd.Series({"amp_ombro_d": 5.0, "amp_ombro_e": 5.0, "jerk_ombro_d": 0.1})
    d = rp.desvios_calibrados(x, med, mad, pd.Series(0.0, index=x.index), n=2)
    assert [v["medida"] for v in d] == ["amp_ombro_d", "amp_ombro_e"]  # jerk sem frase é pulado
    assert d[0]["z_calibrado"] == -6.0
