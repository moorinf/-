"""Create a standalone rehearsal page from the matching slideshow PDF and two scripts."""
from pathlib import Path
import base64
import json
import sys

import pymupdf

H = Path(__file__).resolve().parent
directory = Path(sys.argv[1]).resolve() if len(sys.argv)>1 else H.parent/'初期成果'
talk = json.loads((H/'讲稿.json').read_text('utf-8'))
brief = json.loads((H/'排练题.json').read_text('utf-8'))
template = (H/'排练页.html').read_text('utf-8')
if template.count('__PAGES__')!=1:
    raise ValueError('排练页数据位置不唯一')
with pymupdf.open(directory/'初期汇报.pdf') as source:
    assert len(source)==len(talk)==len(brief)==10
    for notes,seconds in [(talk,300),(brief,180)]:
        assert sum(x['seconds'] for x in notes)==seconds
    pages=[]
    for page,s,b in zip(source,talk,brief):
        if s['title'] not in ''.join(page.get_text().split()):
            raise ValueError('讲稿与幻灯片不匹配')
        scale = 1600/page.rect.width
        image = page.get_pixmap(matrix=pymupdf.Matrix(scale,scale),alpha=False).tobytes('png')
        pages.append(dict(title=s['title'],seconds=s['seconds'],cues=s['cues'],brief=b,
                          slide='data:image/png;base64,'+base64.b64encode(image).decode('ascii')))
data=json.dumps(pages,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')
file=directory/'汇报排练.html'
file.write_text(template.replace('__PAGES__',data),encoding='utf-8',newline='\n')
print(file,file.stat().st_size)
