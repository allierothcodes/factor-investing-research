import io
import zipfile
import numpy as np
import pandas as pd
import pytest
from factorlab.data import ASSETS, parse_monthly
from factorlab.backtest import Config, STRATEGIES, simulate, targets
from factorlab.metrics import statistics, paired_bootstrap

@pytest.fixture
def synthetic():
    idx=pd.period_range("2000-01",periods=120,freq="M")
    rng=np.random.default_rng(21)
    r=rng.normal(.006,.035,(len(idx),6))
    df=pd.DataFrame(r,index=idx,columns=ASSETS)
    return df.assign(Market=r.mean(axis=1),RF=.001)

def test_metrics():
    r=[-.20,.10,.10]
    x=statistics(r,[0,0,0])
    assert x["max_drawdown"]==pytest.approx(.20)
    assert x["cumulative"]==pytest.approx(.8*1.1**2-1)
    assert x["cagr"]==pytest.approx((.8*1.1**2)**4-1)
    assert x["volatility"]==pytest.approx(np.std(r,ddof=1)*np.sqrt(12))
    assert x["sharpe"]==pytest.approx(np.mean(r)/np.std(r,ddof=1)*np.sqrt(12))

def test_portfolio_parser(tmp_path):
    f=tmp_path/"p.zip"
    with zipfile.ZipFile(f,"w") as z:
        z.writestr("p.csv","header\nAverage Value Weighted Returns -- Monthly\n,SMALL LoBM,ME1 BM2,SMALL HiBM,BIG LoBM,ME2 BM2,BIG HiBM\n200001,1,2,3,4,5,6\n200002,2,3,4,5,6,7\n\nAverage Equal Weighted Returns -- Monthly\n,ignored\n200001,5\n")
    x=parse_monthly(f,True)
    assert list(x.columns)==ASSETS
    assert x.shape==(2,6)
    assert x.iloc[0,-1]==.06

@pytest.mark.parametrize("strategy",STRATEGIES[1:])
def test_constraints_and_chronology(synthetic,strategy):
    cfg=Config(start="2006-01",end="2009-12")
    out=simulate(synthetic,strategy,cfg)
    reb=out.index.month.isin([1,4,7,10])
    np.testing.assert_allclose(out[ASSETS].sum(axis=1),1)
    assert out[ASSETS].min().min()>=-1e-9
    assert out.loc[reb,ASSETS].max().max()<=cfg.cap+1e-9
    assert (out.loc[~reb,"turnover"]==0).all()
    np.testing.assert_allclose(1+out.net,(1+out.gross)*(1-out.turnover*cfg.cost_bps/10000))
    changed=synthetic.copy()
    changed.loc["2007-01":,ASSETS]*=2
    alt=simulate(changed,strategy,cfg)
    pd.testing.assert_frame_equal(out.loc[:"2006-12"],alt.loc[:"2006-12"])
    # January target cannot see December or January return with skip=1.
    changed=synthetic.copy()
    changed.loc["2006-12",ASSETS]*=4
    alt=simulate(changed,strategy,cfg)
    np.testing.assert_allclose(out.loc["2007-01",ASSETS],alt.loc["2007-01",ASSETS])

def test_drift_and_one_way_cost(synthetic):
    cfg=Config(start="2006-01",end="2006-04",cost_bps=50)
    x=simulate(synthetic,"Equal weight",cfg)
    w=np.full(6,1/6)
    for d in x.index[:3]:
        np.testing.assert_allclose(x.loc[d,ASSETS],w)
        r=synthetic.loc[d,ASSETS].to_numpy()
        w=w*(1+r)/(1+w@r)
    turn=.5*np.abs(w-1/6).sum()
    assert x.iloc[-1].turnover==pytest.approx(turn)
    assert x.iloc[-1].net==pytest.approx((1-.005*turn)*(1+x.iloc[-1].gross)-1)

def test_market(synthetic):
    x=simulate(synthetic,"Market",Config(start="2006-01",end="2009-12"))
    np.testing.assert_allclose(x.net,synthetic.loc["2006-01":"2009-12","Market"])
    assert x.turnover.sum()==0

def test_optimizer_known_diagonal():
    # Independent inverse-variance closed-form solution for diagonal covariance.
    r=np.vstack([np.diag([1.,2.,3.,4.,5.,6.]),-np.diag([1.,2.,3.,4.,5.,6.])])*.01
    expected=1/np.arange(1,7,dtype=float)**2
    expected/=expected.sum()
    np.testing.assert_allclose(targets(r,np.zeros(len(r)),"Minimum variance",1),expected,atol=2e-5)

def test_bootstrap_pairing(synthetic):
    r=synthetic.Market
    b=paired_bootstrap(r,r,synthetic.RF,draws=100)
    assert all(b[k]==0 for k in ["delta","lo","hi","family_lo","family_hi"])
    assert b==paired_bootstrap(r,r,synthetic.RF,draws=100)

def test_invalid_cap(synthetic):
    with pytest.raises(ValueError):
        targets(synthetic[ASSETS],synthetic.RF,"Minimum variance",.1)
