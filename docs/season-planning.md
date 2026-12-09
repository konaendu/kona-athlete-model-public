# Three seasons: available training time and FTP checkpoints

In the local test bench (`python3 coach_dashboard.py`), open **Three seasons &
FTP**. To load a local season JSON, use `season_view.demo_seasons()` as a
template (`python3 -c 'import json; from season_view import demo_seasons; print(json.dumps(demo_seasons(), indent=2))'`).
The hosted copy uses only fictional data.

- The example contrasts a six-hour cycling ceiling with eight hours in
  season two and nine in season three. A larger time budget does not mean all
  of it gets used, and the example holds hard days at one. Use only genuinely
  available time, considering other sports, shift work, sleep and travel.
- Record the actual planned week, the longest ride, and hard days; note which
  change is practical and what you'd retest. The paired charts show cycling
  hours available and **entered** FTP checkpoints. A schedule violation
  suppresses that path's FTP goal for that season. There is no hard-coded
  conversion from extra hours to extra watts.
- Start with a labeled FTP test, device estimate or reported value. Only
  later tests using the same declared test method can be added to the tested
  series, and the anchor must also be a test. No prediction is fabricated for
  a missing retest. Repeat with matched setup and conditions. The raw 20-minute
  mean, a protocol-specific FTP estimate, 60-minute power, late-effort test
  and VO₂max are separate measures; do not silently convert between them
  ([Borszcz et al., 2018](https://pubmed.ncbi.nlm.nih.gov/29801189/)).
- Compare FTP with at least one test matched to the event. For a late 70.3
  fade, track comparable late-effort power and race rehearsal conditions.
  A better result can come from execution or better readiness, not just a
  change in FTP.

The earlier history-based scenario simulation compares one eligible block
under explicit assumptions. There is no estimate for season-to-season FTP,
no repeated optimization using its own forecast, and no conversion of
late-effort watts into FTP. Before a learned long-horizon forecast is eligible,
build a rider-disjoint, season-aware validation set with comparable repeated
tests, verified actual exposure, gaps/recovery, and training changes. Score
against unchanged FTP and a simple observed-change baseline. Freeze the
prediction horizon and model before revealing later season tests.
