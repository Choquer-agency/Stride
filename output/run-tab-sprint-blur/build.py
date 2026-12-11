from pathlib import Path
P=Path(__file__).parent;PRE=P.parent/'run-tab-profile-blur'
for mode in ['black','red']:
 s=(PRE/('indoor-'+mode+'.html')).read_text().replace(str((PRE/'profile-motion.png').resolve()),str((P/'profile-sprint.png').resolve())).replace('blur(1.5px)','blur(2px)')
 s=s.replace('</style>', '.indoor .scene{top:-40px;height:645px;object-fit:cover;object-position:center top;mask-image:linear-gradient(#000 75%,transparent 100%)}'+ '</style>',1)
 (P/('indoor-'+mode+'.html')).write_text(s)
(P/'README.txt').write_text('Design-only refinement of the approved red/black side-profile direction. Same background portrait edited for a visible sprinting arm/hand beside face and slightly stronger horizontal motion blur. Black treatment remains CSS monochrome. Code UI and layout unchanged; main app untouched.\n')
