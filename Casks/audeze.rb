cask "audeze" do
  version "1.5.79"
  sha256 "7b99b6af3f2566fb43ce435ea3d5c47f589b1af4e9fa733fc1978bdfa9b4d63d"

  url "https://d33uvmgxncb29w.cloudfront.net/Audeze_App/Mac/Audeze_#{version}.pkg",
      verified: "d33uvmgxncb29w.cloudfront.net/Audeze_App/Mac/"
  name "Audeze"
  desc "Headset configuration, equalizer and firmware update utility"
  homepage "https://www.audeze.com/pages/audezeapp"

  livecheck do
    url "https://www.audeze.com/audeze-app-mac"
    regex(/Audeze[._-]v?(\d+(?:\.\d+)+)\.pkg/i)
    strategy :header_match
  end

  depends_on macos: :monterey

  pkg "Audeze_#{version}.pkg"

  uninstall quit:    "com.audeze.audeze",
            pkgutil: "com.audeze.audeze"

  caveats <<~EOS
    The vendor installer also adds a Maxwell head-tracking library to
    the current user's Dolby Atmos Renderer support directory. This
    shared integration is not removed automatically on uninstall.
  EOS
end
