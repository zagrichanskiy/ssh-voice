#!/usr/bin/python3
"""Usage: release.py VERSION ARCHIVE

Prints the Homebrew formula with the download URL of VERSION and the checksum of ARCHIVE.
"""
import hashlib
import re
import sys
from pathlib import Path


class ReleaseError(Exception):
    pass


class Formula:
    """The Homebrew formula text."""

    PATH = Path(__file__).resolve().parent / "Formula" / "ssh-voice.rb"
    URL = "https://github.com/zagrichanskiy/ssh-voice/releases/download/v{0}/ssh-voice-{0}.tar.gz"
    VERSION = re.compile(r"(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)")
    # Without the homepage line, a url and sha256 elsewhere would get a second pair.
    SOURCE = re.compile(
        r'^  homepage ".*"\n'
        r'(?P<source>(?:  url ".*/v(?P<version>[0-9.]+)/.*"\n  sha256 ".*"\n)?)'
        r'  license ', re.MULTILINE)

    def __init__(self, text):
        self._text = text

    def released(self, version, archive):
        """Return the formula text that installs the given version from the archive bytes."""
        numbers = self._numbers(version)
        places = list(self.SOURCE.finditer(self._text))
        if len(places) != 1:
            raise ReleaseError(f"found {len(places)} places for url and sha256, expected one")
        place = places[0]
        current = place["version"]
        if current and numbers < self._numbers(current):
            raise ReleaseError(f"{version} is lower than the released {current}")
        source = (f'  url "{self.URL.format(version)}"\n'
                  f'  sha256 "{hashlib.sha256(archive).hexdigest()}"\n')
        return self._text[:place.start("source")] + source + self._text[place.end("source"):]

    @classmethod
    def _numbers(cls, version):
        match = cls.VERSION.fullmatch(version)
        if match is None:
            raise ReleaseError(f"{version} is not a version like 1.2.3")
        return tuple(int(number) for number in match.groups())


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    version, archive = sys.argv[1:]
    formula = Formula(Formula.PATH.read_text())
    try:
        text = formula.released(version, Path(archive).read_bytes())
    except ReleaseError as error:
        sys.exit(str(error))
    sys.stdout.write(text)


if __name__ == "__main__":
    main()
