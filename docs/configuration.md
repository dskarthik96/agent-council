# Configuration and privacy

Use [run --dry-run](profiles.md) to preview the output budget offline. It reads local configuration and requires no API key.

The installed CLI reads `~/.agent-council/config.yaml` if it exists, or uses bundled defaults. To customize it, copy [the default config](../agent_council/default-config.yaml) to that location. To use a different config, pass `--config path/to/config.yaml` before the CLI subcommand or as an MCP server launch argument. Relative knowledge and memory paths resolve from the configuration directory. The source launcher also accepts a local `config.yaml`.

The config lists the leader model, enabled specialists, optional Ollama settings, and knowledge and memory paths. Add Markdown notes to the configured knowledge directory when you want Council to consider relevant snippets.

Provide `ANTHROPIC_API_KEY` through the environment or a local `.env` in the configuration directory. Keep it out of Git and out of issue reports. Live questions, relevant notes, specialist responses, and explicitly supplied revisit evidence can be sent to configured providers. Decision records created by the CLI are local JSON files and can contain private context. Only share a record you have reviewed.

Use the offline demo or framing preview to explore without model calls. Use `agent-council doctor` to check local settings, then run a live review to verify provider access.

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
