from pathlib import Path
P=Path(__file__).parent;PRE=P.parent/'run-tab-sprint-blur'
for mode in ['black','red']:
 s=(PRE/('indoor-'+mode+'.html')).read_text().replace(str((PRE/'profile-sprint.png').resolve()),str((P/'forward-sprint.png').resolve()))
 (P/('indoor-'+mode+'.html')).write_text(s)
(P/'README.txt').write_text('Design-only pose refinement. Same red/black grainy horizontal-blur style and unchanged Run UI. Athlete updated to forward-leaning sprint stance with open hand beside forehead, based on supplied pose reference. Black version uses the same monochrome CSS treatment. Main app untouched.\n')
