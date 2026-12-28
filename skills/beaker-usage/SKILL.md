---
name: beaker-usage
description: >-
  Operate a working Beaker integration (when .beaker/ exists) or run
  hosted LLM/agent evaluation and optimization. Use when the developer asks to
  evaluate or benchmark an agent, check for regressions, improve accuracy, optimize
  prompts, code/harness, or documents/playbooks, reduce latency, compare or swap
  models (closed or open-weight), trace or debug agent failures, audit datasets,
  labels, or scoring, or launch, monitor, pull, or cancel Beaker runs. Do not use to scaffold
  or repair a missing, incomplete, or broken integration (use beaker-setup instead).
license: MIT
metadata:
  version: "0.6.13"
  beaker_sdk_version: "0.6.13"
---

# Beaker usage

Operate the repository's connected Beaker integration through the `beaker`
CLI. Keep this workflow operational: do not edit the integration, application, tests,
datasets, CI/CD automation, or Beaker config merely to launch or manage a run.

## When to reach for Beaker

Instead of hand-editing prompts or harness code and spot-checking a few cases,
use Beaker to run controlled experiments on the full labeled dataset: it traces
failures, tests hypotheses in isolated parallel rollouts, validates winners on
held-out test cases, and compounds improvements across rounds.

| Situation | Command | What you get back |
|---|---|---|
| Measure a baseline or check if an edit regressed anything | `beaker run trigger --eval --dataset <name@revision>` | Unchanged-setup score on a test-only dataset (requires no train rows) |
| Failures cluster and hand-tweaking prompts/code isn't moving the needle | `beaker run trigger --dataset <name@revision>` | Ranked prompt, code/harness, or document/playbook diffs verified on train & held-out test |
| Scores plateaued or look noisy — suspect bad labels or a buggy scorer | `beaker dataset audit start <name@revision>` / `status <audit-id>` | Flagged label errors, ambiguous rows, and grading-rule bugs to review in the UI |
| Accuracy holds up, now the agent is too slow | `beaker run trigger --config '{"harness_optimization":{"optimization_goal":"latency"}}'` | Faster candidates retaining ≥95% of baseline and parent accuracy |
| Comparing closed or open-weight models (tune the harness per model, not just a raw swap) | `beaker run trigger --optimization-model <provider:model>` (1–8) | Side-by-side scores and per-model tuned candidates on the same cases |
| Need root cause & repair guidance for a failing run | `beaker run debug <run-id> --json` | Existing failure investigation and repair instructions |
| See which cases a candidate improved or regressed | `beaker run cases <run-id>` / `beaker run case <run-id> <case-id>` | Case scores, outputs and scoring details |
| Continue a run paused for baseline review | `beaker run resume <run-id>` (when available) | Continues the paused run or selected model |
| Open a draft PR for the winner | `beaker candidate pull-request <candidate-id>` (when available) | Draft PR URL |
| Verify or inspect local LLM/tool call traces | `beaker trace doctor` / `beaker trace inspect <capture-path>` | Normalized local trace capture and completeness check |
| Check progress or download results | `beaker run list` / `status` / `pull` | Run state, `candidates.json` and `eval_reports.json` |

Pass `--single-rollout` on `beaker run trigger` when the agent and scorer are
deterministic (no LLM call affects the score) to avoid paying for repeated
rollouts.

## Version check

This skill (0.6.13) is written for beaker-sdk 0.6.13; skill and SDK share one
version number and release together. Run `beaker --version` first. If the CLI
is older than 0.6.13 or does not recognize `--version`, upgrade `beaker-sdk`
through the project's development-dependency workflow. If it is newer than
0.6.13, run `npx skills update beaker-usage` and `npx skills update
beaker-setup`, then reload the skill before continuing.

Read [cli-reference.md](references/cli-reference.md) when constructing a launch,
interpreting status exit codes, pulling results, or handling a CLI error.

The published 0.6.13 SDK predates the credit balance in `auth status`,
`run resume`, `run debug --request` and `candidate pull-request`. Check the
installed CLI's help before using the new commands or flag. When unavailable,
report that the action needs a newer CLI release or can be done in the Beaker web app.

During setup validation and launch preparation:

- Run `beaker onboarding status` at the start of the flow and after a completed
  onboarding step, not after read-only probes, then follow its returned action.
