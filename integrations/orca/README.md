# Orca integration · experimental manual probe

Scope: one Codex Worker carrying the QA role from the actual Prompt Squad registry. This is not a persistent BOT or a full defect workflow. No automated schedules, production writes, paid API calls, independent verification, permission enforcement, or real budget reservations. The diagnostic has zero paid-call authorization. Only test manually with the owner's existing non-metered plan and explicit acknowledgement; otherwise stop after prepare. Orca approval remains enabled.

The target interface is Orca 1.4.294 (the observed Windows version). The command flags are based on its bundled orchestration guide and the current upstream CLI source. Live start/receipt/inbox compatibility is **unverified**. Unknown results must block; no retry. The source of native task state is Orca, not a parallel state machine.

## Setup (PowerShell, from the branch checkout)

    python -m venv .venv
    .\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
    .\.venv\Scripts\python.exe tests/contracts/validate.py
    .\.venv\Scripts\python.exe tests/governance/validate.py
    .\.venv\Scripts\python.exe -m unittest discover -s tests/integration -v

Keep Orca running. Set these to your actual local paths; do not commit IDs or credentials.

    $orca = "C:/Users/lmm_w/AppData/Local/Programs/orca/resources/bin/orca.exe"
    $workspace = "C:/Users/lmm_w/orca/projects/test-demo1"
    $run = Join-Path $env:TEMP ("prompt-squad-" + [guid]::NewGuid())
    .\.venv\Scripts\python.exe -m integrations.orca.cli --orca $orca doctor
    .\.venv\Scripts\python.exe -m integrations.orca.cli --orca $orca prepare --workspace $workspace --run-dir $run
    $run

Doctor and prepare are read-only toward Orca; prepare creates diagnostic files only. Verify bundle.json and spec.md. No test command is executed on the project. The sample is embedded, so a prior bug fix does not change the probe.

## Actual Orca chat integration

Use a dedicated Orca coordinator conversation in the isolated test workspace. Load the repository's skills/prompt-squad/SKILL.md using Orca's project skill mechanism (or explicitly ask that chat to read that file from the local checkout for the first test). The skill must be able to access the complete checkout and its Python environment; importing a standalone skill does not install dependencies. Automatic skill discovery/installation is not verified.

Tell the coordinator the absolute repository, executable, workspace and run directory printed above. Explicitly authorize one manual diagnostic turn only if you are using an existing non-metered model plan. Ask it to run the following from the checkout inside its own shell (substitute your values; PowerShell variables from another shell do not carry over):

    .\.venv\Scripts\python.exe -m integrations.orca.cli --orca "<orca-exe>" start --run-dir "<run-dir>" --confirm-manual-probe

The flag is a manual test acknowledgement, NOT a governance approval, budget grant or bypass of Orca security. Do not run start on a metered API or use it as an autonomous workflow. Start requires the real coordinator context; a standalone terminal may not have one. The Worker must report using native worker_done. On wake ask the coordinator to execute (or let the skill execute):

    .\.venv\Scripts\python.exe -m integrations.orca.cli --orca "<orca-exe>" collect --run-dir "<run-dir>"

Success requires a real native Dispatch and matching worker_done in read-only inbox history, a valid report with the exact nonce and correct arithmetic, and a schema-valid Prompt Squad Result tied to the native dispatch. The worker's claims are not independent evidence. Keep the bundle, start intent, start receipt, observations and result locally (may include private paths or model output).

If start fails, times out or loses its receipt, do not retry: inspect Orca using worker-show or worker-list and the original receipt. If collect fails, inspect its observation; do not fabricate a result. A missing completion does not prove cancellation. No automatic cleanup or retries.

## What this verifies

- Actual registry and prompt loading, manual task/context/event and governance record schema checks.
- Exact logical role and workspace scope preflight checks; deny unlisted operations at the helper level (not a sandbox).
- Native supervised Worker launch and non-consuming history retrieval through CLI, subject to real compatibility.
- Result contract, native task/dispatch correlation, report shape and deterministic arithmetic acceptance.

Not verified: persistent BOT mapping, all roles, actual unit tests, multi-role coordination, hard permissions or costs, quality gate, automatic triggers, reliable shutdown. Do not mark Phase 2/3 accepted from this probe alone.
