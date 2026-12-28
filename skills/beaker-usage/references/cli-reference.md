# Beaker usage CLI reference

## Contents

- [Global command placement](#global-command-placement)
- [Onboarding status](#onboarding-status)
- [Discovery](#discovery)
- [Launch commands](#launch-commands)
- [Single rollout for deterministic agents](#single-rollout-for-deterministic-agents)
- [Evaluation runs](#evaluation-runs)
- [Latency optimization](#latency-optimization)
- [Rollout concurrency for model comparisons](#rollout-concurrency-for-model-comparisons)
- [Comparison-model flags](#comparison-model-flags)
- [Run lifecycle](#run-lifecycle)
- [Audit, debug, and trace commands](#audit-debug-and-trace-commands)
- [Status exit codes](#status-exit-codes)
- [Common failures](#common-failures)

## Global command placement

Run from the configured Beaker project root. Put global selectors before the
command group:

```bash
beaker --config-file services/invoices/.beaker/beaker.yaml run list --json
```

Select an agent before a dataset or run command. State which agent you selected,
then pass it with `--agent` so every command uses the same one.

Choose `integrations.<id>` with `--integration-id <id>`. Without an explicit
ID, the CLI uses `default_integration`, then a sole entry; multiple entries
without a selection fail and list the available IDs. Pass the selected ID to
onboarding status, environment checks, smoke and launch:

```bash
beaker onboarding status --integration-id invoices --json
beaker agent env check --integration-id invoices --agent <selected-agent>
beaker run trigger --integration-id invoices --agent <selected-agent> --dataset <name@revision>
```

## Onboarding status

```bash
beaker onboarding status
beaker onboarding status --json
```

Use this command during setup validation and launch preparation after a
completed onboarding step, not after read-only probes, and whenever the next
action is unclear. For inspecting, monitoring, pulling, or cancelling a known
run with its preconditions met, run only the relevant command and consult
onboarding status only after a failure or when the next action is unclear.

Steps and completion:

- The ordered steps are `beaker_dependency_declared`, `config_present`,
  `logged_in`, `github_connected`, `agent_selected`, `integration_configured`,
  `tracing_wired`, `dataset_available`, `required_env_configured`,
  `integration_pushed`, and `experiment_launched`.
- Onboarding is complete once `experiment_launched` is complete. Shipping a
  winning candidate pull request is developer-owned follow-up work outside
  the onboarding loop.
- `github_connected` checks only the organization's GitHub App installation;
  `agent_selected` also requires a selected agent with a non-empty repository
  association that the App can read.
- `tracing_wired` has `blocking: false`, so it is optional and advisory: when
  tracing is included, make a best effort to complete its wiring as part of
  the integration before pushing, but never let it delay the required push.
- `integration_pushed` is the final blocking agent-owned step; it must be
  complete before a hosted optimization run, but is not mandatory for dataset
  upload. Commit and push it without asking the developer to confirm, unless
  they told you not to take autonomous actions, to the branch named in the
  step's action: the current branch when it is already the selected agent's
  `beaker/<YYYYMMDD-HHMM>-<agent-name>` branch from the last hour, so a retry
  reuses it, and a newly stamped one otherwise. When the checkout sits on
  `main`, `master`, `trunk`, or `develop`, the step reason repeats that branch
  suggestion rather than accepting a default-branch push. Complete
  `dataset_available` and `required_env_configured` before this final push. The
  agent normally completes dataset selection and `experiment_launched` too,
  but the developer may also complete them through the platform UI.

Reading the JSON and acting on it:

- JSON contains `steps`, `next`, `blocked_on_developer`, and `errors`; each
  step has `id`, `state`, `reason`, `owner`, `next_action`, and `blocking`;
  `next` has `id`, `owner`, and `action`; and `blocked_on_developer` lists
  developer-owned known-incomplete (`todo`) steps with their relayable
  actions.
- `next` is the first incomplete agent-owned step in canonical order. If no
  agent-owned step remains, `next` is the first known-incomplete
  developer-owned step. Follow the returned action.
- Relay only newly discovered blocked developer actions verbatim without
  attempting them, tracking what was already reported in this session, then
  continue with the returned `next.action` while independent agent work
  remains. Do not perform `integration_pushed` while `dataset_available` or
  `required_env_configured` is incomplete; wait once no earlier agent work
  remains.
- An `unknown` step has not been checked yet and never means the developer
  must act, so it is not listed in `blocked_on_developer`.
- Stop and wait only when `next` itself is developer-owned.
- When onboarding is complete, `next.id` is `null` and `next.action` contains
  the completion message.
- Exit `0` means the state and an actionable `next` were computed, even if
  incomplete; selection and hosted errors remain in `errors` but return `0`
  when `next` is actionable.
- Exit `2` is reserved for a not-computed payload where no actionable `next`
  could be produced. For exit `2`, read `errors`, retry once, and if the
  failure persists relay the error to the developer.

## Discovery

```bash
beaker auth status
beaker agent list --json
beaker github status --repo <owner/repository>
beaker github branches --repo <owner/repository> --json
beaker dataset list --agent <selected-agent> --json
beaker dataset show <dataset-name-or-revision> --agent <selected-agent> --json
beaker model list --available-only --json
```

`auth status` shows the signed-in user and organization. In CLI builds with
balance support it also shows available credits and, when applicable, where
to buy them or who can buy them. The published 0.6.13 SDK predates balance
support, `run resume`, `run debug --request` and `candidate pull-request`.
Check the installed CLI's help for the new commands and flag.

`github branches` uses the stored user CLI login. Run `beaker login` only when
that login is missing or expired. Runtime commands use the project credentials
created during setup.

`agent list --json` includes `github_repository` and `beaker_config_path`.
Filter by the current checkout's exact GitHub `owner/name`, select the intended
optimization target, and use its repository-relative `beaker_config_path` as
the global `--config-file` selector when operating from the Git root.

## Launch commands

Without `--ref`, the CLI uses the current checked-out branch when it belongs to
the linked repository and exists on its remote. Otherwise, it uses the
repository's GitHub default branch. The command prints the current branch when
selected locally, or `default branch` when the server selects the fallback.
Pass `--ref <remote-branch>` only to override this selection with another
remote branch, preferably one returned by `beaker github branches`.

Agent optimization of the production system over the configured editable
surface. Prefer this launch; it is the default for every optimization request,
and a Beaker agent's first run must use this form, filling in the
placeholders but adding no `--optimization-model`:

```bash
beaker run trigger --integration-id <id> --agent <selected-agent> --dataset <name@revision> --json
```

An Integration declares `repository(...)`, `documents(groups=...)`, or both. All support
comparison models. Keep the production
model behavior when `runtime.model` is absent. When a comparison is explicitly
requested, verify that the selected model reaches the application through its
existing injection seam. Compatible Chat Completions clients can use
`inference_target(runtime)`; native clients use their supported model override
and retain their request shape. If the client cannot run the selected provider
and model, report the limitation instead of using the production model. See
[model-selection guidance](../../beaker-setup/references/model-routing-and-tracing.md#model-selection-boundary).
TRAIN drives search. Without model comparison, TEST evaluates the selected
winner. Comparisons evaluate the unchanged setup and each model's seed and
selected winner on TEST.

Agent optimization comparing explicitly selected models:

```bash
beaker run trigger --integration-id <id> --agent <selected-agent> --dataset <name@revision> \
  --optimization-model openai:<model-a> \
  --optimization-model anthropic:<model-b> \
  --json
```

`--ref` overrides the automatic selection with a remote GitHub branch. It does
not push or include local-only commits or working tree changes. Tags and commit
SHAs are not valid hosted sources; the server returns `422` with
`<owner/repository>@<ref> is not a GitHub branch.` Ask for a remote branch that
points to the intended commit instead.

## Single rollout for deterministic agents

By default Beaker rolls out cases more than once to measure scoring noise: the
optimization baseline is repeated, and an evaluation run scores every case 3
times. When the agent and scorer are deterministic, so the same case always
gets the same score, those repeats only add cost. Pass `--single-rollout`:

```bash
beaker run trigger --integration-id <id> --agent <selected-agent> --dataset <name@revision> \
  --single-rollout --json
```

Use it only when you have confirmed determinism, for example rule-based code
with no model calls, a fixed fake model, or recorded responses with exact-match
scoring. Leave it off when any LLM call, sampled tool, or LLM judge affects the
score, including calls at temperature 0. It sets
`harness_optimization.single_rollout_mode` and applies to both optimization and
`--eval` runs.

## Evaluation runs

`beaker run trigger --eval` scores the unchanged agent without optimizing it.
The dataset must have no train rows: upload it with only `--split test=N`
(a missing train split counts as empty). Every case is rolled out 3 times, or once with `--single-rollout`,
and `beaker run status` reports each score as the mean with its spread across
rollouts. With `--optimization-model` or `--decision-model`, each selected
model is scored the same way.

```bash
beaker run trigger --integration-id <id> --agent <selected-agent> --dataset <name@revision> --eval --json
```

## Latency optimization

By default a run optimizes the Integration's score. To make the agent faster
instead, set `harness_optimization.optimization_goal` to `"latency"`. There is
no typed flag, so pass it with `--config`, together with fixed rollout shares
so that changing load does not skew timing:

```bash
beaker run trigger --integration-id <id> --agent <selected-agent> --dataset <name@revision> \
  --config '{"greedy_rollout_concurrency": false, "harness_optimization": {"optimization_goal": "latency"}}' \
  --json
```

To make it the default for every launch from `.beaker/beaker.yaml`:

```yaml
config_defaults:
  greedy_rollout_concurrency: false
  harness_optimization:
    optimization_goal: latency
```

Latency mode is experimental. A candidate is kept only when it is measurably
faster on TRAIN and its mean accuracy stays at or above 95% of both its
parent's and the original baseline's. Keep the Integration's objective as the
accuracy measure; do not add latency to the score. Lower cost alone cannot
promote a candidate. The baseline runs three times over the full TRAIN split
and each candidate up to twice, so expect more executions than a score run.
With `--optimization-model`, each selected model runs its own latency
optimization. Use this goal only when the developer asks to optimize speed or
latency, and confirm it in `config.harness_optimization.optimization_goal`
from `beaker run status <run-id> --json`.

## Experiment instructions

Pass the developer's instructions as a per-run input:

```bash
beaker run trigger --integration-id <id> --agent <selected-agent> --dataset <name@revision> \
  --instructions "Focus on refund decisions. Try a verification step." --json
```

For multiline text or text that is awkward to quote in a shell, prefer a UTF-8
file and pass its path:

```bash
beaker run trigger --integration-id <id> --agent <selected-agent> --dataset <name@revision> \
  --instructions-file ./experiment-instructions.txt --json
```

Use an existing developer-specified file, or write the supplied text to a
temporary file without shell expansion. Do not commit a temporary instruction
file just to launch a run. Use only one of the two flags; both also work with
bare `beaker run`.

Instructions are limited to 8,000 characters. Oversized text is rejected,
not truncated. If the request exceeds the limit, ask the developer to shorten
it rather than silently summarize it. Leading and trailing whitespace are
removed; internal whitespace and line breaks are preserved. Empty or
whitespace-only text means no instructions.

The CLI sends `experiment_instructions` as a top-level API request field,
which the backend saves as `config.experiment_instructions`. Do not place it
inside `--config`, `config_defaults`, `extra`, or `trigger_metadata`. It overrides
any `experiment_instructions` default on the selected integration for this run;
it is not automatically copied into a new experiment.

The Python SDK accepts `experiment_instructions="..."` on both
`BeakerClient.create_optimization_run()` and
`BeakerClient.create_optimization_run_from_config()`. When using the SDK,
keep it separate from the `config` argument.

For a retry after an unanswered submission, preserve both the instructions
and the `--idempotency-key`. Changed instructions require a new submission
key; the backend rejects reusing a key for a different request.

Check `beaker run trigger --help` before relying on these flags.

## Launch config overrides with `--config`

`beaker run trigger --config '<json>'` takes a JSON object of launch-config
overrides. Optional top-level `config_defaults` in `.beaker/beaker.yaml` form
the base and apply to every integration in that file; `--config` overrides them.
Leave the mapping absent unless shared defaults are needed. The merged object
must satisfy the strict server launch contract, which rejects unknown keys with
`422`. Do not confuse this flag with the global `--config-file` option, which
selects the YAML file.

Prefer typed flags whenever one exists. Use `--config` only for launch keys
without a typed flag when the developer explicitly asks for them. For latency
comparisons, follow the rollout concurrency guidance below.
Supported keys include `spend_budget_usd`, `scorer_model`, `max_concurrency`,
`greedy_rollout_concurrency`, `harness_optimization`, `prompts_to_update`, and
`extra` (opaque passthrough to the Integration setup via `SetupRuntime.config`).
Supported non-model `optimization_config` settings can
also be supplied there. With `--optimization-model`, omit
`optimization_config.optimization_models` from `--config` to avoid conflicting
model selections; let the platform choose defaults for settings the developer
has not requested.

```bash
beaker run trigger --integration-id <id> --agent <selected-agent> --dataset <name@revision> \
  --config '{"spend_budget_usd": 5}' --json
```

## Rollout concurrency for model comparisons

Model comparisons default to greedy scheduling for accuracy and fixed shares
for latency. Greedy scheduling lets models and the current setup borrow idle
slots. Fixed shares give each participant a stable concurrency cap.

If the developer asks to measure or compare latency across models, explicitly
set `greedy_rollout_concurrency` to `false` unless they request greedy scheduling.
State the chosen mode before launch. In greedy mode, concurrency shifts as peers
finish, pause, or resume. The resulting load changes on providers, databases,
and sandbox CPU can skew per-case timing.

```bash
beaker run trigger --integration-id <id> --agent <selected-agent> --dataset <name@revision> \
  --optimization-model <provider:model> \
  --config '{"greedy_rollout_concurrency": false}' --json
```

The rollout concurrency setting only controls scheduling. To optimize for
latency rather than only measure it, see
[Latency optimization](#latency-optimization).

Before interpreting timings from an existing comparison, check
`config.greedy_rollout_concurrency` in `beaker run status <run-id> --json`.
If it is `true`, mention that changing load may have affected the results.

## Comparison-model flags

| Flag | Contract |
|---|---|
| `--optimization-model provider:model` | Repeat 1–8 times; values must come from `model list`. Omit to optimize the production system. Requires a configured Integration with model routing wired. |

`--optimization-model` supplies `optimization_config.optimization_models`.
Other supported `optimization_config` settings may be supplied through
`--config`, but do not provide `optimization_models` there at the same time.
The CLI has no `--execution-mode` flag.

For Integration runs, `--test-all-candidates`, `top_k_test_eval`, and
`test_baseline` do not change TEST evaluation. Do not pass these controls;
acceptance by the launch API does not mean they are supported for Integrations.

## Run lifecycle

```bash
# Discover runs.
beaker run list --json
beaker run list --status RUNNING --limit 25 --offset 0 --json

# Check once.
beaker run status <run-id> --json

# Poll for at most 45 seconds.
beaker run status <run-id> --watch --poll-interval 15 --poll-timeout 45 --json

# Cancel atomically.
beaker run cancel <run-id> --json

# End early at a checkpoint, keeping the best validated changes.
beaker run stop <run-id> --json

# Continue after a baseline review pause (when available).
beaker run resume <run-id> --agent <selected-agent>

# Download candidates and evaluation reports.
beaker run pull <run-id> --output-dir .beaker/results/<run-id>
```

Run-list filters include `--status`, `--trigger-reason`, `--limit` from 1
through 100, and non-negative `--offset`.

`run stop` requests a graceful stop. Check `run status` afterward. Use
`--force` only if the developer explicitly asks to stop immediately. The
last validated leader, if any, can still be applied.

`run resume` continues a run paused for baseline review. For comparison
runs, use `--model <provider:model>` to continue one paused model or
`--all` to continue all paused models. Use `run status` when checking the
pause without continuing the run.

## Evaluated cases

```bash
beaker run cases <run-id> --agent <selected-agent> --json
beaker run case <run-id> <case-id> --agent <selected-agent> --json
```

These commands read case evidence for optimization runs launched without
explicit model selection. `cases` defaults to the selected candidate and
sorts worst scores first. Use `--hypothesis <number>` to choose a hypothesis
or to inspect a run with no selected candidate, and `--side base` to read
the candidate it was compared against. Use `--filter regressed` or
`--filter improved` to narrow the list, `--against baseline` to measure
against the original baseline, and `--limit` and `--offset` to page results.

`case` takes an ID from that list and shows the input, expected output,
prediction, differences, scoring checks and any error. Pass the same
`--hypothesis` and `--side` as the list query, and use `--rollout <number>`
to inspect a particular rollout.

## Candidate commands

```bash
beaker candidate download <candidate-id> --agent <selected-agent> --output-dir <new-or-empty-dir>
beaker candidate change-set <candidate-id> --agent <selected-agent>
beaker candidate pull-request <candidate-id> --agent <selected-agent>
```

Use the winning candidate's `id` from `candidates.json` (`is_best: true`).
`download` unpacks the bundle, including `manifest.json`, `changes.json`,
and the `before/` and `after/` trees. `change-set` prints document changes
as JSON. Use `--groups <comma-separated-groups>` to select a document
target or `--output-dir <dir>` to save the JSON.

When available, `pull-request` opens the winner's draft PR or returns the
existing PR URL. It uses the signed-in Beaker account's GitHub connection.
If the CLI says creation is in progress, rerun it to check for the URL.

## Audit, debug, and trace commands

```bash
# Start a dataset & scoring audit (spends credits; confirm before starting).
beaker dataset audit start <name@revision> --agent <selected-agent> \
  [--budget-usd <usd>] [--branch <branch>] [--split train|test] \
  [--no-agent-code] [--instructions "..." | --instructions-file <path>] --json

# Check or watch an audit.
beaker dataset audit status <audit-id> --agent <selected-agent> \
  [--watch --poll-interval 15 --poll-timeout 45] --json

# Read failure analysis and repair instructions for a run.
beaker run debug <run-id> --agent <selected-agent> --json

# Start or retry analysis (when available, spends credits; confirm first).
beaker run debug <run-id> --agent <selected-agent> --request

# Validate and inspect local trace captures.
beaker trace doctor [--path .beaker/traces]
beaker trace inspect <capture-path>
```

Dataset audit findings and proposed edits are reviewed and applied in the Beaker
web app link printed by `dataset audit start`/`status`.

## Status exit codes

| Code | Meaning | Agent action |
|---|---|---|
| `0` | Run completed | Report completion; pull results if requested |
| `1` | Run is terminal but failed or was cancelled | Report status and `error_message` when present |
| `2` | Client, authorization, validation, or lookup error | Diagnose the printed error; do not label the run failed without a run response |
| `3` | Run is still active, or a bounded poll timed out | Continue monitoring only if requested |

JSON polling emits one document: the final response observed during that
invocation. A timeout message may also appear on stderr with exit code `3`.
After launch, immediately tell the developer that repository setup is finished
and the hosted run has started. Name the current state and explain that any
remaining wait is for Beaker's hosted results, not more integration work.
While monitoring, report meaningful state changes without making an active run
sound like unfinished setup.

## Common failures

- **Command or flag is missing:** the installed Beaker CLI predates the usage
  lifecycle. Report that it must be upgraded through the repository's existing
  dependency workflow; do not call the API directly.
- **Not logged in:** run `beaker login`, then retry GitHub branch discovery.
- **Repository is unreadable:** ask the developer or organization owner to
  update the GitHub App installation. Use `$beaker-setup` for connection work.
- **Source is not a GitHub branch (`422`):** the supplied `--ref` is a tag,
  commit SHA, or unknown branch. Select a remote branch returned by `beaker
  github branches`; do not retry with the tag or SHA.
- **No datasets:** stop and use `$beaker-setup`; do not invent or upload
  synthetic optimization data.
- **Missing required evaluation environment variables:** the run fails before
  candidate dispatch. Use `$beaker-setup` to set each declared name with
  `beaker agent env set NAME --value-stdin`, then start a new run.
- **No available models:** comparison-model launch is not ready. Ask the
  developer to configure provider credentials or launch agent optimization
  without `--optimization-model`.
- **Unsupported or unavailable model:** rerun
  `beaker model list --available-only --json` and ask the developer to choose
  from that result.
- **Run remains `PREPARING_BUILD` or `QUEUED`:** report the state and do not
  retrigger.
- **Run is `FAILED`:** report `error_message` and the UI link. Do not edit the
  integration unless the developer asks to diagnose or repair it.
- **Cancellation rejects a terminal run:** report the authoritative terminal
  state; do not retry cancellation in a loop.
