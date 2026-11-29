# Finds the camera position, heading, tilt and lens that best line up known places with where
# they appear in a reference photo. Brute-force search over a grid of positions; for each
# position, heading and tilt are searched together with numpy; the lens is fixed from the photo's EXIF. No scipy needed.
# Usage: python3 world/source/terrain/match_camera.py A   (or B)
import json, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
W = os.path.join(HERE, "..", "dem-raw", "work")
OX, OY = 342911, 5098980
core = np.fromfile(os.path.join(W, "core_10m.bin"), "<f4").reshape(800, 800)
back = np.fromfile(os.path.join(W, "backdrop_20m.bin"), "<f4").reshape(1800, 1800)


def ground(x, y):
    c = (x + OX - 338911) / 10 - .5; r = (5100980 - (y + OY)) / 10 - .5
    if 0 <= c < 799 and 0 <= r < 799:
        return float(core[int(r), int(c)])
    c = (x + OX - 322911) / 20 - .5; r = (5109980 - (y + OY)) / 20 - .5
    return float(back[int(r), int(c)])


# Local positions in meters from the pass (UTM 32N), heights: published summit heights where the
# grid shaves narrow summits, otherwise ground height (None).
PLACES = {
    "Verte": (-281.3, -10196.3, 4122), "Mont Blanc": (-8712.2, -21303.6, 4806),
    "Petit Dru": (-1461.4, -10366.2, 3733), "Argentiere": (-3252.1, -4644.4, None),
    "Chamonix": None,
}

# Pixel positions read off the 1600 px wide copies of the photos.
PHOTOS = {
    # lens from the photos' EXIF (35 mm equivalent): A 39 mm, B 58 mm, both 20 Sep 2019, 4 minutes apart
    "A": dict(size=(1600, 1067), lens=39, obs={"Verte": (305, 300), "Petit Dru": (510, 378), "Mont Blanc": (935, 438)},
              search=[(x, y) for x in range(-3000, 1001, 100) for y in range(-3000, 1001, 100)]),
    "B": dict(size=(1600, 1067), lens=58, obs={"Mont Blanc": (305, 128), "Chamonix": (930, 615)},
              search=[(x, y) for x in range(-3000, 1001, 100) for y in range(-3000, 1001, 100)]),
}


def visible(cam, p, margin=0.0):
    """True if the straight line from cam to place p clears the ground (with curvature)."""
    x, y, z = p
    if z is None:
        z = ground(x, y) + 2
    d = np.hypot(x - cam[0], y - cam[1])
    for t in np.linspace(0.01, 1 - min(0.5, 600 / d), 400):
        px, py = cam[0] + t * (x - cam[0]), cam[1] + t * (y - cam[1])
        line = cam[2] + t * (z - cam[2]) - (t * d) ** 2 / (2 * 6371000) * (1 - 0.13)
        if ground(px, py) > line + margin:
            return False
    return True


def setup_places():
    import subprocess
    o = subprocess.run(["gdaltransform", "-s_srs", "EPSG:4326", "-t_srs", "EPSG:32632"],
                       input="6.8694 45.9237", capture_output=True, text=True).stdout.split()
    PLACES["Chamonix"] = (float(o[0]) - OX, float(o[1]) - OY, None)  # Chamonix town centre (OSM)


def solve(photo, eye=1.6):
    w, h = photo["size"]
    names = list(photo["obs"])
    uv = np.array([photo["obs"][n] for n in names], float)
    yaw = np.radians(np.arange(150, 260, 0.25))[:, None, None]
    pitch = np.radians(np.arange(-20, 20, 0.25))[None, :, None]
    f = np.array([photo["lens"] / 36 * w])[None, None, :]
    fwd = np.stack(np.broadcast_arrays(np.sin(yaw) * np.cos(pitch), np.cos(yaw) * np.cos(pitch), np.sin(pitch) + 0 * yaw))
    right = np.stack(np.broadcast_arrays(np.cos(yaw) + 0 * pitch, -np.sin(yaw) + 0 * pitch, 0 * yaw + 0 * pitch))
    up = np.cross(right, fwd, axis=0)
    best = None
    for (px, py) in photo["search"]:
        cz = ground(px, py) + eye
        if not all(visible((px, py, cz), PLACES[n]) for n in names):
            continue  # a camera that can't see the peaks can't have taken the photo
        err = 0
        for k, n in enumerate(names):
            x, y, z = PLACES[n]
            if z is None:
                z = ground(x, y)
            d = np.array([x - px, y - py, z - cz])
            d[2] -= (d[0]**2 + d[1]**2) / (2 * 6371000) * (1 - 0.13)  # curvature and refraction
            zc = np.tensordot(d, fwd, 1); xr = np.tensordot(d, right, 1); yu = np.tensordot(d, up, 1)
            u = w / 2 + f * xr / zc; v = h / 2 - f * yu / zc
            err = err + (u - uv[k, 0])**2 + (v - uv[k, 1])**2
        i = np.unravel_index(np.argmin(err), err.shape)
        e = float(err[i])
        if best is None or e < best[0]:
            best = (e, px, py, i)
    e, px, py, (iy, ip, jf) = best
    fpx = photo["lens"] / 36 * w
    return dict(rms_px=round((e / len(names))**.5, 1), x=px, y=py, ground_m=round(ground(px, py)),
                yaw_deg=round(150 + iy * 0.25, 2), pitch_deg=round(-20 + ip * 0.25, 2),
                lens_mm=round(36 * fpx / w, 1))


if __name__ == "__main__":
    setup_places()
    which = sys.argv[1]
    print(json.dumps({which: solve(PHOTOS[which])}))
