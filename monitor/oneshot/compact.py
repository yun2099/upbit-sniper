"""Read-only eth_call simulation. Expand repeated addresses into Multicall3.aggregate3 calldata inside eth_call.
No transaction broadcast, signing, deployment, state override, or account required.
The simulated constructor makes one STATICCALL, returning n and sparse (nonzero or failed) result pairs.
Validate against the standard ABI path in bsc.py before scanning. All amounts in raw units.
"""
from ..verify import MC
class Code:
    def __init__(self):self.body=bytearray();self.labels={};self.refs={}
    def emit(self,*parts):
        for p in parts:
            if type(p)==int:
                n=max(1,(p.bit_length()+7)//8);self.body.extend(bytes([0x5f+n])+p.to_bytes(n,'big'))
            elif p.startswith('@'):
                self.refs[len(self.body)+1]=p[1:];self.body.extend(bytes.fromhex('610000'))
            elif p.endswith(':'):
                self.labels[p[:-1]]=len(self.body);self.body.append(0x5b)
            else:self.body.extend(bytes.fromhex(p))
    def data(self,label,addresses):
        self.labels[label]=len(self.body)
        for a in addresses:self.body.extend(bytes.fromhex(a[2:]))
    def build(self):
        for i,k in self.refs.items():self.body[i:i+2]=self.labels[k].to_bytes(2,'big')
        return '0x'+self.body.hex()
def initcode(wallets,tokens):
    n=len(wallets)*len(tokens);nt=len(tokens)
    c=Code();e=c.emit
    mem=0x7000; out=0x400
    # scratch 0 = i, 32 = element pointer, 64 = copied address word, 96 = sparse results length
    e(0x82ad56cb<<224,mem,'52',32,mem+4,'52',n,mem+36,'52')
    e(0,0,'52','build:')
    e(n*32,0,'51',192,'02','01',0,'51',32,'02',mem+68,'01','52')
    e(mem+68+n*32,0,'51',192,'02','01',32,'52')
    for is_token in (True,False):
        e(20,nt,0,'51','06' if is_token else '04',20,'02','@tokens' if is_token else '@wallets','01',76,'39')
        e(64,'51',32,'51',0 if is_token else 132,'01','52')
    for off,k in ((32,1),(64,96),(96,36),(128,0x70a08231<<224)):
        if off==128:continue
        e(k,32,'51',off,'01','52')
    e(0x70a08231<<224,32,'51',128,'01','52')
    # selector overlaps ABI address, restore it
    e(64,'51',32,'51',132,'01','52')
    e(0,'51',1,'01','80',0,'52',n,'14','15','@build','57')
    e(0,0,68+224*n,mem,int(MC,16),'5a','fa','15','@fail','57')
    e('3d',0,mem,'3e',mem,'51',32,'14','15','@fail','57',mem+32,'51',n,'14','15','@fail','57')
    e(n,out,'52',32,96,'52',0,0,'52','parse:')
    e(0,'51',32,'02',mem+64,'01','51',mem+64,'01',32,'52')
    e(32,'51','51','15','@bad','57',32,'51',32,'01','51',64,'14','15','@bad','57')
    e(32,'51',64,'01','51',32,'14','15','@bad','57')
    e(32,'51',96,'01','51','80','15','@zero','57','@pair','56')
    e('bad:',0,'pair:',out+32,96,'51','01','52',0,'51',1,'01',out,96,'51','01','52',96,'51',64,'01',96,'52','@next','56')
    e('zero:','50','next:',0,'51',1,'01','80',0,'52',n,'14','15','@parse','57')
    e(96,'51',out,'f3','fail:',0,0,'fd')
    c.data('tokens',tokens);c.data('wallets',wallets)
    return c.build()

def query(rpc,aa,tt,n):
    raw=rpc.call('eth_call',[{'data':initcode(aa,tt)},hex(n)])
    if not raw.startswith('0x') or len(raw)%128!=66:
        raise ValueError('invalid return length')
    nums=[int(raw[i:i+64],16) for i in range(2,len(raw),64)]
    if nums[0]!=len(aa)*len(tt):
        raise ValueError('invalid length')
    last=0
    values=[]
    for i,v in zip(nums[1::2],nums[2::2]):
        if not last<i<=nums[0]:raise ValueError('index mismatch')
        last=i
        a,t=divmod(i-1,len(tt))
        values.append([aa[a],tt[t],str(v) if v else None])
    return values
