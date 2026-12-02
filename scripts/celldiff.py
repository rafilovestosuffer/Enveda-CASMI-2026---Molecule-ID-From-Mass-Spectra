import json,sys,difflib,hashlib
sys.stdout.reconfigure(encoding='utf-8')
def cells(p):
    j=json.load(open(p,encoding='utf-8'))
    return [''.join(c['source']) for c in j['cells'] if c['cell_type']=='code']
A=cells(sys.argv[1]); B=cells(sys.argv[2]); maxl=int(sys.argv[3]) if len(sys.argv)>3 else 80
ha={hashlib.md5(s.encode()).hexdigest():i for i,s in enumerate(A)}
print('A cells',len(A),'B cells',len(B))
for i,s in enumerate(B):
    h=hashlib.md5(s.encode()).hexdigest()
    if h in ha: print(f'B{i} == A{ha[h]} ({len(s)})'); continue
    # find best match by first line
    first=s.split('\n',1)[0]
    cand=[k for k,t in enumerate(A) if t.split('\n',1)[0]==first]
    if not cand:
        print(f'B{i} NEW ({len(s)}): {first[:150]}'); continue
    k=cand[0]
    d=[l for l in difflib.unified_diff(A[k].splitlines(),s.splitlines(),lineterm='',n=0) if not l.startswith(('---','+++'))]
    print(f'B{i} ~ A{k} changed lines {len(d)}')
    for l in d[:maxl]: print('    ',l[:250])
