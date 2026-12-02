import math
probes={'R1_c106':0.456,'R2_c106':0.070,'final_c028':0.393,'genlock':0.401,'pclock':0.307,'e2swap':0.322,
'final_c027':0.417,'pcdemote':0.377,'F1G':0.188,'F1UD':0.007,'G1G':0.007,'pcdisF':0.102,'e2dis':0.015,'R2_c064b':0.031,
'G1TMF':0.007}
for mode in ['round','trunc']:
  print(mode)
  good=[]
  for N in range(100,400):
    bad=[]
    for n,s in probes.items():
        if mode=='round': c=[k for k in range(N+1) if abs(k/N-s)<=0.0005+1e-12]
        else: c=[k for k in range(N+1) if s-1e-12<=k/N< s+0.001-1e-12]
        if not c: bad.append(n)
    if len(bad)<=1: good.append((N,bad))
  print(good)
