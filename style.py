"""Shared visual style for every figure: blush background, rose-to-plum
pressure colours, dusty blue / raspberry for the two groups, serif titles.

Group colours were checked for colour-blind separation (OKLab distance:
19 normal vision, 13 protanopia, 9 deuteranopia).
"""
import logging

import matplotlib as mpl
from matplotlib.colors import LinearSegmentedColormap

# --- palette ---
BACKGROUND = "#fdf7f5"      # blush cream
INK = "#3a2830"             # plum-black text
MUTED = "#8a7279"           # secondary text
LINE = "#d9c5c3"            # axes and outlines
GRID = "#f1e2df"
ACCENT = "#b8325e"          # raspberry highlight (cursor, force arrows)

CONTROL = "#6f8fb3"         # dusty blue
PD = "#c8507a"              # raspberry rose
GROUP_COLORS = {"Control": CONTROL, "Parkinson's": PD}
LEFT = "#c4adb6"            # left foot (light mauve, matches the walker's far leg)
RIGHT = "#4a2c3d"           # right foot (plum, matches the walker's near leg)

# low pressure (blush) -> high pressure (deep plum)
PRESSURE_CMAP = LinearSegmentedColormap.from_list(
    "pressure_rose", ["#fdf7f5", "#f8dde0", "#f0aebb", "#dd7490", "#b23f66", "#6b1d40"])
PRESSURE_CMAP.set_bad(alpha=0)
# less in Parkinson's (sage) <- no difference (blush) -> more in Parkinson's (raspberry)
DIFF_CMAP = LinearSegmentedColormap.from_list(
    "diff_sage_rose", ["#3f7266", "#9fc2b6", "#f6efed", "#eaa6b8", "#a8325a"])
DIFF_CMAP.set_bad(alpha=0)

# first installed font is used (Didot / Avenir Next ship with macOS)
SERIF = ["Didot", "Bodoni 72", "Baskerville", "Gelasio", "Georgia", "DejaVu Serif"]
SANS = ["Avenir Next", "Avenir", "Inter", "Helvetica Neue", "DejaVu Sans"]


def apply():
    """Set matplotlib defaults so every figure shares the look."""
    logging.getLogger("matplotlib.font_manager").setLevel(logging.ERROR)   # silences missing-font notes
    mpl.rcParams.update({
        "figure.facecolor": BACKGROUND, "axes.facecolor": BACKGROUND, "savefig.facecolor": BACKGROUND,
        "font.family": "sans-serif", "font.sans-serif": SANS, "font.size": 10,
        "text.color": INK, "axes.labelcolor": MUTED, "xtick.color": MUTED, "ytick.color": MUTED,
        "axes.edgecolor": LINE, "axes.spines.top": False, "axes.spines.right": False,
        "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.8, "axes.axisbelow": True,
        "axes.titlesize": 11, "axes.titlecolor": INK, "axes.titlepad": 8,
        "axes.prop_cycle": mpl.cycler(color=[CONTROL, PD, MUTED]),
        "lines.linewidth": 2.2, "lines.solid_capstyle": "round",
        "legend.frameon": False, "legend.labelcolor": INK,
        "xtick.major.size": 0, "ytick.major.size": 0,
    })


def title(fig, text, **kwargs):
    """Figure title in the serif display font."""
    kwargs.setdefault("fontsize", 17)
    return fig.suptitle(text, fontfamily=SERIF, color=INK, **kwargs)
