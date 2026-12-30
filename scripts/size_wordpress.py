"""Design sizing only, on made-up rules. What each screen shows follows the real WordPress 7.2 screens.
caps: e=edit own drafts eo=others ep=published p=publish d=trash own drafts do=others dp=published

Usage: python scripts/size_wordpress.py 8 .03 120 7   (teams, share of careless mistakes, made-up tests, extra recordings)
"""
import random,sys,statistics as st
CAPS="e eo ep p d do dp".split(); CELLS=[(a,o,s) for a in("edit","trash","publish") for o in(0,1) for s in(0,1) if not(a=="publish" and s)]
def need(a,o,s):
    if a=="edit": return ["e"]+["eo"]*o+["ep"]*s
    if a=="trash": return ["e"]+(["do"]*o+["dp"]*s or ["d"])
def dist(c,P):   # chances of each outcome, given a chance for each permission
    a,o,s=c
    if a=="publish":
        e=P["e"]*(P["eo"] if o else 1); return {"ok":e*P["p"],"review":e*(1-P["p"]),"no":1-e}
    x=1
    for k in need(a,o,s): x*=P[k]
    if a=="edit" and s: return {"ok":x*P["p"],"review":x*(1-P["p"]),"no":1-x}   # saving takes a published post offline
    return {"ok":x,"no":1-x}
def draw(rng,T):
    q={"e":.85,"eo":.5,"ep":.55,"p":.5,"d":.6,"do":.5,"dp":.5}
    L=[{k:rng.random()<q[k] for k in CAPS} for _ in range(T)]
    return [{k:v and c["e"] for k,v in c.items()} for c in L]
def watch(true,c,full,K):   # permissions a recording settles, added to K
    a,o,s=c; K=dict(K); K["e"]=true["e"]
    if not true["e"]: return K
    rows=[(0,0),(0,1),(1,0),(1,1)] if full else [(o,s)]     # which posts the list shows
    for _ in 0,1:
        for (oo,ss) in rows:
            infer(K,true,["eo"]*oo+["ep"]*ss)
        infer(K,true,["do"]*o+["dp"]*s or ["d"]) if (a=="trash" or all(true[k] for k in need("edit",o,s))) else None
    if a!="trash" and all(true[k] for k in need("edit",o,s)): K["p"]=true["p"]   # Publish or Submit for Review
    return K
def infer(K,true,ks):
    if all(true[k] for k in ks):
        for k in ks: K[k]=True
    else:
        u=[k for k in ks if K.get(k) is not True]
        if len(u)==1: K[u[0]]=False
def chances(Ks,t):
    P={}
    for k in CAPS:
        v=Ks[t].get(k)
        if v is None:
            seen=[K[k] for i,K in enumerate(Ks) if k in K and i!=t]; P[k]=(sum(seen)+1)/(len(seen)+2)
        else: P[k]=float(v)
    return P
def unsure(Ks,t): 
    P=chances(Ks,t); return sum(1-max(dist(c,P).values()) for c in CELLS)
def run(T,full,seed,slip,N=5,pool_share=.6):
    rng=random.Random(seed); tr=draw(rng,T); S=[(t,c) for t in range(T) for c in CELLS]; rng.shuffle(S); n=int(len(S)*pool_share); pool,exam=S[:n],S[n:]
    start=rng.sample(pool,3); out={}
    for arm in("random","asked","spread","random2"):
        r=random.Random(seed*7+(2 if arm=="random2" else 1)); Ks=[{} for _ in range(T)]; left=[x for x in pool if x not in start]; got=[0]*T
        def see(x): Ks[x[0]]=watch(tr[x[0]],x[1],full,Ks[x[0]]); got[x[0]]+=1
        for x in start: see(x)
        def mark(): 
            ok=0; q=random.Random(seed*11+len(left))
            for t,c in exam:
                D=dist(c,chances(Ks,t)); g=max(D,key=D.get); real=max(dist(c,{k:float(v) for k,v in tr[t].items()}).items(),key=lambda z:z[1])[0]; ok+=(g==real) and q.random()>slip
            return 100*ok/len(exam)
        curve=[mark()]
        for _ in range(N):
            if arm.startswith("random"): x=r.choice(left)
            elif arm=="spread": m=min(got[t] for t,_ in left); x=r.choice([y for y in left if got[y[0]]==m])
            else:
                def gain(y):
                    t,c=y; P=chances(Ks,t); b=unsure(Ks,t); g=0
                    for _ in range(5):
                        s={k:r.random()<P[k] for k in CAPS}; K2=list(Ks); K2[t]=watch(s,c,full,Ks[t]); g+=b-unsure(K2,t)
                    return g+r.random()*1e-6
                x=max(left,key=gain)
            left.remove(x); see(x); curve.append(mark())
        out[arm]=curve
    return out

T,slip,n=int(sys.argv[1]),float(sys.argv[2]),int(sys.argv[3]); N=int(sys.argv[4]); R=[run(T,True,s,slip,N) for s in range(n)]; rng=random.Random(1)
def rate(k,a,b,seeds,bar):
    xs=[r[a][k]-r[b][k] for r in R]; hit=0
    for _ in range(8000): z=[rng.choice(xs) for _ in range(seeds)]; hit+=sum(z)/seeds>=bar and sum(v>0 for v in z)>=.8*seeds
    return round(hit/80)
L=[f"{T} teams, slip {slip}, {n} runs"]
for k in range(2,N+1):
    m={a:st.mean(r[a][k] for r in R) for a in R[0]}
    L.append(f" after {k}: random {m['random']:.0f} asked {m['asked']:.0f} spread {m['spread']:.0f} |"+" |".join(f" {S} seeds bar {B}: best {rate(k,'asked','random',S,B)} spread-level {rate(k,'spread','random',S,B)} luck {rate(k,'random2','random',S,B)}" for S,B in((5,10),(5,5),(10,5),(10,10))))
print("\n".join(L))
