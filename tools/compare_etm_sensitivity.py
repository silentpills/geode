"""Two isolated ETM sensitivities on GeoDE's real reference station series.
Run at the fork root via .pixi/envs/default/bin/python -I -B tools/compare_etm_sensitivity.py
Reads only JSON blobs, never imports upstream code or opens the production DB.

Follow the component-wise weighted fit in upstream geode/tests/reference/matlab/
toy_arma/real_series.m. Only change one term at a time.  SAJA has a single
postseismic term for Maule 2010 (column 7). IGM1 stays intact. Vary only the
vertical rate prior per geode/etm/stacker/constraints/vertical_velocity.py.
Formal standard deviations assume independent, known per-epoch error scales.
No reclassification of outliers, ETM refit pipeline, GLS or network stack.
"""

import json
import subprocess

import numpy as np

REV = "3290b472b5608ab0acffe60f69e9b87bea3ca75b"


def fit(A, y, sigma, prior=False):
    X = A / sigma[:, None]
    z = y / sigma
    if prior:
        # Pseudo-observation 0 +/- 2 mm/yr on the second coefficient.
        X = np.vstack((X, np.eye(1, X.shape[1], 1) / 2.0))
        z = np.append(z, 0.0)
    u, s, vt = np.linalg.svd(X, full_matrices=False)
    if s[-1] <= 1e-11 * s[0]:
        raise ValueError("poorly determined fit")
    B = vt.T / s
    coef = B @ (u.T @ z)
    cov = B @ B.T
    model = A @ coef
    rms = np.sqrt(np.average((model - y) ** 2, weights=sigma**-2))
    return coef, cov, model, rms


def compare(name):
    path = f"geode/tests/reference/matlab/arg.{name}.json"
    data = json.loads(subprocess.check_output(["git", "show", f"{REV}:{path}"]))
    obs = data["observations"]
    A = np.asarray(data["design_matrix"], float)
    mjd = np.asarray(obs["time_vector_mjd"], float)
    assert np.allclose(A[:, 0], 1)
    assert np.allclose(A[:, 1] - A[0, 1], (mjd - mjd[0]) / 365.25, atol=0.01)
    print(name, "epochs", len(mjd), "span_yr", round(np.ptp(mjd) / 365.25, 2))
    for i, comp in enumerate("NEU"):
        r = data["raw_results"][i]
        keep = np.asarray(r["outlier_flags"], bool)
        y = 1000 * np.asarray(obs["neu"][i], float)[keep]
        sigma = 1000 * np.asarray(r["obs_sigmas"], float)[keep]
        assert np.isfinite(y).all() and np.isfinite(sigma).all() and (sigma > 0).all()
        full = A[keep]
        base = fit(full, y, sigma)
        cases = [("full", full, base)]
        if name == "saja_ppp":
            assert full.shape[1] == 7 and np.all(np.diff(full[:, 6]) >= 0)
            cases.append(("no_Maule", full[:, :6], fit(full[:, :6], y, sigma)))
        for label, design, plain in cases:
            for prior in [False, True] if comp == "U" else [False]:
                coef, cov, model, wrms = fit(design, y, sigma, True) if prior else plain
                if prior:
                    expected = plain[0][1] * 4 / (4 + plain[1][1, 1])
                    np.testing.assert_allclose(coef[1], expected, atol=1e-7)
                d = model - base[2]
                last = design[-1]
                print(
                    f"{comp} {len(y):4d} {label:8s} prior={int(prior)}"
                    f" rate={coef[1]:+.5f} +/-{np.sqrt(cov[1, 1]):.5f}"
                    f" d_rate={coef[1] - base[0][1]:+.5f}"
                    f" d_last={d[-1]:+.5f} last_sigma={np.sqrt(last @ cov @ last):.5f}"
                    f" max_abs_d={np.max(np.abs(d)):.5f} WRMS={wrms:.5f}"
                )


print("Source", REV, "independent-epoch WLS, fixed masks and sigmas")
print(
    "Rates [mm/yr], formal 1 sigma. Position shifts [mm] relative to full no-prior fit."
)
print(
    "d_last = fitted last retained epoch shift, max_abs_d = largest fitted position shift."
)
for station in ("saja_ppp", "igm1_igs20"):
    compare(station)
