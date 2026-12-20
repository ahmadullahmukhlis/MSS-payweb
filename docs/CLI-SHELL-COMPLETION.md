# Shell completion

Generate static scripts with `pyweb completion bash`, `pyweb completion zsh`, or `pyweb completion fish`. Bash: `source <(pyweb completion bash)`. Zsh: save output as `_pyweb` in a directory on `fpath`, then initialize `compinit`. Fish: save output to `~/.config/fish/completions/pyweb.fish`. Scripts include registered commands and their long options; argument values are not completed. Regenerate after installing new commands. Only trusted project command providers should be loaded during generation. Existing library-level completion API remains unchanged.
