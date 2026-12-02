"""Reproduce CancelScope EDA, charts, uncertainty, tests, and report outputs."""
from pathlib import Path
import json, math
import numpy as np
import pandas as pd
from scipy import stats
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns
import plotly.express as px
from report_writer import write_report

ROOT=Path(__file__).resolve().parent
DATA=ROOT/"data"/"hotels.csv"; FIG=ROOT/"figures"; OUT=ROOT/"reports"
SEED=42; rng=np.random.default_rng(SEED); ALPHA=.05; BOOT=2000; PERM=5000
MONTHS=["January","February","March","April","May","June","July","August","September","October","November","December"]
BANDS=["0-7 days","8-30 days","31-90 days","91-180 days","181-365 days","366+ days"]

def wilson(k,n):
    """Wilson score confidence interval for a binomial proportion."""
    p=k/n; z=stats.norm.ppf(.975); den=1+z*z/n
    mid=(p+z*z/(2*n))/den; half=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/den
    return [mid-half,mid+half]

def diff_ci(k1,n1,k2,n2):
    """Newcombe interval for the difference of two independent proportions."""
    p1,p2=k1/n1,k2/n2; l1,u1=wilson(k1,n1); l2,u2=wilson(k2,n2); d=p1-p2
    return [d-math.sqrt((p1-l1)**2+(u2-p2)**2),d+math.sqrt((u1-p1)**2+(p2-l2)**2)]

def group_rates(df,col):
    """Return counts, cancellation rate, and small-cell flag by group."""
    t=df.groupby(col,observed=False,dropna=False).is_canceled.agg(canceled="sum",n="count").reset_index()
    t["rate"]=t.canceled/t.n; t["small"]=t.n<100
    return t

def save_rate_chart(t,col,title,name,ordered=False):
    """Save a sorted zero-based rate chart with n printed at each bar."""
    t=t.dropna(subset=[col,"rate"]).copy()
    if ordered: t["_i"]=t[col].astype(str).map({x:i for i,x in enumerate(BANDS)}); t=t.sort_values("_i")
    else: t=t.sort_values(["rate",col],kind="stable")
    labels=[str(v)+(" *" if small else "") for v,small in zip(t[col],t.small)]
    fig,ax=plt.subplots(figsize=(9,max(4,.4*len(t)))); bars=ax.barh(labels,t.rate*100,color=sns.color_palette("crest",n_colors=len(t)))
    ax.set(xlim=(0,max(5,float(t.rate.max()*128))),xlabel="Cancellation rate (%)",ylabel=col.replace("_"," ").title(),title=title)
    for b,r,n in zip(bars,t.rate,t.n): ax.text(b.get_width()+.3,b.get_y()+b.get_height()/2,f"{r:.1%} (n={int(n):,})",va="center",fontsize=8)
    ax.text(0,-.12,"* n < 100; flagged and not interpreted",transform=ax.transAxes,fontsize=8)
    fig.tight_layout(); fig.savefig(FIG/name,dpi=150,bbox_inches="tight"); plt.close(fig)
    return t

def numeric_plot(df,col,name,title,unit):
    """Plot a numeric histogram and box plot; return describe and IQR fences."""
    x=df[col].dropna().astype(float); q1,q3=x.quantile([.25,.75]); iqr=q3-q1; lo=q1-1.5*iqr; hi=q3+1.5*iqr
    bins={str(b):np.histogram(x,bins=b)[0].tolist() for b in (30,60)}
    fig,(a,b)=plt.subplots(1,2,figsize=(12,4.5),gridspec_kw={"width_ratios":[3,1]})
    sns.histplot(x,bins=50,ax=a,color="#287c8e"); a.set(title=f"{title}: 50-bin histogram",xlabel=unit,ylabel="Bookings")
    sns.boxplot(x=x,ax=b,color="#f6bd60"); b.set(title=f"{title}: box plot",xlabel=unit)
    fig.tight_layout(); fig.savefig(FIG/name,dpi=150,bbox_inches="tight"); plt.close(fig)
    return {"n":int(x.count()),"mean":float(x.mean()),"median":float(x.median()),"sd":float(x.std()),"skew":float(x.skew()),"q1":float(q1),"q3":float(q3),"iqr":float(iqr),"lower_fence":float(lo),"upper_fence":float(hi),"outside_fences":int(((x<lo)|(x>hi)).sum()),"histogram_bin_counts":bins}

