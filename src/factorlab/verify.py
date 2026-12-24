"""Independent audit: alternative parsing, position accounting, KKT and metrics."""
from pathlib import Path
import csv
import io
import json
import math
import statistics as st
import zipfile
import numpy as np
import pandas as pd
from .data import ASSETS, load
from .backtest import Config, STRATEGIES, simulate
from .metrics import statistics

def raw_table(path,marker):
    with zipfile.ZipFile(path) as z:
        lines=z.read(z.namelist()[0]).decode("latin1").splitlines()
    i=next(i for i,x in enumerate(lines) if marker in x)
    if marker.startswith("Average"):
        i+=1
    out={}
    for r in csv.reader(io.StringIO("\n".join(lines[i+1:]))):
        if not r or len(r[0].strip())!=6 or not r[0].strip().isdigit():
            break
        out[r[0].strip()]=[float(x)*.01 for x in r[1:]]
    return out

def verify(directory=Path("data"), output=Path("local_outputs")):
    df,_=load(directory)
    portfolios=raw_table(directory/"ftp_202412_6_Portfolios_2x3_CSV.zip","Average Value Weighted Returns -- Monthly")
    factors=raw_table(directory/"ftp_202412_F-F_Research_Data_Factors_CSV.zip",",Mkt-RF")
    assert len(portfolios)==len(factors)==len(df)==1182
    for d,row in df.iterrows():
        key=d.strftime("%Y%m")
        np.testing.assert_allclose(row[ASSETS],portfolios[key],atol=1e-14,rtol=0)
        f=factors[key]
        assert abs(row.Market-f[0]-f[3])<1e-14 and abs(row.RF-f[3])<1e-14
    cfg=Config()
    audit={"source_months":len(df),"evaluation_months":360,"strategies":{}}
    for s in STRATEGIES:
        x=simulate(df,s,cfg)
        capital=peak=1.
        max_dd=0.
        holdings=None
        returns=[]
        gross_returns=[]
        turnovers=[]
        kkt_gap=0.
        for d,row in x.iterrows():
            actual=portfolios[d.strftime("%Y%m")]
            if s=="Market":
                f=factors[d.strftime("%Y%m")]
                net=f[0]+f[3]
                gross=net
                t=0.
            else:
                w=row[ASSETS].to_numpy(float)
                rebalance=holdings is None or d.month in (1,4,7,10)
                if holdings is None:
                    t=0.
                else:
                    old=holdings/capital
                    t=sum(abs(float(a-b)) for a,b in zip(w,old))/2
                    if not rebalance:
                        np.testing.assert_allclose(old,w,atol=1e-10,rtol=0)
                if rebalance:
                    assert abs(sum(w)-1)<1e-9 and min(w)>=-1e-9 and max(w)<=cfg.cap+1e-9
                if rebalance and s in ("Minimum variance","Mean variance"):
                    idx=df.index.get_loc(d)
                    h=df.iloc[idx-cfg.skip-cfg.window:idx-cfg.skip]
                    r=h[ASSETS].to_numpy()
                    cov=np.cov(r.T)
                    grad=cov@w if s=="Minimum variance" else cfg.risk_aversion*cov@w-(r-h.RF.to_numpy()[:,None]).mean(axis=0)
                    # A feasible transfer from any positive donor to uncapped recipient must not lower objective.
                    gap=max([0.]+[float(grad[i]-grad[j]) for i in range(6) for j in range(6) if w[i]>1e-6 and w[j]<cfg.cap-1e-6])
                    kkt_gap=max(gap,kkt_gap)
                    assert gap<2e-6, (s,d,gap)
                gross=sum(float(a)*b for a,b in zip(w,actual))
                invested=capital*(1-cfg.cost_bps/10000*(t if rebalance else 0))
                holdings=np.array([invested*float(a)*(1+b) for a,b in zip(w,actual)])
                net=holdings.sum()/capital-1
                if not rebalance:
                    t=0.
            assert abs(net-row.net)<1e-10 and abs(gross-row.gross)<1e-10 and abs(t-row.turnover)<1e-10
            capital*=1+net
            peak=max(peak,capital)
            max_dd=max(max_dd,1-capital/peak)
            returns.append(net)
            gross_returns.append(gross)
            turnovers.append(t)
        rf=[factors[d.strftime("%Y%m")][3] for d in x.index]
        excess=[r-f for r,f in zip(returns,rf)]
        cagr=capital**(12/len(returns))-1
        calculated={"cumulative":capital-1,"cagr":cagr,"volatility":st.stdev(returns)*math.sqrt(12),
                    "sharpe":st.mean(excess)/st.stdev(excess)*math.sqrt(12),
                    "sortino":st.mean(excess)*math.sqrt(12)/math.sqrt(st.mean([min(e,0)**2 for e in excess])),
                    "max_drawdown":max_dd,"calmar":cagr/max_dd}
        reported=statistics(x.net,df.RF.loc[x.index])
        for k,v in calculated.items():
            assert abs(v-reported[k])<1e-9,(s,k,v,reported[k])
        # Same independent compound check on gross performance.
        assert abs(math.prod(1+r for r in gross_returns)-1-statistics(x.gross,rf)["cumulative"])<1e-9
        audit["strategies"][s]={"annual_turnover":st.mean(turnovers)*12,"max_kkt_transfer_violation":kkt_gap,**calculated}
    # Independent reconstruction of the primary bootstrap via sums and sums of squares.
    # Same deterministic block-start stream; use direct loop assembly, not metrics.py.
    base=simulate(df,"Equal weight",cfg).net.to_numpy()
    rf=df.RF.loc[cfg.start:cfg.end].to_numpy()
    n=len(base)
    inference=pd.read_csv(output/"inference.csv") if (output/"inference.csv").exists() else None
    audit["bootstrap_primary"]={}
    for name in STRATEGIES[2:]:
        alt=simulate(df,name,cfg).net.to_numpy()
        rng=np.random.default_rng(20261224)
        offsets=rng.integers(0,n,size=(5000,math.ceil(n/12)))
        deltas=[]
        for starts in offsets:
            ids=[(int(start)+j)%n for start in starts for j in range(12)][:n]
            def ratio(e):
                z=e[ids]
                total=float(z.sum())
                variance=(float(z@z)-total**2/n)/(n-1)
                return math.sqrt(12)*total/n/math.sqrt(variance)
            deltas.append(ratio(alt-rf)-ratio(base-rf))
        ordered=sorted(deltas)
        def quantile(q):
            index=(len(ordered)-1)*q
            left=int(index)
            frac=index-left
            return ordered[left]*(1-frac)+ordered[min(left+1,len(ordered)-1)]*frac
        bounds=[quantile(q) for q in (.025,.975,.025/3,1-.025/3)]
        audit["bootstrap_primary"][name]=dict(zip(("lo","hi","family_lo","family_hi"),bounds))
        if inference is not None:
            row=inference[(inference.strategy==name)&(inference.block==12)].iloc[0]
            np.testing.assert_allclose(row[["lo","hi","family_lo","family_hi"]].to_numpy(float),bounds,atol=1e-9,rtol=0)
    output.mkdir(parents=True,exist_ok=True)
    (output/"verification.json").write_text(json.dumps(audit,indent=2)+"\n")
    print("Independent raw-series, holdings, gross/net, KKT and financial metric checks passed.")
    return audit

if __name__=="__main__":
    verify()