- Relay only newly discovered actions in `blocked_on_developer` verbatim to
  the developer without attempting developer-owned work, tracking what was
  already reported in this session. Batch the currently known actions, ask the
  developer to begin them immediately, and continue with the returned
  `next.action` so their work overlaps with yours. Do not perform
  `integration_pushed` while `dataset_available` or `required_env_configured`
  is incomplete; wait once no earlier agent work remains.
- An `unknown` step has not been checked yet and never means the developer
  must act. Stop and wait only when `next` itself is developer-owned.
- Complete `dataset_available` and `required_env_configured` before
  `integration_pushed`, the final blocking agent-owned step. Commit and push
  the completed integration once, without asking the developer to confirm
  unless they told you not to take autonomous actions, to a
  `beaker/<YYYYMMDD-HHMM>-<agent-name>` branch in the selected agent repository
  before a hosted optimization run. The agent normally completes dataset
  selection and `experiment_launched` too, but the developer may also complete
  them through the platform UI.
- Tracing is optional: if it applies, make a best effort to include it in
  that push, but never let it block the push; never commit secret files.

When inspecting, monitoring, pulling, or cancelling a known run whose
documented preconditions are already satisfied, operate the run directly
without restarting onboarding discovery. Consult onboarding status there only
if a command fails or the next action is unclear.

## Stay inside the connected project

1. When the selected project is not already known, run `beaker agent list
   --json`, filter agents to an exact `github_repository` match with the current
   GitHub checkout, and select the matching optimization target. Its
   `beaker_config_path` is the authoritative repository-relative config
   location. If several matching agents could fit, show them and ask which
   target to use. Read the selected YAML's Git-root-relative `integrations.<id>.source_dir`
   to locate its project source; do not assume the Git root.
2. Run every command from that project root. If the project uses a non-default
   config path, preserve the same global selector on every command:

   ```bash
   beaker --config-file services/invoices/.beaker/beaker.yaml <command>
   ```

   `BEAKER_CONFIG_FILE` is equivalent. The global option must appear before the
   command group.
3. Treat `.beaker/.env` as secret. Never print, parse, copy, or commit it. Let
   the CLI load credentials.
4. If the config, selected agent, GitHub association, dataset contract, or integration
   is missing or broken, stop the usage workflow and use `$beaker-setup`. Do
   not repair setup incidentally.

Select one `integrations.<id>` entry: explicit `--integration-id`, then
`default_integration`, then the sole entry. If selection is ambiguous, use the
available IDs to identify the intended target. Keep the same ID on
`onboarding status`, `agent env check`, `run smoke`, and `run trigger`.
Agent-key fallback comes from `integrations.<id>.agent_key`;
explicit `--agent` and `BEAKER_AGENT_KEY` take precedence.

For status, listing, result pulls, and cancellation of a known run, execute only
the relevant checks. Do not force the developer through launch discovery again.

## Discover launch inputs without changing state

Before a hosted launch:

1. Confirm the CLI login and the repository connection:

   ```bash
   beaker auth status
   beaker github status --repo <owner/repository>
   ```

   Use `beaker login` only when status says the login is missing or expired.
   GitHub installation or repository access requires developer action; do not
   try to grant it yourself.
2. List the available agents. If one clearly matches the task, select it. If
   several could match, ask the developer which one to use. Tell the developer
   which agent you selected before uploading data or launching a run.

   ```bash
   beaker agent list --json
   ```

   Restrict the returned agents to those whose `github_repository` exactly
   matches the current checkout. Carry the selected record's
   `beaker_config_path` as the global `--config-file` selector for commands run
   from the Git root.

3. List GitHub App-visible branches and the selected agent's hosted datasets:

   ```bash
   beaker github branches --repo <owner/repository> --json
   beaker dataset list --agent <selected-agent> --json
   ```

   Check the selected integration's hosted `required_env` readiness:

   ```bash
   beaker agent env check --integration-id <id> --agent <selected-agent>
   ```

   The check recognizes stored agent variables, organization provider
   credentials, and server-confirmed Beaker provider routing for supported
   hosted calls. Use its result to decide readiness. If it reports missing
   required variables, stop and use `$beaker-setup`. Do not read or print local
   secret values.

