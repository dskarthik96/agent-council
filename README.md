# Agent Council

A Python CLI that routes a question to specialist LLM agents, gathers their perspectives, and synthesizes a single decision. The terminal displays the agents selected and the token counts returned by the model provider.

## Try it without credentials

With Python 3.10 or newer:

```sh
git clone https://github.com/dskarthik96/agent-council.git
cd agent-council
python3 run.py --demo
python3 -m unittest -v
```

The demo runs the same route, dispatch, and judgment flow with deterministic responses. It prints the strategist and critic perspectives on choosing an evaluation tool, followed by the council's recommendation.

## Run with live models

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
export ANTHROPIC_API_KEY=your_key
python run.py "Should a small team build or buy its first LLM evaluation tool?"
python run.py --interactive
```

Live specialist responses and final judgment use Anthropic. An available Ollama model can handle routing. Edit `config.yaml` to choose models and enable specialists. The interactive setup wizard is available as `python setup.py`.

## Read the code

- [Leader orchestration](leader/agent.py) validates the routing response, dispatches specialists, and synthesizes the decision.
- [Model selection](core/models.py) separates the routing, judgment, and memory compression model choices.
- [Council tests](tests/test_council.py) cover the offline decision flow and fallback for malformed routing.
- [Cost worksheet](token_analysis.md) models costs for one example using stated token and pricing assumptions. Treat it as an estimate. Output quality and real-world savings depend on workload and model choice.

MIT licensed.

## Repository layout

`run.py` is the CLI, `leader/` coordinates requests, `core/` handles models and context, `skills/` contains specialists, and `tests/` exercises request routing. Pull requests to `main` run the **Verify changes** check.
