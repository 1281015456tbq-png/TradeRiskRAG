from indexer import *
for m in sources:
    path=Path('data/'+m['code']+'.json')
    d=read(path)
    sec='卷首'
    toc={}
    for r in d[:12]:
        if '第四节' in r['text'] and '第六节' in r['text']:
            s=re.sub(r'[\s.…]+','',r['text'])
            for num,title,p in re.findall(r'(第[一二三四五六七八九十]+节)([^\d]{2,36}?)(\d{1,3})',s):
                toc[int(p)]=num+' '+title
    for r in d:
        h=re.search(r'(?m)^\s*(第[一二三四五六七八九十百\d]+节)\s*([^\n]{2,38})\s*$',r['text'][:600])
        if len(toc)<8 and h and not re.search(r'[.…]{2}|\d$',h[2].strip()):sec=h[1]+' '+h[2].strip()
        sec=toc.get(r['page'],sec)
        r['section']=sec
    path.write_text(json.dumps(d,ensure_ascii=False),'utf8')
    print(m['name'],len(toc),d[30]['section'])

