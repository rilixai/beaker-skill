---
name: beaker-setup
description: >-
  Set up or repair a Python repository's Beaker integration for automated LLM and
  AI agent evaluation, benchmarking, tracing, and optimization. Use when the
  developer wants to configure Beaker, repair a broken or incomplete integration,
  or wants to evaluate or benchmark an agent, improve accuracy, optimize prompts,
  code/harness, or documents/playbooks, reduce latency, compare or swap models
  (closed or open-weight), trace or debug agent failures, or audit datasets,
  labels, and scoring on real labeled data. Keep tooling under .beaker and
  preserve production behavior. Do not use to operate an already-working
  integration (use beaker-usage) or for general non-LLM coding tasks.
license: MIT
metadata:
  version: "0.6.13"
  beaker_sdk_version: "0.6.13"
---

# Beaker setup

Turn the repository's real LLM or agent task into a Beaker optimization
integration. Find the application entrypoint, candidate source, model call,
scorer, and labeled data before completing the integration. Finish with a
passing local structural smoke check when real labeled examples are available;
launch remotely only when the developer requests it.

If the developer did not ask for Beaker by name and the target package or
service has no Beaker integration yet, briefly explain how Beaker fits their
goal and get their agreement before running `beaker init`, installing
`beaker-sdk`, creating an agent, uploading datasets, or pushing a branch.

## Load the installed skill first

When asked to install or update this skill, finish that command before loading
and following the newly installed copy; never install and load in parallel. If
this session loaded an older copy before replacement, reload the skill or start
a fresh session instead of continuing with stale instructions.

## Version check

This skill (0.6.13) is written for beaker-sdk 0.6.13. The skill and the SDK are
released in lockstep with the same version number, so any difference between
them means one side is stale. Before the happy path, run `beaker --version`
(or `uvx --from 'beaker-sdk>=0.6.13' beaker --version` while Beaker is not yet
installed in the project). If the installed CLI is older than 0.6.13, or does
not recognize `--version`, upgrade `beaker-sdk` through the project's
development-dependency workflow before continuing; older CLIs may lack commands
or flags this skill relies on. If the CLI is newer than 0.6.13, this skill is
stale: run `npx skills update beaker-setup` and `npx skills update
beaker-usage`, then reload the skill as described above. Do not work around a
mismatch by guessing at CLI behavior.

## Happy path

Follow this order. The rest of this skill and `references/` are constraints and recovery.

1. Run `beaker auth status` (`beaker login` only if it fails), then `beaker agent list --json`. Use `uvx --from beaker-sdk beaker ...` until `beaker-sdk` is installed in the project.
2. Identify the package or service being optimized, not the Git root: in a monorepo that is the directory holding the task's own `pyproject.toml`.
3. Select that project's existing Beaker config, or enter the project root and run `beaker init`.
4. Check `integrations.<id>.source_dir` right away: it must be the project's Git-root-relative directory (e.g. `services/invoices`), and `"."` only when the project is the Git root. Fix it immediately if it disagrees.
5. Install the `beaker-sdk` dependency command `beaker init` printed, in the project's development/tooling dependency group.
6. After initial discovery, batch all currently known unresolved decisions together (metric to optimize, labeled-data source, dataset size, agent name, judge model, required credentials). Batching is best effort — do not wait for exhaustive discovery; ask later decisions as they arise and keep doing independent discovery and implementation while the developer responds.
7. Replace every `TODO(beaker)` in the integration and wire the real model call.
8. Run `beaker agent setup "<Agent Name>"` (add `--integration-id <id>` when the config has several integrations). Setup records the agent key in `integrations.<id>.agent_key`. A name the developer supplied is approval; do not ask again.
9. Relay newly discovered GitHub, labeled-data, and credential actions verbatim as soon as `beaker onboarding status` reports them; ask the developer to begin immediately while you continue independent work.
10. Upload or select the labeled dataset, retain its immutable `name@revision` or artifact id, pass that same selector explicitly to smoke and launch, confirm hosted env values with `beaker agent env check`, and validate with `beaker run smoke --strict`. Do not commit an org-specific dataset selector to YAML by default.
11. Commit and push once, after config and dataset are final, to `beaker/<YYYYMMDD-HHMM>-<agent-name>`.
12. Run `beaker agent build` to build the pushed commit's image and wait (can take several minutes; if it times out or exits 3, run it again to rejoin). On Failed, run `beaker agent build-status`, fix what its error and build log show, push to the same branch, and build again until Ready.
13. Launch the first hosted run with `beaker run trigger` only when the developer asks. Pass `--eval` when they asked for an evaluation-only or baseline benchmark run (scores the unchanged setup without optimizing; requires a test-only dataset with no train rows). Do not pass `--optimization-model` unless they explicitly asked to compare models. Pass `--single-rollout` when the agent and scorer are deterministic (no LLM call affects the score). As soon as it starts, tell the developer setup is finished, name the run state, and make clear remaining wait is for the hosted run.
14. Run `beaker onboarding status` after each completed step above (never after read-only probes).

