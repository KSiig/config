#!/usr/bin/env bash
set -e

CONFIG_DIR="${HOME}/config"
# `install.sh zsh` sets up only the zsh config; no argument runs the full play.
ARGS=()
[[ "${1:-}" == "zsh" ]] && ARGS=(--tags zsh)

install_linux() {
  sudo apt update
  sudo apt upgrade -y
  sudo apt install -y python3 git pipx
  pipx install ansible --include-deps
  pipx ensurepath
  export PATH="${HOME}/.local/bin:${PATH}"
}

install_macos() {
  if ! command -v brew >/dev/null 2>&1; then
    /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
  fi
  eval "$(/opt/homebrew/bin/brew shellenv)"
  brew install ansible git
}

if [[ ! -d "${CONFIG_DIR}" ]]; then
  case "$(uname -s)" in
    Darwin) install_macos ;;
    Linux)  install_linux ;;
    *) echo "Unsupported OS: $(uname -s)" >&2; exit 1 ;;
  esac

  git clone https://github.com/KSiig/config "${CONFIG_DIR}"
fi

cd "${CONFIG_DIR}"
exec < /dev/tty
if [[ "$(uname -s)" == "Darwin" ]]; then
  ansible-playbook "${ARGS[@]}" playbook.yml
else
  ansible-playbook -K "${ARGS[@]}" playbook.yml
fi
