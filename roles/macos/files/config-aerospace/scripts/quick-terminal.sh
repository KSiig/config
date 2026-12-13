#!/usr/bin/env bash
# The Ghostty quick terminal: a panel that sits outside AeroSpace's workspaces.
# On the ultrawide it lives in a strip on the right that gaps.outer.right
# keeps free of tiled windows; the strip exists only while the panel shows.
#
#   quick-terminal.sh         Jump to the panel (showing it if hidden), or from
#                             the panel back to the window AeroSpace has
#                             focused. Without the ultrawide there is no
#                             strip, so jumping back also hides the panel.
#   quick-terminal.sh toggle  Show or hide the panel on any screen.
#   quick-terminal.sh sync    Hammerspoon runs this when a screen is plugged in
#                             or out: hide without the ultrawide, show with it.
export PATH="/opt/homebrew/bin:$PATH" # Hammerspoon's PATH has no Homebrew
monitor="${QUICK_TERMINAL_MONITOR:-LG ULTRAWIDE}"
config=$(realpath ~/.aerospace.toml)

has_strip=false
aerospace list-monitors --format '%{monitor-name}' | grep -qxF "$monitor" && has_strip=true

panel_visible() {
  [ "$(osascript -e 'tell application "System Events" to tell process "Ghostty" to return (every window whose subrole is "AXFloatingWindow") is not {}' 2>/dev/null)" = true ]
}

panel_focused() {
  [ "$(osascript -e 'tell application "System Events"
    if not (frontmost of process "Ghostty") then return false
    tell process "Ghostty" to return (subrole of (value of attribute "AXFocusedWindow")) is "AXFloatingWindow"
  end tell' 2>/dev/null)" = true ]
}

# AeroSpace has no command to change a gap, so rewrite the ultrawide's right
# gap in the config (1108 = strip, 8 = no strip) and reload it
set_strip() {
  $has_strip || return
  grep -q "monitor\.'LG ULTRAWIDE' = $1 " "$config" && return
  sed -i '' -E "s/(monitor\.'LG ULTRAWIDE' = )[0-9]+/\1$1/" "$config"
  aerospace reload-config
}

toggle_panel() {
  osascript -e 'tell application "Ghostty" to perform action "toggle_quick_terminal" on terminal 1' > /dev/null
}

show_panel() {
  set_strip 1108
  # Toggling the panel in also focuses it
  panel_visible || { toggle_panel; sleep 0.5; }
  # Ghostty sits the panel flush against the screen edge; on the ultrawide,
  # move it in by the 8px outer gap (x = 3440 - 8 - 1092). Ghostty forces full
  # height, so the bottom gap cannot be matched without patching Ghostty.
  move=''
  $has_strip && move='set position of quick to {2340, 30}'
  osascript <<APPLESCRIPT
tell application "System Events" to tell process "Ghostty"
  set quick to first window whose subrole is "AXFloatingWindow"
  $move
  set frontmost to true
  set value of attribute "AXMain" of quick to true
  perform action "AXRaise" of quick
end tell
APPLESCRIPT
}

hide_panel() {
  panel_visible && toggle_panel
  set_strip 8
}

# AeroSpace never sees focus move to the panel, however it got there, so its
# focused window is still the one to go back to. For the same reason
# `aerospace focus` alone is a no-op: bring that window's app to the front first
return_focus() {
  read -r id pid < <(aerospace list-windows --focused --format '%{window-id} %{app-pid}')
  [ -n "$pid" ] || return
  osascript -e "tell application \"System Events\" to set frontmost of (first process whose unix id is $pid) to true"
  aerospace focus --window-id "$id"
}

case "$1" in
  sync)
    if $has_strip; then show_panel; else hide_panel; fi
    ;;
  toggle)
    if panel_visible; then
      panel_focused && was_focused=true
      hide_panel
      [ -n "$was_focused" ] && return_focus
    else
      show_panel
    fi
    ;;
  *)
    if panel_focused; then
      $has_strip || hide_panel
      return_focus
    else
      show_panel
    fi
    ;;
esac
