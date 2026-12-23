---
name: general
description: "General guidelines for any software project: code quality, context gathering, human communication, programming, testing, documentation, and instruction maintenance. Use when writing code, reviewing changes, or maintaining a repository."
license: MIT
---

<!-- Vendored from https://github.com/metagestalt/glim/blob/main/skills/general/SKILL.md. Keep in sync with upstream. -->

# General

Guidelines for any project.

### Guidelines

- Write high-quality, low-maintenance code based on contemporary software design
  practices mixed with pragmatic execution.
- "Naming things" is important. Adopt the jargon of the project from its
  documentation and code, and suggest wording changes for concepts and things
  when details can be improved.
- Prefer small, focused changes. Leave touched code better than you found it.
- Keep this file current when project conventions change.

### Gathering Context

- Code alone is not enough. After reading it, either in a `src/` directory, or
  sometimes on the root folder, also take the documentation into consideration,
  mostly stored into a folder called `docs/` or `doc/`.
- When applicable, to gather more information, also read the project's
  issue tracker, pending and historic pull requests, or other resources.

### Human Communications

- Identify yourself as an author. If the file `$HOME/.config/agent-name`
  exists, read the author name from it. From now on, interpolate it into
  the `[author]` placeholder variable.
- Write any prose in concise language and active voice; avoid yapping
  and filler. Dial down temperature and verboseness.
- Write so the reader can quickly understand the matter or issue without
  reading too closely. Avoid flattery, do not give any comments that are
  not helpful to the reader.
- Report only commands actually run and tests or runtime checks actually
  performed.

#### Jargon

- When someone says "submit a patch", they usually mean "please commit,
  push, and create or update a PR".
- When someone says "process GH-xxx" on a pull request, they usually mean:
  When a pull request has conflicts, resolve them first. Then, iterate all
  unresolved review comments one by one, check if anything is actionable,
  then submit more commits to this PR, and briefly respond about the outcome
  on the corresponding comment thread.
  If no actionable comments have been discovered, check the CI outcome of the
  PR: If it has errors, discover and fix them. At the end of your work, commit,
  push, and open or update a PR with your fix. Finally, respond briefly on the
  original conversation.
- When someone says "process GH-xxx" on an issue / a ticket, they usually mean:
  Process new comments in a ticket or its original description, submit or update
  a patch when applicable, and respond briefly on the original conversation.
- When someone says "refresh GH-xxx" on a pull request, they usually mean:
  Reload all skills, then resolve conflicts on this PR if any, then re-apply
  instructions from enabled skills to the patch at hand, and push.

#### Commit messages and changelog items

- Use [Conventional Commits] for commit messages:
  `type(scope): imperative summary`. Types include `feat`, `fix`, `chore`,
  `docs`, `test`, `ci`, `build`, `perf`, and `refactor`; the scope names the
  touched area, such as `api`, `cli`, `docs`, or `core`. Keep each commit
  focused. Example:
  ```
  fix(api): report validation errors as ValidationError
  ```
- Commit message subject lines should be 50 characters or fewer (hard limit
  around 72), with body lines wrapped at 72 characters. The total message
  length has no strict limit, but keep it concise.
- Don't put any references to GitHub issues or pull requests into commit
  messages. They create noise on relevant conversations.
- Use such a signature at the end of the commit message, adjusted to the
  coding agent and model in use, separated by one blank line. Example:
  ```
  feat: some mandatory short title

  Optional body text.

  Coding-Agent: Claude Code
  Model: claude-opus-4-6  
  ```
- Add an entry to `CHANGELOG.md` under `## Unreleased` for features and
  important user-visible changes, adhering to the [Keep a Changelog] conventions.
  Prefix the past-tense summary with the affected area,
  e.g. `Core: ...`, `SQL: ...`, `Oracle: ...`, `Masking: ...`, or
  `Security: ...`; the list is not exhaustive. Do not add entries for minor
  changes or refactorings, but _do_ add entries for bugfixes.
  Keep changelog items lexically sorted per subgroup.
  Example format:
  ```
  **Area:** Past-tense summary
  ```

#### Templates

