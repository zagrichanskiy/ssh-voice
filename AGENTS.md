# ssh-voice

Offers a Mac's microphone as the PipeWire source `mac-mic` on Linux hosts while an SSH session to
them is open. `README.md` describes setup and behaviour.

## Files

| File | Runs on | Purpose |
|---|---|---|
| `ssh_config` | Mac | Included under the user's `Host` line; starts the agent through `launchctl submit` |
| `ssh-voice` | Mac | The agent, one per host: PulseAudio, SSH tunnel, reconnecting, exit |
| `host.py` | Linux host | Passed over SSH as `python3 -c`; runs PipeWire with `mac-mic` |
| `check.py` | Mac | Installed as `ssh-voice-check`; records from `mac-mic` on the named hosts |
| `Formula/ssh-voice.rb` | Mac | The Homebrew formula; this repository is also the tap |
| `release.py` | GitHub Actions | Prints the formula with the `url` and `sha256` of a release |
| `.github/workflows/release.yml` | GitHub Actions | Publishes a release for a version tag |

## Rules

- Python standard library only. Code on the Mac runs on `/usr/bin/python3`, version 3.9.
- No install script, no plist files, no files on the host outside `$XDG_RUNTIME_DIR/ssh-voice`.
- `ssh_config` gives `launchd` the path under `opt/ssh-voice`, never one under `Cellar`, which
  changes with every version.
- The formula installs `ssh_config` with mode 0644. A group-writable file makes `ssh` fail for every
  host with "Bad owner or permissions".
- Only the release workflow writes `url` and `sha256` in the formula.
- Release right after merging a change of `install` that the released archive does not support.
  Users get the formula from `main` but the files from the archive.
- No host names, addresses or user ids in the repository.
- Never restart the host's main PipeWire, and never change its configured default source.
- `mac-mic` gets a high `priority.session` only when the host has no configured default source.
  Streams whose target is missing fall back to the source with the highest priority.
- PulseAudio loads `module-coreaudio-device` for one device. `module-coreaudio-detect` aborts when
  an audio device disappears.
- The agent's own SSH connection keeps `PermitLocalCommand=no` and `ControlMaster=no`.

## Checking a change

There are no unit tests. `ssh_config` works only after the formula has replaced
`@HOMEBREW_PREFIX@`, so start the agent from the checkout yourself. Keep an SSH session to a real
host open and run:

```sh
LOG=$(mktemp)
launchctl remove ssh-voice.HOST
while launchctl list ssh-voice.HOST >/dev/null 2>&1; do sleep 1; done
launchctl submit -l ssh-voice.HOST -o "$LOG" -e "$LOG" -- "$PWD/ssh-voice" HOST
```

When `cat "$LOG"` shows `connected`, run `./check.py HOST`.

- `check.py` passes again without help after the agent, its `pulseaudio` or its `ssh` dies.
- `check.py` fails after `launchctl remove`.
- `systemctl --user show pipewire -p ActiveEnterTimestamp` on the host does not change.
- On a host with a configured default source, `pw-link -l` shows no stream moved to `mac-mic`.

Afterwards, `launchctl remove ssh-voice.HOST` stops the agent of the checkout. The next login starts
the installed one.

Check a change of the formula or `release.py` with a version not lower than the one in the formula:

```sh
./release.py 0.1.0 README.md | diff Formula/ssh-voice.rb -
```

The output shows only the `url` and `sha256` lines.

## Releasing

```sh
git switch main && git pull
git tag v0.1.0
git push origin v0.1.0
```

The tag starts `.github/workflows/release.yml`:

1. It fails unless the tagged commit is on `main`.
2. It fails if the formula of the tag and the one on `main` differ in more than `url` and `sha256`.
3. It builds the source archive and checks the version with `release.py`.
4. It publishes a GitHub release with the archive and generated notes, which are the changelog.
5. It writes `url` and `sha256` of that archive into the formula and pushes the commit to `main`.

- `main` has to accept direct pushes from `github-actions[bot]`.
- Rerun a failed run. It keeps a release that is already published and finishes the rest.
- `release.py` refuses a version lower than the one in the formula.
