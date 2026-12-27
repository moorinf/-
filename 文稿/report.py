"""Build the opening report using the supplied school page design (python-docx)."""
from pathlib import Path
import os, re, sys, json, zipfile
from docx import Document
from docx.shared import Pt,RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH as A, WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.opc.constants import RELATIONSHIP_TYPE as RT
H=Path(__file__).resolve().parent
ROOT=H.parent
TEMPLATE=H/'报告版式.docx'
TOPIC='企业备件库存管理系统的设计与实现'
FIG=H/'图稿'
SCREENS=ROOT/'evidence'/'screens'
CH='宋体'
CN_HEADING='黑体'
EN='Times New Roman'
def el(tag,**attrs):
    x=OxmlElement('w:'+tag)
    for k,v in attrs.items():x.set(qn('w:'+k),str(v))
    return x

def set1(par,tag,**attrs):
    for x in list(par.findall(qn('w:'+tag))):par.remove(x)
    part=el(tag,**attrs)
    if par.find(qn("w:sectPr")) is None: par.append(part)
    else:par.insert(par.index(par.find(qn("w:sectPr"))),part)
    return part

def fmt(p,size=12,before=0,after=0,line=20,align=A.LEFT,indent=0,keep=False,page=False):
    f=p.paragraph_format
    f.alignment=align
    f.space_before=Pt(before)
    f.space_after=Pt(after)
    f.widow_control=False
    f.keep_together=False
    f.keep_with_next=keep
    f.page_break_before=page
    f.first_line_indent=Pt(indent)
    if line:f.line_spacing=Pt(line)
    else:f.line_spacing=1.0
    pr=p._p.get_or_add_pPr()
    for flag in ['snapToGrid','autoSpaceDE','autoSpaceDN']:
        set1(pr,flag,val=0)
    return p

def font(r,size=12,bold=False,ch=CH,latin=EN,color='000000',italic=False):
    r.font.name=latin
    r.font.size=Pt(size)
    r.font.bold=bold
    r.font.italic=italic
    r.font.color.rgb=RGBColor.from_string(color)
    f=r._r.get_or_add_rPr().find(qn('w:rFonts'))
    f.set(qn('w:eastAsia'),ch)
    f.set(qn('w:cs'),latin)
    set1(r._r.get_or_add_rPr(),'snapToGrid',val=0)
    return r

def run(p,txt,sz=12,b=False,ch=CH,latin=EN,col='000000'):
    return font(p.add_run(txt),sz,b,ch,latin,col)

def body(p,txt):
    for piece in re.split(r'(\[\d+(?:-\d+)?\])',txt):
        if not piece:continue
        cite=re.fullmatch(r'\[(\d+)(?:-\d+)?\]',piece)
        if cite:
            link(p,piece,'Ref'+cite[1],size=10,sup=True,internal=True)
        else:run(p,fixspace(piece))

def fixspace(t):
    return re.sub(r'(?<=\d) (?=(?:B|MiB|ms|Hz|KiB)\b)','\u00a0',t)
def bookmark(p,key,i):
    p._p.insert(1,el('bookmarkStart',id=i,name=key))
    p._p.append(el('bookmarkEnd',id=i))

def link(p,text,anchor,size=11,sup=False,internal=False,color="000000",bold=False,ch=CH):
    h=el("hyperlink")
    if internal:
        h.set(qn('w:anchor'),anchor)
        # WPS otherwise exports bookmark links as relative URIs instead of GoTo.
        h.set(qn('w:history'),'1')
    else:
        rid=p.part.relate_to(anchor,RT.HYPERLINK,is_external=True)
        h.set(qn("r:id"),rid)
    rr=run(p,text,size,bold,ch,EN,color)
    if sup:rr.font.superscript=True
    h.append(rr._r)
    p._p.append(h)
    return h

def field_part(p,kind,txt=None,sz=10.5):
    r=run(p,'',sz)
    if kind=='code':
        a=el('instrText')
        a.set(qn('xml:space'),'preserve')
        a.text=' '+txt+' '
    else:a=el("fldChar",fldCharType=kind)
    r._r.append(a)

def field(p,code,cached,sz=10.5,col='000000'):
    field_part(p,"begin",sz=sz)
    field_part(p,"code",code,sz)
    field_part(p,"separate",sz=sz)
    run(p,str(cached),sz,col=col)
    field_part(p,"end",sz=sz)

def widths(table,units):
    table.autofit=False
    table.alignment=WD_TABLE_ALIGNMENT.CENTER
    for i,v in enumerate(units):
        table.columns[i].width=Pt(v)
        for c in table.columns[i].cells:c.width=Pt(v)
    tbl=table._tbl.tblPr
    for n in tbl.findall(qn('w:tblW')):n.set(qn('w:w'),str(int(sum(units)*20)));n.set(qn('w:type'),'dxa')

def margins(tbl,vert=46,horiz=75):
    c=set1(tbl._tbl.tblPr,"tblCellMar")
    for n in ("top","left","bottom","right"):c.append(el(n,w=vert if n in ('top','bottom') else horiz,type='dxa'))

