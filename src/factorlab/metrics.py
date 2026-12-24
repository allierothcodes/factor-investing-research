"""Monthly financial statistics and paired block bootstrap."""
import numpy as np

def sharpe(returns, rf, axis=None):
    excess = np.asarray(returns)-np.asarray(rf)
    with np.errstate(divide="ignore", invalid="ignore"):
        return np.sqrt(12)*np.mean(excess,axis=axis)/np.std(excess,axis=axis,ddof=1)

def statistics(returns, rf):
    r = np.asarray(returns)
    e = r-np.asarray(rf)
    wealth = np.r_[1.,np.cumprod(1+r)]
    drawdown = wealth/np.maximum.accumulate(wealth)-1
    cagr = wealth[-1]**(12/len(r))-1
    downside = np.sqrt(np.mean(np.minimum(e,0)**2))
    dd = -drawdown.min()
    return dict(months=len(r), cumulative=wealth[-1]-1,cagr=cagr,volatility=r.std(ddof=1)*np.sqrt(12),
                sharpe=float(sharpe(r,rf)),sortino=np.sqrt(12)*e.mean()/downside if downside else np.nan,
                max_drawdown=dd,calmar=cagr/dd if dd else np.nan)

def paired_bootstrap(alternative, baseline, rf, block=12, draws=5000, seed=20261224, family=3):
    a,b,f = map(np.asarray,(alternative,baseline,rf))
    n = len(a)
    if len(b)!=n or len(f)!=n or not 1<=block<=n or draws<2 or family<1:
        raise ValueError("Invalid bootstrap inputs")
    rng=np.random.default_rng(seed)
    starts=rng.integers(0,n,size=(draws,int(np.ceil(n/block))))
    idx=((starts[:,:,None]+np.arange(block))%n).reshape(draws,-1)[:,:n]
    diffs=sharpe(a[idx],f[idx],axis=1)-sharpe(b[idx],f[idx],axis=1)
    q=np.quantile(diffs,[.025,.975,.025/family,1-.025/family])
    return dict(delta=float(sharpe(a,f)-sharpe(b,f)),lo=q[0],hi=q[1],family_lo=q[2],family_hi=q[3],block=block,draws=draws)
