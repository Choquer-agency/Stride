from pathlib import Path
import runpy,re
P=Path(__file__).parent
v=runpy.run_path(str(P/'compare.py'))
css=v['css']+'''\n.pace{top:219px}.target{top:395px}.chart{top:443px;height:132px}.flow{top:625px;height:34px}.legend{top:667px}.session .elapsed{font:14px IBM;letter-spacing:1px}.flow-head{position:absolute;top:602px;left:24px;right:24px;font:12px IBM;color:var(--muted)}.flow-head strong{font:400 23px Sport;color:var(--ink)}.next-phase{position:absolute;top:695px;left:24px;right:24px;font-size:13px;color:var(--muted)}.next-phase span{font:10px IBM;margin-right:8px}.totals{position:absolute;top:753px;left:24px;right:24px;display:flex;justify-content:space-between;align-items:flex-end}.totals strong{font:400 48px/.95 Sport}.totals small{font-size:14px;color:var(--muted);margin-left:5px}.totals .caption-small{display:block;font:10px IBM;color:var(--muted);margin-bottom:7px}.totals .heart{text-align:right}.totals .heart strong{font-size:37px}.totals svg{width:39px;height:16px;stroke:#ed819b;fill:none;stroke-width:1.5;margin-right:8px}.chart svg{width:100%;height:100%}'''
def simplify(screen,is_long):
 screen=re.sub(r'<div class="phase row">.*?</div></div><div class="pace">','<div class="pace">',screen,count=1)
 time='1:28:04' if is_long else '25:12'
 screen=screen.replace('<span class="mono record muted"><i></i>LIVE</span>',f'<span class="record elapsed"><i></i>{time}</span>')
 screen=re.sub(r'<div class="metrics glass">.*?</div></div><div class="split row">.*?</div><button class="pause"','<button class="pause"',screen,count=1)
 head='<div class="flow-head row"><span>'+('STEADY / 26 KM' if is_long else 'REP 2 / 5')+'</span><strong>'+('11.80 km left' if is_long else '300 m left in rep')+'</strong></div>'
 cue='' if is_long else '<div class="next-phase"><span>NEXT</span>500 m easy recovery · 6:15–6:45 /km</div>'
 dist='14.20' if is_long else '4.20';hr='141' if is_long else '166'
 totals=f'<div class="totals"><div><span class="caption-small">DISTANCE / KM</span><strong>{dist}</strong></div><div class="heart"><span class="caption-small">HEART RATE / BPM</span><svg viewBox="0 0 44 18"><path d="M0 10H12L15 7 18 16 22 2 25 10H44"/></svg><strong>{hr}</strong></div></div>'
 screen=screen.replace('<button class="pause"',head+cue+totals+'<button class="pause"',1)
 return screen
long=simplify(v['long'],True);interval=simplify(v['interval'],False)
html='<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><style>'+css+'</style></head><body><h1>STRIDE / LESS, CLEARER</h1><p class="intro">Time at the top. Phase and countdown with the effort graph. Distance and heart rate without a card.<br>Code-rendered previews · Illustrative data · App unchanged</p><div class="gallery"><div class="col"><div class="caption">01 / SUNDAY LONG RUN</div><div class="control"><button onclick="theme(\'long\')">Light / dark</button></div>'+long+'</div><div class="col"><div class="caption">02 / INTERVAL SESSION</div><div class="control"><button onclick="theme(\'live\')">Light / dark</button></div>'+interval+'</div></div><script>'+v['script']+'</script></body></html>'
(P/'simplified.html').write_text(html)