def cellside(cell,edge,color='303030',sz=6):
    pr=cell._tc.get_or_add_tcPr()
    t=pr.find(qn('w:tcBorders'))
    if t is None:t=set1(pr,'tcBorders')
    t.append(el(edge,val='single',sz=sz,space=0,color=color))

def no_borders(table):
    pr=table._tbl.tblPr
    bb=set1(pr,'tblBorders')
    for edge in ('top','left','bottom','right','insideH','insideV'):
        bb.append(el(edge,val='nil'))

def table(d,entries,cols,aligns,sz=10.5,line=15.5,vert=52):
    t=d.add_table(rows=len(entries),cols=len(cols))
    widths(t,cols)
    inset=84
    margins(t,vert,inset)
    # Match the explicit cell start inset when an editor changes table alignment.
    t._tbl.tblPr.insert_element_before(el('tblInd',w=inset,type='dxa'),'w:tblLayout','w:tblLook')
    no_borders(t)
    for n,(row,ls) in enumerate(zip(t.rows,entries)):
        assert len(ls)==len(cols),ls
        pr=row._tr.get_or_add_trPr()
        set1(pr,'cantSplit')
        if not n:set1(pr,'tblHeader')
        for j,(cell,txt) in enumerate(zip(row.cells,ls)):
            side=set1(cell._tc.get_or_add_tcPr(),'tcMar')
            for edge in ('start','end'):
                side.append(el(edge,w=inset,type='dxa'))
            cell.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
            if not n:
                cellside(cell,'top','171717',10)
                cellside(cell,'bottom','262626',6)
            elif n==len(entries)-1:cellside(cell,'bottom','171717',10)
            if not n:
                set1(cell._tc.get_or_add_tcPr(),'shd',val='clear',fill='EFF3F6')
            p=fmt(cell.paragraphs[0],line=line,align={'C':A.CENTER,'R':A.RIGHT,'L':A.LEFT}[aligns[j]],keep=not n)
            run(p,fixspace(txt),sz,not n,CN_HEADING if not n else CH,EN,'000000')
    return t

def title(d,txt,level,idx,top,first):
    style=d.styles.get_by_id('Heading'+str(level),1)
    p=fmt(d.add_paragraph(style=style),before=0 if level==1 or top else 13.1,
          after=18 if level==1 else 6,line=20,align=A.CENTER if level==1 else A.LEFT,
          page=top and not first,keep=True)
    if first:
        p.paragraph_format.space_before=Pt(24)
    pr=p._p.get_or_add_pPr()
    set1(pr,'outlineLvl',val=level-1)
    run(p,txt.replace('  ',' ') if level==1 else txt,15 if level==1 else 14,False,CN_HEADING)
    bookmark(p,'Part'+str(idx),idx)
    return p

def print_contents(d,items):
    for z,(txt,level,idx,no) in enumerate(items):
        p=fmt(d.add_paragraph(),line=20)
        pf=p.paragraph_format
        pf.left_indent=Pt(24 if level==2 else 0)
        pf.tab_stops.add_tab_stop(Pt(425),WD_TAB_ALIGNMENT.RIGHT,WD_TAB_LEADER.DOTS)
        if z==0:
            field_part(p,"begin");field_part(p,"code",r'TOC \o "1-2" \h \z \u');field_part(p,'separate')
        link(p,txt.replace('  ',' ') if level==1 else txt,'Part'+str(idx),size=12,internal=True,ch=CN_HEADING if level==1 else CH)
        run(p,'\t',12)
        field(p,'PAGEREF Part'+str(idx)+' \\h',no,12)
        if z==len(items)-1:field_part(p,'end')

def refs(d):
    bib=json.loads((H/'参考文献.json').read_text('utf8'))
    for i,(txt,url) in enumerate(bib,1):
        p=fmt(d.add_paragraph(),line=17.7,after=3.5,align=A.LEFT,indent=-22)
        p.paragraph_format.left_indent=Pt(22)
        p.paragraph_format.tab_stops.add_tab_stop(Pt(22))
        p.paragraph_format.keep_together=True
        run(p,f'[{i}]\t',10.5)
        run(p,txt+' ',10.5)
        if 'doi.org/' in url:
            run(p,'\n',10.5)
            link(p,'DOI\u00a0'+url.split('doi.org/')[1],url,10.5,color='145FAD')
        else:
            run(p,'[2026‑12‑28].\n',10.5)
            label=url
            if len(url)>90:
                cut=url.rfind('/',0,76)+1
                label=url[:cut]+'\n'+url[cut:]
            link(p,label,url,10 if len(label)>71 else 10.5,color='145FAD')
        bookmark(p,"Ref"+str(i),300+i)

def report_figure(d,name,w,txt,pre,post,newpage):
    p=fmt(d.add_paragraph(),line=0,align=A.CENTER,before=float(pre),keep=True,page=newpage)
    for i,key in enumerate(name.split('+')):
        file=(FIG/key) if (FIG/key).exists() else (SCREENS/key)
        if i:run(p,'\u3000\u3000',10)
        drawing=p.add_run().add_picture(str(file),width=Pt(float(w)))
        drawing._inline.docPr.set("descr",txt+('（左）' if not i else '（右）') if '+' in name else txt)
    cap=fmt(d.add_paragraph(),before=4,after=float(post),line=20,align=A.CENTER)
    run(cap,txt,10.5)
    cap.paragraph_format.keep_together=True

