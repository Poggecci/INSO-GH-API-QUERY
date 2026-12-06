# Source Code

## Purpose

- Contains all importable Python source code for the INSO Metrics project
- Entry points are CLI scripts that read config files, fetch GitHub data, calculate metrics, and write output
- Core engine: `generateTeamMetrics.py` orchestrates issue fetching, scoring, sprint tracking, and lecture topic task metrics

## Ownership

- All modules under `src/` are importable Python packages
- Entry-point scripts live directly in `src/` (e.g., `generateMilestoneMetricsForActions.py`, `exportMetricsForCourseMilestone.py`)
- Utility modules live in `src/utils/` — no CLI entry points there
- Output formatting lives in `src/io/` — no business logic there
- Deprecated V1 support lives in `src/legacy/`

## Local Contracts

- `generateMilestoneMetricsForActions.py` — primary entry point for GitHub Actions; reads v2.0 config, outputs Markdown reports.
  Writes each report body to `<report>.md.tmp`, prepends `FAILURE_BANNER` when that milestone raised, then renames in place.
  Any milestone failure exits the process with code 1 after all reports and the index page are written, so a failed
  Actions run turns red instead of committing a zeroed report
- `exportMetricsForCourseMilestone.py` — local professor run; reads v1.0 local config, outputs CSV files. Each team entry accepts an optional `rejectedIssues` key holding a plain list of issue numbers rejected under the course review rule
- `exportMetricsForLectureTopicTasks.py` — standalone lecture topic task CSV exporter for local professor run; reads the same optional per-team `rejectedIssues` key so rejected issues do not count as lecture topic tasks
- `exportMetricsForDiscussionParticipation.py` — standalone discussion participation CSV exporter for local professor run
- `generateTeamMetrics.py` — core metrics engine; fetches issues via GraphQL, calculates scores, sprint completion, LTT metrics, and cycle/lead time per developer concurrently.
  The project-items query pages at `first: 50`; larger pages (`first: 100`) exceed GitHub GraphQL's per-query node
  cap and fail with `RESOURCE_LIMITS_EXCEEDED`, which is not the hourly point quota and cannot be fixed with a stronger PAT
  `fetchProcessedIssues` marks issues listed in `rejectedIssues` as rejected after the pre-processing hooks run and before the counting gate, so the config key and a hook setting `issue.rejected = True` behave identically
- `getProject.py`, `getMilestones.py`, `getTeamMembers.py`, `getTeams.py` — GitHub GraphQL API fetchers
- `generateLectureTopicTaskMetrics.py` — wrapper that fetches processed issues and delegates to LTT metric calculation; forwards `rejectedIssues` to `fetchProcessedIssues`
- GraphQL queries are inline strings in the modules that use them
- All API calls go through `src/utils/queryRunner.py:runGraphqlQuery`
- `getTeamMetricsForMilestone` uses threading (`ThreadPoolExecutor`, `Queue`) to split the issue iterator for concurrent issue metrics and LTT metrics processing

## Work Guidance

- Follow the fetch → parse → filter → score → output pattern when adding new metrics
- Entry-point scripts parse config JSON, detect version, and dispatch to appropriate handlers
- Keep `scoring.md` in sync with scoring logic changes in `src/utils/issues.py`
- Keyword-only arguments for functions with many parameters
- Type hints throughout, dataclasses for models
- Max line length: 120 chars

## Verification

- Run `poetry run pytest` from the project root
- Tests mock `runGraphqlQuery` and `getProject` — no live API calls in tests
- See `test/AGENTS.md` for test conventions

## Child DOX Index

- `src/utils/AGENTS.md` — Utility layer: data models, parsing, scoring, discussions, date/time, GraphQL runner
- `src/io/AGENTS.md` — Output formatting: Markdown report writers
- `src/legacy/AGENTS.md` — Deprecated V1 config support
