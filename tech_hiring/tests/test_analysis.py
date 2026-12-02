"""Independent C numerical checks and critical QWI disclosure/aggregation checks."""
from pathlib import Path
import importlib.util
import subprocess
import tempfile
import unittest
import numpy as np
import pandas as pd

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location("tech_prepare",ROOT/"scripts/prepare.py")
prep=importlib.util.module_from_spec(spec)
spec.loader.exec_module(prep)

class NumericalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        (ROOT/"build").mkdir(exist_ok=True)
        subprocess.run(["cc","-O2","-std=c11",str(ROOT/"src/regression.c"),"-lm","-o",str(ROOT/"build/regression")],check=True)

    def test_centered_ols_hc3_and_training_only_fold_predictions(self):
        rng=np.random.default_rng(2026)
        n=42
        raw=np.column_stack([rng.normal(10,2,n),rng.normal(8,.6,n),rng.normal(0,12,n)])
        y=-15+raw@np.array([1.5,-2.5,.3])+rng.normal(size=n)*(1+np.abs(raw[:,2])/8)
        with tempfile.TemporaryDirectory() as tmp:
            tmp=Path(tmp)
            frame=pd.DataFrame({"state_fips":np.arange(1,n+1),"log_tech_employment_2022":raw[:,0],
                                "log_young_earnings_2022":raw[:,1],"pretrend_gap_logpoints":raw[:,2],
                                "hiring_growth_gap_logpoints":y})
            frame.to_csv(tmp/"input.csv",index=False,lineterminator="\n")
            subprocess.run([str(ROOT/"build/regression"),str(tmp/"input.csv"),str(tmp)],check=True,capture_output=True)
            coeff=pd.read_csv(tmp/"coefficients.csv")
            preds=pd.read_csv(tmp/"predictions.csv")
            metrics=pd.read_csv(tmp/"metrics.csv")
            for model,k in [("mean",0),("baseline",2),("with_pretrend",3)]:
                X=np.column_stack([np.ones(n),raw[:,:k]-raw[:,:k].mean(axis=0)])
                beta=np.linalg.lstsq(X,y,rcond=None)[0]
                c=coeff.query("model==@model")
                np.testing.assert_allclose(c.estimate,beta,atol=1e-9)
                inv=np.linalg.inv(X.T@X)
                h=np.einsum("ij,jk,ik->i",X,inv,X)
                residual=y-X@beta
                cov=inv@(X.T@(((residual/(1-h))**2)[:,None]*X))@inv
                np.testing.assert_allclose(c.hc3_se,np.sqrt(np.diag(cov)),atol=1e-8)
                p=preds.query("model==@model")
                np.testing.assert_allclose(p.leverage,h,atol=1e-9)
                for fold in range(5):
                    test=p.fold.to_numpy()==fold
                    center=raw[~test,:k].mean(axis=0)
                    Xt=np.column_stack([np.ones(sum(~test)),raw[~test,:k]-center])
                    Xv=np.column_stack([np.ones(sum(test)),raw[test,:k]-center])
                    b=np.linalg.lstsq(Xt,y[~test],rcond=None)[0]
                    np.testing.assert_allclose(p.oof_prediction.to_numpy()[test],Xv@b,atol=1e-9)
                expected=np.sqrt(np.mean((y-p.oof_prediction.to_numpy())**2))
                self.assertAlmostEqual(metrics.query("model==@model").iloc[0].cv_rmse,expected,places=9)
                self.assertAlmostEqual(c.iloc[0].estimate,y.mean(),places=10)

class SourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source,_=prep.load_source()

    def test_suppressed_positive_value_is_excluded(self):
        source=self.source.copy()
        mask=(source.geography=="06")&(source.industry=="5132")&(source.agegrp=="A03")&(source.year=="2022")&(source.quarter=="1")
        self.assertEqual(mask.sum(),1)
        source.loc[mask,"sHirN"]="5"
        source.loc[mask,"HirN"]="999"
        row,reasons=prep.state_record(source,"06")
        self.assertIsNone(row)
        self.assertTrue(any("suppressed" in reason for reason in reasons))

    def test_missing_quarter_is_not_zero_filled(self):
        source=self.source.copy()
        mask=(source.geography=="06")&(source.industry=="5415")&(source.agegrp=="A03")&(source.year=="2024")&(source.quarter=="4")
        row,reasons=prep.state_record(source[~mask],"06")
        self.assertIsNone(row)
        self.assertTrue(any("missing" in reason for reason in reasons))

    def test_age_aggregation_and_earnings_weights(self):
        row,reasons=prep.state_record(self.source,"06")
        self.assertEqual(reasons,[])
        s=self.source[self.source.geography=="06"]
        older=s[(s.year=="2024")&s.agegrp.isin(["A05","A06"])]
        self.assertEqual(row["older_2024"],pd.to_numeric(older.HirN).sum())
        base=s[(s.year=="2022")&(s.agegrp=="A03")]
        weights=pd.to_numeric(base.EmpS)
        expected=np.average(pd.to_numeric(base.EarnS),weights=weights)
        self.assertAlmostEqual(row["young_monthly_earnings_2022"],expected,places=10)

if __name__=="__main__":
    unittest.main()
