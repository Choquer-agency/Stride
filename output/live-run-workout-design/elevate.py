from pathlib import Path
import runpy,re
P=Path(__file__).parent
v=runpy.run_path(str(P/'simplify.py'))
html=v['html']
css='''
.session .elapsed{font:400 27px Sport;letter-spacing:0;font-variant-numeric:tabular-nums}.chart{top:440px;height:171.6px}.chart svg{overflow:visible}.chart .band{fill-opacity:.065;stroke-opacity:.4;stroke-dasharray:3 5}.chart .guide{stroke-width:.5;stroke-dasharray:1 5}.chart .trace{stroke-width:1.9}.chart .hr-trace{fill:none;stroke:#e68aa1;stroke-width:1.3;stroke-linejoin:round;stroke-linecap:round;opacity:.9}.chart .area{fill:url(#paceFade);opacity:.13}.chart .now-guide{stroke:var(--ink);stroke-width:.6;stroke-opacity:.25;stroke-dasharray:2 4}.chart .hr-dot{fill:#e68aa1}.chart .key{font:8px IBM;letter-spacing:.4px}.chart .pace-key{fill:var(--ink)}.chart .heart-key{fill:#e68aa1}.flow-head{top:620px}.flow{top:647px}.legend{top:688px}.next-phase{top:712px}.totals{top:768px}.totals .caption-small{margin-bottom:5px}.totals strong{font-size:40px}.totals .heart strong{font-size:34px}
'''
html=html.replace('</style>',css+'</style>',1)
def chart(hr,long):
 # Separate axes: pace and HR each retain an independent range in this concept.
 pace='M0 76L12 81 25 74 37 70 49 73 61 65 74 71 87 68 100 74 113 67 126 72 139 64 152 70 165 64 178 69 191 75 204 71 217 76 230 69 243 73 256 65 269 70 282 72 295 66 308 73 321 69 334 75 347 70 360 73 375 69'
 heart='M0 100L14 98 28 100 42 96 56 93 70 95 84 90 98 91 112 86 126 89 140 84 154 87 168 82 182 85 196 81 210 84 224 79 238 82 252 78 266 81 280 76 294 79 308 75 322 78 336 74 350 77 364 73 375 75'
 uid='longFade' if long else 'intervalFade'
 return f'''<svg viewBox="0 0 382 172" preserveAspectRatio="none" role="img" aria-label="Last 500 metres: white pace line and pink heart-rate line, independent scales"><defs><linearGradient id="{uid}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="currentColor" stop-opacity=".5"/><stop offset="1" stop-color="currentColor" stop-opacity="0"/></linearGradient></defs><text class="key pace-key" x="0" y="10">━ PACE</text><text class="key heart-key" x="382" y="10" text-anchor="end">━ HEART RATE · {hr} BPM</text><path class="guide" d="M0 31H382M0 86H382M0 141H382"/><rect class="band" x="0" y="44" width="382" height="64"/><path d="{pace} L375 141H0Z" fill="url(#{uid})" opacity=".10"/><path class="hr-trace" d="{heart}"/><path class="trace" d="{pace}"/><path class="now-guide" d="M375 28V144"/><circle cx="375" cy="69" r="7" fill="var(--ink)" opacity=".08"/><circle cx="375" cy="69" r="3.7" fill="var(--ink)"/><circle class="hr-dot" cx="375" cy="75" r="2.5"/><text x="0" y="167">LAST 500 M</text><text x="382" y="167" text-anchor="end">NOW</text></svg>'''
# Replace each current chart independently.
i=0
def replace_chart(m):
 global i
 i+=1
 return '<div class="chart">'+chart(141 if i==1 else 166,i==1)+'</div>'
html=re.sub(r'<div class="chart"><svg.*?</svg></div>',replace_chart,html,flags=re.S)
html=html.replace('STRIDE / LESS, CLEARER','STRIDE / LIVE TELEMETRY').replace('Time at the top. Phase and countdown with the effort graph. Distance and heart rate without a card.','Matching title and timer · 30% taller pace chart · Pink heart-rate history with an independent scale.')
(P/'elevated.html').write_text(html)
