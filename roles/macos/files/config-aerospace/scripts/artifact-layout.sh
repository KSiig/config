#!/usr/bin/env bash
# Arrange the Claude artifact windows (Edge PWA) in workspace 7:
#   left column   = the artifacts gallery (claude.ai/code/artifacts), pinned
#   middle column = the artifact being read
#   right column  = every other artifact, oldest first, as v_tiles so each title bar shows
# Usage: artifact-layout.sh [new]
#   new  -> the newest window becomes the middle one (on-window-detected)
#   none -> the focused window becomes the middle one (the swap key)
# AeroSpace can't read the PWA's window titles, so the gallery is found by asking
# Edge for each window's URL and matching it to a window id by its frame. If that
# fails, the oldest window is taken as the gallery.
PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
ws=7
app_id=com.microsoft.edgemac.app.fmpnliohjhemenmnlpbfagaolkdacoja
state="${TMPDIR:-/tmp}/aerospace-artifact-main"
gallery_pct=24 main_pct=44

[[ $1 == new ]] && sleep 0.3 # let on-window-detected finish moving the new window here

ids=($(aerospace list-windows --workspace "$ws" --app-bundle-id "$app_id" --format '%{window-id}' | sort -n))
(( ${#ids[@]} >= 2 )) || exit 0
has() { [[ " ${ids[*]} " == *" $1 "* ]]; }

focused=$(aerospace list-windows --focused --format '%{window-id}' 2>/dev/null)
# State: "<middle id> <gallery id> <screen width>", then the ids the layout was built for
{ read -r saved saved_gallery saved_w; read -r -a known; } 2>/dev/null <"$state"
save() { printf '%s %s %s\n%s\n' "$main" "$gallery" "$screen_w" "${ids[*]}" >"$state"; }

to_right_edge() {
    for _ in {1..20}; do
        aerospace move --window-id "$1" --boundaries workspace --boundaries-action fail right 2>/dev/null || break
    done
}

# Sizes the columns, focuses the middle window and saves the state.
# $1 = number of windows in the right column
finish() {
    aerospace balance-sizes --workspace "$ws"
    if [[ -n $screen_w ]]; then
        # each resize takes from both neighbours, so size the middle one first
        (( $1 )) && aerospace resize --window-id "$main" width $(( screen_w * main_pct / 100 ))
        aerospace resize --window-id "$gallery" width $(( screen_w * gallery_pct / 100 ))
    fi
    aerospace focus --window-id "$main"
    save
}

# Swap key on a window in the right column: the columns already exist, so it
# trades places with the middle window in one step. On the middle window or the
# gallery the key still rebuilds the whole layout below (use that to repair it).
if [[ $1 != new && $focused != "$saved" && $focused != "$saved_gallery" ]] \
    && has "$focused" && has "$saved" && has "$saved_gallery" \
    && aerospace swap --window-id "$focused" left; then
    main=$focused gallery=$saved_gallery screen_w=$saved_w
    save
    exit 0
fi

# One new window while the columns already exist: it takes the middle and the
# old middle window joins the right column, in a few moves instead of a rebuild.
if [[ $1 == new && -n $saved_w ]] && has "$saved" && has "$saved_gallery"; then
    new=()
    for id in "${ids[@]}"; do [[ " ${known[*]} " == *" $id "* ]] || new+=("$id"); done
    if (( ${#new[@]} == 1 )); then
        main=${new[0]} gallery=$saved_gallery screen_w=$saved_w
        to_right_edge "$main" # wherever it opened, it is now the last column
        case $(( ${#ids[@]} - 3 )) in # windows already in the right column
            0) aerospace move --window-id "$main" left ;;
            1) aerospace move --window-id "$main" left
               aerospace move --window-id "$main" left
               aerospace join-with --window-id "$saved" right
               aerospace layout --window-id "$saved" v_tiles ;;
            *) aerospace move --window-id "$saved" right # into the right column
               aerospace move --window-id "$main" left   # into it as well
               aerospace move --window-id "$main" left ;; # and out on its left
        esac
        finish 1
        exit 0
    fi
fi

aerospace flatten-workspace-tree --workspace "$ws"
sleep 0.2 # frames settle into plain tiles, one distinct frame per window

# Prints "<gallery window id> <width of its screen>"
read -r gallery screen_w < <(osascript -l JavaScript - "${ids[@]}" <<'EOF' 2>/dev/null
ObjC.import('CoreGraphics'); ObjC.import('AppKit');
function run(ids) {
  const cg = ObjC.deepUnwrap(ObjC.castRefToObject($.CGWindowListCopyWindowInfo($.kCGWindowListOptionAll, 0)))
    .filter(c => ids.includes(String(c.kCGWindowNumber)));
  const w = Application('Microsoft Edge').windows().find(w => w.activeTab.url().includes('claude.ai/code/artifacts'));
  if (!w) return '';
  const b = w.bounds();
  const m = cg.find(c => c.kCGWindowBounds.X === b.x && c.kCGWindowBounds.Y === b.y
                    && c.kCGWindowBounds.Width === b.width && c.kCGWindowBounds.Height === b.height);
  if (!m) return '';
  const ss = $.NSScreen.screens;
  for (let i = 0; i < ss.count; i++) {
    const f = ss.objectAtIndex(i).visibleFrame;
    if (b.x >= f.origin.x && b.x < f.origin.x + f.size.width) return `${m.kCGWindowNumber} ${f.size.width}`;
  }
  return `${m.kCGWindowNumber}`;
}
EOF
)
has "$gallery" || gallery=${ids[0]}
artifacts=()
for id in "${ids[@]}"; do [[ $id == "$gallery" ]] || artifacts+=("$id"); done

if [[ $1 == new ]]; then main=${artifacts[${#artifacts[@]}-1]}
elif has "$focused" && [[ $focused != "$gallery" ]]; then main=$focused
elif has "$saved" && [[ $saved != "$gallery" ]]; then main=$saved
else main=${artifacts[${#artifacts[@]}-1]}
fi
others=()
for id in "${artifacts[@]}"; do [[ $id == "$main" ]] || others+=("$id"); done

aerospace layout --window-id "$gallery" h_tiles
for id in "$gallery" "$main" "${others[@]}"; do to_right_edge "$id"; done

if (( ${#others[@]} >= 2 )); then
    aerospace join-with --window-id "${others[1]}" left
    for id in "${others[@]:2}"; do
        aerospace move --window-id "$id" left
    done
    aerospace layout --window-id "${others[0]}" v_tiles
fi

finish "${#others[@]}"
