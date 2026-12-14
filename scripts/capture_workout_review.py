"""Capture the simulator-only --workout-screenshot-review harness (no phone install)."""
from pathlib import Path
import argparse,json,subprocess,time,shutil
parser=argparse.ArgumentParser()
parser.add_argument('--device',default='BC3D1A8B-7682-490A-AB47-C4C76339641D')
parser.add_argument('--output',default='output/workout-review-20261214')
parser.add_argument('--start',type=int,default=0)
parser.add_argument('--refresh-gym',action='store_true')
parser.add_argument('--ids',default='')
args=parser.parse_args()
out=Path(args.output).resolve();shots=out/'screenshots';shots.mkdir(parents=True,exist_ok=True)
def sim(*cmd):
 return subprocess.run(['xcrun','simctl',*cmd],check=True,capture_output=True,text=True).stdout.strip()
container=Path(sim('get_app_container',args.device,'com.stride-v.2.app','data'))
manifest=json.loads((container/'Documents/screenshot-manifest.json').read_text())
(out/'manifest.json').write_text(json.dumps(manifest,indent=2))
screens=manifest['screens']
print(f'{len(screens)} native screen states across {len(manifest["schedule"])} scheduled sessions',flush=True)
selected_ids={int(x) for x in args.ids.split(',') if x}
for item in screens:
 if selected_ids and item['id'] not in selected_ids: continue
 if item['id']<args.start: continue
 if args.refresh_gym and not (item['screen'].startswith('gym') or item['screen']=='run-finished'): continue
 (container/'Documents/screenshot-request.txt').write_text(f'{item["id"]}:top:{time.time()}')
 time.sleep(0.7)
 sim('io',args.device,'screenshot',str(shots/item['file']))
 if item['bottom']:
  (container/'Documents/screenshot-request.txt').write_text(f'{item["id"]}:bottom:{time.time()}')
  time.sleep(0.3)
  sim('io',args.device,'screenshot',str(shots/(Path(item['file']).stem+'-bottom.png')))
 if item['id']%10==0: print(f'{item["id"]+1}/{len(screens)} · {item["workout"]} · {item["label"]}',flush=True)
print('CAPTURE COMPLETE',flush=True)
