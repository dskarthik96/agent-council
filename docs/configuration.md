# Configuration and privacy

Use [run --dry-run](profiles.md) to preview the output budget offline. It reads local configuration and requires no API key.

The installed CLI reads `~/.agent-council/config.yaml` if it exists, or uses bundled defaults. To customize it, copy [the default config](../agent_council/default-config.yaml) to that location. To use a different config, pass `--config path/to/config.yaml` before the CLI subcommand or as an MCP server launch argument. Relative knowledge and memory paths resolve from the configuration directory. The source launcher also accepts a local `config.yaml`.

The config lists the leader model, enabled specialists, optional Ollama settings, and knowledge and memory paths. Add Markdown notes to the configured knowledge directory when you want Council to consider relevant snippets.

For Anthropic, provide `ANTHROPIC_API_KEY` through the environment or a local `.env` in the configuration directory. Keep it out of Git and out of issue reports. Live questions, relevant notes, specialist responses, and explicitly supplied revisit evidence can be sent to configured providers. Decision records created by the CLI are local JSON files and can contain private context. Only share a record you have reviewed.

Use the offline demo or framing preview to explore without model calls. Use `agent-council doctor` to check local settings, then run a live review to verify provider access.

## Choose a provider

Run one of these once. The command refuses to replace an existing configuration and stores no API keys. Use `agent-council --config other.yaml init ...` to create a separate one.

```sh
agent-council init --provider anthropic
agent-council init --provider openai --model gpt-4o-mini
agent-council init --provider ollama --model llama3.2
agent-council init --provider compatible --base-url https://example.org/v1 --model my-model
```

With no arguments, `init` looks for installed models on the local Ollama server. Otherwise it selects OpenAI if only its key is set, and defaults to Anthropic in all other cases. Check the printed selection before running live commands. Use `doctor` to check configuration and credential presence.

| Provider | Credential | Interface |
| --- | --- | --- |
| anthropic | ANTHROPIC_API_KEY | Messages |
| openai | OPENAI_API_KEY | Chat Completions |
| [gemini](https://ai.google.dev/gemini-api/docs/openai) | GEMINI_API_KEY | Google OpenAI-compatible endpoint |
| [openrouter](https://openrouter.ai/docs/quickstart) | OPENROUTER_API_KEY | OpenRouter API |
| ollama | None | Local server on port 11434 |
| compatible | COUNCIL_API_KEY | Chat Completions at the explicit base URL |

In 2.7.0rc1, use `agent-council init --provider gemini --model MODEL_ID` or `agent-council init --provider openrouter --model MODEL_ID`. Substitute a model ID supported by your account. These hosted services use fixed URLs. OpenRouter may forward requests to downstream providers. Gemini CLI sign-in does not supply a Gemini API key.

Use an endpoint-specific key for compatible providers. HTTPS is required except on loopback. Model support and accepted parameters vary by service. For a fully local configuration, use the Ollama init command. The older `local_models.enabled` option on its own still permits cloud synthesis.

To mix providers, edit the generated YAML. For example, keep the top-level Ollama provider, then set an OpenAI leader and a local critic. Keep the other sections of your file.

```yaml
provider: ollama
model: llama3.2
leader:
  provider: openai
  model: gpt-4o-mini
agents:
  critic:
    skill: critic
  executor:
    skill: executor
```

The top-level provider applies unless overridden by `leader`, `routing` or an agent. The leader handles challenges and synthesis. The router also compresses long interactive sessions. A remote leader can receive all specialist responses. Use [developer reviews](developer-reviews.md) with `--local` to override mixed roles for one patch or plan.

## Optional cost estimates

For `run --stats`, set USD rates per million tokens by the exact model ID returned by the provider. The numbers below are illustrative. Use your own contracted prices.

```yaml
pricing_usd_per_million:
  example-model:
    input_tokens: 1.0
    output_tokens: 4.0
    cache_read_tokens: 0.1
    cache_write_tokens: 1.25
```

The estimate sums each reported token count times its rate and divides by one million. Missing rates for any used category leave that stage unpriced. A failed call can still incur charges even when no usage was returned.
