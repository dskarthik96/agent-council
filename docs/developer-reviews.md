# Review a change before merging

Install or upgrade with `python -m pip install "agent-council-cli[mcp,tui]==2.7.0rc1"`. Run `agent-council --version` and check for 2.7.0rc1.

Start with a tracked change or a plan in a UTF-8 file. These commands work without credentials and make no model calls.

```sh
agent-council review --show-input
agent-council review --staged --json
agent-council review src/ tests/ --show-input
git diff --no-ext-diff --no-textconv -- src/ | agent-council review --stdin
agent-council plan PLAN.md
printf 'Deploy on Friday. Verify error rates.\n' | agent-council plan - --show-input
```

The last example flags a missing rollback keyword. The check is a reminder to consider recovery. It cannot establish whether the plan is safe.

## Review a committed branch (v2.7.0rc1)

```sh
agent-council setup --check
agent-council review --base main --show-input
agent-council review --base origin/main --risk high src/
agent-council review --commit HEAD
agent-council review --base main --file-by-file --max-tokens 3000 --json
```

`--base REF` resolves a local ref and compares its merge base with HEAD to HEAD. It leaves out later changes on the base branch and uncommitted work. Fetch the ref yourself if missing. `--commit REV` compares a commit with its first parent or the empty tree for a root commit. Select only one of base, commit, staged or stdin. Paths are literal and relative to your current directory. Plain review still inspects tracked changes against HEAD.

Git previews omit common lockfiles, node_modules, minified assets and selected generated suffixes before loading patch bodies. The [exact list](../agent_council/git_review.py) is deliberately narrow. Review the omissions. Dependency changes can matter. Include them with `--include-generated` and a path. This never relaxes sensitive-file filtering. Stdin remains a bounded raw patch.

**Large reviews.** Use `--file-by-file` for up to 100 eligible files. Every file gets an independent review, so cross-file effects may be missed. Each patch must fit the byte and line limits. Oversized or unsupported files are reported and cause nonzero exit. A detected credential blocks dispatch for the entire batch. A fatal provider error stops further calls. Input inventories are limited to 100,000 bytes. Narrow the path if needed.

Preview first. Check aggregate limits before adding `--live` or `--local`. An explicit `--max-tokens` is divided equally across eligible files and the remainder left unused. Without it, each file uses its own profile ceiling. Input charges remain separate. For `--via`, preview with `--dry-run`. Removing that flag launches one client review per eligible file. The client controls cost and call count.

Citations still use numbered evidence. For a matched unified-diff hunk line, `locations` maps its label to a path, line number and side. Removed lines refer to the old file. Context and additions refer to the new file. Headers have no inferred source coordinate. Batch JSON groups results by path under `files`. A matched citation is not proof of correctness.

## From a review to a regression test

The [payment retry walkthrough](payment-retries.md) follows a proposed checkout change through a plan review, a decision tree and a coding task. In v2.7.0rc1, save a live Council result with `--json`, then use `agent-council decision review.json --view handoff --markdown` to create the checklist offline. A preview contains no recommendation.

## Reading the preview

With the bundled configuration, the stdin example above selects the executor and critic. A standard lean review allows three model calls and up to 1,100 generated tokens. The preview itself uses zero model calls. Add `--json` to inspect `checks`, `excluded` and `max_output_tokens` from a script.

If the diff is empty, stage a new file or edit a tracked file. If the input is too large, pass a path such as `agent-council review src/api/` or split the plan into smaller files.

## What the model sees

- `review` uses the repository-wide diff against HEAD, including staged and unstaged tracked changes. Stage new files to include them. Pass paths relative to the current directory to narrow the diff. On a branch without a commit it reads the index. `--staged` always reads the index. An empty input exits with an explanation.
- `plan` reads just the named regular file or stdin. Neither command reads the knowledge base or adds project history to the prompt. Configured role instructions still apply.
- Each patch or plan is limited to 48,000 bytes after Git inventory exclusions and 2,000 lines after filtering. Git binary patches, quoted Git paths and common sensitive filenames such as `.env` and private key files are skipped. Suspected credentials in remaining text stop the review, including deleted lines that would still reach the reviewer. Direct Python references such as `password = os.environ["DB_PASSWORD"]`, `os.getenv("DB_PASSWORD")`, `os.environ.get("DB_PASSWORD")` and `getpass.getpass()` are allowed. A literal fallback or another credential on the same line can still block the review. These checks are best effort. Inspect the numbered input with `--show-input` and use a narrow diff for private projects.
- The offline preview shows the proposed budget and performs basic checks for source changes without test filenames, merge markers and trailing whitespace in added lines or validation and rollback terms in plans. An explicit “no rollback available” is flagged. Finding validation and rollback terms does not establish safety. It does not ask a model for a verdict.

## Ask one coding client

Starting in 2.4, use `agent-council review --staged --via codex` or `agent-council plan PLAN.md --via claude-code` for a single external review. Use `--dry-run --show-input` first. See [client authentication and limitations](integrations.md#one-opinion-from-the-terminal).

## Ask the Council

Choose a provider with [init](configuration.md). With a local Ollama model installed, try the first command. The second uses configured providers and may send the patch to an external service and incur charges.

```sh
agent-council plan PLAN.md --local --mode debate
agent-council review --staged --live --profile lean --max-tokens 900 --stats --json
```

Both commands default to lean. Use `--dry-run` with either flag to preview instead. `--local` overrides all roles with the configured Ollama model or the first detected local model. It only contacts the loopback Ollama endpoint. Use a trusted local server and a locally installed model. No automatic cloud fallback is attempted.

Reviewers are asked to identify the consequence, evidence and smallest useful test. Labels such as `[L12]` refer to the numbered patch or plan, including diff headers. The JSON result matches citations in the final answer to exact excerpts under `references.matched` and lists invalid line numbers under `references.unknown`. Matching a line does not verify the claim. Treat model findings as suggestions. Responses may quote private code.

## Use in a pipeline

An offline GitHub Actions step after checkout with full history and installation of the CLI can preview a pull request. It needs no provider key.

```yaml
- name: Preview changes
  env:
    BASE_SHA: ${{ github.event.pull_request.base.sha }}
  shell: bash
  run: |
    set -o pipefail
    git diff --no-ext-diff --no-textconv "$BASE_SHA" HEAD | agent-council review --stdin --json
```

A successful exit indicates processing completed. Check the returned findings and failures separately. Avoid sending untrusted pull request content to privileged workflows.

## Architecture

```text
Question or brief ────────────────────────────────┐
                                                  ▼
Patch or plan → Filter and number lines ──┬──→ Council
                                         │       ├─ Select specialists
                                         │       ├─ Review independently
                                         │       ├─ Challenge in debate mode
                                         │       └─ Synthesize a recommendation
                                         ├──→ One CLI opinion via --via
                                         └──→ Offline checks and budget preview
```

The strategist considers longer-term consequences, the critic challenges assumptions, the researcher identifies missing evidence, and the executor proposes practical tests. Selected specialists work in parallel. Debate adds a challenge when at least two reviewers respond. For patches and plans, Council checks final-answer citations against the numbered input.
