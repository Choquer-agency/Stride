from pathlib import Path
P=Path(__file__).parent;PRE=P.parent/'run-tab-campaign'
s=(PRE/'indoor-red.html').read_text()
s=s.replace(str((PRE/'campaign-red.png').resolve()),str((P/'profile-motion.png').resolve()))
for name in ['red','black']:
 css='.indoor .scene{filter:blur(1.5px)'+(' grayscale(1) brightness(.67)' if name=='black' else '')+';transform:scale(1.015)}'
 idx=s.index('<style id="light-theme"')
 h=s[:idx].replace('</style>',css+'</style>',1)+s[idx:]
 (P/('indoor-'+name+'.html')).write_text(h)
(P/'README.txt').write_text('Design-only background iteration: motion-smeared side-profile silhouette inspired by supplied red sports advertising reference, without text. More horizontal photographic blur, plus subtle 1.5px CSS background blur. Black variant is a monochrome CSS treatment of the same art. Existing code UI, controls, glass, dots, typography and theme toggle unchanged. Main app untouched.\n')
