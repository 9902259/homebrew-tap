# Homebrew tap

This tap packages Kraken CLI, Kraken Desktop, Freefall, and the OpenMono font families for Homebrew.

## Add the tap

This is a private repository. Use a GitHub account with access. If Git is already authenticated to GitHub, skip the two `gh auth` commands.

```sh
gh auth login --hostname github.com --git-protocol https
gh auth setup-git --hostname github.com
brew tap 9902259/tap
brew trust --tap 9902259/tap
```

Trusting the tap allows Homebrew to load its current and future package definitions.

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

## Package updates

[Update Homebrew packages](https://github.com/9902259/homebrew-tap/actions/workflows/update-packages.yml) checks upstream releases daily at 03:23 UTC and can also be run manually. It verifies the release downloads, checks that Homebrew loads the recipes, and builds and tests Kraken CLI when its formula changes. Validated updates are committed to `main`.
