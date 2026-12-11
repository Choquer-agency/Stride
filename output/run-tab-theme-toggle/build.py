from pathlib import Path
import base64,re,json
P=Path(__file__).parent;ROOT=P.parent.parent
base=(P.parent/'run-tab-soft-motion/indoor.html').read_text()
light=(P.parent/'run-tab-light/indoor.html').read_text()
light_css='/* Color-only light theme.'+light.split('/* Color-only light theme.',1)[1].split('</style>',1)[0]
white_logo='data:image/svg+xml;base64,'+base64.b64encode((ROOT/'StrideApp/Assets.xcassets/StrideLogo.imageset/StrideLogo.svg').read_text().replace('fill="black"','fill="white"').encode()).decode()
black_logo='data:image/svg+xml;base64,'+base64.b64encode((ROOT/'StrideApp/Assets.xcassets/StrideLogo.imageset/StrideLogo.svg').read_bytes()).decode()
portrait=str((P/'white-portrait.png').resolve());dark_bg=str((P.parent/'run-tab-soft-motion/runner-abstract.png').resolve())
# The light photograph itself is white; no opacity wash is needed to turn it white.
light_css+='''\n.indoor .scene{top:30px;height:875px;object-fit:cover;object-position:center top;filter:none;opacity:1;mix-blend-mode:normal}.indoor .shade{background:linear-gradient(#ffffffa6,#ffffff30 18%,#ffffff05 36%,#ffffff30 68%,#ffffffec 87%)}.theme-toggle{color:#333;background:#ffffff75;border-color:#00000024}\n'''
extra=''' .profile-group{display:flex;align-items:center;gap:10px}.theme-toggle{width:34px;height:34px;border-radius:50%;display:grid;place-items:center;border:1px solid #ffffff35;background:#ffffff10;color:#eee;backdrop-filter:blur(14px);padding:8px;cursor:pointer}.theme-toggle svg{width:17px;height:17px;display:block}.theme-toggle:focus-visible{outline:2px solid #ff493e;outline-offset:3px}\n'''
base=base.replace('</style>',extra+'</style>',1)
moon='<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5"><path d="M20.5 14A8.7 8.7 0 0 1 10 3.5 8.8 8.8 0 1 0 20.5 14Z"/></svg>'
sun='<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5"><circle cx="12" cy="12" r="4"/><path d="M12 1v3m0 16v3M1 12h3m16 0h3M4.2 4.2l2.2 2.2m11.2 11.2l2.2 2.2m0-15.6-2.2 2.2M6.4 17.6l-2.2 2.2"/></svg>'
base=base.replace('<div class="profile">BC</div>','<div class="profile-group"><button type="button" class="theme-toggle" id="theme-toggle" aria-label="Switch to dark mode">'+moon+'</button><div class="profile">BC</div></div>')
for default in ['light','dark']:
 html=base.replace('</head>','<style id="light-theme"'+(' disabled' if default=='dark' else '')+'>'+light_css+'</style></head>')
 if default=='light':html=html.replace(white_logo,black_logo).replace(dark_bg,portrait)
 script='''<script>(()=>{let mode=DEFAULT;const styles=document.getElementById('light-theme'),button=document.getElementById('theme-toggle');function apply(){const light=mode==='light';styles.disabled=!light;document.querySelector('.logo').src=light?BLACKLOGO:WHITELOGO;document.querySelector('.scene').src=light?PORTRAIT:DARKBG;button.innerHTML=light?MOON:SUN;button.setAttribute('aria-label',light?'Switch to dark mode':'Switch to light mode');button.setAttribute('aria-pressed',String(light));document.documentElement.dataset.theme=mode;}button.onclick=()=>{mode=mode==='light'?'dark':'light';apply()};window.setPreviewTheme=m=>{mode=m;apply()};apply();})();</script>'''
 for key,val in [('DEFAULT',default),('BLACKLOGO',black_logo),('WHITELOGO',white_logo),('PORTRAIT',portrait),('DARKBG',dark_bg),('MOON',moon),('SUN',sun)]:script=script.replace(key,json.dumps(val))
 html=html.replace('</body>',script+'</body>')
 (P/('indoor-'+default+'.html')).write_text(html)
(P/'README.txt').write_text('Isolated indoor theme-toggle prototype. Header moon/sun button beside BC switches full light/dark palette, logo and background photograph. Light image is a genuinely high-key white generated portrait, not a washed-out dark asset. Existing layout, session details and pill controls retained. Sample HR/connection data. Main app untouched.\n')
