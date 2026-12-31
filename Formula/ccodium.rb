class Ccodium < Formula
  desc "Terminal coding assistant with user-approved file access"
  homepage "https://github.com/9902259/homebrew-tap/tree/main/ccodium"
  url "https://github.com/9902259/homebrew-tap/archive/acd6d4c9e274faed842f0ecacafb9f2eb968e4705db21b2975ea570915090ce1.tar.gz"
  version "0.1.0"
  sha256 "b4d8ec525c9a2a512fb7b4448c8b1812cb118c592fe143987c4d88256119dc2e"
  license "MIT"

  depends_on "bun"

  def install
    libexec.install "package.json", "ccodium"
    (bin/"ccodium").write <<~SH
      #!/bin/sh
      exec "#{Formula["bun"].opt_bin}/bun" "#{libexec}/ccodium/cli.ts" "$@"
    SH
  end

  test do
    assert_equal version.to_s, shell_output("#{bin}/ccodium --version").strip
    assert_match "anthropic|responses|chat", shell_output("#{bin}/ccodium --help")
  end
end
