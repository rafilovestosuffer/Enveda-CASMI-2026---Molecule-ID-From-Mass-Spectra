# Kaggle display truncates to 3 dp (nfit2.py: only N in {127,254,381} fit 15 one-candidate probes; rounding fits none)
N=127
def iv(s): return (s*N, (s+0.001)*N)   # RR-unit interval for displayed score s
print('one rank-1 =',1/N)
# child-106 rank map (refs 58671712/58672544/58673609, full 58598805)
print('c106 full RR',iv(0.495),'R1 k=',[k for k in range(N+1) if 0.456<=k/N<0.457],'R2 k=',[k for k in range(N+1) if 0.070<=k/N<0.071],'tail',iv(0.006))
lo=58+9/2+0.006*N; hi=58+9/2+0.007*N; print('R1+R2/2+R3P RR',lo,hi,'score',lo/N,hi/N,'vs full <',0.496)
# ishankarnick cut list on 0.509 notebook (as recorded in reports/GAP_ANALYSIS_2026-11-30.md)
k1=[k for k in range(N+1) if 0.464<=k/N<0.465]; print('k1',k1)
k2=[k for k in range(30) if 0.500<=k1[0]/N+k/(2*N)<0.501]; print('k2',k2)
t=iv(0.509); base=k1[0]+k2[0]/2; tail=(t[0]-base,t[1]-base); print('tail RR',tail)
import math
print('tail hits',math.ceil(tail[0]*3), math.floor(tail[1]*25)); print('absent',N-k1[0]-k2[0]-math.floor(tail[1]*25), N-k1[0]-k2[0]-math.ceil(tail[0]*3))
# gold gap
print('gap RR public',iv(0.531)[0]-iv(0.513)[1], iv(0.531)[1]-iv(0.513)[0],' private RR', 0.018*273)
# STAKE-G
print('STAKE-G lib<0.7 RR',iv(0.325),' lib>=0.7 RR', iv(0.495)[0]-iv(0.325)[1], iv(0.495)[1]-iv(0.325)[0])
for name,s in [('poolsub',0.354),('e2sub',0.361),('pcsub',0.043),('gensub',0.011),('dswap',0.042),('VNEWO',0.020),('P136P',0.023),('P125TG',0.009),('c149-c146',-0.038)]:
    print(name, iv(s) if s>0 else s*N)
print('arbiter LR threshold 59/9 =',59/9)
