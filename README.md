# remote-voice

Use your Mac's built-in microphone on a Linux host you are logged in to over SSH, for example for
voice input in Claude Code running on that host.

Open an SSH session and a PipeWire source named `mac-mic` appears on the host a few seconds later.
Close the last session and it disappears after about a minute. Nothing is installed on the host.

## Requirements

| Mac | Linux host |
|---|---|
| Homebrew with its Command Line Tools | PipeWire with `module-pulse-tunnel` and WirePlumber |
| `pulseaudio` from Homebrew | `python3` |
| SSH login with a key, without a password prompt | A systemd user session (`XDG_RUNTIME_DIR`) |

Used with macOS 27, Ubuntu 24.04 (PipeWire 1.0.5) and Ubuntu 26.04 (PipeWire 1.6.2).

## Setup

```sh
brew install pulseaudio
git clone <this repository> ~/work/dev/remote-voice
```

Add to `~/.ssh/config`, with your own host names:

```
Host myhost otherhost
    Include ~/work/dev/remote-voice/ssh_config
```

If the clone is somewhere else, change the path here and in `ssh_config`.

Log in to a host and check it from another terminal:

```sh
~/work/dev/remote-voice/check.py myhost
```

`check.py` records from `mac-mic` on each host you name and fails if the source is missing or
silent. macOS may ask for microphone access the first time.

## Update

```sh
git -C ~/work/dev/remote-voice pull
launchctl remove remote-voice.myhost
```

The next login starts the new version.

## Which source programs record from

- No default source chosen on the host: `mac-mic` becomes the default while it is connected.
- A default source chosen on the host: it stays the default, and `mac-mic` is selected explicitly.

To select it for Claude Code only, add this to `~/.bashrc` on the host:

```sh
if [ -n "$SSH_CONNECTION" ]; then
    alias claude='PIPEWIRE_NODE=mac-mic PULSE_SOURCE=mac-mic claude'
fi
```

## How it works

```mermaid
flowchart LR
    subgraph Mac
        mic[Microphone] --> pulse[Private PulseAudio]
        agent[remote-voice agent] -. starts .-> pulse
    end
    subgraph Host[Linux host]
        pw[Separate PipeWire process] --> src[mac-mic]
    end
    pulse -- Unix socket over SSH --> pw
```

1. `LocalCommand` in `ssh_config` asks `launchd` to run `remote-voice HOST` after each login. If it
   is already running, nothing happens.
2. The agent starts a PulseAudio with only the built-in microphone, and its own SSH connection that
   forwards the PulseAudio socket.
3. That connection runs `host.py`, which starts a separate PipeWire process holding `mac-mic`. The
   host's main PipeWire is never restarted.
4. If any part stops, the agent reconnects. If that fails, `launchd` starts the agent again. When
   no other SSH connection to the host has existed for 60 seconds, the agent exits.

## Security

While `mac-mic` is connected, any process of your user on the host, and root, can record from the
Mac's microphone. PulseAudio on the Mac runs with module loading disabled for its clients.

Any SSH connection counts as a session, including background ones from editors and other tools.

## Limitations

- `LocalCommand` runs only for the names listed under `Host`, not for `scp`, `sftp`, or sessions
  that reuse a `ControlMaster` connection.
- Hosts behind `ProxyJump` are not supported.
- A `LocalForward` or `RemoteForward` configured for the host also applies to the agent's
  connection. A port that is already taken stops the agent from connecting.

## Troubleshooting

| What | Command |
|---|---|
| Log | `tail ~/Library/Logs/remote-voice.myhost.log` |
| Running agents | `launchctl list \| grep remote-voice` |
| Stop until the next login | `launchctl remove remote-voice.myhost` |

## Uninstall

Remove the `Include` from `~/.ssh/config`, stop the agents with `launchctl remove`, and delete the
clone.
