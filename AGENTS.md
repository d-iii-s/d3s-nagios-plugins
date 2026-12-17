# Guidelines for AI agents

These rules apply to AI coding agents working in this repository (humans are
welcome to follow them too).

## Working style

* Make as few changes as possible. Do not rewrite code that does not need
  rewriting.
* Keep the human-readable part of plugin output unchanged unless changing it
  is the point of the task.
* Ask when something is unclear instead of guessing.
* Report problems outside the scope of the current task instead of fixing them
  on the side, so that they can be handled one by one.
* Add or update tests with every change. Run them before committing
  (`pip install -r requirements-dev.txt -e .`, then `pytest`).
* Describe user-visible changes in the *Unreleased* section of `CHANGELOG.md`.
  Mark AI-driven changes with `(Claude driven, github-username reviewed)`.

## Performance data

Plugins derive from `NagiosPluginBase` (`src/d3s/nagios.py`):

* `add_perf_data()` is only for Nagios-compliant performance data: a numeric
  value with a unit, optionally with thresholds and bounds.
* Everything else (text, booleans, ...) goes to `add_extra_data()` and is
  reported as long output.
* `set_message_from_data()` can use both kinds of data in the status message.

## Git

* Do not commit or push unless asked to. If the change looks big, ask about
  creating a Git branch for that feature.
* Make small, self-contained, easily reviewable commits (e.g., formatting-only
  changes go to a separate commit).
* Keep commit messages short: a subject line and, when really needed, a body of
  a line or two.
* The human is both the author and the committer. Credit the AI with a trailer
  at the end of the message, for example:

      Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>

* Never change the Git configuration.

