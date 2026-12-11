Assault Runner FTMS export — November 1, 2026

Stride run: 26.00 km, 2:49:01, treadmill AssaultRunner752753.
Characteristic: Bluetooth Fitness Machine Service Treadmill Data (2ACD).

Files:
- assault-runner-raw-ftms-2026-11-01.csv: exact CSV copied from the iPhone, 10,102 notifications, 2026-11-01T19:59:25.834Z to 2026-11-01T22:48:27.365Z.
- assault-runner-raw-ftms-km-8-to-10.csv: 999 unchanged rows from the full CSV whose reported total distance was 8,000–10,000 metres inclusive. This overlaps the video window.

Kilometre 8 first appears at 2026-11-01T20:52:50.391Z (2026-11-01 01:52:50 PM MST).
Kilometre 10 first appears at 2026-11-01T21:09:24.387Z (2026-11-01 02:09:24 PM MST).

CSV columns:
timestamp_utc = phone receipt timestamp (UTC).
uptime_seconds = phone system uptime at receipt; not a treadmill clock.
packet = Stride's sequential counter starting at 1; not a treadmill counter.
characteristic_uuid = 2ACD.
raw_hex = full hexadecimal bytes of the treadmill notification as received over Bluetooth.
flags, speed_kmh, distance_m, elapsed_seconds, heart_rate_bpm = values decoded from the notification; blank means not present.

Stride recorded every received FTMS notification before throttling display updates. This is a record of what reached the phone, not a capture of packets that never arrived. The kilometre segment is filtered using the treadmill-reported cumulative distance, which advanced in 10-metre steps. No sensor values or timestamps were edited.

SHA-256 original full CSV: 9a5fb73ba04c97e4c4f8459bd76a1938b972e5edb622ea811117928a8a30c956
