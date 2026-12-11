from pathlib import Path
P=Path(__file__).parent;PRE=P.parent/'run-tab-forward-sprint'
for mode in ['black','red']:
 s=(PRE/('indoor-'+mode+'.html')).read_text().replace(str((PRE/'forward-sprint.png').resolve()),str((P/'defined-motion.png').resolve())).replace('blur(2px)','blur(0px)')
 (P/('indoor-'+mode+'.html')).write_text(s)
(P/'README.txt').write_text('Design-only photographic motion refinement. Defined base sprint silhouette with separate horizontal long-exposure streaks, using the supplied reference as motion-treatment guidance. Uniform CSS blur removed. Same pose and Run UI layout, pill controls, dots, glass and theme toggle. Main app untouched.\n')
