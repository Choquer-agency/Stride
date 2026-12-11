from pathlib import Path
import re
P=Path(__file__).parent;PRE=P.parent/'run-tab-refined'
# Keep the dial as its own reusable SVG concept; omit it from today's run screen.
s=(PRE/'outdoor.html').read_text()
dial=re.search(r'<svg class="dial".*?</svg>',s,re.S)[0]
(P/'saved-distance-dial.svg').write_text(dial.replace('<svg class="dial"','<svg xmlns="http://www.w3.org/2000/svg" width="200" height="178"'))
css='''
/* Iteration: liquid card, full pills, monochrome map, dot-screen texture. */
.outdoor .scene{filter:grayscale(1) brightness(.98) contrast(1.08)}
.indoor .scene{top:30px;height:875px;object-fit:cover;object-position:center top;filter:brightness(.86) saturate(.9);opacity:1}
.texture{position:absolute;inset:0;pointer-events:none;z-index:2;background-image:radial-gradient(circle,rgba(255,255,255,.2) .55px,transparent .85px);background-size:4px 4px;opacity:.38;mix-blend-mode:screen}
.header,.tabs,.title,.mode-switch,.main-card,.readiness,.map-credit,.marker,.map-heading{z-index:3}
.main-card{background:linear-gradient(120deg,#ffffff20,#ffffff07);backdrop-filter:blur(25px)}
.indoor .main-card{background:linear-gradient(120deg,#ffffff23,#ffffff09)}
.distance-plain{position:absolute;top:78px;left:23px;right:23px;display:flex;align-items:baseline;gap:8px}
.distance-plain b{font:400 120px/.96 Sport;letter-spacing:-4px;color:#f7f7f7}
.distance-plain span{font:400 31px Sport;color:#d0d0d0}
.distance-note{position:absolute;right:23px;top:194px;font:9px IBM;letter-spacing:1px;color:#b9b9b9}
.cta,.nav{border-radius:999px}
.readiness{top:719px;align-items:center;height:22px;font-size:10px}
.hr-live{display:flex;align-items:center;gap:7px}
.hr-live svg{width:58px;height:22px;display:block}
.hr-live b{font:400 16px Sport;color:#fff;white-space:nowrap}
.hr-live small{font:8px IBM;color:#aaa}
.hr-connected{width:4px;height:4px;border-radius:50%;background:#ff655b;box-shadow:0 0 8px #ff493e80}
.phone .title h1{font-size:68px}
'''
for mode in ['outdoor','indoor']:
 html=(PRE/(mode+'.html')).read_text()
 html=re.sub(r'<svg class="dial".*?</svg>','<div class="distance-plain"><b>6.0</b><span>km</span></div><span class="distance-note">DISTANCE GOAL</span>',html,flags=re.S)
 if mode=='indoor':html=html.replace(str((PRE/'treadmill-smoke.png').resolve()),str((P/'runner-abstract.png').resolve()))
 html=html.replace('<div class="shade"></div>','<div class="shade"></div><div class="texture"></div>')
 html=html.replace('Start session','Start Session')
 html=html.replace('<span>HR MONITOR +</span>','<span class="hr-live"><i class="hr-connected"></i><svg viewBox="0 0 66 24" aria-label="Heart-rate monitor receiving"><path d="M0 13H12L16 10L20 18L25 3L30 21L34 13H43L47 10L51 16L55 5L59 13H66" fill="none" stroke="#ff6d63" stroke-width="1.1"/></svg><b>72 <small>BPM</small></b><small>LIVE</small></span>')
 # This is a sample preview marker, not the athlete's actual current position.
 html=html.replace('</style>',css+'</style>')
 (P/(mode+'.html')).write_text(html)
(P/'README.txt').write_text('Design-only iteration. Original left-aligned distance layout restored. Dial archived in saved-distance-dial.svg for possible use elsewhere. All interface elements, pulse indicator, session bars and dot texture are code. Map is a grayscale CSS treatment of the real Mapbox sample-area 3D map. Indoor background is an abstract generated runner/motion asset. Sample session number, 72 bpm pulse and connection states are illustrative, not live health data. Both Start Session and menu are full pills. No app source or published map style modified. Rebuild: python3 output/run-tab-soft-motion/build.py\n')
