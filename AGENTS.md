# ssh-voice

## Rules

- Python standard library only. Code on the Mac runs on `/usr/bin/python3`, version 3.9.
- No install script, no plist files, no files on the host outside `$XDG_RUNTIME_DIR/ssh-voice`.
- `ssh_config` points at `opt/ssh-voice`, never at `Cellar`, which changes with every version.
- `ssh_config` is installed with mode 0644. `ssh` rejects a group-writable included file and then
  connects to no host.
- The tag in the formula is the release: a push to `main` that names a new tag creates that tag
  and its GitHub release.
- No host names, addresses or user ids in the repository.
- Never restart the host's main PipeWire, and never change its configured default source.
- `mac-mic` gets a high `priority.session` only when the host has no configured default source.
  Streams whose target is missing fall back to the source with the highest priority.
- PulseAudio loads `module-coreaudio-device` for one device. `module-coreaudio-detect` aborts when
  an audio device disappears.
- The agent's own SSH connection keeps `PermitLocalCommand=no` and `ControlMaster=no`.

## Checking a change

There are no unit tests. Keep an SSH session to a real host open and start the agent from the
checkout:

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

`launchctl remove ssh-voice.HOST` stops the agent of the checkout; the next login starts the
installed one.
