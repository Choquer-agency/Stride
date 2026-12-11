from pathlib import Path
import re

P=Path(__file__).parent
fonts=''.join(re.findall(r'@font-face\{[^}]+\}',(P/'elevated.html').read_text()))
pace='M18 112 C41 119 54 137 76 126 S110 92 135 98 S171 111 193 91 S226 87 250 105 S286 122 310 96 S344 68 365 81 S397 111 425 99 S459 84 479 93 S516 113 539 93 S573 68 595 80 S624 103 649 90 S680 83 698 77'
heart='M18 136 C42 134 54 151 76 144 S111 126 135 134 S172 141 193 132 S229 111 250 120 S286 143 310 131 S342 115 365 122 S397 145 425 131 S459 105 479 118 S514 139 539 129 S571 111 595 117 S629 134 649 122 S679 109 698 113'
html='''<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><style>'''+fonts+'''
*{box-sizing:border-box}body{margin:0}main{max-width:900px;margin:auto;color:#f7f7f5}
.chart{background:#0d0e10;border:1px solid #ffffff1c;border-radius:var(--radius,18px);padding:25px 25px 20px;overflow:hidden}
.top{display:flex;align-items:flex-start;justify-content:space-between;gap:12px;margin-bottom:25px}
.eyebrow{font:10px IBM;letter-spacing:1.4px;color:#9a9c9d}.title{font:400 29px Sport;margin:7px 0 0}
.live{font:10px IBM;color:#c7c9c7;margin-top:2px}.live i{display:inline-block;width:6px;height:6px;border-radius:50%;background:#ff3c35;box-shadow:0 0 8px #ff3c35;margin-right:7px}
.data{display:flex;align-items:end;justify-content:space-between;gap:10px}
.pace{font:400 59px Sport;line-height:.9}.pace small{font:11px IBM;color:#a2a4a3;margin-left:5px}
.right{text-align:right}.right .target{font:10px IBM;color:#9fa4a2}.right .status{font:10px IBM;color:#70dda7;margin-top:9px}
.graph{position:relative;margin-top:12px;border-radius:10px;background:radial-gradient(#ffffff1a .5px,transparent .8px);background-size:5px 5px}
svg{display:block;width:100%;height:260px;overflow:visible}
svg text{font:10px IBM;fill:#8c9691;letter-spacing:.5px}svg .limit{fill:#80dfad;font-size:9px}
.legend{display:flex;align-items:center;gap:18px;justify-content:flex-end;font:10px IBM;color:#a7aaa8;margin-top:2px}
.swatch{display:inline-block;width:16px;height:2px;vertical-align:middle;margin-right:6px}.swatch.red{background:#ff3b36}.swatch.pink{background:repeating-linear-gradient(90deg,#ff91c4 0 2px,transparent 2px 5px)}
@media(max-width:550px){.chart{padding:19px 14px 16px}.top{margin-bottom:22px}.title{font-size:25px}.pace{font-size:46px}.data .right{max-width:150px}.right .target{font-size:8px}svg{height:218px}.legend{font-size:8px;gap:11px}}
</style></head><body><main><section class="chart">
<div class="top"><div><div class="eyebrow">SUNDAY LONG RUN / LIVE TELEMETRY</div><h2 class="title">PACE & HEART RATE</h2></div><div class="live"><i></i>LIVE</div></div>
<div class="data"><div class="pace">6:12<small>/KM</small></div><div class="right"><div class="target">TARGET 6:00–6:30 /KM</div><div class="status">● ON TARGET &nbsp; ♥ 141 BPM</div></div></div>
<div class="graph"><svg viewBox="0 0 716 240" preserveAspectRatio="none" role="img" aria-label="Red pace curve with downward glow inside open green target rails; brighter pink dotted heart-rate line">
<defs><linearGradient id="redfall" x2="0" y2="1"><stop stop-color="#ff3b36" stop-opacity=".35"/><stop offset=".22" stop-color="#ff3b36" stop-opacity=".16"/><stop offset=".7" stop-color="#ff3b36" stop-opacity=".04"/><stop offset="1" stop-color="#ff3b36" stop-opacity="0"/></linearGradient>
<filter id="soft"><feGaussianBlur stdDeviation="7"/></filter></defs>
<path d="M18 39H698 M18 174H698" stroke="#72d9a4" stroke-width="1.2" stroke-opacity=".8"/>
<text class="limit" x="18" y="29">6:00 /KM</text><text class="limit" x="18" y="189">6:30 /KM</text>
<path d="'''+pace+''' L698 191H18Z" fill="url(#redfall)"/>
<path d="'''+pace+'''" fill="none" stroke="#ff3b36" stroke-width="10" opacity=".28" filter="url(#soft)"/>
<path d="'''+pace+'''" fill="none" stroke="#ff423a" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
<path d="'''+heart+'''" fill="none" stroke="#ff9dcb" stroke-width="1.785" stroke-linecap="round" stroke-dasharray="2 5.25"/>
<circle cx="365" cy="81" r="4.8" fill="#0d0e10" stroke="#ff423a" stroke-width="2.2"/>
<circle cx="595" cy="80" r="4.8" fill="#0d0e10" stroke="#ff423a" stroke-width="2.2"/>
<circle cx="698" cy="77" r="6" fill="#ff423a"/><circle cx="698" cy="113" r="4.4" fill="#ff9dcb"/>
<text x="18" y="229">LAST 500 M</text><text x="698" y="229" text-anchor="end">NOW</text>
</svg></div><div class="legend"><span><i class="swatch red"></i>PACE</span><span><i class="swatch pink"></i>HEART RATE</span><span style="color:#76d9a5">— TARGET RANGE</span></div>
</section></main></body></html>'''
(P/'graph-combined.html').write_text(html)
