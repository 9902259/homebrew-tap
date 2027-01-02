cask "rabbit-os3" do
  version "0.1.88"
  sha256 "ead7558a44e51c450790b7f9380bab24242ec912288288c924aa689f8e6c17da"

  url "https://os3-app.rabbit.tech/mac/rabbit-OS3-#{version}-mac-universal.dmg"
  name "rabbit OS3"
  desc "AI assistant for desktop tasks, research and content creation"
  homepage "https://www.rabbit.tech/os3"

  livecheck do
    url :homepage
    regex(/rabbit-OS3-(\d+(?:\.\d+)+)-mac-universal\.dmg/i)
  end

  depends_on macos: ">= :big_sur"

  app "rabbit OS3.app"

  zap trash: "~/Library/Preferences/tech.rabbit.os3.client.plist"
end
