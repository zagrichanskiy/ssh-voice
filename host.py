"""Runs on the Linux host. remote-voice passes it over SSH; nothing is installed.

prepare  stop the previous connection, write the configuration, print the socket path
serve    run mac-mic in its own PipeWire process until the SSH connection closes stdin
"""
import os
import shutil
import subprocess
import sys
import threading
from pathlib import Path


class MicrophoneSource:
    """The mac-mic source and its files in the user runtime directory."""

    PIPEWIRE = """\
context.properties = { log.level = 1 }
context.spa-libs = {
    audio.convert.* = audioconvert/libspa-audioconvert
    support.*       = support/libspa-support
}
context.modules = [
    { name = libpipewire-module-rt  flags = [ ifexists nofail ] }
    { name = libpipewire-module-protocol-native }
    { name = libpipewire-module-client-node }
    { name = libpipewire-module-adapter }
    { name = libpipewire-module-pulse-tunnel
      args = {
          tunnel.mode = source
          pulse.server.address = "unix:@SOCKET@"
          stream.props = {
              node.name = "mac-mic"
              node.description = "Mac microphone"
              priority.session = @PRIORITY@
          }
      }
    }
]
"""

    # File descriptors cannot cross the SSH tunnel, so shared memory must be off.
    CLIENT = "enable-shm = no\nenable-memfd = no\n"

    # Streams whose own target is missing fall back to the source with the highest
    # priority, so mac-mic leads only where the user has not chosen a default source.
    PRIORITY_DEFAULT = 3000
    PRIORITY_LAST = 1

    def __init__(self, runtime_directory):
        self._directory = Path(runtime_directory) / "remote-voice"
        self._socket = self._directory / "pulse.sock"
        self._pipewire_conf = self._directory / "pipewire.conf"
        self._client_conf = self._directory / "client.conf"

    def prepare(self):
        previous = f"^pipewire -c {self._pipewire_conf}"
        subprocess.run(["pkill", "-u", str(os.getuid()), "-f", previous])
        shutil.rmtree(self._directory, ignore_errors=True)
        self._directory.mkdir(mode=0o700)
        self._pipewire_conf.write_text(
            self.PIPEWIRE
            .replace("@SOCKET@", str(self._socket))
            .replace("@PRIORITY@", str(self._priority())))
        self._client_conf.write_text(self.CLIENT)
        print(self._socket)

    def _priority(self):
        chosen = subprocess.run(
            ["pw-metadata", "0", "default.configured.audio.source"],
            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, text=True, timeout=5,
        ).stdout
        if "value:" in chosen and '"mac-mic"' not in chosen:
            return self.PRIORITY_LAST
        return self.PRIORITY_DEFAULT

    def serve(self):
        pipewire = subprocess.Popen(
            ["pipewire", "-c", str(self._pipewire_conf)],
            stdin=subprocess.DEVNULL,
            env={**os.environ, "PULSE_CLIENTCONFIG": str(self._client_conf)},
        )
        threading.Thread(target=self._stop_on_disconnect, args=[pipewire], daemon=True).start()
        sys.exit(pipewire.wait())

    @staticmethod
    def _stop_on_disconnect(pipewire):
        while os.read(0, 4096):
            pass
        pipewire.terminate()


source = MicrophoneSource(os.environ["XDG_RUNTIME_DIR"])
{"prepare": source.prepare, "serve": source.serve}[sys.argv[1]]()
