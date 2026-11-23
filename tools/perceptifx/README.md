# Perceptifx model gate (synced copy)

Copied from Perceptifx `models/` (repository edgarbirlew-source/Perceptifx). Do not edit here: change it in Perceptifx,
then sync. Source: Perceptifx PR #51 (model QC), #52, the PFX-M09 + repair-orders PR, and #54 (PFX-M10 no doubled body parts). Rules: `rules/model-rules.json` (made from Edgar's verdicts).

publish-check job `perceptifx-model-gate` runs `gate.py` on every library model a pull request adds or changes:
renders, measured checks (block on failure), then the Claude + OpenAI review on perceptifx-web (advisory; findings
and disagreements listed for Edgar in the job summary). Models already live are reported, never blocked.
Run by hand: Actions, publish-check, Run workflow, ids = a model id, a comma list, or `all`.
How Edgar's verdicts become rules: Perceptifx `docs/MODEL-QC.md`.
Repair work orders: each failing checked model gets a GitHub issue here (label `perceptifx-repair`) with what failed,
evidence renders in the run artifact and what a pass looks like. The ModelForge builder works them through its Drive
inbox (OWNER-REQUEST / -DONE). An order closes itself when the gate passes the model. No paid generation without Edgar's yes.
