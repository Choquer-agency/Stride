"""Exercise the production lobby's start gate for run and gym selections."""
from pathlib import Path
import subprocess, tempfile
root = Path(__file__).resolve().parents[1]
s = (root/'Views/Run/RunLobbyView.swift').read_text()
def declaration(signature):
 a=s.index(signature); b=s.index('{',a); end=b+1; depth=1
 while depth:
  depth+=(s[end]=='{')-(s[end]=='}');end+=1
 return s[a:end].replace('private var','var')
code='''import Foundation
enum RunMode { case treadmill, outdoor }
struct Workout { var isCompleted = false; var isRun = true }
struct Harness {
 var selectedWorkout: Workout? = nil
 var visibleMode = RunMode.treadmill
 var isConnected = false
 static func isRunSession(_ w: Workout) -> Bool { w.isRun }
'''
for sig in ['private var selectedSessionIsRun:', 'private var treadmillNeedsConnection:', 'private var canStart:']:
 code+=declaration(sig)+'\n'
code+='''}
var h=Harness()
assert(!h.canStart && h.treadmillNeedsConnection)
h.selectedWorkout=Workout()
assert(!h.canStart)
h.isConnected=true
assert(h.canStart && !h.treadmillNeedsConnection)
h.isConnected=false // freshness expiry / disconnect blocks start again
assert(!h.canStart)
h.visibleMode = .outdoor
assert(h.canStart)
h.visibleMode = .treadmill
h.selectedWorkout=Workout(isRun: false)
assert(h.canStart && !h.treadmillNeedsConnection)
h.selectedWorkout=Workout(isCompleted: true)
assert(h.canStart)
print("PASS: disconnected/free/planned treadmill gate, fresh data, disconnect, outdoor, gym and completed-session review")
'''
assert 'guard !selectedSessionIsRun || runMode != .treadmill || bluetoothManager.hasFreshTreadmillData else { return }' in s
assert '.disabled(!canStart)' in s and '.scaleEffect(connectionPulse' in s
with tempfile.TemporaryDirectory() as d:
 p=Path(d)/'main.swift';p.write_text(code);binary=Path(d)/'check'
 subprocess.run(['swiftc',str(p),'-o',str(binary)],check=True)
 subprocess.run([str(binary)],check=True)
