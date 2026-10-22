"""Build the portable milestone talk from committed evidence. Standard library only.

Run from any directory: python docs/slides/build_deck.py
The output embeds its fonts, screenshots, scorecard data, CSS, and JavaScript.
No model calls, external runtime dependencies, or remote slide assets.
"""
from pathlib import Path
import argparse
import base64
import html
import importlib
import json

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
REV = '88250ffc22e76c8b80b80e4282e37f3d890927a8'
GH = 'https://github.com/roshan-k-patel/AC215_honest-alpha/blob/' + REV + '/'
CARD = json.loads((ROOT / 'evidence/v2/scorecard.json').read_text())
NEUTRAL = next(g for g in CARD if g['key']['brief_framing'] == 'neutral')
TIERS = NEUTRAL['tiers']
MAIN = 6
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--version', choices=('original', 'v2'), default='original',
                    help='Build a separate editorial version without overwriting the original deck.')
VERSION = parser.parse_args().version
SUFFIX = '-v2' if VERSION == 'v2' else ''
EDIT_KEY = ('honest-alpha-ms2-v2-20261022-v2-edits' if SUFFIX else
            'honest-alpha-ms2-six-slide-20261022-v5-edits')


def asset(path):
    p = ROOT / path
    mime = 'image/png' if p.suffix == '.png' else 'font/woff2' if p.suffix == '.woff2' else 'font/ttf'
    return 'data:' + mime + ';base64,' + base64.b64encode(p.read_bytes()).decode()


def source(path, label=None):
    return '[' + (label or path) + '](' + GH + path + ')'


def image(path, alt, cls=''):
    return '<img class="' + cls + '" src="' + asset(path) + '" alt="' + html.escape(alt) + '">'


SLIDES = []


def slide(title, body, notes, src='', cls=''):
    i = len(SLIDES) + 1
    mark = str(i) + ' / ' + str(MAIN)
    if src:
        notes += '\n\nREFERENCE SOURCES (for preparation):\n' + src
    SLIDES.append({'title': title, 'notes': notes})
    return ('<section class="slide ' + cls + '" id="s' + str(i) + '" data-title="' + html.escape(title, quote=True) + '" aria-label="' + html.escape(title, quote=True) + '">'
            '<header class="slide-header"><span>Honest Alpha</span><span>' + mark + '</span></header>'
            '<div class="slide-content">' + body + '</div></section>')


def heading(text, sub=''):
    return '<h2 data-edit>' + text + '</h2>' + ('<p class="subtitle" data-edit>' + sub + '</p>' if sub else '')


def node(x, y, w, h, title, text, kind=''):
    return '<div class="diagram-node ' + kind + '" style="left:' + str(x) + 'px;top:' + str(y) + 'px;width:' + str(w) + 'px;height:' + str(h) + 'px"><strong>' + title + '</strong><span>' + text + '</span></div>'


def arrows(paths, width=1712, height=590):
    return '<svg class="wires" viewBox="0 0 ' + str(width) + ' ' + str(height) + '" aria-hidden="true"><defs><marker id="arrow' + str(len(SLIDES)) + '" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto"><path d="M0,0 L8,4 L0,8" fill="none" stroke="currentColor" stroke-width="1.5"/></marker></defs>' + ''.join('<path d="' + p + '" fill="none" stroke="currentColor" stroke-width="2.5" marker-end="url(#arrow' + str(len(SLIDES)) + ')"/>' for p in paths) + '</svg>'


build_talk = importlib.import_module('talk_content_v2' if SUFFIX else 'talk_content').build_talk

deck = build_talk(slide, heading, source, image, node, arrows, TIERS)

# === TYPOGRAPHY AND FIXED STAGE ===
font_css=''
for family,name in [('Source Sans 3','source-sans-3'),('STIX Two Text','stix-two-text')]:
    p = HERE / 'assets' / (name + '.woff2')
    if not p.exists(): p=HERE / 'assets' / (name+'.ttf')
    font_css += '@font-face{font-family:"'+family+'";font-style:normal;font-weight:200 900;font-display:swap;src:url("'+asset(str(p.relative_to(ROOT)))+'") format("'+('woff2' if p.suffix=='.woff2' else 'truetype')+'");}\n'
