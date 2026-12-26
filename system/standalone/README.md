# Native offline companion

Build from the repository root with `cargo build --locked --bin domino-standalone`.
On a Linux or macOS machine with the binary installed, choose a **new private directory** on a local filesystem.

```sh
export DOMINO_PROFILE="$HOME/.local/state/domino-standalone"
domino-standalone remember 'My desk plant is named Juniper'
domino-standalone ask 'What is my desk plant called?'
domino-standalone ask 'What is its name again?'
domino-standalone more-curious
domino-standalone run
```

The foreground scheduler wakes after 15 seconds and every 45–90 seconds thereafter.
For a short bench session use `run 2` to wake every two seconds. Stop with Ctrl-C.
Other terminals using the same directory can issue commands concurrently. They
read and update the on-disk profile under a short exclusive directory lock.
Only one scheduler runs per profile. No HTTP listener, board socket, desktop
process or Python runtime participates.

- `status` reports mood, energy, learned preferences, encounters, decisions,
  expression code and notebook size. `greet` records a local encounter.
  `quiet` and `resume` change expression mode. There is no actuator or display driver in this executable.
- `more-curious`, `less-playful` and the corresponding commands for each
  of calm, curious and playful affect later autonomous choices. Feedback on
  the same trait has a 30-second cooldown. `shape-123` submits an existing
  silhouette ID. `forget-learning` clears learned feedback and episode history.
- `notes` lists local IDs. `correct 1 'My desk plant is named Ivy'` replaces
  a note, creating a new ID. `forget 2` removes that ID. These operations
  clear the follow-up subject. Backups created before deletion remain sensitive.
- Use `ask -` or `remember -` with standard input for private text. Shell
  arguments may appear in history and process listings.

Saved facts and mood queries work without a model. For free conversation,
set `DOMINO_MODELS` to a local folder containing `smol.gguf` and put the
trusted `llama-completion` executable on PATH. Local generation gets the
question, mood and selected matching notes over stdin. It has a 20-second
timeout. Its text can be inaccurate. Missing or failed inference returns an
explicit offline result. Conversation transcripts and generated answers are
not persisted. Notebook entries and the last recalled subject are persisted.

## Backup and migration

```sh
domino-standalone export "$HOME/domino-backup.json"
DOMINO_PROFILE="$HOME/new-companion" domino-standalone import "$HOME/domino-backup.json"
DOMINO_PROFILE="$HOME/new-companion" domino-standalone status
```

An export is a private plaintext copy of the standalone mind, notebook and
subject. Protect the file. Export will not replace an existing path. Import
requires a new destination. A malformed profile is rejected without rewriting
it. If the previous profile is damaged, import a known-good archive into
a new directory and point clients there. Use `adopt /path/to/memory.json`
in a new profile to import a trusted copy of the legacy native mind alone.
This does not sync with a running body or recover a separate desktop notebook.
Do not point this program at existing device storage.

Tests use isolated profiles. Run `cargo test --locked --bin domino-standalone --test standalone`.
