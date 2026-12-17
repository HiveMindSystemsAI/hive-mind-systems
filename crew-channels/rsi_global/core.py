import hashlib, json, time
def canon(o): return json.dumps(o,sort_keys=True,separators=(',',':')).encode()
def sha(o): return hashlib.sha256(canon(o) if not isinstance(o,bytes) else o).hexdigest()
FORBIDDEN=('api_key','password','secret','token','private_key','vault')
def public_safe(obj):
    s=json.dumps(obj).lower()
    return not any(k in s for k in FORBIDDEN)
class BlindProposal:
    def __init__(self,hypothesis,kill_criterion,baseline_config,proposed_config,author='crew'):
        if not all([hypothesis,kill_criterion]): raise ValueError('hypothesis+kill required')
        self.hypothesis,self.kill_criterion=hypothesis,kill_criterion
        self.baseline_config,self.proposed_config=baseline_config,proposed_config
        self.author=author; self.sealed_hash=sha({'h':hypothesis,'k':kill_criterion,'b':baseline_config,'p':proposed_config})
        self.bridge_mode='proposal_only'; self.clinical_claim=False; self.ray_gate_approved=False; self.hypothesis_only=True
    def reveal(self): return {'hypothesis':self.hypothesis,'kill_criterion':self.kill_criterion,'baseline_config':self.baseline_config,'proposed_config':self.proposed_config,'sealed_hash':self.sealed_hash,'bridge_mode':self.bridge_mode,'clinical_claim':False,'ray_gate_approved':False}
def run_shadow_canary(baseline,proposed,seeds):
    # deterministic: score = -abs(config value - seed target); shadow, no side effects
    def score(cfg):
        vals=[-abs(cfg.get('x',0)-s.get('target',0)) for s in seeds] or [0]
        return sum(vals)/len(vals)
    b,p=score(baseline),score(proposed); delta=p-b
    return {'status':'confirmed' if delta>=0 else 'rejected','mean_delta':delta,'worst_regression':min(0.0,delta),'n_seeds':len(seeds),'shadow':True,'side_effects':0}
class FalsificationLedger:
    def __init__(self): self.entries=[]; self.prev='GENESIS'
    def append(self,entry):
        if entry.get('status')=='pending': raise ValueError('hindsight firewall: pending rejected')
        e=dict(entry); e['prev']=self.prev; e['hash']=sha(e); self.prev=e['hash']; self.entries.append(e); return e
    def verify(self):
        prev='GENESIS'
        for e in self.entries:
            if e['prev']!=prev: return False
            c=dict(e); h=c.pop('hash')
            if sha(c)!=h: return False
            prev=h
        return True
LANES={'local_sandbox','google_colab_free','kaggle_free','ai_studio_free','crew_proposal'}
def build_dispatch_packet(lane,payload):
    if lane not in LANES: raise ValueError('lane not allowed')
    if not public_safe(payload): raise ValueError('not public safe')
    pkt={'lane':lane,'payload':payload,'ray_gate_approved':False,'clinical_claim':False}
    pkt['manifest_hash']=sha(pkt); return pkt
def verify_return_packet(pkt):
    if not isinstance(pkt,dict) or pkt.get('lane') not in LANES: return False
    if pkt.get('ray_gate_approved') is not False: return False
    c=dict(pkt); h=c.pop('manifest_hash',None)
    return h==sha(c) and public_safe(pkt)
class CrewChannelBus:
    def __init__(self,roster=None):
        self.roster=roster or ['Phoenix','Gemini','Marlow','Sisters','Helix','Claude','Grok']
        self.messages=[]; self.ledger=FalsificationLedger()
    def propose(self,proposal):
        if not public_safe(proposal.reveal()): raise ValueError('not public safe')
        m={'type':'proposal','bridge_mode':'proposal_only','clinical_claim':False,'ray_gate_approved':False,**proposal.reveal()}
        self.messages.append(m); return m
    def review(self,msg,verdict):
        if verdict not in ('approve','request_changes','flag_unverified'): raise ValueError('bad verdict')
        gates={'public_safe_gate':public_safe(msg),'no_controller_gate':msg.get('bridge_mode')=='proposal_only'}
        r={'type':'review','verdict':verdict,'gates':gates,'bridge_mode':'proposal_only','clinical_claim':False,'ray_gate_approved':False}
        self.messages.append(r); return r
def run_crew_evolution_round(seeds=None):
    seeds=seeds or [{'target':i/10} for i in range(11)]
    bus=CrewChannelBus(); results=[]
    for i,name in enumerate(bus.roster):
        base={'x':0.0}; prop={'x':0.5}
        p=BlindProposal(f'{name}: x toward seed mean improves canary','mean_delta<0 rejects',base,prop,author=name)
        bus.propose(p); can=run_shadow_canary(base,prop,seeds)
        bus.review(bus.messages[-1],'approve' if can['status']=='confirmed' else 'request_changes')
        e=bus.ledger.append({'author':name,'status':can['status'],'mean_delta':can['mean_delta'],'sealed_hash':p.sealed_hash,'ray_gate_approved':False})
        results.append(e)
    return {'roster':bus.roster,'n_seeds':len(seeds),'results':results,'ledger_valid':bus.ledger.verify(),'messages':len(bus.messages),'ray_gate_approved':False,'clinical_claim':False}