base_path=HERE/'assets/viewport-base.css'
base=base_path.read_text()
CSS = (HERE / ('design-v2.css' if SUFFIX else 'design.css')).read_text() + r'''
/* === PRESENTATION CONTROLS, NOTES, EDITING, AND OVERVIEW === */
.deck-controls{background:#132a40ee;border:1px solid #536a8077;color:#e9eff6;border-radius:8px;display:flex;align-items:center;gap:3px;padding:5px 7px;opacity:0;transition:opacity .18s;bottom:12px;font-size:13px}.deck-controls:hover,.deck-controls:focus-within,body.controls-visible .deck-controls{opacity:1}.deck-controls button{background:none;border:0;color:inherit;padding:7px 10px;cursor:pointer;border-radius:4px}.deck-controls button:hover{background:#ffffff20}.deck-controls output{min-width:62px;text-align:center;font-variant-numeric:tabular-nums}.notes{display:none;position:fixed;right:0;top:0;width:390px;height:100%;background:#f4f7fb;color:var(--ink);padding:25px 25px 80px;z-index:900;overflow:auto;border-left:1px solid #8399ac}.notes h3{font-size:24px;margin:20px 0}.notes p{font-size:19px;line-height:1.5;white-space:pre-line}.notes .note-meta{font-size:15px;color:var(--muted);margin-top:10px}.notes button{font-size:16px;padding:6px 10px;background:var(--navy);color:white;border:0;cursor:pointer}.notes small{font-size:16px;display:block;color:var(--muted);margin-top:25px}.notes-open .notes{display:block}.progress{position:fixed;bottom:0;left:0;height:3px;background:#d84b32;z-index:1100;transition:width .2s}#overview{position:fixed;inset:0;background:#273447f7;color:white;z-index:1200;padding:35px;overflow:auto;visibility:hidden;opacity:0;pointer-events:none}#overview.open{visibility:visible;opacity:1;pointer-events:auto}#overview h2{font-size:38px;color:white;margin-bottom:25px}#overview .overview-grid{display:grid;grid-template-columns:repeat(3,1fr);gap:15px}#overview button{background:#f7f9fc;color:var(--navy);text-align:left;border:3px solid transparent;padding:20px;font-size:22px;min-height:110px;cursor:pointer}#overview button.current{border-color:#546e8d}#overview button span{display:block;font-size:14px;color:var(--muted);margin-bottom:10px}.edit-mode [data-edit]{outline:2px dashed #546e8d80;outline-offset:5px;cursor:text}.edit-mode .deck-controls{opacity:1}.toast{position:fixed;top:20px;left:50%;transform:translateX(-50%);background:#142d46;color:white;padding:12px 22px;border-radius:5px;font-size:16px;z-index:1600;opacity:0;pointer-events:none}.toast.show{opacity:1}.blanked .deck-viewport{visibility:hidden}.blanked{background:#000}.help{font-size:14px!important;color:#d3dfec}.timer{font-variant-numeric:tabular-nums}
@media screen and (max-width:600px){.deck-controls{width:calc(100% - 12px);justify-content:center;flex-wrap:wrap;font-size:12px;bottom:10px}.deck-controls button{padding:6px 7px}.deck-controls output{min-width:50px}.notes{width:min(390px,100%)}#overview{padding:18px}#overview .overview-grid{grid-template-columns:1fr 1fr}#overview button{padding:12px;font-size:17px}}


/* === PRINT: ONE SLIDE PER LANDSCAPE PAGE === */
@page{size:1920px 1080px;margin:0}@media print{.notes,#overview,.toast,.progress,.edit-hotzone{display:none!important}.slide{print-color-adjust:exact;-webkit-print-color-adjust:exact}.opening.active .hero-copy,.opening.active .hero-proof{animation:none!important}.edit-mode [data-edit]{outline:none!important}}

'''
JS = r'''
/* === NAVIGATION, NOTES, OFFLINE EDITING, AND PORTABLE EXPORT === */
class SlidePresentation {
 constructor(){
  this.slides=Array.from(document.querySelectorAll('.slide'));this.stage=document.getElementById('deckStage');this.current=0;this.editing=false;this.startTime=null;
  this.key=EDIT_KEY;this.texts=Array.from(document.querySelectorAll('[data-edit]'));this.restoreEdits();
  const saved=(location.hash.match(/^#s(\d+)$/)||[])[1];this.show(saved?Number(saved)-1:0,false);
  window.addEventListener('resize',()=>this.scale());window.addEventListener('hashchange',()=>{const v=(location.hash.match(/^#s(\d+)$/)||[])[1];if(v)this.show(Number(v)-1,false)});
  document.addEventListener('keydown',e=>this.keyboard(e));
  // Printing includes every slide in the PDF reading order, then restores screen navigation.
  window.addEventListener('beforeprint',()=>this.slides.forEach(el=>{el.setAttribute('aria-hidden','false');el.inert=false}));
  window.addEventListener('afterprint',()=>this.show(this.current,false));
  document.getElementById('prev').onclick=()=>this.show(this.current-1);document.getElementById('next').onclick=()=>this.show(this.current+1);
  document.getElementById('notesButton').onclick=()=>this.notes();document.getElementById('closeNotes').onclick=()=>this.notes();
  document.getElementById('overviewButton').onclick=()=>this.overview();document.getElementById('fullButton').onclick=()=>this.full();document.getElementById('editButton').onclick=()=>this.edit();document.getElementById('saveButton').onclick=()=>this.export();
  let touchX=0;this.stage.addEventListener('touchstart',e=>{touchX=e.changedTouches[0].clientX},{passive:true});this.stage.addEventListener('touchend',e=>{if(this.editing||e.target.closest('a,button'))return;const delta=e.changedTouches[0].clientX-touchX;if(Math.abs(delta)>45)this.show(this.current+(delta<0?1:-1))},{passive:true});
  document.addEventListener('pointermove',()=>{document.body.classList.add('controls-visible');clearTimeout(this.hideControls);this.hideControls=setTimeout(()=>document.body.classList.remove('controls-visible'),1800)});
  this.texts.forEach(el=>el.addEventListener('input',()=>this.saveEdits()));
  setInterval(()=>{let t=this.startTime?Math.floor((Date.now()-this.startTime)/1000):0;document.getElementById('timer').textContent=String(Math.floor(t/60)).padStart(2,'0')+':'+String(t%60).padStart(2,'0')},1000);
  this.buildOverview();this.scale();
 }
 scale(){const availableWidth=window.innerWidth-(document.body.classList.contains('notes-open')?390:0);const factor=Math.min(availableWidth/1920,window.innerHeight/1080);this.stage.style.transform='translate('+((availableWidth-1920*factor)/2)+'px,'+((window.innerHeight-1080*factor)/2)+'px) scale('+factor+')'}
 show(index,hash=true){this.current=Math.max(0,Math.min(index,this.slides.length-1));this.slides.forEach((el,i)=>{el.classList.toggle('active',i===this.current);el.classList.toggle('visible',i===this.current);el.setAttribute('aria-hidden',i===this.current?'false':'true');el.inert=i!==this.current});document.getElementById('counter').textContent=(this.current+1)+' / '+MAIN_COUNT;document.getElementById('progress').style.width=(this.current+1)/MAIN_COUNT*100+'%';document.getElementById('noteTitle').textContent=NOTES[this.current].title;document.getElementById('noteText').textContent=NOTES[this.current].notes;document.getElementById('nextTitle').textContent=this.current+1<NOTES.length?'Next: '+NOTES[this.current+1].title:'End of presentation';document.title='Honest Alpha · '+(this.current+1)+' · '+NOTES[this.current].title;if(hash)history.replaceState(null,'','#s'+(this.current+1))}
 keyboard(e){const typing=e.target.closest('[contenteditable="true"],input,textarea');if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==='s'){e.preventDefault();this.export();return}if(typing)return;const k=e.key;if(e.repeat){if(['ArrowRight','ArrowDown','PageDown',' ','ArrowLeft','ArrowUp','PageUp'].includes(k))e.preventDefault();return}if(['ArrowRight','ArrowDown','PageDown',' '].includes(k)){e.preventDefault();this.show(this.current+1)}else if(['ArrowLeft','ArrowUp','PageUp'].includes(k)){e.preventDefault();this.show(this.current-1)}else if(k==='Home'){e.preventDefault();this.show(0)}else if(k==='End'){e.preventDefault();this.show(this.slides.length-1)}else if(k.toLowerCase()==='n')this.notes();else if(k.toLowerCase()==='o')this.overview();else if(k.toLowerCase()==='f')this.full();else if(k.toLowerCase()==='e')this.edit();else if(k.toLowerCase()==='b')document.body.classList.toggle('blanked');else if(k.toLowerCase()==='t'){this.startTime=Date.now();this.toast('Talk timer started')}else if(k==='Escape'){document.getElementById('overview').classList.remove('open');document.body.classList.remove('blanked');if(this.editing)this.edit()}}
 notes(){document.body.classList.toggle('notes-open');document.getElementById('notesPanel').setAttribute('aria-hidden',document.body.classList.contains('notes-open')?'false':'true');this.scale()}
 overview(){this.buildOverview();document.getElementById('overview').classList.toggle('open')}
 buildOverview(){const grid=document.getElementById('overviewGrid');grid.replaceChildren();NOTES.forEach((item,i)=>{const b=document.createElement('button');b.classList.toggle('current',i===this.current);const meta=document.createElement('span');meta.textContent='Slide '+(i+1);b.append(meta,document.createTextNode(item.title));b.onclick=()=>{this.show(i,true);document.getElementById('overview').classList.remove('open')};grid.append(b)})}
 full(){if(!document.fullscreenElement)document.documentElement.requestFullscreen().catch(()=>this.toast('Use Chrome’s full-screen command'));else document.exitFullscreen()}
 edit(){this.editing=!this.editing;document.body.classList.toggle('edit-mode',this.editing);this.texts.forEach(el=>el.contentEditable=this.editing?'true':'false');this.toast(this.editing?'Editing on. Changes stay in this browser. Save HTML to keep a portable copy.':'Editing off')}
 restoreEdits(){try{const x=JSON.parse(localStorage.getItem(this.key)||'[]');x.forEach((v,i)=>{if(this.texts[i]&&typeof v==='string')this.texts[i].innerHTML=v})}catch(e){}}
 saveEdits(){try{localStorage.setItem(this.key,JSON.stringify(this.texts.map(e=>e.innerHTML)))}catch(e){this.toast('Browser storage unavailable. Use Save HTML.')}}
 export(){const clone=document.documentElement.cloneNode(true);clone.querySelector('body').className='';clone.querySelector('#overview').classList.remove('open');clone.querySelector('#notesPanel').setAttribute('aria-hidden','true');clone.querySelectorAll('[contenteditable]').forEach(e=>e.removeAttribute('contenteditable'));clone.querySelectorAll('.slide').forEach((e,i)=>{e.classList.toggle('active',i===0);e.classList.toggle('visible',i===0);e.removeAttribute('inert')});clone.querySelector('#overviewGrid').replaceChildren();const blob=new Blob(['<!doctype html>\n'+clone.outerHTML],{type:'text/html;charset=utf-8'});const a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download=EXPORT_NAME;a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000);this.toast('Portable HTML saved')}
 toast(message){const el=document.getElementById('toast');el.textContent=message;el.classList.add('show');clearTimeout(this.toastTimeout);this.toastTimeout=setTimeout(()=>el.classList.remove('show'),3500)}
}
const presentation=new SlidePresentation();
'''
notes_json=json.dumps(SLIDES,ensure_ascii=False).replace('</',r'<\/')
document='''<!doctype html>
<!-- Honest Alpha Milestone 2. Single-file offline presentation. Built from committed evidence.
     Navigation: arrows / space. N: presenter notes. O: slide index. F: fullscreen.
     E: inline text editing. Ctrl/Cmd+S: save a portable edited copy. T: talk timer. B: blank.
     Presentation: 6 slides. Source data revision: '''+REV+'''. -->
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="description" content="Honest Alpha: Advanced Practical Data Science milestone 2. Reproducible research-agent baseline, evaluation and application."><title>Honest Alpha · Milestone 2</title><style>'''+font_css+base+CSS+'''</style></head><body>
<div class="deck-viewport"><main class="deck-stage" id="deckStage" aria-label="Honest Alpha milestone presentation">'''+''.join(deck)+'''</main></div>
<nav class="deck-controls" aria-label="Presentation controls"><button id="prev" aria-label="Previous slide">‹</button><output id="counter" aria-live="polite"></output><button id="next" aria-label="Next slide">›</button><button id="notesButton" title="Presenter notes (N)">Notes</button><button id="overviewButton" title="Slide index (O)">Index</button><button id="fullButton" title="Fullscreen (F)">Full screen</button><button id="editButton" title="Edit text (E)">Edit</button><button id="saveButton" title="Save portable HTML (Ctrl/Cmd+S)">Save HTML</button></nav>
<aside class="notes" id="notesPanel" aria-hidden="true" aria-label="Presenter notes"><button id="closeNotes">Close notes</button><div class="note-meta">Pace: 1:45 · 1:45 · 2:00 · 5:00 demo · 1:45 · 1:15 closing. Target 13:30. T starts the timer.</div><h3 id="noteTitle"></h3><p id="noteText"></p><small id="nextTitle"></small><small>Timer <span class="timer" id="timer">00:00</span></small></aside>
<div id="overview" role="dialog" aria-label="Slide index"><h2>Presentation slides</h2><p class="help">Select a slide. O or Escape closes this index.</p><div class="overview-grid" id="overviewGrid"></div></div>
<div class="progress" id="progress"></div><div class="toast" id="toast" role="status"></div>
<script>const NOTES='''+notes_json+''';const MAIN_COUNT='''+str(MAIN)+''';const EDIT_KEY='''+json.dumps(EDIT_KEY)+''';const EXPORT_NAME='''+json.dumps('honest-alpha-milestone2'+SUFFIX+'.html')+''';'''+JS+'''</script></body></html>'''
(HERE/('milestone2'+SUFFIX+'.html')).write_text(document)
(HERE/('presenter-notes'+SUFFIX+'.md')).write_text('# Honest Alpha — presenter notes'+(' (v2)' if SUFFIX else '')+'\n\nSix slides, targeting 13:30 including one four-minute walkthrough and time for explanation and clicks. Every slide is part of the talk. Detailed methods and exact confidence intervals are in ../demo/TEAM_GUIDE.md.\n\n'+''.join('## '+str(i+1)+'. '+s['title']+'\n\n'+s['notes']+'\n\n' for i,s in enumerate(SLIDES)).rstrip()+'\n')
print('Built',VERSION,len(SLIDES),'slides;',round(len(document.encode())/1024),'KiB')
