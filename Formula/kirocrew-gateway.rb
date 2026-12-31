class KirocrewGateway < Formula
  desc "Kiro Crew gateway using Homebrew Python"
  homepage "https://kiro.dev/docs/crew/"
  version "0.17.1"
  license "Apache-2.0"
  revision 1

  on_arm do
    url "https://github.com/kirodotdev/KiroCrew/releases/download/v#{version}/kirocrew-#{version}-py3-none-macosx_11_0_arm64.whl",
        using: :nounzip
    sha256 "463362e07e36906ac3d70758f87b55c5ad2a7c91847b40ee86986fef2d903e6c"
  end
  on_intel do
    url "https://github.com/kirodotdev/KiroCrew/releases/download/v#{version}/kirocrew-#{version}-py3-none-macosx_11_0_x86_64.whl",
        using: :nounzip
    sha256 "3dbe25a73641659b4e4dead4c47fe396db6f8d40162de1cabb29c6a0b1438eec"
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
