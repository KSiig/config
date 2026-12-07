# Kasper Siig's Config

This repo sets up my terminal and my Mac. It runs in two modes:

- **Full setup.** On an Apple silicon Mac it rebuilds the whole machine: Homebrew apps, CLIs, dotfiles, AeroSpace, Hammerspoon, Claude Code and agent skills. On Linux (including a Docker container) it sets up the full shell environment: zsh, tmux, Neovim, Node.js and Homebrew.
- **zsh only.** Just oh-my-zsh, its plugins and the zsh dotfiles. Nothing else is installed or changed.

Intel Macs are not supported.

# Motivation

I tend to work in many various shells. Whether it's because I'm changing PCs, or because I'm working inside a Docker container, I'm always missing that one command, or that one tool.

This project is meant to solve that, so I can always get my shell up'n'running like I'm used to. No matter where I am

# Built With

Here's a comprehensive list of the tools used in this project, and why they're used.

- Ansible - The core of everything. It takes care of setting up the terminal as it should be
- Molecule - Used to test the various roles
- Docker - Used as a driver for Molecule

# Usage

Both modes start with the same script. It installs Ansible (with Homebrew on a Mac, with pipx on Linux), clones this repo to `~/config` and runs `playbook.yml`.

## Mode 1: set up an entire Mac

On a fresh Apple silicon Mac:

1. Run the full play:

   ```bash
   curl -fsSL https://raw.githubusercontent.com/KSiig/config/main/install.sh | bash
   ```

   Or, with the repo already cloned:

   ```bash
   cd ~/config
   ansible-playbook playbook.yml
   ```

2. If you have access to the private overlay (see [Private overlay](#private-overlay)), sign in to GitHub, clone it and link it. `gh` is installed by step 1.

   ```bash
   gh auth login
   gh repo clone KSiig/config-private ~/config-private
   ~/config/roles/macos/files/link-config.sh
   ```

3. Work through the manual steps the play printed at the end (`roles/macos/files/MANUAL.txt`), and put back the files listed under [Not in git](#not-in-git).

On Linux the same command sets up the full shell environment instead. The macOS steps skip themselves there.

## Mode 2: set up only the zsh config

On a Mac or on Linux, including a Docker container:

```bash
curl -fsSL https://raw.githubusercontent.com/KSiig/config/main/install.sh | bash -s -- zsh
```

Or, with the repo already cloned:

```bash
cd ~/config
ansible-playbook -K playbook.yml --tags zsh
```

This runs only the `zsh` role. It installs zsh on Debian or Ubuntu and makes it the login shell, clones oh-my-zsh and its plugins, and links the dotfiles from `roles/zsh/files` into your home folder. Existing files with the same names are replaced by links. `-K` asks for your sudo password, which the Debian steps need; on a Mac you can leave it out.

# What the full Mac setup does

Ansible installs the Homebrew bundle without a terminal, so it leaves casks that can prompt for an administrator password to you. After the play, use `scripts/install-sudo-casks.sh` and `scripts/install-remaining-sudo-casks.sh` from your terminal to finish installing them. `openai-whisper` pulls PyTorch, so the Homebrew step takes a while. At the end the play prints `roles/macos/files/MANUAL.txt`.

The role installs the Homebrew bundle, CLIs that are not in Homebrew (npm globals, pipx, uv, rustup, Plannotator, cc-clip, Swiftly), dotfiles, agent skills, VS Code extensions, and LaunchAgents.

Left out on purpose: WiFiMan, BlueStacks, Autodesk Fusion, Parsec, Raspberry Pi Imager, Google Drive, MiniMax Code, WireGuard.

## Not in git

This repo is public. These are not in git. Put them back before relying on the machine:

- `~/.creds`
- `~/.ssh/` (private keys and the config for `openclaw`, `pi`, and `workbox`)
- `gh auth login` (`~/.config/gh/hosts.yml` is not in git)
- `~/.kube/config`
- Claude login (`~/.claude/.credentials.json` is not in git)
- Grok login (`~/.grok/auth.json` and `mcp_credentials.json` are not in git)
- In `~/.creds`, export `TAILNET_MAGICDNS_SUFFIX` and `TAILSCALE_WORKBOX_IPV4`. The values were removed from `~/.zcustom` and are not stored here. Copy them off the old Mac before wiping.

## Not installed from Homebrew

- Xcode, from the App Store (`xcodes` and `mas` are installed)
- Amphetamine, from the App Store
- PDFgear, from the vendor
- Google Docs, Sheets, and Slides (no cask)
- AeroSpace comes back as the stable cask. The old `aerospace-dev` cask pointed at a local build zip.

Sign in again to 1Password, Docker, az, and the browser.

## Private overlay

A few files cannot live in a public repo: work-specific rules and aliases, brand files for the `visual-aid` skill, the voice sample for the speech hook, and extra Claude Code settings. They live in a private repo cloned to `~/config-private`. `link-config.sh` links them when that folder exists and skips them when it does not, so this repo works on its own.

## Agent skills

`~/.agents/skills` is a normal folder. `link-config.sh` links each skill from `roles/macos/files/agents-skills` into it, so skills installed by other tools stay out of git. `~/.claude/skills` points at the same folder.

# Testing

This project uses [Molecule](https://github.com/ansible-community/molecule) to test the roles. In order to test a role, simply go to the root folder of the role (i.e `./roles/tmux/`) and type the following.

```bash
molecule test
```

## Prerequisites

The following should be installed before you're able to run Molecule:

- Molecule | `pip3 install molecule`
- Molecule Docker driver | `pip3 install molecule-docker`
- Pytest | `pip3 install pytest`
