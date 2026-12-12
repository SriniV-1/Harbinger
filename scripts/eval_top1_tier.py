"""Top-1% tier experiment: rules chosen on early quarters, judged on later ones.

Run after: python scripts/run_function_backtest.py --propagate --tier-model --tag _tier
"""
import pandas as pd, numpy as np
from foresight.forecast.hybrid import has_history
from foresight.forecast.metrics import recall_at_top, bootstrap_recall_diff
p=pd.read_pickle('.cache/fdata/predictions_tier_propagated.pkl')
h=has_history(p).to_numpy(float)
print('tier rows with p_tier', p.p_tier.notna().sum(), 'tier rows', int(h.sum()))
def sq(x): x=np.asarray(x,float); x=np.nan_to_num(x,nan=np.nanmin(x)); return (x-x.min())/(x.max()-x.min()+1e-12)*0.999
loc=np.log1p(p['loc'].to_numpy(float)); m=p['p_model'].to_numpy()
t=np.where(np.isnan(p.p_tier),0,p.p_tier)
V={'histsize': p['p_histsize'].to_numpy(),
   'tier>tiermodel, rest>model': h*(1+sq(t)) + (1-h)*sq(m),
   'tier>tiermodel+size': h*(1+sq(sq(t)+sq(loc))) + (1-h)*sq(m)}
cut=sorted(p.cutoff.unique()); mid=cut[len(cut)//2]
for k,v in V.items():
    p[k]=v/2.0001
    e,l=p[p.cutoff<mid],p[p.cutoff>=mid]
    print(f"{k:28s} early1 {recall_at_top(e,k,.01):.3f} late1 {recall_at_top(l,k,.01):.3f} all1 {recall_at_top(p,k,.01):.3f} all5 {recall_at_top(p,k,.05):.3f}")
l=p[p.cutoff>=mid]
for k in list(V)[1:]:
    print(k, 'late vs histsize', {f: {kk: round(vv,3) for kk,vv in bootstrap_recall_diff(l,k,'histsize',f).items()} for f in (.01,.05)})
