"""Chemical/thermo/McCaskill-style surrogate solver (Ray paste Dec 18, safe equivalent).
Candidate-only: submit=False, exact_gate=UNVERIFIED. Turner1999 dangles=1 gate is
separate and decides; this Turner2004-style surrogate never submits.
Falsifier: no exact-margin win vs floor-seeded baseline at equal evals = retire/retune.
"""
import math, random
R_GAS=0.00198720425864083; T_STD=310.15; RT=R_GAS*T_STD
CHEMICAL_CODES={"A":{"name":"AMP","formula":"C10H14N5O7P","mw":347.22,"pubchem_cid":6083},
"U":{"name":"UMP","formula":"C9H13N2O9P","mw":324.18,"pubchem_cid":6030},
"G":{"name":"GMP","formula":"C10H14N5O8P","mw":363.22,"pubchem_cid":135398631},
"C":{"name":"CMP","formula":"C9H14N3O8P","mw":323.20,"pubchem_cid":6131}}
IUPAC={"A":("A",),"U":("U",),"G":("G",),"C":("C",),"R":("A","G"),"Y":("C","U"),
"S":("G","C"),"W":("A","U"),"K":("G","U"),"M":("A","C"),"B":("C","G","U"),
"D":("A","G","U"),"H":("A","C","U"),"V":("A","C","G"),"N":("A","U","G","C")}
VALID={("A","U"),("U","A"),("G","C"),("C","G"),("G","U"),("U","G")}
DNA_NN={"AA/TT":(-7.9,-22.2),"AT/TA":(-7.2,-20.4),"TA/AT":(-7.2,-21.3),
"CA/GT":(-8.5,-22.7),"GT/CA":(-8.4,-22.4),"CT/GA":(-7.8,-21.0),
"GA/CT":(-8.2,-22.2),"CG/GC":(-10.6,-27.2),"GC/CG":(-9.8,-24.4),"GG/CC":(-8.0,-19.9)}
DNA_COMP={"A":"T","T":"A","G":"C","C":"G"}
def rna_to_dna(rna, promoter=True):
    if set(rna)-set("AUGC"): raise ValueError("RNA bases only")
    coding=rna.replace("U","T"); full=("TAATACGACTCACTATA"+coding) if promoter else coding
    return coding, full, "".join(DNA_COMP[b] for b in full)[::-1]
def dna_thermo(dna, na=0.05, mg=0.002, dntp=0.0, conc=2.5e-7):
    if len(dna)<2 or set(dna)-set("ATGC"): raise ValueError("DNA >=2")
    dh=ds=0.0
    for t in (dna[0],dna[-1]):
        dh+=0.1 if t in "GC" else 2.3; ds+=-2.8 if t in "GC" else 4.1
    for i in range(len(dna)-1):
        top=dna[i:i+2]; bot=DNA_COMP[dna[i]]+DNA_COMP[dna[i+1]]
        key=f"{top}/{bot}"
        if key not in DNA_NN: # symmetric equivalent
            key=f"{bot[::-1]}/{top[::-1]}"
        h,s=DNA_NN[key]; dh+=h; ds+=s
    na_eq=(na*1000+120*math.sqrt(max(0.0,(mg-dntp)*1000)))/1000
    ds_salt=ds+0.368*(len(dna)-1)*math.log(max(1e-6,na_eq))
    return {"dH":dh,"dS":ds_salt,"dG37":dh-T_STD*ds_salt/1000,
            "Tm_C":(dh*1000)/(ds_salt+1.9872*math.log(conc/4))-273.15,"Na_eq":na_eq}
