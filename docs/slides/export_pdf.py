"""Export the slide narrative to PDF without a browser.

Requires reportlab. Reads the built HTML so presentation text has one source.
"""
from pathlib import Path
from html.parser import HTMLParser
from html import escape
from io import BytesIO
import base64
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Paragraph
from reportlab.lib.utils import ImageReader

HERE = Path(__file__).resolve().parent
class Node:
    def __init__(self, tag='', attrs=()):
        self.tag, self.attrs, self.children = tag, dict(attrs), []
    def find(self, tag=None, cls=None):
        result=[]
        for child in self.children:
            if isinstance(child, Node):
                if (tag is None or child.tag==tag) and (cls is None or cls in child.attrs.get('class','').split()): result.append(child)
                result.extend(child.find(tag,cls))
        return result
    def text(self):
        return ''.join(x.text() if isinstance(x,Node) else x for x in self.children)
    def markup(self):
        out=''
        for x in self.children:
            if isinstance(x,str): out+=escape(x)
            elif x.tag=='br': out+='<br/>'
            elif x.tag=='strong': out+='<b>'+x.markup()+'</b>'
            elif x.tag=='span' and self.tag=='th': out+='<br/>'+x.markup()
            else: out+=x.markup()
        return out
class Parser(HTMLParser):
    def __init__(self): super().__init__(); self.root=Node(); self.stack=[self.root]
    def handle_starttag(self,t,a):
        n=Node(t,a); self.stack[-1].children.append(n)
        if t not in ('img','br','meta','link','input','hr','col','path'): self.stack.append(n)
    def handle_endtag(self,t):
        for i in range(len(self.stack)-1,0,-1):
            if self.stack[i].tag==t: self.stack=self.stack[:i]; break
    def handle_data(self,d): self.stack[-1].children.append(d)
p=Parser();p.feed((HERE/'milestone2.html').read_text())
slides=[n for n in p.root.find('section') if n.attrs.get('id','').startswith('s') and n.attrs.get('id','')[1:].isdigit()]
assert len(slides)==8
C=canvas.Canvas(str(HERE/'milestone2.pdf'),pagesize=(960,540))
C.setTitle('Honest Alpha — Milestone 2'); C.setAuthor('Saul Richardson, Roshan Patel, Brandon Li')
NAVY='#263c57'; MUTED='#5e6268'
def text(value,x,y,w,size=15,color='#202124',bold=False):
    if isinstance(value,Node): value=value.markup()
    style=ParagraphStyle('p',fontName='Times-Bold' if bold else 'Times-Roman',fontSize=size,leading=size*1.24,textColor=HexColor(color))
    para=Paragraph(value,style); _,h=para.wrap(w,520)
    if y+h>510: raise ValueError(f'Text exceeds slide: {value[:70]} bottom={y+h}')
    para.drawOn(C,x,540-y-h)
    return y+h

def first(n,cls): return n.find(cls=cls)[0]
def rule(y):
    C.setStrokeColor(HexColor('#c6c9cd'));C.setLineWidth(.6);C.line(48,540-y,912,540-y)
def heading(s):
    h=s.find('h2')[0]; y=text(h,48,67,864,30,NAVY)
    return text(first(s,'subtitle'),48,y+10,864,15,MUTED)+18
