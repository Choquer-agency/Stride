from pathlib import Path
import re
import runpy

P=Path(__file__).parent
v=runpy.run_path(str(P/'outdoor-glance-full-map.py'))
html=v['html']
html=html.replace('<div class="hero"><div class="value">6:12</div><div class="caption">CURRENT PACE /KM</div></div>','<div class="hero"><div class="caption">CURRENT PACE /KM</div><div class="value">6:12</div></div>')
snapshot='''<div class="snapshot">
<div class="cell"><label>AVERAGE PACE / KM</label><strong>6:18</strong></div>
<div class="cell"><label>HEART RATE / BPM</label><strong>141 <span class="heart">♥</span></strong></div>
<div class="cell"><label>DISTANCE TO GO</label><strong>11.80 <small>KM</small></strong></div>
<div class="cell"><label>DISTANCE COVERED</label><strong>14.20 <small>/ 26 KM</small></strong></div>
</div>'''
html=re.sub(r'<div class="glance">.*?</div></div><div class="map">',snapshot+'<div class="map">',html,count=1,flags=re.S)
html=re.sub(r'<div class="map-heading">.*?</div></div><div class="map-footer">','<div class="map-footer">',html,count=1,flags=re.S)
styles='''<style>
.hero{top:186px}.hero .caption{margin:0 0 7px}.hero .value{font-size:130px}
.snapshot{position:absolute;top:405px;left:24px;right:24px;display:grid;grid-template-columns:1fr 1fr;border-top:1px solid #ffffff31;background:rgba(8,9,10,.10);backdrop-filter:blur(2px)}
.snapshot .cell{height:83px;padding:12px 0 0;text-align:center}
.snapshot label{display:block;font:10px IBM;color:#b8babb;letter-spacing:.25px}
.snapshot strong{display:block;font:400 36px Sport;line-height:1.05;margin-top:5px;white-space:nowrap}
.snapshot small{font:14px Sport;color:#b8babb}.snapshot .heart{font:22px Sport;color:#ff9dcb;margin-left:4px}
.map-footer{padding-left:18px;padding-right:18px}
</style>'''
html=html.replace('</head>',styles+'</head>',1)
(P/'outdoor-glance-organized.html').write_text(html)
