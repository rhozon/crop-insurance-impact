"""The page's power calculator in JavaScript gives the same numbers as Python (skipped without Node)."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest
from scipy import stats

from cix import power

ROOT = Path(__file__).resolve().parents[1]
pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")


def js(expr: str):
    code = f"const C = require({json.dumps(str(ROOT / 'app' / 'core.js'))}); console.log(JSON.stringify({expr}));"
    return json.loads(subprocess.run(["node", "-e", code], capture_output=True, text=True, check=True).stdout)


def test_normal_functions():
    for z in (-4.2, -1.96, -0.3, 0.0, 0.5, 1.64, 3.7):
        assert js(f"C.pnorm({z})") == pytest.approx(stats.norm.cdf(z), rel=1e-10, abs=1e-15)
    for p in (0.001, 0.025, 0.2, 0.5, 0.8, 0.975, 0.9995):
        assert js(f"C.qnorm({p})") == pytest.approx(stats.norm.ppf(p), rel=1e-10, abs=1e-12)


def test_power_calculator_matches_python():
    for args in ((400, 0.5, 3, 4, 0.6, 1.0), (1500, 0.2, 6, 10, 0.8, 0.35), (80, 0.4, 1, 1, 0.0, 2.0)):
        a = ",".join(str(x) for x in args)
        assert js(f"C.se({a})") == pytest.approx(power.se(*args), rel=1e-12)
        assert js(f"C.mde({a},0.05,0.8)") == pytest.approx(power.mde(*args), rel=1e-9)
        eff = power.mde(*args) * 0.7
        assert js(f"C.power({eff},{a},0.05)") == pytest.approx(power.power(eff, *args), rel=1e-9)
