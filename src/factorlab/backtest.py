"""Chronological target estimation and self-financing, drifting allocations."""
from dataclasses import dataclass
import numpy as np
import pandas as pd
from scipy.optimize import minimize
from .data import ASSETS

STRATEGIES = ["Market", "Equal weight", "Inverse volatility", "Minimum variance", "Mean variance"]

@dataclass(frozen=True)
class Config:
    start: str = "1995-01"
    end: str = "2024-12"
    window: int = 60
    frequency: int = 3
    cost_bps: float = 10
    cap: float = .40
    skip: int = 1
    risk_aversion: float = 5.

def targets(history, rf, name, cap, gamma=5.):
    r = np.asarray(history, dtype=float)
    n = r.shape[1]
    if n*cap < 1-1e-12 or cap <= 0:
        raise ValueError("Infeasible cap")
    equal = np.full(n, 1/n)
    if name == "Equal weight":
        return equal
    cov = np.cov(r, rowvar=False, ddof=1)
    if name == "Inverse volatility":
        vol = np.sqrt(np.diag(cov))
        if np.any(vol <= 0):
            raise ValueError("Non-positive volatility")
        raw = 1/vol
        w = np.zeros(n)
        active = np.ones(n, dtype=bool)
        while active.any():
            proposal = (1-w.sum()) * raw[active]/raw[active].sum()
            capped = proposal > cap
            ix = np.flatnonzero(active)
            if not capped.any():
                w[ix] = proposal
                break
            w[ix[capped]] = cap
            active[ix[capped]] = False
        return w
    if name not in ("Minimum variance", "Mean variance"):
        raise ValueError(name)
    mu = np.zeros(n) if name == "Minimum variance" else (r-np.asarray(rf)[:,None]).mean(axis=0)
    g = 1 if name == "Minimum variance" else gamma
    # Scale objective to improve optimizer tolerances; does not affect minimizer.
    fun = lambda w: 1000*(.5*g*w@cov@w-mu@w)
    jac = lambda w: 1000*(g*cov@w-mu)
    result = minimize(fun, equal, jac=jac, method="SLSQP", bounds=[(0,cap)]*n,
                      constraints=[{"type":"eq","fun":lambda w:w.sum()-1,"jac":lambda w:np.ones(n)}],
                      options={"ftol":1e-11,"maxiter":300})
    w = result.x
    if not result.success or abs(w.sum()-1)>1e-8 or w.min() < -1e-8 or w.max()>cap+1e-8:
        raise RuntimeError(f"Optimizer failed: {result.message}")
    return w

def simulate(df, name, cfg=Config()):
    if cfg.frequency not in (1,3,12) or cfg.skip<0 or cfg.window<2 or cfg.cost_bps<0 or cfg.cost_bps>=10000:
        raise ValueError("Invalid configuration")
    evaluation = df.loc[cfg.start:cfg.end]
    if evaluation.empty or evaluation.index[0] != pd.Period(cfg.start,"M") or evaluation.index[-1] != pd.Period(cfg.end,"M"):
        raise ValueError("Incomplete requested evaluation")
    if name == "Market":
        return pd.DataFrame({"gross":evaluation.Market,"net":evaluation.Market,"turnover":0.,"concentration":np.nan},index=evaluation.index)
    rows, w = [], None
    for date in evaluation.index:
        idx = df.index.get_loc(date)
        if w is None or (date.month-1) % cfg.frequency == 0:
            end = idx - cfg.skip
            start = end - cfg.window
            if start < 0:
                raise ValueError("Insufficient history")
            hist = df.iloc[start:end]
            new = targets(hist[ASSETS],hist.RF,name,cfg.cap,cfg.risk_aversion)
            turnover = 0. if w is None else .5*np.abs(new-w).sum()
            w = new
        else:
            turnover = 0.
        r = df.loc[date,ASSETS].to_numpy(dtype=float)
        gross = float(w@r)
        cost = cfg.cost_bps/10000*turnover
        net = (1-cost)*(1+gross)-1
        rows.append([gross,net,turnover,float(w@w),*w])
        w = w*(1+r)/(1+gross)
        if not np.isclose(w.sum(),1,atol=1e-10):
            raise RuntimeError("Drift accounting error")
    return pd.DataFrame(rows,index=evaluation.index,columns=["gross","net","turnover","concentration",*ASSETS])