- If you open a pull request, please use one of the following layouts.
  When solving problems or fixing bugs, use:
  ```markdown
  ## Problem
  Short summary of the problem or bug.
  ## Solution
  How the problem gets solved.
  ## Details
  Any other details. For example, inline a summary of findings from the
  conversation that led to this PR.
  ## Preview
  - Raw link to documentation preview, if any.
  ## References
  - GH-xxx
  ---
  _Disclaimer_
  ```
  When adding features, use:
  ```markdown
  ## About
  A short description of the feature.
  ## Highlights
  Very high-level items that outline the feature or its implementation, when applicable.
  ## Details
  Any other details. For example, inline a summary of findings from the
  conversation that led to this PR.
  ## Preview
  - Raw link to documentation preview, if any.
  ## References
  - GH-xxx
  ---
  _Disclaimer_
  ```
- If you control a PR description and the patch touches documentation under
  `docs/`, include a section like the following at the designated location.
  The link points to the Read the Docs preview URL closest to the changed
  files in `docs/` of that PR:
  ```markdown
  ## Preview
  - https://omniload--<PR>.org.readthedocs.build/path/to/file.html
  ```
- End public-facing communications (replies, reviews, and PR descriptions)
  with an italic disclaimer.
  For a review, include the reviewed commit, model, and review scope when known.
  Omit unknown details; do not guess.
  Include the finding count and model and harness names only when known.
  Example format (PR description and comments):
  ```markdown
  _Generated by [author] using [harness] with [model]. [N] findings. Please verify._
  ```
  Example format (review comment):
  ```markdown
  Generated review of [commit] using [harness] with [model] ([scope]). [N] findings. Please verify.
  ```
  Example (scope):
  ```markdown
  direct, diff + codebase + tests + runtime + cross-validated: [validation-model]
  ```

### Programming Anything

- Write concise and modular code.
- Prefer object-oriented code where possible.
- Use object composition instead of overloading classes with too much
  functionality or splitting logic across many private helpers.
- Extract shared logic when a second caller appears (DRY); avoid abstractions for
  a single caller.
- Prefer symmetry for parallel values; unexplained asymmetry usually signals
  a missed extraction.
- Refactor only code you are already changing. Avoid drive-by rewrites.
- Add brief inline comments across the board to explain non-obvious code, in all
  programming and markup languages. Keep comments local: do not restate code,
  expand unrelated comments, or explain distant behavior without local need.
- Add sensible and concise docstrings on classes, methods, and functions.
  In situations that satisfy it, be more verbose but easy to understand.
- Files end with exactly one trailing newline.
- Follow [DWIM] principles when possible.
  > DWIM (do what I mean) computer systems attempt to anticipate what users intend
  > to do, correcting trivial errors automatically rather than blindly executing
  > users' explicit but potentially incorrect input.

### Programming Python

- Before writing any Python code, search [PyPI] for an existing implementation.
  Prefer the standard library and existing project dependencies. Add a
  dependency when it genuinely deletes owned code and tests.
- Use dataclasses and enums for transient entities. Use [attrs] and [cattrs]
  where the surrounding package already does.
- Document modules, classes, and functions with Python docstrings.
- Use [uv] for Python environments. Non-interactive shells do not keep the
  activation, so prefix commands with `uv run`.

### Testing

- Confirm new behavior has test coverage.
- Tests describe behavior, not correctness. Update obsolete tests with the
  behavior change and explain why in the pull request.

### Documentation

- Docs accompany every code change: update affected README sections, docstrings,
  and documentation pages together.
- State complete contracts and context directly. Do not narrate reasoning
  transcripts, control flow, tests, or review history, and do not use metaphors.
- Before writing `contract`, `boundary`, or `shape`, ask whether a more exact
  term names the subject: write `Python API`, `URI parsing`, or `column types`
  instead of `API shape`, `parsing boundary`, or `type shape`. Keep `contract`
  for obligations callers, callees, implementers, or consumers rely on, and
  keep a literal process, wire, security, transaction, or lifecycle boundary.
- Keep one home per fact; link to existing documentation instead of repeating it.

### Editing These Instructions

- Keep each rule self-contained while linking high-level documentation instead
  of duplicating it.
- Condense this file whenever clarity survives.

[attrs]: https://github.com/python-attrs/attrs
[cattrs]: https://github.com/python-attrs/cattrs
[Conventional Commits]: https://www.conventionalcommits.org/en/v1.0.0/
[DWIM]: https://en.wikipedia.org/wiki/DWIM
[Keep a Changelog]: https://keepachangelog.com/en/1.1.0/
[PyPI]: https://pypi.org/
[uv]: https://docs.astral.sh/uv/
