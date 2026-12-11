from pathlib import Path
import runpy

P=Path(__file__).parent
root=P.parent.parent
v=runpy.run_path(str(P/'graph-blue-ui.py'))
css=v['css']
screen=v['screen']
indoor=screen('indoor','indoor')
outdoor=screen('outdoor','outdoor')
indoor=indoor.replace('↗ OUTDOOR','⌁ TREADMILL')
route='''<svg class="map-route" viewBox="0 0 430 932" preserveAspectRatio="none" aria-hidden="true"><defs><filter id="route-glow"><feGaussianBlur stdDeviation="5"/></filter></defs><path d="M215 466 L215 500 L171 542 L171 602 L243 675 L243 730 L197 776 L197 836 L235 872 L235 932" fill="none" stroke="#ff3931" stroke-width="13" stroke-opacity=".28" filter="url(#route-glow)"/><path d="M215 466 L215 500 L171 542 L171 602 L243 675 L243 730 L197 776 L197 836 L235 872 L235 932" fill="none" stroke="#ff443b" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/><circle cx="215" cy="466" r="17" fill="#ff3931" opacity=".17"/><circle cx="215" cy="466" r="8" fill="#ff3931" stroke="white" stroke-width="2.5"/></svg>'''
outdoor=outdoor.replace('<div class="texture"></div>','<div class="texture"></div>'+route,1)
def refine(s):
    return s.replace('stroke-width="1.785"','stroke-width="1.52"').replace('<strong>14.20</strong>','<strong>14.20 <small>/ 26 KM</small></strong>')
indoor=refine(indoor)
outdoor=refine(outdoor)
mapshot=root/'output/run-tab-refined/mapbox-map.png'
css+=f'''
.phone:before{{background:none}}.phone.indoor,.phone.outdoor{{--pace-color:#ff423a;--green:#3f9ef9}}.phone.indoor{{background:#0e0f10}}.phone.outdoor{{background:linear-gradient(180deg,#090a0a66 0%,#090a0a80 38%,#090a0aa8 74%,#090a0abb 100%),url("{mapshot}") center center/cover}}.phone.outdoor .texture{{opacity:.48}}.map-route{{position:absolute;inset:0;width:100%;height:100%;z-index:-1;pointer-events:none;opacity:.5}}.totals strong small{{font:16px Sport;color:var(--muted);white-space:nowrap;margin-left:3px;letter-spacing:0}}.totals>div:first-child strong{{white-space:nowrap}}.chart svg{{filter:drop-shadow(0 2px 5px #0008)}}
'''
html='<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><style>'+css+'</style></head><body><div class="gallery"><div class="col"><p class="caption">01 / INDOOR · BLACK DOTS</p>'+indoor+'</div><div class="col"><p class="caption">02 / OUTDOOR · CENTERED ROUTE</p>'+outdoor+'</div></div><p class="compare-note">RED PACE · PINK DOTTED HEART RATE · 14.20 / 26 KM · NO AMBIENT RED HAZE</p><script>function pauseRun(b){let p=b.closest(".phone");p.classList.toggle("paused");b.textContent=p.classList.contains("paused")?"▶  RESUME SESSION":"Ⅱ  PAUSE SESSION"}</script></body></html>'
(P/'graph-blue-indoor-outdoor.html').write_text(html)
