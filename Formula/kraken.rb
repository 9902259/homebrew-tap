class Kraken < Formula
  desc "Trade and manage a Kraken account from the terminal"
  homepage "https://github.com/krakenfx/kraken-cli"
  url "https://github.com/krakenfx/kraken-cli/archive/refs/tags/v0.6.0.tar.gz"
  sha256 "fd8353586920ae867c1cdaa2485a1cc04392f497856227f8a69dfcc3b449698e"
  license "MIT"

  depends_on "cmake" => :build
  depends_on "rust" => :build

  def install
    # Match the upstream release's optional DuckDB recording support.
    system "cargo", "install", *std_cargo_args(path: "crates/kraken-cli", features: ["record-duckdb"])
  end

  test do
    assert_match version.to_s, shell_output("#{bin}/kraken --version")
    assert_match "kraken-mcp", shell_output("#{bin}/kraken-mcp --help")
    assert_match "kraken-shell", shell_output("#{bin}/kraken-shell --help")
  end
end
