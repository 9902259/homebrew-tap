cask "kiro-cli" do
  version "3.14.0"
  sha256 "743bd98c0a19eb3cc2f07ce22b732116c9cb48cd9ed4f8a2f497d8dad8c7d04d"

  url "https://desktop-release.q.us-east-1.amazonaws.com/#{version}/kirocli-universal-darwin.zip"
  name "Kiro CLI"
  desc "AI-powered productivity tool for the command-line"
  homepage "https://kiro.dev/docs/cli/"

  livecheck do
    url "https://desktop-release.q.us-east-1.amazonaws.com/latest/manifest.json"
    strategy :json do |json|
      json["version"]
    end
  end

  depends_on formula: ["bun", "python@3.15"]
  depends_on :macos

  command_wrapper "kiro-cli", content: <<~SH
    #!/bin/sh
    export PATH="#{HOMEBREW_PREFIX}/opt/bun/bin:#{HOMEBREW_PREFIX}/opt/python@3.15/libexec/bin:#{HOMEBREW_PREFIX}/bin:$PATH"
    export KIRO_NO_AUTO_UPDATE=1
    exec "#{staged_path}/kirocli/bin/kiro-cli" "$@"
  SH

  zap trash: [
    "~/.local/bin/kiro-cli",
    "~/.local/bin/kiro-cli-chat",
    "~/Library/Application Support/kiro-cli",
    "~/Library/Caches/com.amazon.codewhisperer",
    "~/Library/Caches/dev.kiro.cli",
    "~/Library/LaunchAgents/com.amazon.codewhisperer.launcher.plist",
    "~/Library/Preferences/dev.kiro.cli.plist",
    "~/Library/WebKit/com.amazon.codewhisperer",
  ]
end
