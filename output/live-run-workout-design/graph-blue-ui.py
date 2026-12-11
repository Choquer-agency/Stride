from pathlib import Path
import re

P=Path(__file__).parent
source=(P/'elevated.html').read_text()
css=re.search(r'<style>(.*?)</style>',source,re.S).group(1)
phone=re.search(r'<main class="phone live" id="long">.*?</main>',source,re.S).group(0)
pace='M18 112 C41 119 54 137 76 126 S110 92 135 98 S171 111 193 91 S226 87 250 105 S286 122 310 96 S344 68 365 81 S397 111 425 99 S459 84 479 93 S516 113 539 93 S573 68 595 80 S624 103 649 90 S680 83 698 77'
heart='M18 136 C42 134 54 151 76 144 S111 126 135 134 S172 141 193 132 S229 111 250 120 S286 143 310 131 S342 115 365 122 S397 145 425 131 S459 105 479 118 S514 139 539 129 S571 111 595 117 S629 134 649 122 S679 109 698 113'
def graph(key):
 return f'''<div class="chart"><svg viewBox="0 0 382 172" preserveAspectRatio="none" role="img" aria-label="Live pace and heart-rate graph with open target rails">
 <defs><linearGradient id="fall-{key}" x2="0" y2="1"><stop stop-color="var(--pace-color)" stop-opacity=".35"/><stop offset=".25" stop-color="var(--pace-color)" stop-opacity=".17"/><stop offset="1" stop-color="var(--pace-color)" stop-opacity="0"/></linearGradient><filter id="soft-{key}"><feGaussianBlur stdDeviation="5"/></filter></defs>
 <path d="M0 30H382 M0 130H382" stroke="var(--green)" stroke-opacity=".85" stroke-width="1.1"/>
 <text class="limit" x="0" y="23">6:00 /KM</text><text class="limit" x="0" y="142">6:30 /KM</text>
 <g transform="translate(-9 0) scale(.55 .72)">
  <path d="{pace} L698 195H18Z" fill="url(#fall-{key})"/>
  <path d="{pace}" fill="none" stroke="var(--pace-color)" opacity=".27" stroke-width="9" filter="url(#soft-{key})"/>
  <path d="{pace}" fill="none" stroke="var(--pace-color)" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
  <path d="{heart}" fill="none" stroke="#ff9dcb" stroke-width="1.785" stroke-linecap="round" stroke-dasharray="2 5.25"/>
  <circle cx="698" cy="77" r="6" fill="var(--pace-color)"/><circle cx="698" cy="113" r="4" fill="#ff9dcb"/>
 </g>
 <text x="0" y="166">LAST 500 M</text><text x="382" y="166" text-anchor="end">NOW</text>
 </svg></div>'''
def screen(key, cls):
 s=phone.replace('id="long"',f'id="{key}"',1).replace('class="phone live"',f'class="phone live {cls}"',1)
 s=re.sub(r'<div class="chart"><svg.*?</svg></div>',graph(key),s,count=1,flags=re.S)
 return s
css+='''body{background:transparent;color:var(--foreground);padding:0}.gallery{display:grid;grid-template-columns:repeat(2,335px);gap:17px;justify-content:center}.col{width:335px}.phone{zoom:.779;--pace-color:#ff423a}.phone.blue-rails{--green:#3f9ef9}.phone.blue-pace{--pace-color:#3f9ef9}.chart .limit{fill:var(--green);font-size:9px}.chart svg{overflow:visible}.caption{font:11px IBM;color:var(--muted-foreground);letter-spacing:.6px;margin:0 0 9px}.compare-note{font:10px IBM;color:var(--muted-foreground);margin:14px 0 0;text-align:center}@media(max-width:700px){.gallery{grid-template-columns:335px;gap:24px}}@media(max-width:360px){.gallery{grid-template-columns:310px}.col{width:310px}.phone{zoom:.72}}'''
html='<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><style>'+css+'</style></head><body><div class="gallery"><div class="col"><p class="caption">01 / BLUE TARGET RAILS · RED PACE</p>'+screen('blue-rails','blue-rails')+'</div><div class="col"><p class="caption">02 / GREEN TARGET RAILS · BLUE PACE</p>'+screen('blue-pace','blue-pace')+'</div></div><p class="compare-note">SAME SUNDAY LONG RUN · FULL LIVE SCREEN · ILLUSTRATIVE DATA</p><script>function pauseRun(b){let p=b.closest(".phone");p.classList.toggle("paused");b.textContent=p.classList.contains("paused")?"▶  RESUME SESSION":"Ⅱ  PAUSE SESSION"}</script></body></html>'
(P/'graph-blue-ui.html').write_text(html)
