import numpy as np
import pandas as pd

import audio_torgo as a

SR = a.SR


def _tom(seg_s, f0=150.0, amp=0.3):
    t = np.arange(int(seg_s * SR)) / SR
    return amp * np.sin(2 * np.pi * f0 * t)


def _ruido(seg_s, amp=0.002, seed=0):
    return amp * np.random.default_rng(seed).standard_normal(int(seg_s * SR))


def test_segmentos_encontra_fala_e_pausa_com_ruido_alto():
    # ruído de fundo forte (faixa ruído-pico < 30 dB, como no arrayMic)
    y = np.concatenate([_ruido(0.5, 0.02), _tom(0.4) + _ruido(0.4, 0.02, 1), _ruido(0.3, 0.02, 2),
                        _tom(0.5) + _ruido(0.5, 0.02, 3), _ruido(0.5, 0.02, 4)])
    seg = a.segmentos_fala(y)
    assert len(seg) == 2
    assert abs(seg[0, 0] / SR - 0.5) < 0.03 and abs(seg[-1, 1] / SR - 1.7) < 0.03
    assert abs((seg[1, 0] - seg[0, 1]) / SR - 0.3) < 0.05


def test_segmentos_ignora_estalo_curto():
    y = np.concatenate([_ruido(0.3), _tom(0.02), _ruido(0.5, seed=1), _tom(0.4), _ruido(0.3, seed=2)])
    seg = a.segmentos_fala(y)
    assert len(seg) == 1 and seg[0, 0] / SR > 0.5


def test_medidas_pausa_e_taxa():
    y = np.concatenate([_ruido(0.3), _tom(0.5), _ruido(0.4, seed=1), _tom(0.5), _ruido(0.3, seed=2)])
    import io
    import soundfile as sf
    buf = io.BytesIO()
    sf.write(buf, y, SR, format="WAV")
    m = a.medidas(buf.getvalue(), n_silabas=4)
    assert abs(m["dur_fala_s"] - 1.4) < 0.05
    assert abs(m["prop_pausas"] - 0.4 / 1.4) < 0.05
    assert abs(m["pausa_media_s"] - 0.4) < 0.05
    assert abs(m["taxa_silabas_s"] - 4 / 1.4) < 0.15
    assert abs(m["f0_mediana_hz"] - 150) < 3 and m["f0_var_st"] < 0.2


def test_silabas():
    assert a.silabas("chair") == 1
    assert a.silabas("The quick brown fox") == 4
    assert a.silabas("table") == 2


def test_por_falante_media_e_voto():
    d = pd.DataFrame({"falante": ["A"] * 3 + ["B"] * 2, "severity": ["typical"] * 3 + ["severe"] * 2,
                      "disartria": [0, 0, 0, 1, 1]})
    f = a.por_falante(d, np.array([0.1, 0.2, 0.9, 0.6, 0.4]))
    assert abs(f.loc["A", "p_media"] - 0.4) < 1e-12 and abs(f.loc["A", "frac_votos"] - 1 / 3) < 1e-12
    assert f.loc["B", "n_falas"] == 2 and f.loc["B", "frac_votos"] == 0.5


def test_loso_nao_treina_com_o_falante_de_teste():
    rng = np.random.default_rng(0)
    g = np.repeat(list("ABCDEF"), 20)
    y = np.repeat([0, 0, 0, 1, 1, 1], 20)
    X = rng.standard_normal((len(y), 3))
    _, dobras = a.oof(a.modelos()["LR"], X, y, g, "LOSO")
    assert len(dobras) == 6
    for te, _ in dobras:
        assert len(set(g[te])) == 1