def report_table(d,entry,newpage):
    cap=fmt(d.add_paragraph(),before=entry.get('pre',6),after=4,line=20,align=A.CENTER,page=newpage,keep=True)
    run(cap,entry['caption'],10.5)
    cap.paragraph_format.keep_together=True
    assert sum(entry['widths'])<=425
    table(d,entry['rows'],entry['widths'],entry['align'],sz=entry.get('size',10.5),
          line=entry.get('line',16),vert=entry.get('padding',69))
    return entry.get('post',7)

def parse_report(src):
    pages=[[]]
    toc=[]
    for line in src.splitlines():
        if not line.strip():continue
        if line=='@page':pages.append([])
        elif line.startswith('#'):
            marks,t=line.split(' ',1)
            idx=len(toc)+1
            toc.append((t,len(marks),idx,len(pages)))
            pages[-1].append(('heading',t,len(marks),idx))
        elif line.startswith('@图 '):pages[-1].append(('figure',*line[3:].split('|')))
        elif line.startswith('@表 '):pages[-1].append(('table',line[3:]))
        elif line.startswith('@式 '):pages[-1].append(('eqn',line[3:]))
        elif line in ('@目录','@参考'):pages[-1].append((line,))
        elif line.startswith('@key '):pages[-1].append(('key',*line[5:].split('|')))
        elif line.startswith('@source '):pages[-1].append(('src',line[8:]))
        elif line.startswith('@'):raise ValueError(line)
        else:pages[-1].append(('para',line))
    return pages,toc

def output_report(file,source=None):
    files=[Path(source)] if source else [H/'01_摘要与方案.txt',H/'02_前期基础.txt']
    pages,toc=parse_report('\n@page\n'.join(f.read_text('utf8') for f in files))
    tables=json.loads((H/'表格.json').read_text('utf8'))
    d=Document(TEMPLATE)
    assert len(d.sections)==2 and len(d.paragraphs)==12
    name=os.getenv('REPORT_NAME','')
    tutor=os.getenv('REPORT_TUTOR','')
    if name and '本地提交版' not in file.parts and ROOT in file.parents:
        raise ValueError('请将填写身份信息的预览保存在本地提交版或独立临时目录')
    for idx,txt in [(4,os.getenv('REPORT_ID','')),(5,name),(9,tutor),(10,tutor)]:
        d.paragraphs[idx]._p.xpath('.//w:t')[1].text=txt
    # 16 Chinese characters fit the same 224 pt underlined field as the name.
    p=d.paragraphs[8]
    assert p.runs[1].text==TOPIC and len(TOPIC)==16
    p.runs[1].font.size=Pt(14)
    set1(d.settings.element,"updateFields",val="true")
    for k,page in enumerate(pages,1):
        space=0
        for i,(kind,*args) in enumerate(page):
            newpage=i==0 and k>1
            if kind=='heading':title(d,*args,i==0,i==0 and k==1)
            elif kind=='figure':report_figure(d,*args,newpage)
            elif kind=='table':
                space=report_table(d,tables[args[0]],newpage)
                continue
            elif kind=='@目录':print_contents(d,toc)
            elif kind=='@参考':refs(d)
            elif kind=='key':
                p=fmt(d.add_paragraph(),line=20,indent=24,page=newpage,before=8)
                run(p,args[0],12,True)
                run(p,args[1],12)
            elif kind=='eqn':
                p=fmt(d.add_paragraph(),line=20,before=5,after=5,align=A.CENTER,page=newpage)
                run(p,args[0],12)
            elif kind in ('src','para'):
                p=fmt(d.add_paragraph(),line=20,before=space,indent=24,align=A.JUSTIFY,page=newpage)
                body(p,args[0])
                if kind=='src':
                    link(p,'原型代码与实验记录','https://github.com/moorinf/-/tree/fcae7907f2b844e9444dffb3b0bdafa08bb31e18',12,color='145FAD')
                    run(p,'复核。')
            else:raise ValueError(kind)
            space=0
    cp=d.core_properties
    cp.title=TOPIC
    cp.subject='本科毕业设计（论文）初期报告'
    cp.author=cp.last_modified_by=name
    cp.keywords='备件库存，领用出库，盘点差异，安全库存，补货决策'
    cp.comments=''
    file.parent.mkdir(parents=True,exist_ok=True)
    d.save(file)
    with zipfile.ZipFile(file) as z,zipfile.ZipFile(TEMPLATE) as u:
        assert not z.testzip()
        for k in u.namelist():
            if k.startswith(('word/header','word/footer','word/media/','word/theme/','word/styles','word/numbering')):
                assert u.read(k)==z.read(k),k
    print("Saved",file,"numbered pages",len(pages),"headings",len(toc),
          "images",len(d.inline_shapes)-1,"tables",len(d.tables))
if __name__=="__main__":output_report(Path(sys.argv[1]).absolute(),*sys.argv[2:3])
