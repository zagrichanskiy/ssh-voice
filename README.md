# ssh-voice

Use your Mac's built-in microphone on a Linux host you are logged in to over SSH, for example for
voice input in Claude Code running on that host.

Open an SSH session and a PipeWire source named `mac-mic` appears on the host a few seconds later.
Close the last session and it disappears after about a minute. Nothing is installed on the host.

## Requirements

| Mac | Linux host |
|---|---|
| Homebrew with its Command Line Tools | PipeWire with `module-pulse-tunnel` and WirePlumber |
| A built-in microphone | `python3` |
| SSH login with a key, without a password prompt | A systemd user session (`XDG_RUNTIME_DIR`) |

Used with macOS 27, Ubuntu 24.04 (PipeWire 1.0.5) and Ubuntu 26.04 (PipeWire 1.6.2).

## Installation

```sh
brew tap zagrichanskiy/ssh-voice https://github.com/zagrichanskiy/ssh-voice
brew install zagrichanskiy/ssh-voice/ssh-voice
```

The full name in the second command makes Homebrew trust this one formula, whose code runs with
your user's rights. Homebrew refuses the short name `ssh-voice` as untrusted. `pulseaudio` is
installed as a dependency.

Add to `~/.ssh/config`, with your own host names:

```
Host myhost otherhost
    Include /opt/homebrew/opt/ssh-voice/ssh_config
```

On an Intel Mac the line is `Include /usr/local/opt/ssh-voice/ssh_config`. For Homebrew in another
directory, replace `/opt/homebrew` with the output of `brew --prefix`.

## Check

Log in to a host and check it from another terminal:

```sh
ssh-voice-check myhost
```

`ssh-voice-check` records from `mac-mic` on each host you name and fails if the source is missing
or silent. macOS may ask for microphone access the first time.

## Update

```sh
brew update
brew upgrade ssh-voice
launchctl list | awk '$3 ~ /^ssh-voice\./ {print $3}' | xargs -n1 launchctl stop
```

The last command restarts the agents of all hosts with the new version. Open SSH sessions stay
open and get `mac-mic` back.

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
        agent[ssh-voice agent] -. starts .-> pulse
    end
    subgraph Host[Linux host]
        pw[Separate PipeWire process] --> src[mac-mic]
    end
    pulse -- Unix socket over SSH --> pw
```

1. `LocalCommand` in `ssh_config` asks `launchd` to run `ssh-voice HOST` after each login. If it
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
- List each host under one name only. Two names for one host start two agents that keep each other
  running.
- Homebrew has to belong to your macOS user. `ssh` rejects an included file that another user owns,
  and then connects to no host.
- A `LocalForward` or `RemoteForward` configured for the host also applies to the agent's
  connection. A port that is already taken stops the agent from connecting.

## Troubleshooting

| What | Command |
|---|---|
| Log | `tail ~/Library/Logs/ssh-voice.myhost.log` |
| Running agents | `launchctl list \| grep ssh-voice` |
| Stop until the next login | `launchctl remove ssh-voice.myhost` |

## Uninstall

Remove the `Include` line from `~/.ssh/config`, then stop the agents and remove the files:

```sh
launchctl list | awk '$3 ~ /^ssh-voice\./ {print $3}' | xargs -n1 launchctl remove
brew uninstall ssh-voice
brew untap zagrichanskiy/ssh-voice
rm -f ~/Library/Logs/ssh-voice.*.log
```

## Contributing

Report problems and propose changes as issues and pull requests on
[GitHub](https://github.com/zagrichanskiy/ssh-voice). `AGENTS.md` lists the files, the rules for
the code and how to check a change from a checkout.

## License

[MIT](LICENSE)
