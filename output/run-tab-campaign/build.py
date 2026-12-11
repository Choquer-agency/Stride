from pathlib import Path
P=Path(__file__).parent;ROOT=P.parent.parent
base=(P.parent/'run-tab-theme-toggle/indoor-dark.html').read_text()
old_black=str((P.parent/'run-tab-soft-motion/runner-abstract.png').resolve())
old_white=str((P.parent/'run-tab-theme-toggle/white-portrait.png').resolve())
extra=''' .indoor .scene{top:0;height:932px;object-fit:cover;object-position:center top;filter:none;opacity:1}.indoor .shade{background:linear-gradient(#05050575,#05050505 20%,#05050505 35%,#0505052b 68%,#050505bb 90%)}.main-card,.indoor .main-card{background:linear-gradient(120deg,#ffffff26,#ffffff0b)}'''
light_extra=''' .indoor .scene{top:0;height:932px;object-fit:cover;filter:saturate(.75);opacity:.25;mix-blend-mode:multiply}.indoor .shade{background:linear-gradient(#ffffffec,#ffffff55 19%,#ffffff05 36%,#ffffff52 68%,#fffffff5 87%)}'''
for name in ['black','red']:
 image_path=str((P/('campaign-'+name+'.png')).resolve())
 s=base.replace(old_black,image_path).replace(old_white,image_path)
 # Add only background/theme color adjustments; preserve the full layout.
 idx=s.index('<style id="light-theme"')
 s=s[:idx].replace('</style>',extra+'</style>',1)+s[idx:]
 # Put light-theme overrides at the end of its disabled style sheet.
 start=s.index('<style id="light-theme"');end=s.index('</style>',start)
 s=s[:end]+light_extra+s[end:]
 (P/('indoor-'+name+'.html')).write_text(s)
(P/'README.txt').write_text('Design-only kinetic running-campaign background comparison: monochrome black/silver and scarlet/red/cream. Both use the unchanged code-rendered indoor Run tab layout, full pill controls, glass card, dot texture, connected-HR sample and working light/dark button beside BC. Background art only is generated. No main app modifications.\n')
