"""Etapa 6: registro dos números finais, conferência e lista de etapas da reprodução.
Não roda os extratores (a conferência completa é feita por src/reproduzir.py)."""
from pathlib import Path

import pytest

import avaliacao_final as af
import reproduzir as rp

RAIZ = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize("pub, reg, tol, ok", [
    ("0.682", "0.682", "exato", True),
    ("0.682", "0.690", "exato", False),
    ("0.682", "0.690", "±0.02", True),
    ("29/30", "28/30", "exato", False),
    ("30/30 · 10/40", "30/30 · 10/40", "exato", True),
    ("172.1 / 141.9", "340.0 / 120.0", "×3", True),
    ("172.1 / 141.9", "600.0 / 120.0", "×3", False),
    ("0.080–0.200", "0.090–0.240", "azure ±0.05", True),
    ("mantido (30.016 h)", "perdido", "exato", False),
    ("-33% / -37%", "-31% / -38%", "±3", True),
    ("0.67", "0.67 / 0.5", "±0.1", False),          # formato diferente nunca confere
])
def test_compara(pub, reg, tol, ok):
    assert af._compara(pub, reg, tol) is ok


def test_leitura_de_tabela_markdown(tmp_path):
    md = tmp_path / "t.md"
    md.write_text("# A\n\n| x | y |\n|---|---|\n| 1 | a |\n\n## Por luz\n\n| luz | v |\n|---|---|\n"
                  "| acesa | 2 |\n| apagada | 3 \\| 4 |\n", encoding="utf-8")
    af._tabelas.cache_clear()
    assert af.cel(str(md), {"luz": "acesa"}, "v", titulo="Por luz") == "2"
    assert af.tab(str(md), "x").iloc[0]["y"] == "a"
    with pytest.raises(KeyError):
        af.tab(str(md), "z")


def test_registro_completo():
    assert len(af.NUMEROS) >= 40
    for x in af.NUMEROS:
        assert x["tabela"] in af.TITULOS
        assert (RAIZ / x["origem"]).parent.exists(), x["origem"]
        assert x["conjunto"] and x["valor"]
        assert x["tol"] == "exato" or "±" in x["tol"] or x["tol"].startswith("×"), x["tol"]
        assert set(x["marca"].replace("·", " ").split()) <= {"OTIMISTA", "PÓS-HOC", "ENCENADO", "SINTÉTICO", "LIMITE"}


def test_tabela_md_escapa_barras():
    md = af.tabela_md("vitais")
    assert "\\|z\\|" in md and md.count("\n") == sum(x["tabela"] == "vitais" for x in af.NUMEROS) + 1


def test_relatorio_tem_marcadores_de_todas_as_tabelas():
    md = af.MD_FINAL.read_text(encoding="utf-8")
    for chave in af.TITULOS:
        assert f"<!-- tabela:{chave} -->" in md


def test_etapas_da_reproducao_existem_e_estao_em_ordem():
    scripts = [cmd[0] for _, cmd in rp.ETAPAS]
    for s in scripts:
        assert (RAIZ / "src" / s).exists(), s
    pos = {s: i for i, s in reversed(list(enumerate(scripts)))}
    # dependências entre etapas (quem lê o que a outra grava)
    assert pos["extrair_pose.py"] < pos["avaliar_pose.py"] < pos["classificar_repeticoes.py"] < pos["calibracao.py"]
    assert pos["calibracao.py"] < pos["relatorio_video.py"] and pos["quedas.py"] < pos["relatorio_video.py"]
    assert pos["audio_torgo.py"] < pos["consultas.py"]            # consultas usam o modelo do TORGO
    assert pos["anomalias_prescricoes.py"] < pos["pacientes_integrados.py"] < pos["fusao_avaliacao.py"]
    assert scripts[-2:] == ["latencias.py", "galeria.py"]