for i,s in enumerate(slides):
    text('Honest Alpha',48,23,700,11,MUTED);text(f'{i+1} / {len(slides)}',880,23,40,11,MUTED);rule(47)
    if 'opening-slide' in s.attrs.get('class',''):
        y=text('Honest Alpha',48,65,864,40,NAVY)
        y=text(first(s,'opening-subtitle'),48,y+5,864,23,NAVY)
        y=text(first(s,'opening-meta'),48,y+7,864,11,MUTED)
        y=text(first(s,'research-question'),48,y+22,864,22,NAVY)
        bottom=y
        for j,a in enumerate(first(s,'motivation-narrative').find('article')):
            x=48+j*447; yy=text(a.find('h3')[0],x,y+22,417,17,NAVY)
            bottom=max(bottom,text(a.find('p')[0],x,yy+8,417,16))
        y=text(first(s,'opening-goal'),48,bottom+23,864,18,NAVY)
        text(first(s,'motivation-footnote'),48,y+14,864,14,MUTED)
    elif 'workflow-slide' in s.attrs.get('class',''):
        y=heading(s);rule(y)
        y=text(first(s,'data-split-ribbon').text().replace('Separation gap','  /  Separation gap  /  '),48,y+9,864,13,NAVY)+16
        bottom=y
        for j,li in enumerate(first(s,'user-journey').find('li')):
            x=48+j*220; yy=text(li.find('span')[0],x,y,204,11,MUTED)
            yy=text(li.find('h3')[0],x,yy+9,204,17,NAVY)
            bottom=max(bottom,text(li.find('p')[0],x,yy+10,204,16))
        rule(bottom+18);text(first(s,'workflow-value'),48,bottom+30,864,16)
    elif 'architecture-slide' in s.attrs.get('class',''):
        y=heading(s)
        for j,cls in enumerate(['evaluation-data','signal-investigation','independent-validation']):
            n=first(s,cls);x=48+j*300
            C.setStrokeColor(HexColor('#8996a4'));C.rect(x,540-y-100,264,100)
            yy=text(n.find('h3')[0],x+12,y+11,240,17,NAVY)
            text(n.find('p')[0],x+12,yy+8,240,14)
            if j<2:
                C.line(x+264,540-y-50,x+295,540-y-50)
                C.line(x+289,540-y-46,x+295,540-y-50);C.line(x+289,540-y-54,x+295,540-y-50)
        y=text(first(s,'system-boundary'),48,y+111,864,13,MUTED)+16
        bottom=y
        for j,cls in enumerate(['test-history','research-history']):
            n=first(s,cls);x=48+j*444
            yy=text(n.find('h3')[0],x,y,420,18,NAVY)
            bottom=max(bottom,text(n.find('p')[0],x,yy+10,420,14.5))
        rule(bottom+13);text(first(s,'architecture-status'),48,bottom+23,864,12.5,MUTED)
    elif 'demo-slide' in s.attrs.get('class',''):
        y=heading(s);img=s.find('img')[0]; data=base64.b64decode(img.attrs['src'].split(',')[1]);im=ImageReader(BytesIO(data))
        C.drawImage(im,48,540-y-266,width=325,height=266,preserveAspectRatio=True,anchor='n',mask='auto')
        yy=y
        for j,li in enumerate(first(s,'demo-actions').find('li')):
            yy=text(f'{j+1}. '+li.find('h3')[0].markup(),400,yy,512,17,NAVY)
            yy=text(li.find('p')[0],400,yy+7,512,15)+15
        y=max(y+266,yy)
        y=text(first(s,'retrieval-path'),48,y+12,864,13,NAVY)
        text(first(s,'status-note'),48,y+9,864,12.5,MUTED)
    elif 'evaluation-slide' in s.attrs.get('class',''):
        y=heading(s);y=text(first(s,'evaluation-setup'),48,y,864,15)+14
        table=s.find('table')[0];y=text(table.find('caption')[0],48,y,864,13,MUTED)+10
        for row in table.find('tr'):
            rule(y);cells=[x for x in row.children if isinstance(x,Node) and x.tag in ['th','td']]
            ends=[]
            for j,c in enumerate(cells):
                ends.append(text(c,[48,480,690][j],y+10,[410,190,222][j],15 if j==0 else 16,NAVY if row==table.find('tr')[0] else '#202124'))
            y=max(ends)+10
        rule(y);y=text(first(s,'result-meaning'),48,y+12,864,15)+17
        n=first(s,'evaluation-purpose');y=text(n.find('h3')[0],48,y,864,18,NAVY)
        text(n.find('p')[0],48,y+9,864,15.5)
    elif 'scenario-slide' in s.attrs.get('class',''):
        y=heading(s)
        for a in first(s,'scenario-rows').find('article'):
            rule(y)
            title_end=text(a.find('h3')[0],48,y+9,190,16,NAVY)
            yy=text(a.find('p')[0],255,y+9,657,14)
            yy=text(first(a,'scenario-result'),255,yy+6,657,13,NAVY)
            y=max(title_end,yy)+11
        text(first(s,'scenario-footer'),48,y+3,864,12.5,MUTED)
    elif 'design-eval-slide' in s.attrs.get('class',''):
        y=heading(s)
        for li in first(s,'design-eval-steps').find('li'):
            y=text(li.find('h3')[0],48,y,864,18,NAVY)
            y=text(li.find('p')[0],48,y+7,864,15.5)+19
        rule(y-4);text(first(s,'design-eval-conclusion'),48,y+7,864,14)
    else:
        y=heading(s)
        for li in first(s,'next-priorities').find('li'):
            y=text(li.find('h3')[0],48,y,864,19,NAVY)
            y=text(li.find('p')[0],48,y+8,864,16)+21
        rule(y-5);text(first(s,'confirmation-plan'),48,y+7,864,14,MUTED)
    C.showPage()
C.save()
print(f'Exported {len(slides)}-page milestone2.pdf')
