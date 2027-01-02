# Install Agent Council CLI

Use Python 3.10 or newer. The payment demo and branch reviews in this guide require the 2.7.0rc2 prerelease.

## 1. Check Python before creating a virtual environment

Run `python3 --version` on macOS or Linux, or `py -3 --version` in Windows PowerShell. If you already have an active virtual environment, run `python --version` inside it instead.

**If the version is below 3.10, stop here.** On macOS, `python3` can point to Apple’s Python 3.9 even when a newer version is installed. Follow [Fix an incompatible Python version](#fix-an-incompatible-python-version) below.

If your active environment already uses Python 3.10 or newer, skip to step 2. Otherwise, create a new environment in a folder without an existing `.venv`.

**macOS or Linux**

```sh
python3 -m venv .venv
source .venv/bin/activate
```

**Windows PowerShell**

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

## 2. Install and verify

```sh
python -m pip install "agent-council-cli[mcp,tui]==2.7.0rc2"
agent-council --version
agent-council demo
```

Expect `agent-council 2.7.0rc2`. If you see the build-versus-buy demo, check which environment is active.

## Troubleshooting

| Symptom | What to check |
| --- | --- |
| Command not found | Activate the environment used for installation. Run `python -m pip show agent-council-cli` to confirm its location. |
| No changes to review | Check `git status --short`. Stage new files or omit `--staged` to include unstaged tracked changes. |
| Preview shows checks but no advice | Choose `--local`, `--live` or `--via` after inspecting the input. |
| The client cannot start MCP | Run `agent-council-mcp --version` and ensure the client sees the same PATH. |
| No input after committing | Use `review --base main` for a branch or `review --commit HEAD` for one commit. |
| A live review fails | Run `agent-council doctor` for Council providers. For `--via`, run `agent-council setup --check`. Sign-in may succeed even if the client cannot write temporary state. |

### Fix an incompatible Python version

If pip reports either error below, check the interpreter in the terminal where installation failed.

```text
ERROR: Could not find a version that satisfies the requirement agent-council-cli (from versions: none)
ERROR: No matching distribution found for agent-council-cli
```

```sh
python --version
python -m pip --version
```

**Python 3.9 or older** cannot install this package. Upgrading pip alone won’t change the interpreter in an existing environment. If installation failed, `zsh: command not found: agent-council` is an expected follow-up.

**On macOS**, run `deactivate` if a virtual environment is active. Check for another interpreter with `which -a python3 python3.14`. If needed, [install Python for macOS](https://www.python.org/downloads/macos/) and open a new terminal.

The example below uses Python 3.14. Replace `python3.14` with your installed Python 3.10+ command or its full path, such as `/opt/homebrew/bin/python3.14` on Apple silicon. Choose a fresh directory name so your existing `.venv` stays intact.

```sh
python3.14 --version
python3.14 -m venv .venv-agent-council
source .venv-agent-council/bin/activate
python --version
python -m pip install "agent-council-cli[mcp,tui]==2.7.0rc2"
agent-council --version
agent-council demo --mode debate
```

In a new terminal, return to the same folder and run `source .venv-agent-council/bin/activate` again.

**Already on Python 3.10 or newer?** Check the package spelling and whether your configured package index carries [agent-council-cli](https://pypi.org/project/agent-council-cli/). If installation succeeded but the command is missing, run `python -m pip show agent-council-cli` in the active environment to confirm where it was installed.
