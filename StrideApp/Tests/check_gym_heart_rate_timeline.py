"""Verify phase timestamps keep delayed/late readings at distinct elapsed times."""
from pathlib import Path
import subprocess
import tempfile

root = Path(__file__).resolve().parents[1]
source = (root / 'Services/HeartRateManager.swift').read_text()
start = source.index('    func samples(since start: Date)')
end = source.index('\n    /// Samples encoded', start)
method = source[start:end]
code = '''import Foundation
struct Harness {
    struct Sample { let t: TimeInterval; let bpm: Int }
    var samplingStart: Date?
    var samples: [Sample] = []
''' + method + '''
}
let base = Date(timeIntervalSince1970: 1000)
let h = Harness(samplingStart: base, samples: [
    .init(t: 10, bpm: 90), .init(t: 105, bpm: 120),
    .init(t: 341, bpm: 122), .init(t: 342, bpm: 124)])
let readings = h.samples(since: base.addingTimeInterval(100))
assert(readings.map(\\.t) == [5, 241, 242])
assert(readings.map(\\.bpm) == [120, 122, 124])
assert(h.samples(since: base.addingTimeInterval(400)).isEmpty)
assert(Harness().samples(since: base).isEmpty)
print("PASS: phase isolation, delayed first reading, distinct late readings, empty/disconnected timeline")
'''
with tempfile.TemporaryDirectory(prefix='stride-gym-chart-') as directory:
    path = Path(directory) / 'main.swift'
    path.write_text(code)
    binary = Path(directory) / 'check'
    subprocess.run(['swiftc', str(path), '-o', str(binary)], check=True)
    subprocess.run([str(binary)], check=True)
