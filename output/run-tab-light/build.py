from pathlib import Path
import base64
P=Path(__file__).parent;ROOT=P.parent.parent;PRE=P.parent/'run-tab-soft-motion'
svg=(ROOT/'StrideApp/Assets.xcassets/StrideLogo.imageset/StrideLogo.svg').read_text()
light_logo='data:image/svg+xml;base64,'+base64.b64encode(svg.encode()).decode()
dark_logo='data:image/svg+xml;base64,'+base64.b64encode(svg.replace('fill="black"','fill="white"').encode()).decode()
css='''
/* Color-only light theme. All geometry and content inherit unchanged. */
.phone{background:#f8f8f8;color:#141414}
.outdoor .scene{filter:grayscale(1) invert(1) brightness(1.08) contrast(.9);opacity:.76}
.indoor .scene{filter:saturate(.7) brightness(1.25);opacity:.25;mix-blend-mode:multiply}
.shade{background:linear-gradient(#ffffffed,#ffffff75 22%,#ffffff05 40%,#ffffff88 70%,#fffffff5 90%)}
.indoor .shade{background:linear-gradient(#ffffffec,#ffffff55 19%,#ffffff05 36%,#ffffff52 68%,#fffffff5 87%)}
.texture{background-image:radial-gradient(circle,rgba(0,0,0,.2) .55px,transparent .85px);mix-blend-mode:multiply;opacity:.28}
.profile{color:#272727;border-color:#00000022;background:#ffffff55}
.tabs span{color:#737373;text-shadow:none}.tabs .on{color:#101010}
.title .mono{color:#606060}.title h1{text-shadow:none;color:#111}
.mode-switch{border-color:#00000020;background:#ffffff75}.mode-switch span{color:#6c6c6c}.mode-switch .on{color:#141414;background:#0000000b}
.main-card,.indoor .main-card{background:linear-gradient(125deg,#ffffffb8,#ffffff6b);border-color:#00000018;border-top-color:#ffffffed;box-shadow:inset 0 1px 1px #ffffff,0 18px 45px #0000000b}
.main-card:before,.main-card:after{border-color:#00000045}
.card-head .mono{color:#606060}.pill{border-color:#00000022;background:#ffffff35;color:#424242}
.distance-plain b{color:#141414}.distance-plain span{color:#5b5b5b}.distance-note{color:#777}
.metrics{border-color:#00000013}.metric-label{color:#6d6d6d}.metric-value{color:#161616}.metric-value small{color:#777}
.flow{border-color:#00000013}.flow .mono{color:#6d6d6d}
.readiness{color:#5b5b5b}.hr-live b{color:#242424}.hr-live small{color:#6c6c6c}
.cta{color:#fff;border-color:#ff3326;box-shadow:0 6px 30px #ff332615}
.nav{background:linear-gradient(140deg,#ffffffbb,#ffffff73);border-color:#00000018;box-shadow:0 10px 30px #00000008}.nav div{color:#777}.nav .on{color:#161616}
.home{background:#191919}.map-heading{color:#555}.map-credit{color:#555;text-shadow:0 1px 4px #fff}
'''
for name in ['outdoor','indoor']:
 s=(PRE/(name+'.html')).read_text().replace(dark_logo,light_logo).replace('</style>',css+'</style>')
 (P/(name+'.html')).write_text(s)
(P/'README.txt').write_text('Light color-only comparison of run-tab-soft-motion. Same markup, geometry, backgrounds, typography, content, controls, and dots. CSS palette overrides and original black Stride wordmark for white background. No application code changed.\n')
