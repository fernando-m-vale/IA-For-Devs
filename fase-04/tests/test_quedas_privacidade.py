"""Regra de queda em séries sintéticas e borrão de rosto (sem dados pesados)."""

import numpy as np
import pandas as pd

import privacidade as pv
import quedas as qd


def _serie(hip_y, presente=None, razao=None, tronco=None, x=160.0):
    n = len(hip_y)
    hip_y = np.asarray(hip_y, float)
    presente = np.ones(n, bool) if presente is None else np.asarray(presente, bool)
    vy = np.gradient(hip_y) * qd.FPS
    return pd.DataFrame({"quadro": np.arange(n), "rotulo": np.nan, "presente": presente,
                         "quadril_y": np.where(presente, hip_y, np.nan),
                         "quadril_x": np.where(presente, x, np.nan),
                         "vy": np.where(presente, vy, np.nan),
                         "tronco": np.full(n, 10.0) if tronco is None else tronco,
                         "razao": np.full(n, 0.5) if razao is None else razao})


P = qd.Parametros(v_desc=0.6, razao=1.2, tronco=60.0)


def test_queda_rapida_dispara():
    # 1 s em pé, desce 0,4 da altura em 0,3 s, depois deitada (caixa larga) por 2 s
    y = np.r_[np.full(30, 0.45), np.linspace(0.45, 0.85, 9), np.full(60, 0.85)]
    razao = np.r_[np.full(39, 0.5), np.full(60, 2.0)]
    t = qd.detectar(_serie(y, razao=razao), P)
    assert t is not None and 39 + P.k - 1 <= t <= 39 + P.k + 2


def test_sentar_devagar_nao_dispara():
    # desce 0,2 da altura em 2 s (0,1 altura/s) e fica com caixa pouco larga
    y = np.r_[np.full(30, 0.45), np.linspace(0.45, 0.65, 60), np.full(60, 0.65)]
    razao = np.r_[np.full(90, 0.5), np.full(60, 0.9)]
    assert qd.detectar(_serie(y, razao=razao), P) is None


def test_pessoa_some_apos_descida_rapida_dispara():
    y = np.r_[np.full(30, 0.45), np.linspace(0.45, 0.85, 9), np.full(40, 0.85)]
    pres = np.r_[np.ones(39, bool), np.zeros(40, bool)]
    assert qd.detectar(_serie(y, presente=pres), P) is not None


def test_deitar_na_cama_nao_dispara():
    y = np.r_[np.full(30, 0.45), np.linspace(0.45, 0.85, 9), np.full(60, 0.85)]
    razao = np.r_[np.full(39, 0.5), np.full(60, 2.0)]
    cama = np.array([[100, 150, 250, 239.0]])  # quadril final em (160, 0,85 × 240 = 204)
    assert qd.detectar(_serie(y, razao=razao), P, moveis=cama) is None
    fora = np.array([[0, 0, 50, 50.0]])
    assert qd.detectar(_serie(y, razao=razao), P, moveis=fora) is not None


def test_borrar_rosto_altera_so_a_regiao_do_rosto():
    rng = np.random.default_rng(0)
    img = rng.integers(0, 255, (200, 200, 3), dtype=np.uint8)
    xy = np.zeros((17, 2))
    conf = np.zeros(17)
    xy[:5] = [[100, 50], [95, 45], [105, 45], [88, 48], [112, 48]]
    conf[:5] = 0.9
    out = pv.borrar_rostos(img, [(xy, conf, None)])
    assert np.abs(out[40:60, 90:110].astype(int) - img[40:60, 90:110]).mean() > 20  # rosto mudou
    np.testing.assert_array_equal(out[150:, :], img[150:, :])                      # resto intacto


def test_borrar_sem_rosto_usa_ombros():
    xy = np.zeros((17, 2))
    conf = np.zeros(17)
    xy[5], xy[6] = [120, 100], [80, 100]
    conf[5] = conf[6] = 0.9
    centro, raio = pv.regiao_rosto(xy, conf)
    assert centro[1] < 100 and raio >= 14


def test_borrar_pessoa_deitada_sem_keypoints_usa_pontas_da_caixa():
    regioes = pv.regioes_rosto(np.zeros((17, 2)), np.zeros(17), np.array([0, 100, 200, 150.0]))
    assert len(regioes) == 2
    assert all(r == 15 for _, r in regioes)  # raio = 0,3 × altura da caixa


def test_mapa_da_cena_ignora_movel_depois_da_descida_e_a_propria_pessoa():
    y = np.r_[np.full(30, 0.45), np.linspace(0.45, 0.85, 9), np.full(30, 0.85)]
    m = _serie(y)
    g = pd.DataFrame({"quadro": np.arange(len(y)), "caixa_x1": 140.0, "caixa_y1": 60.0,
                      "caixa_x2": 180.0, "caixa_y2": 220.0})
    obj = pd.DataFrame([
        {"quadro": 0, "classe": "bed", "conf": 0.9, "x1": 200, "y1": 150, "x2": 320, "y2": 240},     # antes: entra
        {"quadro": 0, "classe": "couch", "conf": 0.9, "x1": 141, "y1": 61, "x2": 179, "y2": 219},    # é a pessoa
        {"quadro": 60, "classe": "couch", "conf": 0.9, "x1": 100, "y1": 150, "x2": 250, "y2": 240},  # depois: fora
    ])
    mapa = qd.mapa_cena(g, m, obj)
    assert len(mapa["bed"]) == 1 and len(mapa["couch"]) == 0
    assert mapa["quadro_limite"] < 60
