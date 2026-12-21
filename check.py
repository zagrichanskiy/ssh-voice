#!/usr/bin/python3
"""Usage: ssh-voice-check HOST...

Records two seconds from mac-mic on every HOST and fails if it is missing or silent.
It does not start the tunnel: an SSH session to HOST has to be open already.
"""
import shlex
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

RECORD = '''
import array, json, os, subprocess, sys, tempfile
nodes = json.loads(subprocess.check_output(["pw-dump"], timeout=10))
names = [((n.get("info") or {}).get("props") or {}).get("node.name") for n in nodes]
if "mac-mic" not in names:
    sys.exit("no mac-mic source")
with tempfile.TemporaryDirectory() as d:
    path = os.path.join(d, "r.wav")
    subprocess.run(["timeout", "3", "pw-record", "--target", "mac-mic", "--rate", "16000",
                    "--channels", "1", "--format", "s16", path],
                   stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                   stderr=subprocess.DEVNULL)
    data = open(path, "rb").read()[44:]
samples = array.array("h", data[:len(data) // 2 * 2])
if len(samples) < 16000:
    sys.exit("recorded only %d samples" % len(samples))
peak = max(abs(s) for s in samples)
if peak == 0:
    sys.exit("silence")
print("ok, peak %d" % peak)
'''


class HostCheck:
    TIMEOUT = 30
    OPTIONS = ("BatchMode=yes", "ConnectTimeout=10", "LogLevel=ERROR", "PermitLocalCommand=no")

    def __init__(self, host):
        self.host = host
        self.passed = False
        self.message = "timed out"

    def run(self):
        options = [word for option in self.OPTIONS for word in ("-o", option)]
        try:
            result = subprocess.run(
                ["ssh", "-T", *options, self.host, "python3 -c " + shlex.quote(RECORD)],
                stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                text=True, timeout=self.TIMEOUT,
            )
        except subprocess.TimeoutExpired:
            return
        self.passed = result.returncode == 0
        self.message = result.stdout.strip()


def main():
    checks = [HostCheck(host) for host in sys.argv[1:]]
    if not checks:
        sys.exit(__doc__)
    with ThreadPoolExecutor() as pool:
        list(pool.map(HostCheck.run, checks))
    for check in checks:
        print(f"{check.host}: {check.message}")
    sys.exit(0 if all(check.passed for check in checks) else 1)


if __name__ == "__main__":
    main()