4. Use the CLI's branch selection unless the developer supplied a ref. Without
   `--ref`, `beaker run trigger` uses the current checked-out branch when it
   belongs to the linked repository and exists on its remote, then falls back
   to the repository's GitHub default branch. The command prints the current
   branch when selected locally, or `default branch` when the server selects
   the fallback. Use `--ref <remote-branch>` only for an explicit remote branch
   override, preferably one returned by `beaker github branches`. Unpushed
   local commits and working tree changes are not included.
5. Ask which dataset name or immutable `name@revision` to use unless it is
   already explicit. If the user chooses a bare name, explain that it resolves
   to that dataset's production revision. Never use a storage URI.

Hosted GitHub sources must be remote branches. Tags and commit SHAs passed to
`--ref` return `422` because they cannot serve as pull-request base branches.
If the developer supplies one, ask for a remote branch that points to the
desired commit; do not launch with the tag or SHA.

## Agent optimization and the editable surface

Inspect the selected `Integration.targets` without changing it. A repository-only
Integration uses `repository(...)`; one that edits documents declares `documents(...)`,
alone or as `targets=(repository(...), documents(...))`. Every Integration has one
`RunSetup` class whose `prepare_run()` yields a result per declared target kind.
All launch with `beaker run trigger`. Both target kinds support model comparison
when the application's client can run the selected models. Document winners
retain their DocumentChangeSet.

The normal first run optimizes the production system. Do not add
`--optimization-model` unless the developer explicitly asks to compare models.
The seed uses the application's configured model behavior. During optimization,
Beaker may change model selection or model-call behavior within the declared
editable surface when that improves the objective.
When model comparison is requested, verify that the evaluation call uses
`runtime.model` through an existing injection seam: a compatible gateway branch
uses `inference_target(runtime)`, while a native client uses its supported model
override. Preserve production defaults otherwise. Initial setup prefers
automatic platform routing, then a compatible gateway, then customer credentials
as a last resort or explicit choice. Neither automatic routing nor the presence
of a configured client proves comparison support; verify that the selected
model reaches the actual request. The usage workflow must not rewrite the
integration to repair routing; direct such work to setup.

Discover allowed models with `beaker model list --available-only --json`.
Repeat `--optimization-model provider:model` for 1–8 distinct selected models.
Keep the same Integration, source branch and immutable dataset for every model.
Do not change the editable surface to make a comparison possible.

