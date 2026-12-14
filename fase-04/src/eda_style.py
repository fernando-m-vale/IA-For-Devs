"""Estilo comum das figuras da exploração (PNG estáticos para o relatório).

Paleta categórica de referência (validada para daltonismo), sempre na mesma ordem;
eixos e grade discretos; linhas de 2 px; texto em tinta neutra, nunca na cor da série.
"""

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

RAIZ = Path(__file__).resolve().parents[1]
RAW = RAIZ / "data" / "raw"
EDA = RAIZ / "outputs" / "eda"
EDA.mkdir(parents=True, exist_ok=True)

SERIES = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
TEXTO, TEXTO_2, GRADE = "#191919", "#666666", "#e6e6e6"
CRITICO = "#dc3c3d"

plt.rcParams.update({
    "figure.dpi": 110, "savefig.dpi": 150, "savefig.bbox": "tight",
    "figure.facecolor": "white", "axes.facecolor": "white",
    "axes.edgecolor": GRADE, "axes.labelcolor": TEXTO_2, "axes.titlecolor": TEXTO,
    "axes.titlesize": 11, "axes.titleweight": "bold", "axes.titlelocation": "left",
    "axes.labelsize": 9, "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "axes.axisbelow": True, "grid.color": GRADE, "grid.linewidth": 0.8,
    "axes.prop_cycle": matplotlib.cycler(color=SERIES),
    "xtick.color": TEXTO_2, "ytick.color": TEXTO_2, "xtick.labelsize": 8, "ytick.labelsize": 8,
    "legend.frameon": False, "legend.fontsize": 8, "lines.linewidth": 2,
    "font.family": "DejaVu Sans",
})

sys.stdout.reconfigure(encoding="utf-8")


def salvar(fig, nome: str) -> Path:
    caminho = EDA / nome
    fig.savefig(caminho)
    plt.close(fig)
    print(f"figura: {caminho.relative_to(RAIZ)}")
    return caminho


def md_tabela(df, floatfmt: str = ".1f", index: bool = False) -> str:
    """DataFrame -> tabela Markdown (sem depender de tabulate)."""
    d = df.reset_index() if index else df
    def fmt(v):
        if isinstance(v, float):
            return format(v, floatfmt)
        return str(v)
    linhas = ["| " + " | ".join(map(str, d.columns)) + " |", "|" + "---|" * len(d.columns)]
    linhas += ["| " + " | ".join(fmt(v) for v in row) + " |" for row in d.itertuples(index=False)]
    return "\n".join(linhas)


def escrever_md(nome: str, partes: list[str]) -> Path:
    caminho = EDA / nome
    caminho.write_text("\n\n".join(partes) + "\n", encoding="utf-8")
    print(f"tabelas: {caminho.relative_to(RAIZ)}")
    return caminho
