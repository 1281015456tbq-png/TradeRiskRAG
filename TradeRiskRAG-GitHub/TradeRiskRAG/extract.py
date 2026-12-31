"""Preserve original pages and geometrically detected tables separately."""
import pymupdf as pdf
from pathlib import Path
import json,re,hashlib
from concurrent.futures import ProcessPoolExecutor
out=Path('data')
def extract(f):
    code=f.stem
    path=out/(code+'.json')
    if path.exists():return
    doc=pdf.open(f)
    rows=[]
    sec='封面与目录'
    for i,page in enumerate(doc,1):
        text=page.get_text()
        head=re.search(r'(?m)^\s*(第[一二三四五六七八九十百\d]+节[^\n]{2,38})\s*$',text[:450])
        if head and not re.search(r'[.…]{2}|\d$',head[1].strip()):sec=head[1].strip()
        grids=[]; error=''
        if len(re.findall(r'\d',text))>22 or len(page.get_drawings())>6:
            try:
                for t in page.find_tables(strategy='lines_strict').tables:
                    a=[[re.sub(r'\s+','',c or '') for c in r] for r in t.extract()]
                    if len(a)>1 and len(a[0])>1:grids.append(a)
            except Exception as e:error=str(e)
        rows.append(dict(page=i,section=sec,text=text,tables=grids,error=error))
    path.write_text(json.dumps(rows,ensure_ascii=False),'utf8')
    print(code,len(rows),sum(len(r['tables']) for r in rows),flush=True)
if __name__=='__main__':
    out.mkdir(exist_ok=True)
    with ProcessPoolExecutor(4) as pool:list(pool.map(extract,sorted(Path('reports').glob('*.pdf'))))

