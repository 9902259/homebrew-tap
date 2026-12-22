cask "kiro" do
  arch arm: "arm64", intel: "x64"

  version "1.7.61"
  sha256 arm:   "0bfe5c1771a709032bdda8417d1589af06744ccdff40d21d7a410772b53b3d41",
         intel: "4420f1aefbd9e7f36c54de98c158d1f107b94d04e97b934cea61a42d19c92b6f"

  url "https://prod.download.desktop.kiro.dev/releases/stable/darwin-#{arch}/signed/#{version}/kiro-ide-#{version}-stable-darwin-#{arch}.dmg"
  name "kiro"
  desc "Agent-centric IDE with spec-driven development"
  homepage "https://kiro.dev/"

  livecheck do
    url "https://prod.download.desktop.kiro.dev/stable/metadata-dmg-darwin-#{arch}-stable.json"
    strategy :json do |json|
      json["releases"]&.map do |release|
        release.dig("updateTo", "version")
      end
    end
  end

  auto_updates true
  depends_on formula: ["bun", "python@3.15"]
  depends_on macos: :ventura

  app "Kiro.app"
  command_wrapper "kiro", content: <<~SH
    #!/bin/sh
    export PATH="#{HOMEBREW_PREFIX}/opt/bun/bin:#{HOMEBREW_PREFIX}/opt/python@3.15/libexec/bin:#{HOMEBREW_PREFIX}/bin:$PATH"
    exec "#{appdir}/Kiro.app/Contents/Resources/app/bin/code" "$@"
  SH

  uninstall quit: "dev.kiro.desktop"

  zap trash: [
        "~/Library/Application Support/com.apple.sharedfilelist/com.apple.LSSharedFileList.ApplicationRecentDocuments/dev.kiro.desktop.sfl*",
        "~/Library/Application Support/Kiro",
        "~/Library/Preferences/dev.kiro.desktop.plist",
        "~/Library/Saved Application State/dev.kiro.desktop.savedState",
      ],
      rmdir: "~/.kiro"
end