## Onboarding loop

`beaker onboarding status` is the loop-control command for setup (details in
[cli-and-hosted-operations.md](references/cli-and-hosted-operations.md#onboarding-loop)):

- Complete repository and agent discovery in **Start safely** first; status
  searches upward from `cwd` and does not discover nested configs below Git root.
- Run it after each completed step (`init`, dependency install, meaningful
  integration edit, `agent setup`, push, build, dataset selection, smoke,
  trigger) and follow its single returned `next.action`. Never ask the developer
  what to do next before consulting it.
- Relay only newly discovered `blocked_on_developer` items verbatim, batching
  them and continuing independent agent-owned work in parallel. Complete
  `dataset_available` and `required_env_configured` before `integration_pushed`;
  wait once no earlier agent work remains. `integration_built` follows the push
  and is the final blocking agent-owned step (`beaker agent build` must reach
  Ready for the pushed commit).
- An `unknown` step never means the developer must act. Stop and wait only when
  `next` itself is developer-owned; finish when `next.id` is `null`.
- Communicate in plain English, concise and free of internal jargon.
- Tracing is optional and advisory: make a best effort to wire and commit it
  with the integration, but never let it block `integration_pushed`.

## Commit and push the integration yourself

`integration_pushed` is agent-owned: commit and push once without asking for
confirmation (unless the developer disallowed autonomous actions) to
`beaker/<YYYYMMDD-HHMM>-<agent-name>`:

```bash
git checkout -b beaker/$(date +%Y%m%d-%H%M)-<agent-name>
git status --short
git add -- "<selected-config>" "<integration-and-helper-files>" \
  "<dependency-and-lock-files>" "<intentional-tracing-files>"
git diff --cached --name-only
git commit -m "Add Beaker integration"
git archive --format=tar.gz HEAD | wc -c          # must stay under 104857600
git ls-tree -r -l HEAD | sort -k4 -n | tail -20   # largest tracked files
git push -u origin HEAD
```

Stage only intentional integration files (config, target, `.beaker/.gitignore`,
dependency/lockfiles, deliberate tracing/seam); never stage secrets or whole
directories. Never push to `main`/`master`/default branch or open a PR unless
asked. Report the branch you pushed. If the archive exceeds 100 MB compressed
(512 MB uncompressed, or 64 MB per file) or you are retrying on a branch <1 hour
old, follow
[Integration branch and archive size](references/validation-and-handoff.md#integration-branch-and-archive-size).

## Isolation, tests, and CI

Treat Beaker as development/evaluation tooling, not an application runtime:

- Keep all Beaker-owned files under the selected project's `.beaker/`. Keep
  Beaker in development/tooling dependencies when supported.
- Leave existing datasets where they live; stage any JSONL conversions in an OS
  temp dir, upload, and clean up — never save generated datasets in the repo.
- Never import or initialize Beaker from production entrypoints or route normal
  traffic through Beaker. Before changing application code, explain why `.beaker/`
  helpers are insufficient; do not refactor production code for Beaker, and add
  only a minimal optional seam with unchanged defaults (except narrowly scoped
  `current_trace()` wiring).
- **No tests, no test-suite runs, no CI/CD automation:** never create or edit
  test files, fixtures, snapshots, CI workflows, pre-commit hooks, or
  `Makefile`/script targets for Beaker, and do not run the repo's test suite
  during onboarding (existing linters/formatters on changed files are fine;
  read existing tests as read-only evidence). If the developer explicitly asks
  for a test or pipeline job, build only what they asked for. Smoke and hosted
  runs are the validation path.

## Start safely and reuse existing integrations

1. Find the Git root and GitHub `owner/name`. Run `beaker auth status` and
   `beaker agent list --json` (via `uvx --from beaker-sdk` until installed).
2. Filter agents to an exact `github_repository` match. If one matches the task,
   use its `beaker_config_path` and enter its `integrations.<id>.source_dir`. If
   several match, ask which target to use.
3. **Reuse shipped integrations (never overwrite):** never overwrite an existing
   integration or populated config — fill an incomplete integration instead. If
   `.beaker/` already holds a working integration (e.g. a cookbook fork), reuse
   it unless asked otherwise (no `beaker init`, no rewrite, no PR). `onboarding
   status` only accepts an agent bound to this checkout's `origin` (or sole
   GitHub remote) with matching `beaker_config_path`; run
   `beaker agent setup "<New Agent Name>" --repo <owner/name>` if the shipped
   `agent_key` points to another repo, then select the dataset, smoke, push only
   what `onboarding status` asks for, and launch.
4. **New setup:** if no config applies, inspect the repo (`pyproject.toml`,
   prompts, model/agent calls, evals, labeled fixtures), enter the target
   project root, and run `beaker init --print` then `beaker init` (use global
   `--config-file` / `BEAKER_CONFIG_FILE` only if the developer wants a custom
   path, and `--agent-key`, `--target`, `--integration-id` for explicit values;
   pass `--target path/to/integration.py` or `--target module:attribute` to
   register an Integration outside the default file — `init` does not scan the
   repo). Install the printed dev dependency.
5. Keep `--integration-id <id>` consistent across `agent setup`, `onboarding
   status`, `agent env check`, `run smoke`, and `run trigger` (`default_integration`
   applies when omitted). `source_dir` is always Git-root-relative;
   `package_import_root` is relative to `source_dir`.

Read [cli-and-hosted-operations.md](references/cli-and-hosted-operations.md) for
monorepo paths, the Beaker YAML preflight, and `experiment_instructions` /
`dataset_audit_instructions` guidance (leave both absent unless they add
non-obvious guidance).

## Implement the real integration

Export a module-level `integration = Integration(...)` under `.beaker/` with
`targets`, a `run_setup` class, and async `run_case` and `score_case` callables:

- **`run_setup.row_model` & `load_cases(row, *, runtime)`:** declare the real
  typed dataset row; yield `Case(id=..., input=..., expected=...)` with unique
  IDs. Stage input files via `runtime.case_files_dir(case_id)` and `CaseFile`
  (candidates can read every file in `Case.files` — keep answer keys and hidden
  checks scorer-only). Open setup clients in async context manager
  `prepare_run(*, runtime)`; setup state does not transfer to `run_case`.
- **`run_case(*, case_input, runtime)`:** call the real candidate application
  and return compact JSON `CaseResult(output=..., output_kind=...)`. Let fatal
  errors propagate (use `RetryableCaseError` only when retries may succeed);
  classify harness-caught errors before returning `CaseResult`. Time only the
  application call in `CaseResult.context["beaker_rollout_duration_ms"]` using
  `asyncio.get_running_loop().time()`.
- **`score_case(*, case, result, case_files_dir)`:** return
  `CaseScore(objective=..., field_scores=..., checks=...)` with passing and
  failing checks. A single clearly established metric needs no confirmation; ask
  which metric/weights to optimize when multiple are plausible, while continuing
  independent wiring. Never invent labeled data.
- **Concurrency:** Beaker runs cases concurrently in one evaluator process.
  Check for process-global mutable state; if present, isolate each case in a
  fresh subprocess under `.beaker/` instead of adding a global lock or
  `max_concurrency: 1`.
- **Editable surface (`targets`):** use `targets=repository()` (or narrowed
  paths relative to `source_dir`) for code/prompt optimization,
  `targets=documents(groups=(...))` for runtime document stores, or both only
  when one candidate must change both together. Preserve the declared editable
  surface; never change it just to enable a run. Use
  `Integration(open_candidate=...)` for per-candidate shared setup. Never move
  scoring policy out of `.beaker/`.

Read [datasets-and-integration.md](references/datasets-and-integration.md) for
typed rows, error classification, timing, concurrency/subprocess checklists,
document targets, and executable examples.

## Route models and trace without changing production defaults

Keep model routing inside `.beaker/` and preserve existing application defaults
when `runtime.model` is absent. Prefer automatic hosted provider routing with
Beaker platform keys, then explicit gateway (`inference_target(runtime)` when
`runtime.model` is set), and customer credentials only as a last resort or
explicit choice. Leave OpenAI, Anthropic, Google/Gemini, OpenRouter, and
TypeSafe keys out of `integrations.<id>.required_env`. Wire a narrow optional
model/client override during setup when one exists so later comparisons work
without a rewrite.

Read [model-routing-and-tracing.md](references/model-routing-and-tracing.md) for
model injection, LLM-as-a-judge (`scoring_inference_target()` + fixed
`scorer_model`), client-type preservation, and candidate workflow tracing.

## Connect hosted access and validate

1. **GitHub App:** run `beaker github status --repo <owner/name>` first (read-only).
   If missing, ask the developer to run `beaker github connect --repo <owner/name>`
   (it opens the browser and polls — relay the URL verbatim and never kill,
   background, or loop-retry it).
2. **Select/create agent:** run `beaker agent setup "<Agent Name>"` (add
   `--repo <owner/name>` only when associating a repo — note `--repo` implicitly
   triggers the browser-blocking GitHub connect flow if the App is not yet
   installed; confirm new names first, never invent a generic repo-named agent).
   Treat the selected agent as the direct owner of its runs and history; create
   another agent only for a confirmed, distinct optimization target. Tell the
   developer which agent was selected before uploading data or launching.
3. **Hosted credentials:** `beaker agent setup` records the agent in
   `beaker.yaml` but does not provision runtime secrets (runtime API keys come
   from Settings -> Credentials -> API keys, e.g. `$BEAKER_API_KEY` for
   developer-owned CI; local provider/customer secrets may still live in
   `.beaker/.env`). Declare non-optional env var names in
   `integrations.<id>.required_env` (names only, never values; local
   `.beaker/.env` is not hosted) and verify with:

   ```bash
   beaker agent env check --integration-id <id> --agent <selected-agent>
   ```

4. **Structural smoke (only with real labeled examples):**

   ```bash
   # Local dataset on disk:
   beaker run smoke --strict --integration-id <id> --config '{"local_dataset_path":"<dataset-dir>"}'
   # Hosted immutable dataset revision or artifact id (do not pass both):
   beaker run smoke --strict --integration-id <id> --agent <selected-agent> --dataset <name@revision>
   ```

   Smoke validates rows, `prepare_run()`, `load_cases()`, file attachments, and
   document materialization; it never calls `run_case()` or `score_case()`.
   When tracing applies, verify with `beaker trace instrument --check`, a local
   capture of `run_case`, `beaker trace doctor --require-model-calls`, and
   `beaker trace inspect` (best effort; never block the push on a tracing warning).

Read [validation-and-handoff.md](references/validation-and-handoff.md) for
file-backed attachment assertions and `Case.files` leakage rules, parallel
hazard checks, the completion checklist, and the final handoff report.

## Non-negotiable rules

- **Real data only:** never invent labeled examples or scores; never commit
  generated JSONL datasets or org-specific `dataset_ref`/`dataset_id` to YAML
  by default; never use Beaker S3 URIs as dataset selectors.
- **Explicit choices:** never silently pick among multiple plausible tasks or
  metrics, never guess an agent name or `--installation-id`, and never trigger
  a hosted run without an explicit developer request.
- **Terminology:** call the named target the **Beaker agent** and the run type
  **agent optimization**; do not use "the agent" for both.
- **Loop & autonomy:** always consult `beaker onboarding status` before asking
  what to do next; treat `beaker dataset upload` and `beaker agent env ...` as
  authorized partner operations once preconditions are met; commit and push
  `integration_pushed` yourself to `beaker/<YYYYMMDD-HHMM>-<agent-name>` (never
  default branch) without asking unless autonomous actions were disallowed.
- **Isolation:** keep Beaker under `.beaker/` and in dev dependencies; add no
  tests, test-suite runs, or CI/CD automation unless explicitly requested; never
  write secrets outside `.beaker/.env` (use `--value-stdin` for hosted secrets).
- **Clients, judges & tracing:** never wrap clients in transparent proxies,
  `__getattr__` forwarders, or ad-hoc monkeypatches (only Beaker's built-in
  `openai.instrument(client)` / `anthropic.instrument(client)` adapters, which
  replace request methods on the instance while keeping its type, or
  framework-specific type-preserving adapters that pass the app's type check);
  if a framework adapter already records a model call, don't trace that call
  again with an SDK adapter or `trace.model_call(...)` (with tool-only adapters
  such as `verifiers`, keep a separate mechanism for model tracing);
  keep tracing wiring in `.beaker/` first (or pass an optional client/callbacks
  arg to the app factory without importing Beaker — ask the user before
  importing Beaker into app code); scope tracing to
  the candidate workflow inside `run_case`, never the scorer/judge; use
  `scoring_inference_target()` + approved fixed `scorer_model` for LLM judges,
  and omit both for deterministic scorers.
- **Launch & web research:** omit `--optimization-model` unless comparing
  models; never pass `--test-all-candidates` (unsupported on Integration runs)
  or tags/SHAs to `--ref` (remote branches only); keep `allow_web_research` off
  by default and never enable it when answers/benchmarks exist online.
