# Notes for coding assistants

Start with [docs/TECHNICAL_HANDOFF.md](docs/TECHNICAL_HANDOFF.md). It describes how the app is
built, how to build, test and release it, the conventions this repository follows, and the
pitfalls found so far. [docs/CHANGE_HISTORY.md](docs/CHANGE_HISTORY.md) has every merged pull
request with its full description, newest first, and the commits on `main`. The reasons behind
each change, with measurements, are in [CHANGELOG.md](CHANGELOG.md).

(`canvas/AGENTS.md` is about the `canvas/` folder only.)

The rules that matter most:

- The project is made with Godot 4.9 dev 1 (on this branch; `main` is on 4.8 stable). Run
  `godot --headless --import` once before anything else.
- Every fix and feature comes with checks, each shown to fail without the change. Before a
  change is done, run the headless suite (`godot --headless -s tests/run_tests.gd`) and the
  desktop tour under Xvfb, alone and with `--fresh`. Nothing may print "leaked at exit".
- Never run two desktop tours at once: they share the user data folder and fail each other.
- Every text the app shows goes through `Labels`, in all eight languages.
- Work on a branch and open a pull request. Pull requests are merged with merge commits. Add a
  changelog entry at the top of `CHANGELOG.md`. Only the owner tags releases.
- Write in plain English with British spelling and short sentences, in code comments, commit
  messages and docs alike. Say where AI made art or translations.
