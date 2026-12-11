from pathlib import Path
import runpy,re,json
P=Path(__file__).parent
v=runpy.run_path(str(P/'build.py'))
css=v['css']+'''\n.chart{height:110px}.flow{top:611px;height:32px;align-items:flex-end;gap:3px}.flow i{flex:1;min-width:0;border-radius:1px;background:#595b5d;opacity:.65}.flow i.done{background:var(--red);opacity:1}.flow i.current{opacity:1;outline:1px solid var(--ink);outline-offset:2px}.metrics{top:663px}.split{top:777px}.pause{top:839px}.legend{position:absolute;top:648px;left:25px;right:25px;display:flex;justify-content:space-between;font:8px IBM;color:var(--muted);letter-spacing:.5px}.legend span{display:flex;gap:6px;align-items:center}.legend i{display:inline-block;width:4px;height:4px;background:var(--red);border-radius:50%}.legend .grey{background:#757779}.metric b{font-size:37px}.metric.clock b{font-size:32px;line-height:45px}.control{min-height:34px}.phase .left .km{font:11px IBM;display:block;margin-top:5px}'''
levels=[8]*8
for i in range(5):
 levels += [29]*4
 if i<4:levels += [10]*2
levels += [8]*12
assert len(levels)==48
def bars(levels,completed,part):
 s='<div class="flow" aria-label="Session effort: red completed, grey upcoming">'
 for i,h in enumerate(levels):
  cls='done' if i<completed else 'current' if i==completed else ''
  style=f'height:{h}px;'
  if i==completed:style+=f'background:linear-gradient(90deg,var(--red) {part}%,#595b5d {part}%);'
  s+=f'<i class="{cls}" style="{style}"></i>'
 return s+'</div><div class="legend"><span><i></i>COMPLETED &nbsp; <i class="grey"></i>UPCOMING</span><span>SESSION FLOW</span></div>'
interval=v['live'].replace(v['flow'],bars(levels,16,80)).replace('id="remaining">800','id="remaining">300')
long=interval.replace('id="live"','id="long"').replace('VO₂ INTERVALS','SUNDAY LONG RUN').replace('REP 2 / 5','STEADY / 26 KM').replace('HOLD THIS PACE','KEEP IT EASY').replace('Next · 500 m easy recovery','Same easy effort all the way to the finish').replace('id="remaining">300','id="remaining">11.80').replace('M TO GO','KM TO GO').replace('id="pace">4:57','id="pace">6:12').replace('id="target">4:50–5:05','id="target">6:00–6:30').replace('<b>4.20','<b>14.20').replace('<b>25:12</b>','<b>1:28:04</b>').replace('<div class="metric"><label>TIME','<div class="metric clock"><label>TIME').replace('<b>166','<b>141').replace('>5:08</strong>','>6:15</strong>').replace('>7.80</strong>','>11.80</strong>')
long=long.replace(bars(levels,16,80),bars([13]*52,28,40))
# Scope duplicate field IDs to their own screen.
for id in ['phaseLabel','phaseTitle','next','remaining','pace','target']:long=long.replace(f'id="{id}"',f'id="long-{id}"')
script='''function theme(id){const p=document.getElementById(id);p.classList.toggle('light');p.querySelector('.logo').src=p.classList.contains('light')?LIGHTLOGO:DARKLOGO}document.querySelector('#live .theme').onclick=()=>theme('live');document.querySelector('#long .theme').onclick=()=>theme('long');function pauseRun(b){const p=b.closest('.phone');p.classList.toggle('paused');b.textContent=p.classList.contains('paused')?'▶  RESUME SESSION':'Ⅱ  PAUSE SESSION'}'''
script=script.replace('LIGHTLOGO',json.dumps(v['logo']('StrideLogo'))).replace('DARKLOGO',json.dumps(v['logo']('StrideLogoDark')))
html='<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><style>'+css+'</style></head><body><h1>STRIDE / LIVE RUN COMPARISON</h1><p class="intro">Steady long run alongside intervals · Red = completed, grey = upcoming; outlined bar = now.<br>Illustrative 26 km Sunday run and 12 km interval session · Design previews only.</p><div class="gallery"><div class="col"><div class="caption">01 / SUNDAY LONG RUN</div><div class="control"><button onclick="theme(\'long\')">Light / dark</button></div>'+long+'</div><div class="col"><div class="caption">02 / INTERVAL SESSION</div><div class="control"><button onclick="theme(\'live\')">Light / dark</button></div>'+interval+'</div></div><script>'+script+'</script></body></html>'
(P/'comparison.html').write_text(html)
