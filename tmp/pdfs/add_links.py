from io import BytesIO
from pathlib import Path
from pypdf import PdfReader, PdfWriter
from pypdf.annotations import Link
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import HexColor
source=Path(r'C:\Users\Elif\OneDrive\Masaüstü\coffeetag.pdf')
out=Path(r'C:\Users\Elif\OneDrive\Masaüstü\coffeetag\tmp\pdfs\coffeetag-links.pdf')
reader=PdfReader(str(source)); page=reader.pages[0]
width=float(page.mediabox.width); height=float(page.mediabox.height)
font_path=Path(r'C:\Windows\Fonts\arial.ttf')
pdfmetrics.registerFont(TTFont('Arial',str(font_path)))
links=[('GitHub Proje Deposu','https://github.com/elifgngrn/coffeetag'),('Google Drive Proje Dokümanı','https://drive.google.com/file/d/1wx1hUdvIIQSzf9AyHPfCu3PhXtLrVpcJ/view?usp=sharing')]
font_size=8.5; baselines_top=[177.5,188.0]
buf=BytesIO(); c=canvas.Canvas(buf,pagesize=(width,height)); c.setFont('Arial',font_size); c.setFillColor(HexColor('#245B87'))
rects=[]
for (label,url),top in zip(links,baselines_top):
    tw=pdfmetrics.stringWidth(label,'Arial',font_size); x=(width-tw)/2; y=height-top
    c.drawString(x,y,label); c.setStrokeColor(HexColor('#245B87')); c.setLineWidth(.45); c.line(x,y-1.2,x+tw,y-1.2)
    rects.append((x-1,y-3,x+tw+1,y+font_size+2,url))
c.save(); buf.seek(0); overlay=PdfReader(buf).pages[0]; page.merge_page(overlay)
writer=PdfWriter(clone_from=reader)
writer.pages[0].merge_page(overlay)
for x0,y0,x1,y1,url in rects:
    writer.add_annotation(0,Link(rect=(x0,y0,x1,y1),url=url,border=[0,0,0]))
with out.open('wb') as f: writer.write(f)
# Reopen the output and check both visible labels and hyperlink actions.
check=PdfReader(str(out)); text=check.pages[0].extract_text() or ''; ann=check.pages[0].get('/Annots') or []
urls=[]
for ref in ann:
    a=ref.get_object(); act=a.get('/A');
    if act and act.get('/URI'): urls.append(str(act['/URI']))
assert all(label in text for label,_ in links), (text[-600:])
assert all(url in urls for _,url in links), urls
print('ok',len(check.pages),len(urls),[l for l,_ in links],out.stat().st_size)
