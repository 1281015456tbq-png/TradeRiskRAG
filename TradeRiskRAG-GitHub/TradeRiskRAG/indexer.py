"""Chinese overlapping bigrams, BM25 and a compact random-indexing vector space."""
import json,re,math,gzip
from collections import Counter,defaultdict
from pathlib import Path
import numpy as np
def read(p):return json.loads(Path(p).read_text('utf8'))
sources=read('sources.json')
names=[m['name'] for m in sources]
topics=['境外 海外 国际化 国外 全球化 出海 海外市场 本地化','营业收入 营收 销售收入 收入构成','研发投入 研发费用 研发支出','比例 占比 比重','汇率 外汇 汇兑','套期保值 对冲 远期结汇 远期外汇 衍生品 套保 套期','贸易摩擦 贸易壁垒 贸易保护 双反 反倾销 关税 反补贴 贸易政策','东南亚 越南 马来西亚 泰国 印尼 印度尼西亚 柬埔寨 菲律宾 新加坡','制造基地 生产基地 工厂 产能 制造中心 生产型企业 产业园 本土化 本地化 海外生产','美国 俄亥俄 伊利诺伊 北美','风险 不确定性 挑战','利润 净利 盈利','资产负债率 偿债能力','投资 建设 投产 扩建','应对 规避 防范 优化 应对措施']
groups=[g.split() for g in topics]
def tokens(t):
    return [w[i:i+2] for w in re.findall('[一-鿿]+',t) for i in range(len(w)-1)]+re.findall('[a-zA-Z]{2,}|20[12][0-9]',t.lower())
def concept(t):return [int(any(w in t for w in g)) for g in groups]
def chunks(m):
    pages=read('data/'+m['code']+'.json')
    for j,r in enumerate(pages):
        p=r['page']; base=[m['name'],p,r['section']]
        raw=re.sub(r'\s+','',r['text'])
        raw=re.sub('^.{0,30}2025年年度报告(?:全文)?[0-9/]{0,8}','',raw)
        for k,pos in enumerate(range(0,len(raw),370)):
            s=raw[pos:pos+460]
            if len(s)>12:yield base+['文'+str(k+1),s]
        for n,grid in enumerate(r['tables'],1):
            lines=[' | '.join(row) for row in grid]
            prefix=''
            if j and n==1 and pages[j-1]['tables']:
                prior=pages[j-1]['tables'][-1]
                if len(prior[0])==len(grid[0]) and '2025' in ''.join(prior[0]) and '2025' not in lines[0] and re.search(r'\d,\d',lines[0]):
                    prefix=f'前页表头候选（P{p-1}，须核对）\n'+'\n'.join(' | '.join(x) for x in prior[:2])+'\n'
            for k in range(1,len(lines),6):
                yield base+[f'表{n}.{k}',prefix+'\n'.join([lines[0]]+lines[k:k+6])]
def build():
    docs=[r for m in sources for r in chunks(m)]
    df=Counter()
    for r in docs:df.update(set(tokens(r[-1])))
    vocab={w:i for i,(w,n) in enumerate((w,n) for w,n in df.items() if n>=2)}
    N=len(docs)
    idf=np.array([math.log((N+1)/(df[w]+.5)) for w in vocab],dtype='f')
    # Random indexing: each term has a stable sparse signed projection into 256 axes.
    rng=np.random.default_rng(42)
    idx=rng.integers(0,256,(len(vocab),4))
    sign=rng.choice([-1.,1.],idx.shape).astype('f')
    vec=np.zeros((N,256+len(groups)),dtype='f')
    posts=defaultdict(list)
    lengths=[]
    for i,r in enumerate(docs):
        t=r[-1]; c=Counter(vocab[w] for w in tokens(t) if w in vocab)
        lengths.append(sum(c.values()))
        for w,f in c.items():posts[w].append((i,f))
        a=np.array(list(c),int)
        vec[i]=project(t,a,idf[a]*(1+np.log(list(c.values()))),idx,sign)
    lens=np.array(lengths)
    term=[];doc=[];weight=[];offset=[0]
    for w in range(len(vocab)):
        for i,f in posts[w]:
            doc.append(i);weight.append(idf[w]*2.5*f/(f+1.5*(.25+.75*lens[i]/lens.mean())))
        offset.append(len(doc))
    with gzip.open('data/chunks.json.gz','wt',encoding='utf8') as f:json.dump([docs,vocab],f,ensure_ascii=False)
    np.savez('data/index.npz',idf=idf,idx=idx.astype('i'),sign=sign,vec=vec,doc=np.array(doc,'i'),weight=np.array(weight,'f'),offset=offset)
    print(N,len(vocab))
def project(t,a,v,idx,sign):
    x=np.bincount(idx[a].ravel(),weights=(sign[a]*v[:,None]).ravel(),minlength=256)
    x=x/max(1,np.linalg.norm(x))
    y=np.array(concept(t))
    return np.r_[x,.85*y/max(1,np.linalg.norm(y))]
if __name__=='__main__':build()


