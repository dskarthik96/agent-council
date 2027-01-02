# Publish a stable release or release candidate

## One-time setup

In [PyPI publishing settings](https://pypi.org/manage/account/publishing/), add a pending GitHub publisher for a new project. For an existing project use its Publishing settings.

| Field | Value |
| --- | --- |
| PyPI project | `agent-council-cli` |
| Owner | `dskarthik96` |
| Repository | `agent-council-cli` |
| Workflow name | `publish.yml` |
| Environment | `pypi` |

The GitHub environment accepts only tags matching `v*`. The upload job obtains short-lived credentials using OpenID Connect. No API token secret is needed.

## Release checklist

1. Update `agent_council/__init__.py` and the changelog. Merge through a checked pull request.
2. Publish a GitHub Release with a matching tag such as `v2.7.0` for stable or `v2.7.0rc1` for a candidate on a commit reachable from main. Mark only candidates as prereleases. The workflow rejects mismatches. A tag push alone does not trigger publication.
3. Check [Publish to PyPI](https://github.com/dskarthik96/agent-council-cli/actions/workflows/publish.yml). The build job checks the release, package filenames, metadata, CLI and tests. Only the upload job receives OIDC permissions.
4. Verify both files on [PyPI](https://pypi.org/project/agent-council-cli/) and install the exact version in a clean environment.

If setup fails before upload, rerun the failed job after fixing the publisher. You can also dispatch the workflow against the existing published tag with `gh workflow run publish.yml --ref v2.4.0`. Check PyPI before retrying. Published files cannot be overwritten. Release a new version for corrected artifacts.