# Turner2004-style stacks (surrogate, labelled)
STACKS={("G","C","G","C"):-3.42,("C","G","C","G"):-2.36,("G","C","A","U"):-2.35,
("A","U","G","C"):-2.11,("A","U","A","U"):-1.10,("U","A","U","A"):-1.33,
("G","U","G","U"):1.29,("U","G","U","G"):0.30}
def pair_map(db):
    st=[]; pm=[-1]*len(db)
    for i,ch in enumerate(db):
        if ch=="(": st.append(i)
        elif ch==")":
            if not st: raise ValueError("unbalanced")
            o=st.pop(); pm[o]=i; pm[i]=o
        elif ch!=".": raise ValueError("dot-bracket only")
    if st: raise ValueError("unbalanced")
    return pm
def eval_energy(seq,db):
    if len(seq)!=len(db): raise ValueError("length")
    pm=pair_map(db); e=0.0
    for i,j in enumerate(pm):
        if j>i:
            if (seq[i],seq[j]) not in VALID: return 1e6
            e+= -1.5 if (seq[i],seq[j]) in {("G","C"),("C","G")} else -0.8
            if j+1<len(seq) and pm[i+1]==j-1:
                e+=STACKS.get((seq[i],seq[i+1],seq[j-1],seq[j]),-1.0)
    return e
def partition(seq):
    """McCaskill-style surrogate: pair probabilities via Boltzmann pair weights."""
    n=len(seq); P=[[0.0]*n for _ in range(n)]
    for i in range(n):
        ws=[]
        for j in range(i+4,n):
            if (seq[i],seq[j]) in VALID:
                w=math.exp(1.5/RT) if (seq[i],seq[j]) in {("G","C"),("C","G")} else math.exp(0.8/RT)
                ws.append((j,w))
        tot=1.0+sum(w for _,w in ws)
        for j,w in ws: P[i][j]=P[j][i]=max(P[i][j],w/tot)
    p_unp=[max(0.0,1-sum(P[i])) for i in range(n)]
    return {"P":P,"p_unp":p_unp,"AUP":sum(p_unp)/n if n else 0.0}
def synthesis_penalty(seq):
    pen=0.0; run=1
    for i in range(1,len(seq)):
        run=run+1 if seq[i]==seq[i-1] else 1
        if run==4: pen+=2.5
        elif run>=5: pen+=5.0
    gc=(seq.count("G")+seq.count("C"))/len(seq)
    if gc<0.35: pen+=20*(0.35-gc)
    elif gc>0.65: pen+=20*(gc-0.65)
    return pen
def solve(target_db, mask=None, steps=200, seed=42):
    rng=random.Random(seed); n=len(target_db); pm=pair_map(target_db)
    if mask and len(mask)!=n: raise ValueError("mask length")
    seq=["A"]*n
    for i in range(n):
        opts=list(IUPAC[mask[i]]) if mask else list("AUGC")
        if pm[i]>i: opts=[b for b in opts]
        seq[i]=rng.choice(opts)
    def loss(s):
        st="".join(s); ens=partition(st)
        ed=n-sum(ens["p_unp"][i] if pm[i]==-1 else ens["P"][i][pm[i]] for i in range(n))
        return ed+2.5*max(0.0,eval_energy(st,target_db))+synthesis_penalty(st),ed
    cur,ed=loss(seq); best=("".join(seq),cur,ed)
    for step in range(steps):
        cand=seq[:]; i=rng.randrange(n)
        opts=list(IUPAC[mask[i]]) if mask else list("AUGC")
        cand[i]=rng.choice(opts)
        if pm[i]!=-1: # keep pair compatible if possible
            compat=[b for b in opts if (b,cand[pm[i]]) in VALID]
            if compat: cand[i]=rng.choice(compat)
        cl,ced=loss(cand); T=max(0.05,1.5*(0.03**(step/max(1,steps-1))))
        if cl<=cur or rng.random()<math.exp(-(cl-cur)/T):
            seq,cur=cand,cl
            if cl<best[1]: best=("".join(cand),cl,ced)
    return {"seq":best[0],"loss":best[1],"ED":best[2],"submit":False,"exact_gate":"UNVERIFIED",
            "falsifier":"no exact-margin win vs floor-seeded baseline at equal evals = retire/retune"}
