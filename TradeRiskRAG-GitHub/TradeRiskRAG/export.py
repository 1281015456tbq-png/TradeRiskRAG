"""Export original runs + a separate, manually reviewed answer key."""
import xlsxwriter, gzip,json
from indexer import read,sources
from pathlib import Path
run=read('evaluation/run.json')
reviews=read('evaluation/review.json')
book=xlsxwriter.Workbook('evaluation/测试记录.xlsx',{'strings_to_urls':False,'strings_to_formulas':False})
top=book.add_format(dict(bg_color='#15374A',font_color='white',bold=True,valign='vcenter'))
def table(title,labels,width,rows,height):
    s=book.add_worksheet(title);s.freeze_panes(1,1);s.hide_gridlines(2)
    s.write_row(0,0,labels.split(),top);s.set_row(0,29)
    for i,w in enumerate(width):s.set_column(i,i,w)
    for i,row in enumerate(rows,1):
        for j,v in enumerate(row):
            style=book.add_format(dict(bg_color=('#F1F6F7' if i%2 else '#FFFFFF') if j!=2 or title!='逐题评估' else {'正确':'#D9F3EC','部分正确':'#FFF1CE','审慎拒答':'#DDEAF9'}[v],font_color='#16384B',font_name='Microsoft YaHei',font_size=10,text_wrap=True,valign='vcenter'))
            s.write(i,j,v,style)
        s.set_row(i,height)
    s.autofilter(0,0,len(rows),len(width)-1)
results=[];answer=[];evidence=[]
for i,(r,(grade,truth,note)) in enumerate(zip(run,reviews),1):
    q='Q'+str(i)
    results.append([q,r['q'],grade,truth,note,sum(len(a['hits']) for a in r['rows'])])
    for a in r['rows']:
        for v,j in a['answers']:
            answer.append([q,a['name'],v,a['hits'][j-1]['id'] if j else '证据不足'])
        for rank,h in enumerate(a['hits'],1):
            evidence.append([q,a['name'],rank,h['id'],h['section'],h['page'],h['bm'],h['cos'],h['score'],h['text']])
table('逐题评估','题号 原题 评定 核对依据（PDF页序） 判断及原因 片段数',[8,38,14,50,45,10],results,98)
table('实际回答','题号 公司 摘答 片段编号',[9,16,92,28],answer,98)
table('召回明细','题号 公司 排名 片段编号 章节 PDF页 BM25 余弦 综合分 文本节选（完整见run.json）',[9,14,8,26,29,9,10,9,9,104],[r[:-1]+[r[-1][:460]] for r in evidence],190)
table('来源','代码 公司 页数 官方PDF SHA256',[12,15,10,70,72],[[s[k] for k in ('code','name','pages','url','sha256')] for s in sources],40)
book.close()
with gzip.open('data/chunks.json.gz','rt',encoding='utf8') as f:count=len(json.load(f)[0])
archive=dict(meta=dict(companies=sources,questions=read('questions.json'),count=count),run=run)
text=Path('index.html').read_text('utf8').replace('<script>','<script>window.ARCHIVE='+json.dumps(archive,ensure_ascii=False).replace('<',r'\u003c')+';</script><script>',1)
Path('evaluation/问答回放.html').write_text(text,'utf8')
print(len(evidence),len(answer))
