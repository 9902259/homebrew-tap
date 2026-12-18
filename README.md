# OpenMono Homebrew tap

This local macOS tap packages OpenMono, OpenMono Kinky, and OpenMono Nerd using the [upstream cask definitions](https://github.com/anomalyco/openmono/tree/6a91729ee0fcdd22894bac658db77145cf128401/packaging/homebrew/Casks).

From this directory, register the tap and install the families you want.

```sh
brew tap local/openmono "$PWD"
brew trust --cask local/openmono/font-openmono local/openmono/font-openmono-kinky local/openmono/font-openmono-nerd
brew install --cask local/openmono/font-openmono
brew install --cask local/openmono/font-openmono-kinky
brew install --cask local/openmono/font-openmono-nerd
```

If you previously installed a family by hand, move its existing TTF files out of `~/Library/Fonts` before installing. To let Homebrew replace those files in place, add `--force` to the corresponding install command.
