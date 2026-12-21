# Report export

```bash
qcib report <session-id>                 # terminal summary + JSON + HTML
qcib report <session-id> --out ./reports # choose the output directory
qcib report <id-a> <id-b>                # side-by-side comparison
```

The HTML report is self-contained: inline styles and an inline score chart,
no external assets. Reports label mock sessions, pilot status and hidden-test
totals, so exported files cannot be mistaken for validated leaderboard data.

Submission to the (future) leaderboard pipeline is separate and opt-in — see
[submission](submission.md).
