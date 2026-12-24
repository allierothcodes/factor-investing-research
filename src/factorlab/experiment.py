"""Run the frozen protocol, generate aggregate tables and local charts."""
from dataclasses import replace
from pathlib import Path
import argparse
import json
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from .data import load, ASSETS
from .backtest import Config, STRATEGIES, simulate
from .metrics import statistics, paired_bootstrap

def run_all(df,cfg):
    return {s:simulate(df,s,cfg) for s in STRATEGIES}

def summarize(df,runs,label):
    rows=[]
    for s,x in runs.items():
        rf=df.RF.loc[x.index]
        for basis in ("gross","net"):
            rows.append(dict(scenario=label,strategy=s,basis=basis,**statistics(x[basis],rf),
                      annual_turnover=x.turnover.mean()*12,mean_hhi=x.concentration.mean()))
    return rows

def run(directory=Path("data"),output=Path("local_outputs"),current=False,allow_changed_current=False):
    output.mkdir(parents=True,exist_ok=True)
    df,hashes=load(directory)
    cfg=Config()
    primary=run_all(df,cfg)
    rows=summarize(df,primary,"primary")
    boot=[]
    for block in (6,12,24):
        for s in STRATEGIES[2:]:
            boot.append(dict(strategy=s,**paired_bootstrap(primary[s].net,primary["Equal weight"].net,df.RF.loc[primary[s].index],block=block)))
    cases = {**{f"window_{v}":replace(cfg,window=v) for v in (36,120)},
             **{f"frequency_{v}":replace(cfg,frequency=v) for v in (1,12)},
             **{f"cost_{v}":replace(cfg,cost_bps=v) for v in (0,25,50)},
             **{f"cap_{v:.2f}":replace(cfg,cap=v) for v in (.3,.6)},
             **{f"skip_{v}":replace(cfg,skip=v) for v in (0,2)}}
    for label,c in cases.items():
        rows.extend(summarize(df,run_all(df,c),label))
    for start,end in (("1995-01","2004-12"),("2005-01","2014-12"),("2015-01","2024-12")):
        # Slice continuous primary path: no strategy restart/turnover reset.
        rows.extend(summarize(df,{s:x.loc[start:end] for s,x in primary.items()},f"{start[:4]}-{end[:4]}"))
    if current:
        new,more=load(directory,"ftp",allow_changed_current=allow_changed_current)
        hashes.update(more)
        rows.extend(summarize(new,run_all(new,cfg),"current_vintage"))
    summary=pd.DataFrame(rows)
    summary.to_csv(output/"performance.csv",index=False,float_format="%.10g")
    pd.DataFrame(boot).to_csv(output/"inference.csv",index=False,float_format="%.10g")
    market=df.Market.loc[primary["Market"].index]
    regime=[]
    for label,mask in [("negative_market",market<0),("nonnegative_market",market>=0)]:
        for s,x in primary.items():
            regime.append(dict(regime=label,strategy=s,months=int(mask.sum()),mean_monthly_net=x.net[mask].mean()))
    pd.DataFrame(regime).to_csv(output/"market_conditions.csv",index=False,float_format="%.10g")
    (output/"provenance.json").write_text(json.dumps({"source_hashes":hashes,"primary_observations":len(df),"first":str(df.index[0]),"last":str(df.index[-1]),"evaluation_months":len(market)},indent=2)+"\n")
    plot(primary,summary,output)
    plot_inference(pd.DataFrame(boot),output)
    return primary,summary,pd.DataFrame(boot)

def plot(runs,summary,output):
    plt.style.use("seaborn-v0_8-whitegrid")
    colors=["#25334a","#167d83","#6f9dc4","#d59b38","#a84951"]
    fig,ax=plt.subplots(2,1,figsize=(10,8),sharex=True,layout="constrained")
    for (s,x),c in zip(runs.items(),colors):
        w=np.r_[1.,(1+x.net).cumprod()]
        times=pd.PeriodIndex([x.index[0]-1,*x.index],freq="M").to_timestamp("M")
        ax[0].plot(times,w,label=s,color=c,lw=1.6)
        ax[1].plot(times,100*(w/np.maximum.accumulate(w)-1),color=c,lw=1.2)
    ax[0].set(yscale="log",ylabel="Growth of $1 (log scale)",title="Hypothetical net-of-allocation-cost performance")
    ax[0].legend(ncol=2,fontsize=9)
    ax[1].set(ylabel="Drawdown (%)",xlabel="Evaluation month")
    fig.savefig(output/"performance.png",dpi=170);plt.close(fig)
    fig,ax=plt.subplots(3,1,figsize=(10,9),sharex=True,layout="constrained")
    for a,s in zip(ax,["Inverse volatility","Minimum variance","Mean variance"]):
        x=runs[s]; a.stackplot(x.index.to_timestamp("M"),x[ASSETS].T,labels=ASSETS,alpha=.85)
        a.set(title=s,ylabel="Weight",ylim=(0,1))
    ax[0].legend(ncol=3,loc="upper center",bbox_to_anchor=(.5,1.47),fontsize=8)
    fig.savefig(output/"allocations.png",dpi=170);plt.close(fig)
    fig,ax=plt.subplots(figsize=(9,4.8),layout="constrained")
    sel=summary[(summary.scenario.isin(["primary","cost_0","cost_25","cost_50"])) & (summary.basis=="net")]
    for (s,c) in zip(runs,colors):
        y=sel[sel.strategy==s].set_index("scenario").loc[["cost_0","primary","cost_25","cost_50"],"sharpe"]
        ax.plot([0,10,25,50],y,marker="o",label=s,color=c)
    ax.set(xlabel="One-way allocation cost (bps)",ylabel="Annualized Sharpe",title="Transaction-cost sensitivity")
    ax.legend(fontsize=8,ncol=2)
    fig.savefig(output/"cost_sensitivity.png",dpi=170);plt.close(fig)

def plot_inference(inference,output):
    with plt.rc_context({"svg.fonttype":"none","font.family":"DejaVu Sans","font.size":10}):
        b=inference[inference.block==12]
        fig,ax=plt.subplots(figsize=(8.2,3.5),layout="constrained")
        for i,(_,r) in enumerate(b.iterrows()):
            ax.errorbar(r.delta,i,xerr=[[r.delta-r.family_lo],[r.family_hi-r.delta]],fmt="o",
                        color=["#167d83","#d59b38","#a84951"][i],capsize=5,lw=2)
        ax.axvline(0,ls="--",color="#526071",lw=1)
        ax.set_yticks(range(3),b.strategy);ax.invert_yaxis()
        ax.set(xlabel="Annualized Sharpe difference vs equal weight",title="Estimated advantage and family-adjusted 95% intervals")
        ax.grid(axis="x",alpha=.25);ax.spines[["top","right","left"]].set_visible(False)
        fig.savefig(output/"sharpe-comparison.svg",metadata={"Date":None})
        plt.close(fig)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--data",type=Path,default=Path("data"))
    p.add_argument("--output",type=Path,default=Path("local_outputs"))
    p.add_argument("--current-vintage",action="store_true")
    p.add_argument("--allow-changed-current",action="store_true",help="Explicitly accept revised current archive hashes; primary remains pinned.")
    a=p.parse_args()
    _,s,b=run(a.data,a.output,a.current_vintage,a.allow_changed_current)
    print(s[(s.scenario=="primary") & (s.basis=="net")].to_string(index=False))
    print(b[b.block==12].to_string(index=False))

if __name__=="__main__":
    main()
