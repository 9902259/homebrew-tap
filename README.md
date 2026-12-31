# Homebrew tap

This tap packages CCodium, Kraken CLI, Kraken Desktop, Freefall, Kiro, Audeze, rabbit OS3, and the OpenMono font families for Homebrew.

## Add the tap

This is a private repository. Use a GitHub account with access. If Git is already authenticated to GitHub, skip the two `gh auth` commands.

```sh
gh auth login --hostname github.com --git-protocol https
gh auth setup-git --hostname github.com
brew tap 9902259/tap
brew trust --tap 9902259/tap
```

Trusting the tap allows Homebrew to load its current and future package definitions.

## Install CCodium

CCodium is an independent Bun coding assistant with Anthropic Messages, OpenAI Responses and Chat Completions support. Install the current source with Bun or the pinned release with Homebrew.

```sh
bun install -g github:9902259/homebrew-tap#main
```

```sh
brew install --formula 9902259/tap/ccodium
```

See [CCodium setup and file approvals](ccodium/README.md).

## Install Kraken

```sh
brew install --formula 9902259/tap/kraken
brew install --cask 9902259/tap/kraken-desktop
```

The formula provides the `kraken`, `kraken-mcp`, and `kraken-shell` commands. The cask installs the macOS desktop app.

## Install Freefall

Freefall requires an Apple silicon Mac running macOS Sonoma or later.

```sh
brew install --cask 9902259/tap/freefall
```

## Install OpenMono

Install the families you want. These casks use the [upstream OpenMono definitions](https://github.com/anomalyco/openmono/tree/6a91729ee0fcdd22894bac658db77145cf128401/packaging/homebrew/Casks).

```sh
brew install --cask 9902259/tap/font-openmono
brew install --cask 9902259/tap/font-openmono-kinky
brew install --cask 9902259/tap/font-openmono-nerd
```

If you previously installed a family by hand, move its existing TTF files out of `~/Library/Fonts` before installing. To let Homebrew replace those files in place, add `--force` to the corresponding install command.

## Install Kiro

```sh
brew install --cask 9902259/tap/kiro 9902259/tap/kiro-cli 9902259/tap/kirocrew
```

Kiro IDE and Kiro CLI are the original vendor binaries, with brewed Bun and
Python 3.15 on the PATH of their terminal launchers. This does not replace
their internal runtime: [Kiro CLI embeds Bun](https://kiro.dev/blog/agents-run-for-days/),
and there is no documented external Bun override. Finder/Dock launch of the
IDE inherits the normal macOS GUI environment.

The Crew cask also installs the separate `kirocrew-gateway` formula, which
uses the published Kiro Crew wheel with Homebrew Python in an isolated
environment. Install only the gateway with
`brew install 9902259/tap/kirocrew-gateway` (install the Kiro CLI separately
for the default agent). To use it with the desktop app, quit the app first,
start `kirocrew gateway --no-open`, wait for it to be ready, then open the
app. [Crew can reuse an existing gateway](https://github.com/kirodotdev/KiroCrew/blob/v0.16.1/website/electron/README.md).
Launching Crew directly when no gateway is running uses its bundled Python
instead. Use Brew rather than Crew's self-update to upgrade the formula;
after a Python minor-version change the gateway needs a rebuild. The wheel
itself is pinned with a checksum; its Python dependencies resolve from PyPI
at install time (wheels only). Python 3.15 is newer than the upstream tested
baseline; compatibility is checked in CI.

Bun follows the installed Homebrew `bun` formula; as of December 22, 2026,
Core has 1.4.5 and the [official Bun tap](https://github.com/oven-sh/homebrew-bun)
has 1.5.0. Python follows Homebrew's current 3.15 series.

Cask definitions are adapted from [Homebrew/homebrew-cask](https://github.com/Homebrew/homebrew-cask/tree/main/Casks/k).
See [the preserved BSD license](LICENSE-homebrew-casks).

## Install Audeze

```sh
brew install --cask 9902259/tap/audeze
```

The [current Audeze App](https://www.audeze.com/pages/audezeapp) supports Maxwell,
Maxwell 2 and Maxwell 2 ANC. Its vendor installer is universal (Intel and Apple
silicon), requires macOS Monterey or later, and also installs the Maxwell head-tracking
integration for Dolby Atmos Renderer. The tap uses the version in the
[official release notes](https://www.audeze.com/pages/app-update-notes) and
download filename because the internal bundle version is not updated.
The legacy Audeze HQ app is not included.

## Install rabbit OS3

The [universal desktop app](https://www.rabbit.tech/os3) supports Intel and Apple silicon Macs running macOS Big Sur or later.

```sh
brew install --cask 9902259/tap/rabbit-os3
```

## Package updates

[Update Homebrew packages](https://github.com/9902259/homebrew-tap/actions/workflows/update-packages.yml) checks upstream releases daily at 03:23 UTC and can also be run manually. It verifies the release downloads, checks that Homebrew loads the recipes, and builds and tests Kraken CLI or the Crew gateway when its formula changes. Validated updates are committed to `main`.
