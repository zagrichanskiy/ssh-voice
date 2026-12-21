# ssh-voice

Use your Mac's built-in microphone on a Linux host you are logged in to over SSH, for example for
voice input in Claude Code running on that host.

Open an SSH session and a PipeWire source named `mac-mic` appears on the host a few seconds later.
Close the last session and it disappears after about a minute. Nothing is installed on the host.

## Requirements

| Mac | Linux host |
|---|---|
| Homebrew | PipeWire with `module-pulse-tunnel` and WirePlumber |
| A built-in microphone | `python3` |
| SSH login with a key, without a password prompt | A systemd user session (`XDG_RUNTIME_DIR`) |

## Installation

```sh
brew tap zagrichanskiy/ssh-voice https://github.com/zagrichanskiy/ssh-voice
brew install zagrichanskiy/ssh-voice/ssh-voice
```

Add to `~/.ssh/config`, with your own host names:

```
Host myhost otherhost
    Include /opt/homebrew/opt/ssh-voice/ssh_config
```

On an Intel Mac the path starts with `/usr/local` instead of `/opt/homebrew`.

Log in to a host, then check it from another terminal:

```sh
ssh-voice-check myhost
```

macOS may ask for microphone access the first time.

## Update

```sh
brew upgrade ssh-voice
launchctl list | awk '$3 ~ /^ssh-voice\./ {print $3}' | xargs -n1 launchctl stop
```

The second command restarts the running agents with the new version.

## Which source programs record from

- No default source chosen on the host: `mac-mic` becomes the default while it is connected.
- A default source chosen on the host: it stays the default, and programs select `mac-mic`
  explicitly.

To select it for Claude Code only, add this to `~/.bashrc` on the host:

```sh
if [ -n "$SSH_CONNECTION" ]; then
    alias claude='PIPEWIRE_NODE=mac-mic PULSE_SOURCE=mac-mic claude'
fi
```

## Security

- While `mac-mic` is connected, any process of your user on the host, and root, can record from
  the Mac's microphone.
- Any SSH connection to the host counts as a session, including background ones from editors and
  other tools.

## Limitations

- Only names listed under `Host` start the agent, and not for `scp`, `sftp` or sessions that reuse
  a `ControlMaster` connection.
- Hosts behind `ProxyJump` are not supported.
- List each host under one name only. Two names for one host start two agents.
- A `LocalForward` or `RemoteForward` configured for the host also applies to the agent's
  connection. A port that is already taken stops the agent from connecting.

## Troubleshooting

| What | Command |
|---|---|
| Log | `tail ~/Library/Logs/ssh-voice.myhost.log` |
| Stop until the next login | `launchctl remove ssh-voice.myhost` |

## Uninstall

Remove the `Include` line from `~/.ssh/config`, then:

```sh
launchctl list | awk '$3 ~ /^ssh-voice\./ {print $3}' | xargs -n1 launchctl remove
brew uninstall ssh-voice
brew untap zagrichanskiy/ssh-voice
```

## License

[MIT](LICENSE)
