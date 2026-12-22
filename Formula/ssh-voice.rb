class SshVoice < Formula
  desc "Use the Mac's built-in microphone on Linux hosts over SSH"
  homepage "https://github.com/zagrichanskiy/ssh-voice"
  url "https://github.com/zagrichanskiy/ssh-voice.git", tag: "v0.1.0"
  license "MIT"
  head "https://github.com/zagrichanskiy/ssh-voice.git", branch: "main"

  depends_on :macos
  depends_on "pulseaudio"

  def install
    inreplace "ssh_config", "@HOMEBREW_PREFIX@", HOMEBREW_PREFIX
    inreplace "ssh-voice", "/opt/homebrew/bin:/usr/local/bin", "#{HOMEBREW_PREFIX}/bin"
    # ssh refuses a group-writable file.
    chmod 0644, "ssh_config"
    prefix.install "ssh_config"
    libexec.install "ssh-voice", "host.py"
    bin.install "check.py" => "ssh-voice-check"
  end

  def caveats
    <<~EOS
      Add to ~/.ssh/config, with your own host names:
        Host myhost otherhost
            Include #{opt_prefix}/ssh_config

      After an upgrade, restart the running agents:
        launchctl list | awk '$3 ~ /^ssh-voice\\./ {print $3}' | xargs -n1 launchctl stop
    EOS
  end

  test do
    assert_match "Usage", shell_output("#{bin}/ssh-voice-check 2>&1", 1)
  end
end
