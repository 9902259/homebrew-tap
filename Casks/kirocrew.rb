cask "kirocrew" do
  version "0.16.1"
  sha256 "74005fc2cc9d92f5ce2452f5e1fb5e11a49cb37e2d5f6bb3338ebea5ee1a013a"

  url "https://github.com/kirodotdev/KiroCrew/releases/download/v#{version}/KiroCrew-#{version}-universal.dmg"
  name "Kiro Crew"
  desc "Persistent AI development workspace with multi-agent support"
  homepage "https://kiro.dev/docs/crew/"

  livecheck do
    url "https://updates.crew.kiro.dev/feed/stable/latest-mac.yml"
    strategy :electron_builder
  end

  auto_updates true
  depends_on formula: "9902259/tap/kirocrew-gateway"
  depends_on macos: :ventura

  app "KiroCrew.app"

  zap trash: [
    "~/.cache/kirocrew-desktop-updater",
    "~/.config/kirocrew-desktop",
    "~/.kirocrew.breadcrumb",
    "~/Library/Application Support/com.apple.sharedfilelist/com.apple.LSSharedFileList.ApplicationRecentDocuments/com.amazon.kiro.crew.sfl*",
    "~/Library/Application Support/kirocrew-desktop",
    "~/Library/Application Support/kirocrew-electron-mac",
    "~/Library/Logs/kirocrew-desktop",
    "~/Library/Preferences/com.amazon.kiro.crew.plist",
  ]

  caveats <<~EOS
    To use Homebrew Python instead of the desktop app's bundled gateway,
    start kirocrew gateway --no-open first, then open KiroCrew.app.
    Use brew upgrade for the separate gateway.
  EOS
end
