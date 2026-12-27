"""Annotate the two native workbooks emitted by the PPTX exporter. Keep series references unchanged."""
from io import BytesIO
from zipfile import ZipFile, ZIP_DEFLATED
from xml.etree import ElementTree as E
from pathlib import Path
import json, os, sys
from xml.sax.saxutils import escape
ns='{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
E.register_namespace('x',ns[1:-1])
def pack(parts):
    local=BytesIO()
    with ZipFile(local,'w',ZIP_DEFLATED) as z:
        for name,body in parts.items():z.writestr(name,body)
    return local.getvalue()
def unpack(buf):
    with ZipFile(BytesIO(buf)) as z:return {name:z.read(name) for name in z.namelist()}
def text(row,addr,value):
    c=E.SubElement(row,ns+'c',r=addr,t='inlineStr')
    E.SubElement(E.SubElement(c,ns+'is'),ns+'t').text=value
def amend(payload,source,index):
    book=unpack(payload)
    style=E.fromstring(book['xl/styles.xml'])
    for f in style.find(ns+'fonts'):
        for child in list(f):
            if child.tag in [ns+'name',ns+'sz',ns+'scheme']:f.remove(child)
        E.SubElement(f,ns+'sz',val='11')
        E.SubElement(f,ns+'name',val='Microsoft YaHei')
    book['xl/styles.xml']=E.tostring(style,encoding='utf-8',xml_declaration=True)
    page=E.fromstring(book['xl/worksheets/sheet1.xml'])
    data=page.find(ns+'sheetData')
    cols=E.Element(ns+'cols')
    E.SubElement(cols,ns+'col',min='1',max='1',width='28',customWidth='1')
    E.SubElement(cols,ns+'col',min='2',max='4',width='23',customWidth='1')
    page.insert(0,cols)
    row=data[0]
    if not any(child.get('r')=='A1' for child in row):
        text(row,'A1',['业务节点','假设到货时间'][index])
        row.insert(0,row[-1]); del row[-1]
    if index==1 and not any(child.get('r')=='C1' for child in row):
        text(row,'C1','假设到货时间')
        row.insert(2,row[-1])
        del row[-1]
    i=len(data)+2
    text(E.SubElement(data,ns+'row',r=str(i)),'A'+str(i),'Source: '+source)
    book['xl/worksheets/sheet1.xml']=E.tostring(page,encoding='utf-8',xml_declaration=True)
    return pack(book)
def main():
    p=Path(sys.argv[1])
    notes=json.loads(Path(sys.argv[2]).read_text('utf-8'))
    parts=unpack(p.read_bytes())
    keys=sorted(k for k in parts if k.endswith('.xlsx'))
    # A literal-only exporter relies on the presentation finalizer for its sheets.
    if len(keys) not in (0,2): raise ValueError('Expected two chart workbooks or two literal charts')
    print(len(keys))
    for idx,key in enumerate(keys):
        parts[key]=amend(parts[key],list(notes.values())[idx],idx)
    # The Latin-only title validator defers CJK to visual review. Check every
    # East Asian run directly in both the input layout and the generated deck.
    template=unpack(Path(sys.argv[3]).read_bytes())
    def title(doc):
        def first(el,local):return el.find('.//{*}'+local)
        tree=E.fromstring(doc['ppt/slides/slide1.xml'])
        head=next(s for s in tree.findall('.//{*}sp') if first(s,'cNvPr').get('name')=='Title')
        runs=[r for r in head.findall('.//{*}r') if first(r,'t').text]
        return ''.join(first(r,'t').text for r in runs),{(
          first(r,'ea').get('typeface'),first(r,'rPr').get('sz'),first(r,'rPr').get('b'),
          first(r,'srgbClr').get('val')) for r in runs}
    assert title(parts)[0]=='企业备件库存管理系统的设计与实现'
    assert title(parts)[1]==title(template)[1]=={('Microsoft YaHei','4000','1','FFFFFF')}
    meta=parts['docProps/core.xml'].decode('utf-8-sig')
    meta=meta.replace('>Presentation<','>企业备件库存管理系统的设计与实现（开题与初期汇报）<')
    meta=meta.replace('>Walnut Exporter<','>'+escape(os.getenv('REPORT_NAME',''))+'<')
    parts['docProps/core.xml']=meta.encode('utf-8')
    p.write_bytes(pack(parts))
if __name__=='__main__': main()