def bootstrap_median(x):
    """Percentile bootstrap discrete median using multinomial resampling."""
    x=np.asarray(x.dropna(),dtype=int); vals,cnt=np.unique(x,return_counts=True); n=len(x)
    draws=rng.multinomial(n,cnt/cnt.sum(),size=BOOT); cum=np.cumsum(draws,axis=1)
    m1=vals[np.argmax(cum>(n-1)//2,axis=1)]; m2=vals[np.argmax(cum>n//2,axis=1)]
    med=(m1+m2)/2; ci=np.quantile(med,[.025,.975])
    return {"n":n,"median":float(np.median(x)),"ci95":[float(ci[0]),float(ci[1])],"resamples":BOOT,"seed":SEED}

def compare_two(a,b):
    """Two-sided pooled z test cross-checked with uncorrected 2x2 chi-square."""
    k1,n1=int(a.is_canceled.sum()),len(a); k2,n2=int(b.is_canceled.sum()),len(b); p1,p2=k1/n1,k2/n2
    pooled=(k1+k2)/(n1+n2); se=math.sqrt(pooled*(1-pooled)*(1/n1+1/n2)); z=(p1-p2)/se
    p=2*stats.norm.sf(abs(z)); chi,pchi,_,_=stats.chi2_contingency([[k1,n1-k1],[k2,n2-k2]],correction=False)
    assert abs(chi-z*z)<1e-8 and abs(p-pchi)<1e-12
    return {"k1":k1,"n1":n1,"p1":p1,"k2":k2,"n2":n2,"p2":p2,"diff_pp":100*(p1-p2),"ci_pp":[100*x for x in diff_ci(k1,n1,k2,n2)],"z":float(z),"p":float(p),"chi2":float(chi),"p_chi":float(pchi)}

def permutation(a,b):
    """Two-sided fixed-size label permutation with 5,000 shuffles and seed 42."""
    y=np.r_[a.is_canceled.to_numpy(),b.is_canceled.to_numpy()]; n1=len(a); observed=abs(a.is_canceled.mean()-b.is_canceled.mean()); extreme=0
    for _ in range(PERM):
        q=rng.permutation(y); extreme+=abs(q[:n1].mean()-q[n1:].mean())>=observed
    return {"n_shuffles":PERM,"seed":SEED,"extreme":int(extreme),"p_plus_one":(extreme+1)/(PERM+1),"resolution":1/(PERM+1)}

def holdout_groups(x):
    """Summarize non-refundable and no-deposit outcomes in a period."""
    a=x[x.deposit_type=="Non Refund"]; b=x[x.deposit_type=="No Deposit"]
    return {"nr_n":len(a),"nr_k":int(a.is_canceled.sum()),"nr_rate":float(a.is_canceled.mean()),"nd_n":len(b),"nd_k":int(b.is_canceled.sum()),"nd_rate":float(b.is_canceled.mean())}

def main():
    """Run data check, EDA, tests, bootstrap, permutation, and report writing."""
    FIG.mkdir(exist_ok=True); OUT.mkdir(exist_ok=True)
    from check_data import main as run_check
    run_check()
    df=pd.read_csv(DATA); df["country_group"]=df.country.fillna("Unknown")
    df["arrival_month"]=pd.Categorical(df.arrival_date_month,categories=MONTHS,ordered=True)
    df["lead_band"]=pd.cut(df.lead_time,[-1,7,30,90,180,365,np.inf],labels=BANDS)
    tabs={}
    for col,title,file,order in [("hotel","Cancellation rate by hotel","fig1_cancel_rate_by_hotel.png",False),("lead_band","Cancellation rate by lead-time band","fig2_cancel_rate_by_lead_band.png",True),("deposit_type","Cancellation rate by deposit type","fig7_cancel_rate_by_deposit_type.png",False),("market_segment","Cancellation rate by market segment","fig8_cancel_rate_by_market_segment.png",False),("customer_type","Cancellation rate by customer type","fig9_cancel_rate_by_customer_type.png",False)]:
        tabs[col]=save_rate_chart(group_rates(df,col),col,title,file,order)
    num={"lead_time":numeric_plot(df,"lead_time","fig3_lead_time_distribution.png","Lead time distribution","Lead time (days)"),"adr":numeric_plot(df,"adr","fig4_adr_distribution.png","Average daily rate distribution","ADR")}
    monthly=df.groupby("arrival_month",observed=True).is_canceled.agg(canceled="sum",n="count").reindex(MONTHS); monthly["rate"]=monthly.canceled/monthly.n
    fig,ax=plt.subplots(figsize=(11,5)); ax.plot(MONTHS,monthly.rate*100,marker="o",color="#287c8e")
    for i,(m,r) in enumerate(monthly.iterrows()): ax.annotate(f"n={int(r.n):,}",(i,r.rate*100),xytext=(0,7),textcoords="offset points",ha="center",fontsize=7)
    ax.set(title="Exploratory cancellation rate by arrival month",xlabel="Arrival month (calendar order)",ylabel="Cancellation rate (%)",ylim=(0,None)); ax.tick_params(axis="x",rotation=35); fig.tight_layout(); fig.savefig(FIG/"fig5_arrival_month_rates.png",dpi=150,bbox_inches="tight"); plt.close(fig)
    strat=df.groupby(["hotel","deposit_type"],observed=True).is_canceled.agg(canceled="sum",n="count",rate="mean").reset_index()
    fig,ax=plt.subplots(figsize=(9,5))
    for hotel,g in strat.groupby("hotel"):
        g=g.set_index("deposit_type").reindex(["No Deposit","Non Refund","Refundable"]).reset_index(); ax.plot(g.deposit_type,g.rate*100,marker="o",label=hotel)
        for r in g.itertuples(): ax.annotate(f"n={int(r.n):,}",(r.deposit_type,r.rate*100),xytext=(0,6),textcoords="offset points",ha="center",fontsize=7)
    ax.set(title="Exploratory deposit rates within hotel strata",xlabel="Deposit type",ylabel="Cancellation rate (%)",ylim=(0,None)); ax.legend(title="Hotel"); fig.tight_layout(); fig.savefig(FIG/"fig6_deposit_by_hotel.png",dpi=150,bbox_inches="tight"); plt.close(fig)
    cat=[]
    fig,axes=plt.subplots(1,3,figsize=(16,5))
    for ax,col in zip(axes,["hotel","deposit_type","market_segment"]):
        counts=df[col].value_counts(dropna=False)
        cat += [{"variable":col,"category":str(k),"n":int(v),"proportion":float(v/len(df))} for k,v in counts.items()]
        sns.countplot(data=df,x=col,order=counts.index,ax=ax,color="#287c8e"); ax.set(title=f"{col.replace('_',' ').title()} (N={len(df):,})",xlabel=col.replace("_"," ").title(),ylabel="Bookings"); ax.tick_params(axis="x",rotation=35)
        for patch in ax.patches: ax.annotate(f"{int(patch.get_height()):,}",(patch.get_x()+patch.get_width()/2,patch.get_height()),ha="center",fontsize=7)
    country_counts=df.country.fillna("Unknown").value_counts(dropna=False)
    cat += [{"variable":"country_group","category":str(k),"n":int(v),"proportion":float(v/len(df))} for k,v in country_counts.items()]
    fig.tight_layout(); fig.savefig(FIG/"fig10_categorical_counts.png",dpi=150,bbox_inches="tight"); plt.close(fig)
    pd.DataFrame(cat).to_csv(OUT/"categorical_profiles.csv",index=False)
    rate_records=[]
    for col,t in tabs.items():
        t.to_csv(OUT/f"rate_by_{col}.csv",index=False)
        for r in t.itertuples(): rate_records.append({"variable":col,"group":str(getattr(r,col)),"canceled":int(r.canceled),"n":int(r.n),"rate":float(r.rate),"small_n_under_100":bool(r.small)})
    pd.DataFrame(rate_records).to_csv(OUT/"cancellation_rates.csv",index=False)
    interactive=group_rates(df,"lead_band").dropna(subset=["rate"])
    figp=px.line(interactive,x="lead_band",y="rate",markers=True,hover_data={"n":True,"canceled":True,"rate":":.2%"},title="Exploratory cancellation rate by lead-time band",labels={"lead_band":"Lead time (days)","rate":"Cancellation rate"})
    figp.write_html(ROOT/"exploratory_cancel_rate_by_lead_time.html",include_plotlyjs=True)
    hotel=compare_two(df[df.hotel=="City Hotel"],df[df.hotel=="Resort Hotel"])
    k,n=int(df.is_canceled.sum()),len(df); dedup=df.drop_duplicates(); wil=wilson(k,n); scipy_ci=stats.binomtest(k,n).proportion_ci(method="wilson")
    assert np.allclose(wil,[scipy_ci.low,scipy_ci.high],atol=1e-10)
    hotel_rates=tabs["hotel"].set_index("hotel"); dep=tabs["deposit_type"].set_index("deposit_type")
    market=pd.crosstab(df.market_segment,df.is_canceled).reindex(columns=[0,1],fill_value=0)
    chi,pchi,dof,expected=stats.chi2_contingency(market,correction=False)
    market_rates=tabs["market_segment"]; valid=market_rates[market_rates.n>=100]
    spread=rng.binomial(valid.n.to_numpy(),valid.rate.to_numpy(),size=(BOOT,len(valid)))/valid.n.to_numpy()
    spreads=spread.max(axis=1)-spread.min(axis=1); spread_ci=np.quantile(spreads,[.025,.975])
    def medboot(series):
        x=np.asarray(series.dropna(),int); u,c=np.unique(x,return_counts=True); draws=rng.multinomial(len(x),c/c.sum(),size=BOOT); cs=np.cumsum(draws,axis=1); a=u[np.argmax(cs>(len(x)-1)//2,axis=1)]; b=u[np.argmax(cs>len(x)//2,axis=1)]; ci=np.quantile((a+b)/2,[.025,.975]); return {"n":len(x),"median":float(np.median(x)),"ci":[float(ci[0]),float(ci[1])],"resamples":BOOT,"seed":SEED}
    cancel_med=medboot(df.loc[df.is_canceled.eq(1),"lead_time"]); noncancel_med=medboot(df.loc[df.is_canceled.eq(0),"lead_time"])
    city=df[df.hotel=="City Hotel"]; resort=df[df.hotel=="Resort Hotel"]; perm=permutation(city,resort)
    train=df[df.arrival_date_year.isin([2015,2016])&df.arrival_date_month.isin(MONTHS[:8])]
    train_h1=holdout_groups(train)
    ctx=df[(df.arrival_date_year==2016)&df.arrival_date_month.isin(MONTHS[:8])]
    hold=df[(df.arrival_date_year==2017)&df.arrival_date_month.isin(MONTHS[:8])]
    h=holdout_groups(hold); h16=holdout_groups(ctx); pooled=(h["nr_k"]+h["nd_k"])/(h["nr_n"]+h["nd_n"]); se=math.sqrt(pooled*(1-pooled)*(1/h["nr_n"]+1/h["nd_n"])); hz=(h["nr_rate"]-h["nd_rate"])/se
    h["diff_pp"]=(h["nr_rate"]-h["nd_rate"])*100; h["ci_pp"]=[100*x for x in diff_ci(h["nr_k"],h["nr_n"],h["nd_k"],h["nd_n"])]; h["p_one_sided"]=float(stats.norm.cdf(hz)); h["label"]="VALIDATED" if h["nr_rate"]<h["nd_rate"] and h["p_one_sided"]<ALPHA else "EXPLORATORY"
    metrics={"overall":{"k":k,"n":n,"rate":k/n,"ci":wil},"duplicates":int(df.duplicated().sum()),"dedup_n":len(dedup),"dedup_rate":float(dedup.is_canceled.mean()),"hotel":hotel,"p_city_given_cancel":float(city.is_canceled.sum()/k),"city_cancel_k":int(city.is_canceled.sum()),"no_deposit_rate":float(dep.loc["No Deposit","rate"]),"no_deposit_n":int(dep.loc["No Deposit","n"]),"nonrefund_rate":float(dep.loc["Non Refund","rate"]),"nonrefund_n":int(dep.loc["Non Refund","n"]),"lead":num["lead_time"],"adr":num["adr"],"median_canceled":cancel_med,"median_not_canceled":noncancel_med,"permutation":perm,"market_chi2":{"stat":float(chi),"p":float(pchi),"df":int(dof),"min_expected":float(expected.min()),"cramers_v":float(math.sqrt(chi/(n*min(market.shape[0]-1,market.shape[1]-1))))},"segment_spread":{"pp":float((valid.rate.max()-valid.rate.min())*100),"ci_pp":[float(spread_ci[0]*100),float(spread_ci[1]*100)]},"holdout":h,"training_2015_16_jan_aug":train_h1,"context_2016":h16,"hotel_ci":{name:{"n":int(hotel_rates.loc[name,"n"]),"k":int(hotel_rates.loc[name,"canceled"]),"rate":float(hotel_rates.loc[name,"rate"]),"ci":wilson(int(hotel_rates.loc[name,"canceled"]),int(hotel_rates.loc[name,"n"]))} for name in ["City Hotel","Resort Hotel"]},"wilson_scipy_agrees":True,"expected_min":float(expected.min()),"deposit_strata":strat.to_dict("records")}
    pd.DataFrame([{ "column":c,"missing_n":int(df[c].isna().sum())} for c in df.columns]).to_csv(OUT/"missingness.csv",index=False)
    (OUT/"analysis_results.json").write_text(json.dumps(metrics,indent=2,default=lambda o:float(o) if isinstance(o,np.floating) else int(o) if isinstance(o,np.integer) else str(o)),encoding="utf-8")
    write_report(df,metrics,tabs)
    print(f"\\nOverall: {k:,}/{n:,} = {k/n:.4%}; 95% CI {wil[0]:.4%}-{wil[1]:.4%}; exact duplicates {metrics['duplicates']:,}; sensitivity {metrics['dedup_rate']:.4%} (n={len(dedup):,})")
    print(f"City minus Resort: {hotel['diff_pp']:.2f} pp, z={hotel['z']:.3f}, p={hotel['p']:.4g}, chi2={hotel['chi2']:.3f}, permutation p={perm['p_plus_one']:.5f}")
    print(f"Market segment chi-square={chi:.2f}, df={dof}, p={pchi:.4g}, min expected={expected.min():.2f}")
    print(f"2017 Jan-Aug holdout={h['label']}, p={h['p_one_sided']:.4g}; saved {len(list(FIG.glob('*.png')))} PNGs and report")

if __name__=="__main__": main()
