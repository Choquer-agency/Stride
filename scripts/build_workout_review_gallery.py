"""Build the browsable native screenshot review and full-resolution archive."""
from pathlib import Path
import json,html,subprocess,zipfile,collections
out=Path('output/workout-review-20261214').resolve();m=json.loads((out/'manifest.json').read_text())
shots=out/'screenshots';display=out/'display';display.mkdir(exist_ok=True)
expected=[]
for x in m['screens']:
 expected.append(x['file'])
 if x['bottom']: expected.append(Path(x['file']).stem+'-bottom.png')
assert all((shots/f).exists() for f in expected), 'Capture incomplete'
for f in expected:
 dst=display/(Path(f).stem+'.jpg')
 if not dst.exists() or dst.stat().st_mtime<(shots/f).stat().st_mtime:
  subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','80','-Z','660',str(shots/f),'--out',str(dst)],check=True,stdout=subprocess.DEVNULL)
gaps=[
 ('2026-12-20','Long Run · 32 km','Optional faster final 3 km is prose only; no automatic target change.'),
 ('2026-12-27','Long Run with MP Block · 30 km','12 km easy → 15 km at 5:20/km → 3 km easy is not parsed into steps. Conditional final 5 km at 5:10/km also has no distinct screen.'),
 ('2026-12-30','Marathon-Pace Repeats','Base 5:20/km steps work. The conditional 5:10/km alternative is not selected automatically.'),
 ('2027-01-10','Long Run · 14 km','The prescribed final 2 km at 5:20/km is not recognized as a separate step.'),
 ('2027-01-13','Easy Run with MP Touch · 7 km','4 km easy → 2 km at 5:20/km → 1 km easy is not parsed into steps. Extra race-week coverage.'),
 ('2027-01-17','Race','Opening-pace guidance, optional late acceleration and heat adjustments remain written instructions rather than automatic phases. Extra race-week coverage.')]
gaps.append(('All gym days','Gym contrast from the white lobby','Working-load text and the status bar can inherit black text on the dark gym background; inspect the weight screens. Captured as-is, not corrected in the review.'))
report={'scope':{'from':m['from'],'through':m['through'],'requestedThrough':m['requestedThrough'],'sessions':len(m['schedule']),'states':len(m['screens']),'images':len(expected)},'gaps':[{'date':d,'workout':w,'finding':f} for d,w,f in gaps],'note':m['note']}
(out/'coverage-audit.json').write_text(json.dumps(report,indent=2))
E=html.escape
categories={'detail':'Before workout','summary':'Completion','outdoor':'Outdoor','run-paused':'Pause','run-finished':'Completion','gym-complete':'Completion'}
cards=[]
for x in sorted(m['screens'], key=lambda x: 1 if x['screen'].startswith('gym') else 2 if x['screen']=='detail' else 3 if x['screen'] in ['summary','run-finished'] else 4 if x['screen'].startswith('nudge') else 5 if x['screen']=='run-paused' else 0):
 cat=categories.get(x['screen'],'Gym' if x['screen'].startswith('gym') else 'Pace cue' if x['screen'].startswith('nudge') else 'Running')
 dates='; '.join(dict.fromkeys(s.split(' · ')[0] for s in x['schedules']));short=x['workout'].split(' — ')[0]
 top=display/(Path(x['file']).stem+'.jpg')
 bottom=display/(Path(x['file']).stem+'-bottom.jpg')
 images=f'<img class="shot" loading="lazy" width="660" height="1435" src="{top}" alt="Screenshot {x["id"]:03d}: {E(x["label"])}" onclick="zoom(this)">'
 if x['bottom']: images+=f'<img class="shot bottom" loading="lazy" width="660" height="1435" hidden src="{bottom}" alt="Screenshot {x["id"]:03d}, scrolled down" onclick="zoom(this)">'
 buttons='<button onclick="flip(this)">Show scrolled view</button>' if x['bottom'] else ''
 cards.append(f'<article data-kind="{cat}" data-text="{E(short+" "+x["label"]+" "+x["target"]+" "+dates)}"><div class="meta">#{x["id"]:03d} · {cat}</div>{images}<b>{E(short)}</b><div>{E(x["label"])}</div><small>{E(x["target"])}</small>{buttons}<details><summary>Scheduled dates</summary><p>{E(dates)}</p></details></article>')
