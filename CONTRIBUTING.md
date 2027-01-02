# Contributing to Agent Council CLI

A useful contribution can be a short reproduction, a clearer example, a regression test, or a code change. Start with an [existing issue](https://github.com/dskarthik96/agent-council-cli/issues) or describe the problem you encountered. For a larger feature, share the proposed user workflow early so others can help narrow the scope.

## Report a problem

Include the output of `agent-council --version` and `python --version`, your operating system, the command you ran, and the expected and actual behavior. Mention whether you used a preview, a local model, a provider, or a coding client. Replace private data with fictional text. Do not post unredacted diffs, credentials, client transcripts, or decision records.

## Set up a checkout

1. [Fork the repository](https://github.com/dskarthik96/agent-council-cli/fork). Copy the clone URL from your fork's **Code** menu.
2. Run `git clone YOUR_FORK_URL`, replacing the placeholder, then `cd agent-council-cli`.
3. Create a branch and a virtual environment using Python 3.10 or newer.

```sh
git switch -c improve-review-example
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[mcp]"
agent-council demo --mode debate --markdown
```

On Windows PowerShell, use `py -m venv .venv` and `.\.venv\Scripts\Activate.ps1` for the environment steps. The MCP extra enables the transport tests.

## Find the right code

| Area | Implementation | Focused test |
| --- | --- | --- |
| Commands and plan or patch input | [CLI](agent_council/cli.py), [developer reviews](agent_council/developer.py) | `python -m unittest tests.test_developer` |
| Provider selection and budgets | [Providers](agent_council/providers.py), [profiles](agent_council/profiles.py) | `python -m unittest tests.test_profiles tests.test_developer` |
| Routing, challenges and specialist roles | [Leader](agent_council/leader/agent.py), [skills](agent_council/skills/) | `python -m unittest tests.test_council tests.test_v2` |
| Coding clients and MCP | [Setup](agent_council/integrations.py), [CLI reviews](agent_council/peer.py), [server](agent_council/mcp_server.py) | `python -m unittest tests.test_integrations tests.test_mcp` |
| Decisions and evidence | [Briefs](agent_council/brief.py), [Workbench](agent_council/workbench.py) | `python -m unittest tests.test_brief tests.test_workbench` |

For a documentation-only change, run the commands you edited. For a new example, start with [build-or-buy.json](examples/build-or-buy.json) and run `agent-council workbench frame examples/build-or-buy.json` offline. Label fictional model answers clearly.

## Before opening a pull request

- Keep the change focused. For a bug, add a small test that reproduces it. Use fixtures for provider and client behavior so tests can run without credentials.
- Keep offline previews free of model calls. If a change affects data sharing, document which inputs leave the machine and how users opt in.
- If you modify a skill, keep the [Codex](.agents/skills/council/SKILL.md) and [Claude Code](.claude/skills/council/SKILL.md) project files aligned with the installer. The integration tests compare them.
- Run the following checks from the repository root. Inspect `git status` for private or generated files before staging your changes.

```sh
python -m unittest discover -s tests -v
git diff --check
git status --short
```

Commit the intended files and push your branch to your fork. Open a pull request against `dskarthik96/agent-council-cli` on `main`. Describe the user-visible change, link any related issue, and list the tests you ran. Include a short before-and-after example for CLI changes.

[GitHub CI](.github/workflows/ci.yml) also builds and installs the wheel and exercises the commands outside the checkout. Maintainers handle [publishing](docs/publishing.md).
