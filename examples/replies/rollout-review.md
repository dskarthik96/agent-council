# Start a shared GPU scheduling pilot with one team or three?

These are illustrative replies written for the guide.

## Same prompt for both

Should we start a shared GPU scheduling pilot with one team or three? Onboarding support is limited. We need to distinguish onboarding failures from scheduler failures and measure queue wait, admission failures, and support effort.

## Without Council · illustrative single-model reply

> Start with one team. It will be easier to support and diagnose the first issues. Expand to more teams once jobs are being admitted reliably and you have enough monitoring to understand why queued jobs are waiting.

## With Council · illustrative review

- **Strategist:** Three teams reveal contention and borrowing patterns sooner. A one-team pilot can pass while leaving the sharing policy untested.
- **Critic:** Three simultaneous onboarding efforts make it harder to tell whether a failed job came from the scheduler, bad configuration, or missing access.
- **Executor:** Start with one real team and a synthetic second queue. Test contention under known conditions while tracking support effort for the real team.
- **Challenge:** If the synthetic queue doesn't reflect realistic job sizes and submission bursts, the team still needs live contention data before drawing conclusions.
- **Final reply:** Start with one team plus scripted contention. Record queue wait, admission failures by cause, and support hours. Add a second real team once a support owner can classify failures from the logs and the scripts show borrowing and release behaving as intended. Use that phase to test realistic contention before adding a third team.

The Council reply makes explicit what the first phase can establish and what still requires multiple teams.

[Run the matching decision brief](../rollout-review.json).
