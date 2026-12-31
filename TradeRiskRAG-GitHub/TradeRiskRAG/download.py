"""Fetch the full annual filings and preserve provenance."""
from pathlib import Path
import urllib.request as u,urllib.parse as p,json,hashlib,time,re
from concurrent.futures import ThreadPoolExecutor
import pymupdf as pdf
companies='002594比亚迪 300750宁德时代 000333美的集团 600690海尔智家 000651格力电器 601012隆基绿能 688223晶科能源 688599天合光能 600660福耀玻璃 002475立讯精密 002241歌尔股份 000157中联重科'.split()
folder=Path('reports')
def get(url,data=None):
    for attempt in range(3):
        try:
            req=u.Request(url,p.urlencode(data).encode() if data else None,headers={'User-Agent':'Mozilla/5.0','Referer':'https://www.cninfo.com.cn/'})
            with u.urlopen(req,timeout=60) as res:return res.read()
        except Exception:
            if attempt==2:raise
            time.sleep(2**attempt)
def sha(b):return hashlib.sha256(b).hexdigest()
def fetch(c):
    code,name=c[:6],c[6:]
    f=folder/(code+'.pdf')
    try:
        if code in previous:
            m=previous[code]
            if f.exists() and sha(f.read_bytes())==m['sha256']:return m
            url=m['url']
        else:
            d=dict(stock=code+','+org[code],column='szse',pageNum=1,pageSize=30,category='category_ndbg_szsh',seDate="2026-01-01~2026-06-30",tabName="fulltext")
            rows=json.loads(get('https://www.cninfo.com.cn/new/hisAnnouncement/query',d))['announcements']
            a=next(x for x in rows if x['secCode']==code and re.fullmatch('.*2025年年度报告(（.*?修订.*?）)?',x['announcementTitle']))
            url='https://static.cninfo.com.cn/'+a['adjunctUrl']
        print(name,url,flush=True)
        b=get(url)
        with pdf.open(stream=b,filetype='pdf') as doc:
            s=re.sub(r'\s+','',''.join(page.get_text() for page in (doc[i] for i in range(min(10,len(doc))))))
            if len(doc)<50 or '2025' not in s or '年度报告' not in s or not (code in s or name in s):raise ValueError((len(doc),s[:90]))
            m=dict(year=2025,code=code,name=name,url=url,pages=len(doc),sha256=sha(b))
        if code in previous and previous[code]['sha256']!=m['sha256']:raise ValueError('PDF changed')
        f.write_bytes(b)
        print('OK',name,m['pages'],flush=True)
        return m
    except Exception as e:print('ERROR',name,e,flush=True)
if __name__=='__main__':
    folder.mkdir(exist_ok=True)
    file=Path('sources.json')
    previous={a['code']:a for a in json.loads(file.read_text('utf8'))} if file.exists() else {}
    if len(previous)<12:org={a['code']:a['orgId'] for a in json.loads(get("https://www.cninfo.com.cn/new/data/szse_stock.json"))['stockList']}
    with ThreadPoolExecutor(3) as pool:out=list(filter(None,pool.map(fetch,companies)))
    if len(out)>=len(previous):file.write_text(json.dumps(out,ensure_ascii=False,indent=2),'utf8')
    if len(out)!=12:raise SystemExit('Incomplete: '+str(len(out)))