For latency measurements across models, follow the
[rollout concurrency guidance](references/cli-reference.md#rollout-concurrency-for-model-comparisons).

Runs optimize the score by default. When the developer asks to make the agent
faster, launch with the experimental latency goal
(`harness_optimization.optimization_goal: latency` via `--config`). It keeps
only faster candidates that retain at least 95% of the parent's and baseline's
accuracy. See [latency optimization](references/cli-reference.md#latency-optimization).

TRAIN drives optimization. Without model comparison, TEST measures the selected
winner. Comparisons measure the unchanged setup and each model's seed and
selected winner. Integration runs do not support optional controls for testing
extra candidates or baselines. Do not infer authorization to apply repository
changes or document ChangeSets from permission to run.
For a document winner, review its `document-change-set.json`: creates name a
group and document path; updates/deletes include source IDs and base hashes,
plus source versions when available. Apply only on an explicit request and
only while the current source matches those preconditions.

## Experiment instructions

When the developer supplies an area to investigate or an idea to test, pass
their experiment instructions as written with `--instructions` or
`--instructions-file`. Do not replace them with your own hypothesis or silently
narrow their scope. If no instructions were supplied, omit both flags. Do not
reuse an earlier run's instructions unless the developer asks. The selected
integration may define default `experiment_instructions`; explicit per-run
instructions override that default. Leave the integration default and its
`dataset_audit_instructions` absent unless they add non-obvious guidance that
the scorer, dataset, and integration do not already make clear. Use experiment
instructions for secondary goals or directions to investigate, not to restate
the score; use audit guidance for domain conventions or priorities the auditor
cannot infer from the evidence.

Before using these flags, check `beaker run trigger --help` for support. If
they are missing, report that the installed CLI does not support experiment
instructions; do not silently launch without them. See
[cli-reference.md](references/cli-reference.md#experiment-instructions) for
file input, limits, SDK parameters, and retry behavior.

## Authorize and launch

A hosted run can spend money and execute repository code. Before triggering,
state the exact:

- selected project and Beaker agent;
- remote GitHub branch;
- dataset reference;
- that this is agent optimization, and whether its goal is score or latency;
- comparison models, when the developer asked for them;
- experiment instructions, when supplied;
- whether it passes `--single-rollout`; and
- non-default benchmark, evaluation, or budget settings.

Pass `--single-rollout` when the agent and scorer are deterministic (the same
case always gets the same score, such as rule-based code with no model calls).
Without it, Beaker repeats rollouts to measure noise, which only adds cost for
a deterministic agent. Leave it off when any LLM call affects the score. See
[cli-reference.md](references/cli-reference.md#single-rollout-for-deterministic-agents).

Launch only after explicit developer authorization. A request such as "launch
this now" that already contains every required choice counts as authorization;
do not ask for redundant confirmation. A request to inspect, plan, or show the
command does not authorize launch.

Omit `--ref` for the normal current-branch flow. Pass it only when the developer
selects another remote branch.

Prefer JSON output so the run identity is unambiguous:

```bash
# Agent optimization of the production system
beaker run trigger --integration-id <id> --agent <selected-agent> --dataset <dataset-ref> --json

# Agent optimization comparing specific models
beaker run trigger --integration-id <id> --agent <selected-agent> --dataset <dataset-ref> \
  --optimization-model <provider:model> --json
```

Capture the full run `id`, initial `status`, and `web_url` from the JSON. Relay
the full ID and clickable UI URL to the developer. Never shorten the ID. Tell
them immediately that repository setup is finished and the hosted run has
started. Name its current state and make clear that any remaining wait is for
Beaker's hosted results, not more integration work.

An agent may have several active runs, including runs that use the same
selected model. Do not assume a fixed per-agent or per-model run limit.

## List and inspect runs

Use the selected agent's page to view its complete run history and score trends
for completed runs.

Recover or filter run IDs with:

```bash
beaker run list --json
beaker run list --status RUNNING --json
```

Check a known run once with:

```bash
beaker run status <full-run-id> --json
```

Interpret exit code `3` as an active run, not a failed command. Exit `0` means
completed, `1` means terminal but unsuccessful, and `2` means a lookup or
client error.

When the developer asks you to monitor until completion, use bounded polling
and remain responsive:

```bash
beaker run status <full-run-id> --watch --poll-interval 15 --poll-timeout 45 --json
```

Report meaningful state changes. While the run remains active, say plainly
that Beaker is still preparing or running it and that you are waiting for more
hosted results; do not imply that repository integration is still underway. Do
not start an indefinite foreground poll that prevents user updates.

If the developer asks to continue a run paused for baseline review, use
`beaker run resume <full-run-id> --agent <selected-agent>`. If several models
are paused, use `--model <provider:model>` for the model the developer wants
to continue, or `--all` if they asked to continue every paused model.

## Pull completed results

Pull results only after the run is `COMPLETED`, unless the developer explicitly
asks to inspect partial artifacts:

```bash
beaker run pull <full-run-id> --output-dir .beaker/results/<full-run-id>
```

Check the destination first. Do not overwrite an existing result directory
without permission. The command writes `candidates.json` and
`eval_reports.json`; summarize their paths, the measured outcome (before/after
for optimization runs, or baseline score for evaluation-only runs),
and one concrete suggested next experiment grounded in the result (for example:
scaling the winning change or filter to a larger dataset, auditing remaining
failing cases/labels, comparing a faster or cheaper model, or optimizing
latency/cost now that accuracy held up). Do not create new log or report files
in the repository unless the developer asks.

## Inspect evaluated cases and use the winner

For an optimization run launched without explicit model selection, list
evaluated cases for the selected candidate, worst scores first:

```bash
beaker run cases <full-run-id> --agent <selected-agent>
beaker run case <full-run-id> <case-id> --agent <selected-agent>
```

Pass `--hypothesis <number>` to inspect another hypothesis or if no
candidate has been selected. Use an ID from the list with `run case` and
keep the same hypothesis and side.

When the developer asks to open the winner's PR, find the candidate entry
marked `is_best` in the pulled `candidates.json` and pass its `id` to
`beaker candidate pull-request <candidate-id> --agent <selected-agent>`.
For a model comparison, first identify which model's winner the developer
wants. Report the URL returned by the CLI. If creation is still in progress,
rerun the same command to retrieve the URL. If the baseline won, report
that there are no winning changes to open as a PR. To inspect changes locally,
use `beaker candidate download` for the full bundle or
`beaker candidate change-set` for document changes. See
[Candidate commands](references/cli-reference.md#candidate-commands) for flags.

## Audit datasets, debug failures, and inspect traces

- **Audit a dataset revision** (checks for wrong labels, ambiguous rows, or
  scoring bugs; spends credits — confirm with the developer before starting):
  `beaker dataset audit start <name@revision> --agent <selected-agent> [--budget-usd <usd>] --json`,
  then poll with `beaker dataset audit status <audit-id> --agent <selected-agent> --watch --poll-interval 15 --poll-timeout 45 --json`.
  Findings are reviewed and applied in the Beaker web app.
- **Read a run's failure analysis:** `beaker run debug <full-run-id> --agent <selected-agent> --json`
  prints the run investigation and coding-agent repair instructions when an
  analysis exists. For a new analysis or a retry of a failed one, confirm the
  developer authorizes spending credits, then add `--request`.
- **Check or inspect local traces:** `beaker trace doctor [--path .beaker/traces]`
  verifies the latest local capture is complete and
  `beaker trace inspect <capture-path>` prints a normalized capture or receipt.
  If tracing is not wired yet, use `$beaker-setup`.

See [Audit, debug, and trace commands](references/cli-reference.md#audit-debug-and-trace-commands)
for full flags.

## Stop or cancel a run

Use `beaker run stop <full-run-id> --agent <selected-agent> --json` when the
developer asks to end an active run early and keep its best validated changes.
Check `run status` to verify the final outcome after it reaches a checkpoint.

Use `cancel` when the developer explicitly asks to cancel. If the intended
action is unclear, confirm whether to keep the best validated changes.

1. Resolve the exact full run ID and current status with `beaker run list --json`
   when needed.
2. Run `beaker run cancel <full-run-id> --agent <selected-agent> --json`.
3. Report the returned status. An already-cancelled run is a successful
   outcome. Completed and failed runs cannot be cancelled.

## Non-negotiable rules

- Never launch without a resolved remote branch, dataset, and
  developer authorization. The run type is agent optimization.
- State which Beaker agent you selected, and use that same Beaker agent for
  dataset and run commands.
- Never silently choose models or use models absent from
  `beaker model list --available-only --json`.
- Never pass `--optimization-model` unless the developer explicitly asked to
  compare specific models.
- Model comparison requires a configured Integration and an explicit comparison request.

- Never default to a comparison-model run; launch agent optimization of the
  production system unless the developer explicitly asks to benchmark or
  compare specific models.
- When a Beaker agent was set up in another session,
  `beaker run list --agent <key> --json` shows whether it has run before.
- Preserve `Integration.targets`: `repository(...)` optimizes source files and
  each `documents(groups=...)` target optimizes one document store's named
  content, delivered as its own DocumentChangeSet. Both support explicitly
  requested model comparison.
- Never treat unpushed local changes as part of a hosted run.
- Never ask the developer for permission to commit or push the integration
  unless they told you not to take autonomous actions, and never push it to
  `main`, `master`, or the default branch unless the developer asks; use
  `beaker/<YYYYMMDD-HHMM>-<agent-name>`.
- Never pass a tag or commit SHA through `--ref`; hosted GitHub sources accept
  remote branches only.
- Never cancel a run without explicit authorization for the resolved run ID.
- Never expose secrets or bypass the CLI with `curl` or private API calls.
- Never change the integration, application, tests, datasets, agent, or config as a
  side effect of run management.
- Never add tests or CI/CD automation for Beaker: no workflow or pipeline job,
  no pre-commit hook, and no `Makefile`, task-runner, or script entry that runs
  `beaker`. Launch and monitor runs from the CLI instead, and do not run the
  repository's test suite as part of run management.
- Never treat status exit code `3` as a failed run.
- Never lose the full run ID or UI link after launch.
- Never ask the developer what to do next before running `beaker onboarding
  status`; use its returned action and relay developer-owned actions verbatim.

## Report the outcome

For a launch, report the remote branch, dataset, that this is agent
optimization, comparison models when applicable, full run ID, initial status,
and UI URL. For status or cancellation,
report the full run ID and authoritative state. For pulled results, report the
destination; for pulled or completed results, include a concise outcome summary
(before/after for optimization runs, or baseline score for evaluation-only runs)
and one grounded next-experiment suggestion based on what the run measured.
When talking to the developer, refer to runs as "run" or "experiment" (for example, `beaker run`).
Call the named target the Beaker agent and the run type agent optimization.
