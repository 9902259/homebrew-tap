class KirocrewGateway < Formula
  desc "Kiro Crew gateway using Homebrew Python"
  homepage "https://kiro.dev/docs/crew/"
  version "0.17.0"
  license "Apache-2.0"
  revision 1

  on_arm do
    url "https://github.com/kirodotdev/KiroCrew/releases/download/v#{version}/kirocrew-#{version}-py3-none-macosx_11_0_arm64.whl",
        using: :nounzip
    sha256 "b0331fbcfc8fc3d36e6d500f70c1020b6ea785bf717fdc774ef377ab2076121e"
  end
  on_intel do
    url "https://github.com/kirodotdev/KiroCrew/releases/download/v#{version}/kirocrew-#{version}-py3-none-macosx_11_0_x86_64.whl",
        using: :nounzip
    sha256 "b6c978c5b8a9925ebbb4c362ff90ec38ed594251e3feb3af3937cb981907f4d5"
  end

  depends_on "uv" => :build
  depends_on "bun"
  depends_on "python@3.15"
  depends_on :macos

  # Wheels ship relocatable Mach-O libraries with @rpath install names.
  # Rewriting those IDs to absolute Cellar paths can exceed their header padding.
  preserve_rpath

  def install
    python = Formula["python@3.15"].opt_bin/"python3.15"
    wheel = "kirocrew-#{version}-py3-none-macosx_11_0_#{Hardware::CPU.arm? ? "arm64" : "x86_64"}.whl"
    # Homebrew stages :nounzip sources under the upstream filename.
    # Resolve dependencies at install time, from PyPI only; Crew itself is the
    # checksummed upstream release wheel, not the unrelated PyPI name.
    system python, "-m", "venv", "--without-pip", libexec
    # Keep the resolver cache inside the build directory.
    ENV["UV_CACHE_DIR"] = (buildpath/"uv-cache").to_s
    system Formula["uv"].opt_bin/"uv", "pip", "install", "--no-config",
           "--no-python-downloads", "--python", libexec/"bin/python",
           "--only-binary", ":all:", "--index-url", "https://pypi.org/simple", wheel
    bin.mkpath
    (bin/"kirocrew").write <<~SH
      #!/bin/sh
      unset PYTHONHOME PYTHONPATH
      export PATH="#{Formula["bun"].opt_bin}:#{Formula["python@3.15"].opt_libexec}/bin:#{HOMEBREW_PREFIX}/bin:$PATH"
      export KIRO_NO_AUTO_UPDATE=1
      if [ -z "$KIROCREW_KIRO_BIN" ] && [ -x "#{HOMEBREW_PREFIX}/bin/kiro-cli" ]; then
        export KIROCREW_KIRO_BIN="#{HOMEBREW_PREFIX}/bin/kiro-cli"
      fi
      exec "#{libexec}/bin/python" -s -P -m kiro_crew "$@"
    SH
    chmod 0755, bin/"kirocrew"
  end

  test do
    assert_match version.to_s, shell_output("#{bin}/kirocrew --version")
    assert_match "--no-open", shell_output("#{bin}/kirocrew gateway --help")
    system libexec/"bin/python", "-c", "import aiohttp, numpy, cryptography, rjieba, yaml"
  end
end