rows=''.join(f'<tr><td>{E(x["date"])}</td><td>{E(x["title"].split(" — ")[0])}</td><td>{x["distanceKm"] or "—"}</td><td>{len(x["phases"]) or "Continuous"}</td><td><button onclick="dateFilter(\'{x["date"]}\')">Show screens</button></td></tr>' for x in m['schedule'])
findings=''.join(f'<li><b>{d} · {E(w)}:</b> {E(f)}</li>' for d,w,f in gaps)
page='''<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Stride · native workout screenshots</title><style>
*{box-sizing:border-box}body{font:14px system-ui,sans-serif;color:var(--foreground,#171717);margin:0}p{line-height:1.6}small,.meta{color:var(--muted-foreground,#666)}.intro{margin:0 0 16px}.facts{display:flex;gap:18px;flex-wrap:wrap;margin:16px 0}.facts strong{font-size:26px}.warning{padding:16px;background:var(--warning-surface,#fff4da);border-radius:12px;margin:16px 0}.warning li{margin:10px 0;line-height:1.5}.controls{display:flex;gap:8px;flex-wrap:wrap;margin:16px 0}input,select,button{font:inherit;padding:9px 12px;border:1px solid var(--border,#ddd);border-radius:8px;background:var(--card,#fff);color:inherit}button{cursor:pointer}input{flex:1;min-width:160px}.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(200px,1fr));gap:16px}article{min-width:0}article b{display:block;font-size:13px;margin-top:9px}article>div:not(.meta){font-size:12px;margin:5px 0}article small{display:block;font-size:11px;line-height:1.5}article button{font-size:11px;padding:5px 7px;margin-top:6px}.shot{width:100%;height:auto;border-radius:12px;border:1px solid #ddd;cursor:zoom-in;display:block}img[hidden],article[hidden]{display:none}.meta{font:11px ui-monospace,monospace;margin-bottom:7px}details{font-size:12px;margin:9px 0}details p{font-size:11px}table{width:100%;border-collapse:collapse;font-size:12px}td,th{text-align:left;padding:9px 5px;border-bottom:1px solid var(--border,#ddd)}.pager{display:flex;align-items:center;gap:12px;flex-wrap:wrap;margin:18px 0}.pager button:disabled{opacity:.4}dialog{border:0;border-radius:12px;padding:12px;max-width:760px;width:94%;max-height:1900px;background:var(--card,#fff);color:inherit}dialog img{display:block;width:100%;max-width:660px;margin:auto}dialog::backdrop{background:#000a}dialog button{float:right;margin-bottom:8px}.caption{font-size:12px}.scrolltable{overflow-x:auto}h3{font-size:16px;margin:20px 0 8px}
</style></head><body>
<p class="intro"><b>Actual iPhone simulator captures · December 14 → January 17.</b> Your active plan, parsed by the current app. Live readings and progress are examples. No UI mockups and no phone installation. The requested 30 days end January 12; five additional sessions cover the remaining days through race day.</p>
<div class="facts"><span><strong>172</strong> screen states</span><span><strong>247</strong> images</span><span><strong>43</strong> scheduled sessions</span></div>
<details class="warning"><summary><b>7 issues found: missing transitions and gym contrast · expand before installing</b></summary><p>These instructions do not currently create every expected speed-change screen. Existing screens are shown honestly; screenshots of nonexistent transitions have not been invented.</p><ul>FINDINGS</ul></details>
<details><summary><b>Full schedule · every session and its parsed phases</b></summary><div class="scrolltable"><table><thead><tr><th>Date</th><th>Workout</th><th>km</th><th>Parsed steps</th><th>Review</th></tr></thead><tbody>ROWS</tbody></table></div><p>Identical easy-run layouts and identical gym exercise/load/side combinations share captures. Every parsed structured-run rep, recovery and speed change is retained. “Continuous” means the app did not produce separate steps; see the missing-transition findings above.</p></details>
<div class="controls"><input id="search" aria-label="Search screenshots" placeholder="Search workout, date, target or exercise…"><select id="kind" aria-label="Screen category"><option>All screens</option><option>Running</option><option>Gym</option><option>Before workout</option><option>Completion</option><option>Pace cue</option><option>Pause</option><option>Outdoor</option></select><button onclick="reset()">Reset</button><button onclick="allScreens()">Show all matches</button></div>
<p class="caption">Click any screenshot to enlarge. Use “Show scrolled view” for the lower part of long screens. Page controls cover the entire set—nothing is omitted.</p>
<div class="pager"><button id="prev" onclick="page--;render()">Previous</button><span id="count"></span><button id="next" onclick="page++;render()">Next</button></div>
<div class="grid">CARDS</div>
<div class="pager"><button onclick="if(page>0){page--;render();window.scrollTo(0,0)}">Previous page</button><button onclick="page++;render();window.scrollTo(0,0)">Next page</button></div>
<dialog id="modal"><button onclick="document.querySelector('#modal').close()">Close ✕</button><img id="large" alt="Enlarged native screenshot"><p id="caption"></p></dialog>
<script>
let page=0,size=16;const cards=[...document.querySelectorAll('article')],q=document.querySelector('#search'),kind=document.querySelector('#kind');function render(){let term=q.value.toLowerCase();let filtered=cards.filter(c=>(kind.value==='All screens'||c.dataset.kind===kind.value)&&c.dataset.text.toLowerCase().includes(term));let pages=Math.max(1,Math.ceil(filtered.length/size));page=Math.max(0,Math.min(page,pages-1));cards.forEach(c=>c.hidden=true);filtered.slice(page*size,(page+1)*size).forEach(c=>c.hidden=false);document.querySelector('#count').textContent=filtered.length+' screen states · page '+(page+1)+' of '+pages;document.querySelector('#prev').disabled=page===0;document.querySelector('#next').disabled=page>=pages-1}q.oninput=kind.onchange=()=>{page=0;render()};function reset(){q.value='';kind.value='All screens';page=0;size=16;render()}function allScreens(){size=1000;page=0;render()}function dateFilter(d){q.value=d;kind.value='All screens';size=1000;page=0;render()}function zoom(img){document.querySelector('#large').src=img.src;document.querySelector('#caption').textContent=img.alt;document.querySelector('#modal').showModal()}function flip(btn){let c=btn.closest('article'),images=c.querySelectorAll('.shot');images.forEach(i=>i.hidden=!i.hidden);btn.textContent=images[0].hidden?'Show top of screen':'Show scrolled view'}document.querySelector('#modal').onclick=e=>{if(e.target.tagName==='DIALOG')e.target.close()};render();console.log('Native review:',cards.length,'states; all photos loaded from simulator captures.');
</script></body></html>'''
page=page.replace('FINDINGS',findings).replace('ROWS',rows).replace('CARDS','\n'.join(cards))
(out/'gallery.html').write_text(page)
# A self-contained downloadable edition works without the surrounding app or local assets.
import base64,re
standalone=re.sub(r'src="([^"]+\.jpg)"',lambda match:'src="data:image/jpeg;base64,'+base64.b64encode(Path(match[1]).read_bytes()).decode()+'"',page)
(out/'gallery-standalone.html').write_text(standalone)
with zipfile.ZipFile(out/'all-screenshots.zip','w',zipfile.ZIP_DEFLATED,compresslevel=5) as z:
 for f in expected: z.write(shots/f,'screenshots/'+f)
 for name in ['manifest.json','active-plan.txt','plan-metadata.json','coverage-audit.json','gallery-standalone.html']:
  z.write(out/name,name)
print(json.dumps({'states':len(m['screens']),'images':len(expected),'sessions':len(m['schedule']),'html':str(out/'gallery.html'),'archiveMB':round((out/'all-screenshots.zip').stat().st_size/1e6,1)},indent=2))
