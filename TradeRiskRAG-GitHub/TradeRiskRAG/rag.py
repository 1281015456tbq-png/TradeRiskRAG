"""Offline hybrid retrieval and extractive answers. No test answers in the index."""
from indexer import *
geo='美国|俄亥俄|伊利诺伊|泰国|越南|匈牙利|巴西|印度|印尼|马来西亚|墨西哥|德国|埃及|东南亚|海外|境外|北美|欧洲|意大利|非洲|土耳其'
prod='生产型企业|生产基地|制造基地|工厂|产能|工业制造|加工制造|本土化|本地化|海外制造|产业园'
place=f'(?:{geo}).{{0,16}}(?:{prod})|(?:{prod}).{{0,16}}(?:{geo})'
industry={'光伏':['隆基绿能','晶科能源','天合光能'],'家电':['美的集团','格力电器','海尔智家']}
class Engine:
    def __init__(self):
        with gzip.open('data/chunks.json.gz','rt',encoding='utf8') as f:self.docs,self.vocab=json.load(f)
        with np.load('data/index.npz') as z:self.z=dict(z)
        self.by={n:[i for i,d in enumerate(self.docs) if d[0]==n] for n in names}
    def ask(self,q,selected=None):
        q=q.strip()
        if not q or len(q)>300:raise ValueError('请输入 1 至 300 字的问题')
        scope=selected or names
        mentioned=[n for n in names if n in q]
        target=mentioned or next((v for k,v in industry.items() if k in q and re.search('家|企业|公司',q)),scope)
        scope=[n for n in target if n in scope]
        if not scope:raise ValueError('问题中的公司不在筛选范围内')
        for n in names:q=q.replace(n,'')
        if any(y!='2025' for y in re.findall(r'20\d\d',q)):raise ValueError('仅支持 2025 年报，请核对年份')
        q=re.sub('2025年?|是什么|有哪些|公司|企业|多少|哪些|请问|年报|披露','',q)
        z=self.z; a=np.array([self.vocab[t] for t in set(tokens(q)) if t in self.vocab],int)
        vec=project(q,a,z['idf'][a],z['idx'],z['sign'])
        sim=(z['vec']@vec)/np.maximum(1e-8,np.linalg.norm(z['vec'],axis=1)*np.linalg.norm(vec))
        bm=np.zeros(len(sim))
        for w in a:
            l,r=z['offset'][w:w+2];bm[z['doc'][l:r]]+=z['weight'][l:r]
        flags=concept(q)
        mode=('loss' if '损失' in q and '关税' in q else 'dev' if flags[2] else 'sales' if flags[1] else 'fx' if flags[4] else 'trade' if flags[6] or '贸易' in q else 'plant' if flags[8] or '布局' in q else 'other')
        keys=set(tokens(q))
        def signal(t):
            match=lambda pat:int(bool(re.search(pat,t)))
            if mode=='sales':
                if flags[0]:return 6*match('前页表头')*match('海外|国外|境外')+4*match(r'(海外|境外|国外)\|?[\d,]{4}')+2*match('营业收入|收入构成')+2*match('海外收入')+match('分地区')
                return 6*match(r'营业收入（元）\|')+5*match(r'营业收入(（元）|\(元\))?\|?[\d,]{5}')+3*match('主要会计数据|本年比上年')-3*match('季度|非经常性')
            if mode=='dev':return 8*match('研发投入占营业收入|研发投入.*比重')+match('研发投入金额')
            if mode=='fx':return 3*match('汇率风险|汇率波动')+3*match('对冲|套期|远期|套保')+match('外汇')
            if mode=='loss':return 4*match('关税')+3*match('美国')+match('双反|损失')
            if mode=='trade':return 3*match('贸易摩擦|贸易壁垒|贸易保护|反倾销|双反')+match('风险|美国')+2*match('应对|规避|降低|开拓|布局|调整|优化|本土化')
            if mode=='plant':
                return 4*match('生产型企业|工业制造')*match('美国|巴西')*match('\\|')+6*flags[9]*match('生产型企业')*match('美国')*match('\\|')+3*match(place)+2*match(prod)+2*match('海外|境外|国际化|本土化|全球化')+2*match('(?:泰国|巴西|越南|匈牙利|美国|印度|马来西亚|印尼|埃及|伊利诺伊|俄亥俄).{0,10}(?:'+prod+')')+4*(flags[9]*match('美国|俄亥俄|伊利诺伊')+flags[7]*match('东南亚|越南|泰国|马来西亚'))-2*match('指[A-Za-z]')
            return 0
        result=[]
        for n in scope:
            ids=np.array(self.by[n])
            def top(scores):return ids[np.argsort(-scores[ids])[:60]]
            def clean(i):return re.sub(r'\s','',self.docs[i][-1])
            cand=set(top(bm))|set(top(sim))
            if mode!='other':
                for i in ids:
                    if signal(clean(i))>=5:cand.add(i)
            def score(i):return (3 if mode=='trade' and '应对' in q and re.search('规避|主动降低|积极应对',clean(i)) else 0)+bm[i]/max(1,bm[ids].max())*2+sim[i]*3+signal(clean(i))
            hits=[];seen=set()
            for i in sorted(cand,key=lambda i:(-score(i),int(i))):
                name,p,sec,k,t=self.docs[i]
                if (p in seen and mode not in ('plant','trade')) or (bm[i]==0 and signal(clean(i))<4 and sim[i]<.28):continue
                seen.add(p)
                hits.append(dict(id=next(m['code'] for m in sources if m['name']==n)+f'-P{p}-'+k,page=p,section=sec,text=t,bm=round(float(bm[i]),2),cos=round(float(sim[i]),3),score=round(float(score(i)),2)))
                if len(hits)>=5:break
            ans=[]
            if mode=='loss' and not any(re.search('美国.{0,30}关税.{0,40}损失.{0,10}[0-9,.]+[万亿]?元',h['text']) for h in hits):ans.append(['召回证据不足以确认美国关税导致的单独损失额。关税科目、税率和保证金不能直接视为损失。',0])
            for j,h in enumerate(hits,1):
                t=h['text']
                if mode=='plant' and '生产型企业' in t and '|' in t:
                    lines=[v.split('|') for v in t.splitlines() if '生产型企业' in v and '美国' in v]
                    val='；'.join(f'{x[0].strip()}（{x[1].strip()}）' for x in lines if len(x)>1)
                    if val and val not in [v for v,k in ans]:ans.append([val,j])
                    continue
                if mode in ('sales','dev'):
                    pat='研发投入占营业收入|研发投入总额占' if mode=='dev' else ('海外收入|(?:海外|境外|国外)[ |]*[0-9,]{4}' if flags[0] else '营业收入(?:（元）)?[ |]*[0-9,]{4}')
                    m=re.search(pat,t)
                    if not m:continue
                    s=t[m.start():m.start()+110].split('\n')[0]
                    if '|' in s and ('2025年' in t[:m.start()] or '2025' in t[:m.start()]):
                        cols=[v.strip() for v in s.split('|') if v.strip()]
                        if len(cols)>1 and re.fullmatch(r'[\d,.%]+',cols[1]) and '季度' not in t:
                            unit='千元' if '千元' in t or (h['page']>1 and '前页表头' in t and self.prev_unit(n,h['page'])) else ''
                            s='2025 年 · '+cols[0]+' '+cols[1]+(unit if not cols[1].endswith('%') and '元' not in cols[0] else '')+'。原行：'+s
                    if mode=='sales' and not (s.startswith('2025 年') or '亿元' in s):continue
                    ans.append([s,j])
                    if s.startswith('2025 年'):break
                else:
                    parts=[v.strip() for v in re.split('[。；\n]',t) if len(v.strip())>=8]
                    def weight(x):return signal(x)+len(keys&set(tokens(x)))*.5
                    if not parts:continue
                    if mode=='plant' and flags[9] and ans:continue
                    if mode=='plant':
                        parts=[v for v in parts if re.search(place,v) and not re.search('工厂项目、|区域仓|产能对美贸易',v) and ('|' in v or not re.search('[0-9.,]{10}',v)) and ('|' in v or not re.search('生产型企业|投资设立|外币货币性',v))]
                        if not parts:continue
                    if mode=='trade':
                        parts=[v for v in parts if re.search('关税|贸易|双反|反倾销|合规供应链',v)]
                        if not parts:continue
                    def bonus(v):
                        if mode=='plant':return 6*int(bool(re.search('泰国|巴西|美国|匈牙利|印度|越南|埃及|墨西哥|印尼|马来西亚',v)))
                        if mode=='trade':return 5*int(bool(re.search('规避|降低|主动|应对',v)) and '应对' in q)
                        return 0
                    s=max(parts,key=lambda v:weight(v)+bonus(v))
                    if weight(s)<(4 if mode=='plant' else 2) or (mode=='plant' and not re.search(place,s)):continue
                    if mode=='other' and len(keys&set(tokens(s)))<max(1,len(keys)*.18):continue
                    if mode=='plant' and '|' not in s and re.search(r'^[0-9.,]{4}',s):continue
                    if not any(s[:30] in x[0] for x in ans):ans.append([s[:235]+('…' if len(s)>235 else ''),j])
                if len(ans)>=(3 if mode=='trade' else 2):break
            result.append(dict(name=n,answers=ans or [['当前检索未找到足够证据，请核对原报告。',0]],hits=hits))
        return result
    def prev_unit(self,n,p):
        return any(self.docs[i][1]==p-1 and '单位：千元' in self.docs[i][-1] for i in self.by[n])


