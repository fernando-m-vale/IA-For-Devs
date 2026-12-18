import numpy as np

import anomalias as an
import anomalias_vitais as av

NORMAL = dict(fr=16, spo2=97, o2=False, pas=120, fc=75, alerta=True, temp=37.0)


def test_news2_faixas_oficiais():
    assert an.news2(**NORMAL)["escore"] == 0 and an.news2(**NORMAL)["nivel"] == "baixo"
    r = an.news2(**dict(NORMAL, fr=26))
    assert r["escore"] == 3 and r["nivel"] == "médio"          # 3 num parâmetro único
    assert an.news2(**dict(NORMAL, temp=39.2))["componentes"]["Temp"] == 2
    assert an.news2(**dict(NORMAL, spo2=91))["componentes"]["SpO2"] == 3
    assert an.news2(**dict(NORMAL, pas=100))["componentes"]["PAS"] == 2
    assert an.news2(**dict(NORMAL, fc=131))["componentes"]["FC"] == 3
    alto = an.news2(fr=25, spo2=91, o2=True, pas=95, fc=115, alerta=False, temp=38.5)
    assert alto["escore"] == 3 + 3 + 2 + 2 + 2 + 3 + 1 and alto["nivel"] == "alto"
    assert an.news2(fc=80)["ausentes"] == ["FR", "SpO2", "O2", "PAS", "consciência", "Temp"]


def test_z_robusto_aquecimento_e_piso():
    z = an.ZRobusto(min_obs=12)
    for h in range(12):
        assert z.atualizar(float(h), {"FC": 80.0}) == {}
    r = z.atualizar(12.0, {"FC": 95.0})
    assert abs(r["FC"] - (95 - 80) / an.PISO_MAD["FC"]) < 1e-9   # MAD = 0 -> piso


def test_z_robusto_janela_esquece_o_passado():
    z = an.ZRobusto(janela_h=24, min_obs=12)
    for h in range(30):
        z.atualizar(float(h), {"FC": 60.0 if h < 10 else 100.0})
    r = z.atualizar(30.0, {"FC": 100.0})
    assert abs(r["FC"]) < 1e-9          # as medidas de 60 bpm (h < 10) já saíram da janela


def test_monitor_alarma_so_na_subida():
    mon = an.MonitorVitais(an.Limiares(news2_nivel="alto", z=np.inf))
    ruim = {"FR": 26, "SpO2": 90, "o2": True, "PAS": 95, "FC": 120, "alerta": True, "Temp": 37.0}
    al = [mon.atualizar(float(h), ruim if 3 <= h <= 6 else {"FR": 16, "SpO2": 97, "o2": False, "PAS": 120,
                                                           "FC": 75, "alerta": True, "Temp": 37.0})["alarmes"]["NEWS2"]
          for h in range(1, 10)]
    assert al == [False, False, True, False, False, False, False, False, False]


def _estadia(n=80, seed=0):
    rng = np.random.default_rng(seed)
    return {h: {"FC": 80 + rng.normal(0, 4), "FR": 16 + rng.normal(0, 1), "SpO2": 97 + rng.normal(0, 1),
                "PAS": 120 + rng.normal(0, 6), "PAD": 70 + rng.normal(0, 4), "PAM": 85 + rng.normal(0, 4),
                **({"Temp": 37 + rng.normal(0, 0.2)} if h % 4 == 0 else {}), "alerta": True, "o2": False}
            for h in range(1, n + 1)}


def test_lote_igual_ao_incremental():
    horas = av.injetar(_estadia(), "taquicardia", 50)
    flo = an.FlorestaIsolamento(n_arvores=50).treinar(av.vigentes(_estadia(seed=1)))
    lim = an.Limiares(news2_nivel="médio", z=4.0, floresta=float(np.percentile(flo.pontuar(av.vigentes(horas)), 90)))
    mon = an.MonitorVitais(lim, flo)
    inc = [mon.atualizar(float(h), horas[h])["alarmes"] for h in sorted(horas)]
    lote = av.alarmes(av.bruto(horas, flo), lim)
    for c in ["NEWS2", "z", "IF", "qualquer", "2 camadas"]:
        assert lote[c].tolist() == [a[c] for a in inc], c


def test_injecao_altera_so_a_janela():
    base = _estadia()
    inj = av.injetar(base, "deriva lenta da PA", 40)
    assert inj[39]["PAS"] == base[39]["PAS"] and inj[64]["PAS"] == base[64]["PAS"]
    assert abs((base[63]["PAS"] - inj[63]["PAS"]) - 1.5 * 24) < 1e-9
    assert inj[50]["FC"] == base[50]["FC"]


def _monitor_rx():
    fx = an.faixas_tipicas([("furosemide", "mg", "IV")] * 20 + [("insulin", "UNIT", "SC")] * 20,
                           [20.0, 40.0] * 10 + [2.0, 10.0] * 10)
    return an.MonitorPrescricoes(fx)


def test_rx_casa_decimal_e_mudanca():
    m = _monitor_rx()
    assert not m.avaliar(1, "Furosemide", "mg", "IV", 40.0)["sinalizada"]
    r = m.avaliar(1, "Furosemide", "mg", "IV", 400.0, registrar=False)
    assert {a["regra"] for a in r["alertas"]} >= {"casa decimal", "fora da faixa"}
    r3 = m.avaliar(1, "Furosemide", "mg", "IV", 120.0, registrar=False)
    assert {a["regra"] for a in r3["alertas"]} == {"mudança ≥3x", "fora da faixa"}  # limite = 40 x 2 = 80
    assert m.anterior[(1, ("furosemide", "mg", "IV"))] == 40.0     # registrar=False não muda o histórico


def test_rx_primeira_dose_fora_da_faixa_e_decimal_pela_mediana():
    m = _monitor_rx()
    r = m.avaliar(2, "Furosemide", "mg", "IV", 300.0)
    assert {a["regra"] for a in r["alertas"]} == {"fora da faixa", "casa decimal"}


def test_rx_insulina_fora_da_regra_de_3x():
    m = _monitor_rx()
    m.avaliar(3, "Insulin", "UNIT", "SC", 2.0)
    assert not m.avaliar(3, "Insulin", "UNIT", "SC", 8.0)["sinalizada"]
