from rag import *
Path('evaluation').mkdir(exist_ok=True)
e=Engine()
run=[]
for i,q in enumerate(read('questions.json'),1):
    rows=e.ask(q)
    print(i,[(a['name'],[(v[:49],a['hits'][j-1]['page'] if j else '-') for v,j in a['answers']]) for a in rows],flush=True)
    run.append(dict(q=q,rows=rows))
Path('evaluation/run.json').write_text(json.dumps(run,ensure_ascii=False,indent=2),'utf8')
