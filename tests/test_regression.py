"""Independent numerical checks of the C implementation using NumPy.

Python reference fits are tests only, never the project's training pipeline.
Run: python -m unittest discover -s tests -v
"""
from pathlib import Path
import csv
import subprocess
import tempfile
import unittest
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
HEADER = "industry_code,ai_exposure,log_pay_2022,log_employment_2022,employment_change_pct\n"

class RegressionTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        subprocess.run(["make"], cwd=ROOT, check=True, capture_output=True)

    def test_coefficients_hc3_predictions_and_cv(self):
        rng = np.random.default_rng(123)
        n = 125
        ai = rng.normal(size=n)
        wage = rng.normal(10, .8, n)
        size = rng.normal(12, 1.5, n)
        # Heteroskedastic synthetic data with a known nonlinear component.
        y = 7 - 2*wage + .4*size + 3*ai - .6*ai**2 + rng.normal(size=n)*(1+np.abs(ai))
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            inp = tmp / "input.csv"
            with inp.open("w") as f:
                f.write(HEADER)
                for i in range(n):
                    f.write(f"{1000+i},{ai[i]:.17g},{wage[i]:.17g},{size[i]:.17g},{y[i]:.17g}\n")
            subprocess.run([str(ROOT / "build/regression"), str(inp), str(tmp)], check=True, capture_output=True)
            def read(name):
                with (tmp / name).open() as f:
                    return list(csv.DictReader(f))
            coeff, predictions, metrics = read("coefficients.csv"), read("predictions.csv"), read("metrics.csv")
            for model, X in [("mean", np.ones((n, 1))), ("controls", np.column_stack([np.ones(n), wage, size])),
                             ("ai_linear", np.column_stack([np.ones(n), wage, size, ai])),
                             ("ai_quadratic", np.column_stack([np.ones(n), wage, size, ai, ai**2]))]:
                b = np.linalg.lstsq(X, y, rcond=None)[0]
                actual = [r for r in coeff if r["model"] == model]
                np.testing.assert_allclose([float(r["estimate"]) for r in actual], b, rtol=1e-9, atol=1e-9)
                inv = np.linalg.inv(X.T@X)
                h = np.einsum("ij,jk,ik->i", X, inv, X)
                e = y-X@b
                meat = X.T@(((e/(1-h))**2)[:,None]*X)
                se = np.sqrt(np.diag(inv@meat@inv))
                np.testing.assert_allclose([float(r["hc3_se"]) for r in actual], se, rtol=1e-8, atol=1e-9)
                pred = [r for r in predictions if r["model"] == model]
                folds = np.array([int(r["fold"]) for r in pred])
                oof = np.array([float(r["oof_prediction"]) for r in pred])
                self.assertEqual(set(folds), set(range(5)))
                for k in range(5):
                    train, test = folds != k, folds == k
                    bk = np.linalg.lstsq(X[train], y[train], rcond=None)[0]
                    np.testing.assert_allclose(oof[test], X[test]@bk, atol=1e-9)
                r = next(r for r in metrics if r["model"] == model)
                self.assertAlmostEqual(float(r["cv_rmse"]), np.sqrt(np.mean((y-oof)**2)), places=9)
                np.testing.assert_allclose([float(r["leverage"]) for r in pred], h, atol=1e-9)
                cook = e**2/(X.shape[1]*np.sum(e**2)/(n-X.shape[1]))*h/(1-h)**2
                np.testing.assert_allclose([float(r["cooks_distance"]) for r in pred], cook, atol=1e-8)

    def test_invalid_input_is_rejected(self):
        valid = [f"{1000+i},{i%7},{10+i/100},{12+(i*i)%11},{i%9}\n" for i in range(40)]
        cases = ["wrong,header\n", HEADER+"".join(valid[:10]),
                 HEADER+"".join(valid[:20]+[valid[19]]+valid[21:]),
                 HEADER+"".join(valid).replace("1000,0,", "1000,nan,", 1),
                 HEADER+"".join(valid).replace("1000,0,", "1000,0,extra,", 1)]
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            for content in cases:
                inp = tmp / "bad.csv"
                inp.write_text(content)
                result = subprocess.run([str(ROOT / "build/regression"), str(inp), str(tmp)], capture_output=True, text=True)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("Error:", result.stderr)

if __name__ == "__main__":
    unittest.main()
