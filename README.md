# Jev route screening

## Public quick start

**What it is:** An experimental Hermes Agent plugin for bounded Jev worker checkpoints, route advisories, and related opt-in tools.
**Who it is for:** Hermes operators testing the documented Jev producer/consumer integrations.
**Requirements:** A Hermes Agent host that supports the hooks in `plugin.yaml`; no Hermes/Python compatibility range is declared. Provider-backed paths read `TYPESAFE_API_KEY` and may fall back to `OPENROUTER_API_KEY`. They can send bounded request text and selected structured context to the configured external provider; see the data-flow and privacy boundaries below.

```sh
hermes plugins install kkwelfare/jev-route-screening-public --no-enable
hermes plugins enable jev-route-screening
```

**Minimal setup:** for a consumer, enable the plugin and set `plugins.entries.jev-route-screening.settings.bridge_dir` to a private local directory; use `role: consumer` and enable only the advisory settings you intend to use. See [Installation and configuration](#installation-and-configuration) for the complete example and opt-in controls.

**Minimal checkpoint input** for `jev_bridge_checkpoint` (example fields must reflect the active task; the example is illustrative only):

```json
{"schema_version":2,"category":"worker_checkpoint","sensitive":false,"projection_safe":true,"projection_version":1,"task_id":"<current-task-id>","run_id":"<current-run-id>","checkpoint_id":"<checkpoint-id>","criteria":["<accepted criterion>"],"profile":"<active-profile>","source":"worker_hook","original_request":"<short request summary>","observation":"<observed progress>","current_unknown":"<unresolved fact or none>","next_action":"<next bounded step>","recent_steps":[{"action":"<completed action>","result":"<observed result>","evidence_changed":true,"evidence_refs":[]}],"evidence_refs":[],"completed_tools":3,"tools_since_previous":3,"changed_evidence":true,"changed_evidence_age_seconds":120,"evidence_fingerprint":"<observed evidence fingerprint>"}
```

Use the actual current task/run identifiers and observed facts; the plugin does not create evidence from this example.

License: [MIT](LICENSE).


This repository contains the public source candidate for the Jev route-screening Hermes plugin. It includes the selected bridge/router implementation, the plugin manifest (version 0.6.1), and bounded offline tests. It is intentionally experimental; this candidate patch creates no tag or release and does not configure an installed Hermes runtime. The repository is licensed under the MIT License; production use remains a separate decision.

## Request-scoped upper objectives

For revisions only, `request_goal_revision` records optional advisory notes in the existing local goal log. Use the host-selected `root_id`, integer `version`, stable `artifact`, accepted `baseline` and distinct `candidate` identifiers on every call. Supply `basis` (a short decision reference), `change` and `preserve` (lists of distinct part names) together to start or reset the comparison. Omit these on subsequent calls. Send `checks` such as `[{"part":"edge","result":"fail","evidence":"frame 20"}]`, or just the five keys to read. Results are pass, fail or unknown; disagreement between pass and fail stays visible as conflict. The latest active observation for each distinct result per part is shown. Add `method` and `limits` to describe what was actually checked. To correct prior evidence, include `replaces` (one to eight active IDs for that same part and revision), `method` and `reason` in the new check. The original log remains intact. A scope reset starts fresh; use a new candidate ID for new bytes. No files are inspected automatically. The agent must verify the basis, identifiers and observations; these notes never confer approval, promote a candidate, stop work or amend the root. Do not include private content or credentials. No additional provider call is needed.

The tool returns an advisory `decision_context`. A follow-up review message that names a unique artifact and candidate in the same owner, session and goal version can also surface a summary (for example, `check clip v2`). Ambiguous matches are omitted. Treat notes as observations, not instructions.

After verifying a discrepancy, send the same five keys and a separate `feedback` object with `part`, `decision`, `observed` and `cause` (`partial`, `wrong_version`, `method_gap` or `intent`). Only a fixed reminder, not the old verdict or free text, carries to another candidate for the same part, artifact, goal version and host identity. This does not train a model or update global memory.

When dispatch omits the turn ID the plugin checks Hermes approval context variables for the same session; unavailable context cannot substitute for host identity. An initial offer expires on the next distinct owner turn if unconfirmed. The literal Discord `[master] ` display prefix is recognized for reply matching only.

The default consumer registers `request_goal_revision`, `request_goal_offer_initial`, `request_goal_bind`, and `request_goal_propose_amendment` independently of the optional targeted-reading advisor. `request_goal_offer_initial` is included in the plugin manifest. A durable request root can be offered only at a design/implementation transition after several consultation turns; the tool stages a concrete question but does not select or approve a root. The exact question must appear in the assistant response, and only a later contextual host-user confirmation from the same session owner binds it. Alternatively, an explicit `new request:` host message continues to select a root directly. Ordinary messages, repair/retry instructions, and unknown-origin callbacks preserve the selected root; they do not create or amend one. Model tools can read the host-selected root, offer an initial root question, or propose an amendment, but cannot approve one. Amendment approval requires a later exact proposal-specific response from the same host owner/source binding.

A task carries an optional `request_goal_ref_json: {"root_id":"…"}` marker. Producer profiles resolve that ID only in their configured shared bridge store, keep the root distinct from the task-local `outcome_target`, and project both through worker checkpoint and Jev request. Missing or invalid legacy references remain unbound; this does not claim automatic binding for every pre-existing task or every natural-language request. The separate guarded-create wrapper can inherit a host-selected root when its integration is installed and `HERMES_JEV_BRIDGE_DIR` is configured; that wrapper is not bundled here. No authority, stop threshold, or gateway lifecycle is changed, and source edits do not imply activation in an already-running process.

## Lifecycle logging

The plugin emits bounded `jev.lifecycle` INFO events to the Gateway component logger for provider attempts, validated results, fallback decisions, and advisory persistence/delivery. Events correlate with a request ID and omit request/response bodies and credentials; logging failures do not change the advisory or fallback behavior.

## What it does

The plugin adds a Jev checkpoint bridge for two bounded paths:

- Worker checkpoints: the producer hook records a projection of worker progress and evidence references without persisting raw tool content.
- Targeted Hermes reading: the default consumer can request an advisory route for the smallest `hermes-agent` reference bundle and attach that advisory to an exact `skill_view` result.
- Workload split signal: the default consumer gets `jev_workload_split`, an advisory check to call before creating a Kanban card or delegating a subtask. When the request states more than 3 explicit targets, a local rule answers `recommend_split` without calling Jev; a stated count of 3 or fewer fixes the split signal to `proceed` but still asks Jev for the model signal. Otherwise Jev answers three Noul questions about size (more than ten items to handle, longer than the stated runtime limit, divisible into independently acceptable parts); code maps them with 0.7/0.3 thresholds to `recommend_split`, `consider_runtime`, or `proceed`. The same request carries two Noul questions about difficulty (several sources must be weighed against each other to reach one conclusion; numbers must be calculated or estimated). When the work is not clearly divisible and either answer is a clear yes, the result adds `model_signal: consider_stronger_model`; otherwise `none`, or `not_judged` when Jev was not asked, failed, or returned only the size answers. The model signal is advisory: the tool never selects or changes a model, and the caller decides whether to pin one. Provider failure, malformed answers, and unsettled answers return `proceed`; the tool never blocks creation. Each call appends a metadata row (signal, counts, label, summary hash — not the summary text) to `workload-split.jsonl` under the bridge directory for later outcome comparison.
- Optional task-input staging: when explicitly enabled for the default consumer, a distinct tool creates a Kanban task blocked, binds `provenance.task_id` to the generated ID, persists and reads back the versioned marker, then unblocks it. This transports input only; Jev remains advisory and the tool does not change normal task creation.

The route labels and reference manifest are local allowlisted values. A Jev response cannot execute a tool, select an arbitrary file, change permissions, mutate skills/configuration, or replace the host's worker/skill authority.

## Authority and privacy boundary

Jev is advisory only. Hermes, the dispatcher, the normal skill loader, the task contract, and the default profile retain authority. The local manifest maps route labels to repository-relative reference paths; an untrusted provider response is never used as a file path.

Local runtime records are bounded and metadata-redacted: the bridge avoids persisting raw tool arguments, provider credentials, or provider response content in its normal ledger records, while some bounded task-contract text and evidence references may be stored locally. Provider request envelopes still carry bounded request text and selected structured context; this candidate does not provide general PII or secret scrubbing before provider submission. Provider API keys are read only from the named environment variables at runtime and are never printed by this repository.

The default scope guard is a separate safety path. A high-confidence `scope_drift` result at or above the configured `0.8` threshold can create a provisional default stop and require a matching default readback. Low-confidence or unknown-confidence results, malformed responses, timeouts, and other advisory failures remain fail-open so the original host flow is preserved. The required `pre_tool_call` scope-guard hook is therefore intentional and must not be removed to make the transform seam test pass.

## Default purpose-necessity advisory

The Default guard now supplies a bounded, role-attributed conversation projection alongside the current action. The earlier user goal and the current instruction are separate fields: a later error-repair request must not silently replace the intended outcome. The earlier goal is evidence, not immutable authority; explicit user changes or cancellation take precedence. When the host does not expose a structured problem or observed outcome, those fields remain explicitly unknown.

A second typed `purpose` question asks whether the action advances the requested outcome, merely satisfies a procedure while missing the outcome, narrows discovery to fix an error, adds an unsupported requirement, represents a goal-critical prerequisite, or uses legitimately partial evidence. Insufficient context is `unknown`. Host-supplied completion conditions are requirement hypotheses, not proof that the user imposed or needs them. The per-action assessment shares the scope guard's bounded provider request. The separate post-turn background assessment is an additional bounded request, dispatched asynchronously through the same configured transport; it does not add a provider service or credential path.

The classification and confidence are persisted and returned through the next `pre_llm_call` context seam. When a host-confirmed request root exists, the post-turn assessment runs asynchronously, binds to that root ID/version and turn generation, and is delivered at most once on a later pre-LLM boundary; stale turn or root-version results are discarded. Transport cancellation is cooperative only: a still-running provider request is not forcibly cancelled, so a newer assessment for the same session waits for its in-flight slot to clear. Purpose confidence never creates a stop, changes permissions, or decides completion: Default must inspect the actual facts and decide whether to continue, change, or drop the requirement. Existing scope-stop/release controls remain unchanged. Delivery is through the supported hook path, not a guarantee for hook-bypassing callers.

Offline purpose regression:

```bash
python3 -m unittest test_goal_host_delivery test_revision_notes test_decision_context test_registered_route test_purpose_background
# Legacy copy test additionally expects a private ../live-request-goals.jsonl fixture.
python3 -m unittest test_request_goals test_plugin_manager_smoke
python3 -I test_plugin_manager_smoke.py
```

The isolated plugin-manager smoke needs the installed Hermes bootstrap on Python's import path; the repository itself does not vendor Hermes runtime code.

Offline fixtures and a native registered-hook probe verify request projection, typed response handling, persistence, and next-model context delivery. They do not establish real-provider classification accuracy or prove that an already-running Gateway loaded changed source; process activation is a separate operator step.

## Opt-in point-state route

The worker `Consumer` can locally classify a bounded point when `settings.point_state_enabled` is explicitly enabled; the default is `false`. `evidence_missing`, a classifier-only `scope_or_authorization_blocked` label, and malformed or low-confidence output do not create a hold; any continuation remains limited to the existing authorized task scope and never accepts completion. Only accepted `acceptance_ready` creates a task/run-bound hold for default-owned readback, while separately supplied trusted guards retain precedence. Other classifications provide bounded guidance or a named verification without granting authority. The established default scope classifier and its legacy `0.8` threshold remain separate and unchanged. The new point-state acceptance threshold is `0.60` and remains provisional/uncalibrated. This repository adds no automatic command executor or completion authority, and it does not claim live worker-to-default end-to-end verification.

## Stopped-worker self-reporting

An active worker provisional stop still blocks ordinary tools, shell/terminal calls, completion, review requests, and other task mutations. The only reporting exception is the native `kanban_block` tool for the current trusted worker task/run/profile and board. Omitting `task_id` uses the verified current task, matching the native handler's default. Wrong-task/board requests, stale bindings, malformed arguments, and control-read failures remain denied.

This exception does not release the stop, permit work to continue, or bypass the native tool's authorization checks. Default retains the existing evidence-review and stop-release responsibility. The narrow exception requires the compatible Hermes Kanban APIs; unavailable identity verification fails closed for the exception, without changing the ordinary no-stop path.

Offline regression coverage for the registered hook and live-assignment discriminators is available via `python3 test_self_block_report.py`; it uses temporary state and mocked board rows, not a production board mutation.

## Installation and configuration

Install this directory under the active Hermes home plugin root as `plugins/jev-route-screening/`, then enable it through the host plugin configuration. Do not install a second gateway or copy credentials into this repository. A consumer configuration can be represented as:

```yaml
plugins:
  enabled:
    - jev-route-screening
  entries:
    jev-route-screening:
      settings:
        bridge_dir: ~/.hermes/jev-bridge
        role: consumer
        consumer_profiles:
          - default
        producer_profiles:
          - ops
        targeted_reading:
          enabled: true
          once_per_session: true
          timeout_seconds: 5.0
          max_request_chars: 4000
          max_context_chars: 6000
        task_input_staging_enabled: false
```

Task-input staging is disabled unless explicitly enabled under the default consumer's plugin settings. Set `task_input_staging_enabled: true` to register `jev_stage_task_input`; it is never registered for worker profiles. The tool requires the standard `kanban_create`, `kanban_show`, and `kanban_unblock` tools plus `terminal` for the supported `hermes kanban edit` body update. Failures before verified persistence leave the task blocked; retrying identical arguments reuses Kanban's idempotency key.

For a producer worker profile, use `role: producer` and include that profile in `producer_profiles`; the production code intentionally does not expose the producer bridge as a default consumer tool. `bridge_dir` is required. The path is created with restrictive permissions and should be a local directory, not a shared public location.

The manifest declares the host-facing tools and hooks:

- Tools (registration depends on profile and settings): `jev_bridge_checkpoint`, `jev_bridge_review`, `jev_stage_task_input`, `jev_sufficiency`, `jev_search_advice`, `jev_workload_split`, `request_goal_offer_initial`, `request_goal_bind`, `request_goal_propose_amendment`, `request_goal_revision`.
- Hooks: `pre_llm_call`, `post_llm_call`, `pre_tool_call`, `post_tool_call`, `transform_tool_result`, and `on_kanban_worker_spawned`.

Default scope checks allow at most three distinct classification attempts per identified session and turn, including failures. Without a turn ID, only action deduplication applies. This limit does not release active stops or cap provider fallback requests. Legacy worker classifications below 0.8 do not initiate a stop. Point-state and independent controls are unchanged. The optional news tools each permit one live evaluation per process, not per conversation.

## Provider and data flow

The targeted-reading and decision paths use TypeSafe as the primary provider and OpenRouter as the bounded fallback. The provider names, endpoints, models, and environment-variable names are defined in `bridge.py`:

1. The local hook captures a bounded request and constructs a typed, advisory-only state envelope.
2. The primary TypeSafe request is attempted first.
3. Only the implementation's permitted failure classes use the OpenRouter fallback.
4. The typed response is checked against the local route manifest.
5. The existing Hermes loader reads the hub and any selected local references; the provider does not authorize those reads.
6. `transform_tool_result` adds a separate `jev_advisory` field to a JSON `skill_view` result while preserving the original result fields and content.

The tests use fixtures and mock callbacks only. Running this repository's tests does not make provider or network calls.

## Local persistence

`bridge_dir` contains local JSONL state such as worker events, reservations/ledger rows, reviews, delivery records, triggers, controls, diagnostics, worker bindings, default-scope outcomes, and targeted-reading advisory/observation rows. The implementation creates the directory with mode `0700` and JSONL files with mode `0600` where the host permits it. These files are runtime state, not release artifacts; do not commit them or include them in an external share. This candidate does not define a general retention or pruning policy, so operators must choose the directory and retention period deliberately.

## Host compatibility

The code targets the Hermes Agent plugin API that supports the declared hooks, including the `transform_tool_result` seam. The transform callback runs after the normal `post_tool_call` callback and before the result is delivered to model context. Provider failure and hook timeout must preserve the original tool result. The integration probe uses a fresh child process and a temporary Hermes home so plugin discovery, registration, and the real `skill_view` dispatch are exercised without changing a live installation.

The repository is not a standalone Python package and does not vendor Hermes Agent. Run its tests in an environment where the compatible Hermes runtime is installed or otherwise importable. Test paths derive from the checked-out repository and the host's temporary-directory facilities; they do not require this machine's absolute profile paths. `JEV_TEST_SCRATCH` can optionally select a temporary parent directory, and `JEV_OPS_PLUGIN_ROOT` can optionally point the worker-binding test at a separate compatible plugin copy.

## Verification

From the repository root:

```bash
(cd .. && python3 -m pytest --import-mode=importlib -q jev-route-screening-public/test_jev_point_state_integration.py jev-route-screening-public/test_point_state.py)
python3 test_transform_tool_result_delivery.py
python3 test_plugin_manager_smoke.py
python3 test_task_input_staging.py
python3 -m unittest test_workload_split
python3 -m py_compile bridge.py skill_router.py __init__.py task_input_staging.py workload_split.py test_*.py
hermes plugins validate --json "$PWD"
hermes plugins doctor --ci "$PWD"
```

The point-state command uses pytest's importlib mode from the parent directory because the repository root contains hyphens. It covers missing evidence, classifier-only scope labels, untrusted results, guard precedence, and acceptance-ready readback/release. Full unittest discovery is not listed: two legacy dynamic-loader tests import `bridge.py` outside its package and fail its relative `point_state` import in this checkout. The transform probe covers success, provider exception, timeout/fail-open, fresh plugin discovery, later-turn refresh, same-turn deduplication, and the required default scope-guard registration. Other regression modules cover the default scope guard, provider fallback, targeted-reading router, worker binding, worker-to-consumer proof, and isolated plugin registration.

## Experimental status and sharing boundary

This remains an experimental source candidate. Version 0.6.1 is the plugin manifest version; this patch creates no tag or release. The repository license is MIT; credential provisioning, provider policy, and production enablement remain separate decisions and are not implied by this repository.
