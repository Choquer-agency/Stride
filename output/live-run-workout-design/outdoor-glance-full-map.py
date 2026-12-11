from pathlib import Path
import runpy

P=Path(__file__).parent
v=runpy.run_path(str(P/'outdoor-glance.py'))
html=v['html']
mapshot=v['mapshot']
# Expand the same map behind the entire screen. The route SVG stays in its
# original 382×306 coordinate space at screen position (24, 500).
html=html.replace(
    'background:#0d0e10;font-family:Inter',
    f'background:linear-gradient(180deg,rgba(0,0,0,.10) 0%,transparent 54%),linear-gradient(180deg,#08090ab8 0%,#08090a8c 41%,#08090a70 70%,#08090a94 100%),url("{mapshot}") center center/cover;font-family:Inter'
)
html=html.replace(
    f'overflow:hidden;border-radius:24px;border:1px solid #ffffff28;background:linear-gradient(180deg,#0607082d 0%,#06070800 35%,#0607082b 100%),url("{mapshot}") center 42%/cover',
    'overflow:visible;border-radius:0;border:0;background:none'
)
html=html.replace(
    '.map:after{content:\'\';position:absolute;inset:0;pointer-events:none;background:radial-gradient(#88888816 .5px,transparent .8px);background-size:4px 4px}',
    ''
)
html=html.replace(
    'background:linear-gradient(#08090be8,#08090b00)',
    'background:none;text-shadow:0 2px 9px #000'
)
html=html.replace(
    'background:linear-gradient(transparent,#08090bdc)',
    'background:none;text-shadow:0 2px 8px #000'
)
html=html.replace('L117 306','L117 432')
html=html.replace('</div><button class="pause"','</div><div class="bottom-dim"></div><button class="pause"',1)
html=html.replace('</style>','main .hero,main .target,main .glance{filter:drop-shadow(0 2px 9px #000)}.map .map-heading{padding-top:17px}.map svg{overflow:visible}.bottom-dim{position:absolute;inset:auto 0 0;height:148px;background:linear-gradient(180deg,transparent,rgba(0,0,0,.40));pointer-events:none;z-index:1}.pause,.home{z-index:2}</style>',1)
(P/'outdoor-glance-full-map.html').write_text(html)
