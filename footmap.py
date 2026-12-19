"""Foot-shaped plantar pressure heatmap.

Only 8 sensors are measured per foot. The smooth map is a Gaussian-weighted
blend of the 8 sensor values, drawn inside a foot outline. It is a
visualisation aid: colour between sensors is estimated, not measured.
"""
import numpy as np
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Ellipse, PathPatch
from matplotlib.path import Path as MPath
from scipy.interpolate import splev, splprep

from gait import SENSOR_X, SENSOR_Y

# light (low pressure) -> deep red (high pressure)
PRESSURE_CMAP = LinearSegmentedColormap.from_list(
    "pressure_red", ["#fbf1ee", "#f7c6b8", "#ef8a73", "#dc3b30", "#a8101f", "#5c0011"])
PRESSURE_CMAP.set_bad(alpha=0)

# Foot outline in a local frame: u = toward big-toe side (+) / little-toe side (-),
# v = heel (-) to toes (+), in the same arbitrary units as the sensor table.
SOLE_UV = np.array([
    (0, -1030), (130, -1000), (215, -900), (258, -720), (275, -480), (262, -200),
    (282, 50), (325, 300), (360, 520), (368, 700), (340, 850), (262, 925),
    (150, 950), (40, 940), (-70, 912), (-172, 866), (-252, 790), (-300, 650),
    (-318, 450), (-310, 200), (-292, -100), (-272, -420), (-250, -720),
    (-210, -900), (-125, -1000)])
# toes: (u, v, width, height, tilt in degrees), big toe first
TOES_UV = [(232, 1040, 190, 225, 8), (85, 1040, 100, 135, 4), (-25, 1010, 90, 118, 0),
           (-125, 965, 82, 104, -8), (-215, 895, 72, 92, -16)]


def _smooth_outline(points, n=300):
    p = np.vstack([points, points[:1]])
    tck, _ = splprep([p[:, 0], p[:, 1]], s=len(p) * 60, per=1)
    u, v = splev(np.linspace(0, 1, n), tck)
    return np.column_stack([u, v])


def _to_xy(uv, side):
    """Local (u, v) -> sensor-table (X, Y). Big-toe side faces the body's midline."""
    uv = np.atleast_2d(np.asarray(uv, float))
    if side == "Left":
        return np.column_stack([-500 + uv[:, 0], uv[:, 1]])
    return np.column_stack([500 - uv[:, 0], uv[:, 1]])


class FootMap:
    """One foot drawn on a matplotlib Axes; update() redraws it with new sensor values."""

    def __init__(self, ax, side="Left", vmin=0, vmax=50, cmap=PRESSURE_CMAP,
                 title=None, show_sensors=True, resolution=12, sigma=210):
        self.ax = ax
        self.X, self.Y = SENSOR_X[side], SENSOR_Y
        self.sole = _to_xy(_smooth_outline(SOLE_UV), side)
        self.toes = []
        for u, v, w, h, tilt in TOES_UV:
            cx, cy = _to_xy([u, v], side)[0]
            self.toes.append((cx, cy, w, h, tilt if side == "Left" else -tilt))

        # pixel grid covering the foot
        xs = np.concatenate([self.sole[:, 0], [t[0] - t[2] for t in self.toes], [t[0] + t[2] for t in self.toes]])
        ys = np.concatenate([self.sole[:, 1], [t[1] + t[3] for t in self.toes]])
        self.extent = (xs.min() - 30, xs.max() + 30, ys.min() - 30, ys.max() + 30)
        gx = np.arange(self.extent[0], self.extent[1], resolution)
        gy = np.arange(self.extent[2], self.extent[3], resolution)
        GX, GY = np.meshgrid(gx, gy)
        pixels = np.column_stack([GX.ravel(), GY.ravel()])

        # which pixels are inside the sole or a toe
        inside = MPath(self.sole).contains_points(pixels)
        for cx, cy, w, h, tilt in self.toes:
            a = np.deg2rad(tilt)
            dx, dy = pixels[:, 0] - cx, pixels[:, 1] - cy
            xr = dx * np.cos(a) + dy * np.sin(a)
            yr = -dx * np.sin(a) + dy * np.cos(a)
            inside |= (xr / (w / 2)) ** 2 + (yr / (h / 2)) ** 2 <= 1
        self.mask = ~inside.reshape(GX.shape)
        self.shape = GX.shape

        # weight of each sensor at each pixel; fades out far from all sensors
        d2 = (pixels[:, None, 0] - self.X) ** 2 + (pixels[:, None, 1] - self.Y) ** 2
        w = np.exp(-d2 / (2 * sigma ** 2))
        self.weights = w / np.maximum(w.sum(axis=1, keepdims=True), np.exp(-1.3 ** 2 / 2))

        self.image = ax.imshow(self._field(np.zeros(8)), origin="lower", extent=self.extent,
                               cmap=cmap, vmin=vmin, vmax=vmax, interpolation="bilinear")
        ax.add_patch(PathPatch(MPath(self.sole), fill=False, lw=1.3, ec="#3d3a36"))
        for cx, cy, w_, h, tilt in self.toes:
            ax.add_patch(Ellipse((cx, cy), w_, h, angle=tilt, fill=False, lw=1.1, ec="#3d3a36"))
        if show_sensors:
            ax.plot(self.X, self.Y, "o", ms=2.5, color="#3d3a36", alpha=0.5)
        ax.set_xlim(self.extent[:2])
        ax.set_ylim(self.extent[2:])
        ax.set_aspect("equal")
        ax.axis("off")
        if title:
            ax.set_title(title, fontsize=10)

    def _field(self, values8):
        z = (self.weights @ np.asarray(values8, float)).reshape(self.shape)
        return np.ma.array(z, mask=self.mask)

    def update(self, values8):
        """Redraw with 8 new sensor values (same order as the data columns)."""
        self.image.set_data(self._field(values8))
        return self.image
    