# remote-voice

Offers a Mac's microphone as the PipeWire source `mac-mic` on Linux hosts while an SSH session to
them is open. `README.md` describes setup and behaviour.

## Files

| File | Runs on | Purpose |
|---|---|---|
| `ssh_config` | Mac | Included under the user's `Host` line; starts the agent through `launchctl submit` |
| `remote-voice` | Mac | The agent, one per host: PulseAudio, SSH tunnel, reconnecting, exit |
| `host.py` | Linux host | Passed over SSH as `python3 -c`; runs PipeWire with `mac-mic` |
| `check.py` | Mac | Records from `mac-mic` on the named hosts |

## Rules

- Python standard library only. Code on the Mac runs on `/usr/bin/python3`, version 3.9.
- No installer, no plist files, no files on the host outside `$XDG_RUNTIME_DIR/remote-voice`.
- No host names, addresses or user ids in the repository.
- Never restart the host's main PipeWire, and never change its configured default source.
- `mac-mic` gets a high `priority.session` only when the host has no configured default source.
  Streams whose target is missing fall back to the source with the highest priority.
- PulseAudio loads `module-coreaudio-device` for one device. `module-coreaudio-detect` aborts when
  an audio device disappears.
- The agent's own SSH connection keeps `PermitLocalCommand=no` and `ControlMaster=no`.

## Checking a change

There are no unit tests. Restart the agent, then check with a real host:

```sh
launchctl remove remote-voice.HOST
ssh HOST true
./check.py HOST
```

- `check.py` passes again without help after the agent, its `pulseaudio` or its `ssh` dies.
- `check.py` fails after `launchctl remove`.
- `systemctl --user show pipewire -p ActiveEnterTimestamp` on the host does not change.
- On a host with a configured default source, `pw-link -l` shows no stream moved to `mac-mic`.
