# Qalam — Standard Persian Keyboard Layout

**Qalam** (قلم) is an [Omarchy](https://omarchy.org/) bar plugin with one job: a
single on/off switch that adds or removes the **standard Persian keyboard
layout**.

![Qalam's card on the Omarchy bar](preview.png)

"Standard Persian" here is XKB's built-in `ir` layout with its `pes` variant
(ISIRI 9147) — the same mapping Windows calls *Persian (Standard)*:

| Key | Types |
| --- | --- |
| `Shift` + `7` | `،` |
| `M` | `پ` |
| `L` | `م` |
| `;` | `ک` |
| `'` | `گ` |

Nothing is installed system-wide and no password is needed. The plugin only
manages `kb_layout` in `~/.config/hypr/input.lua`, so the choice survives
Hyprland reloads, restarts and logins, and is undone cleanly by switching the
toggle off.

## Install

```bash
omarchy plugin add https://github.com/GhostErfan/standard-persian-keyboard-layout.git --enable
```

Or clone it straight into Omarchy's plugin directory:

```bash
git clone https://github.com/GhostErfan/standard-persian-keyboard-layout.git \
  ~/.config/omarchy/plugins/io.github.ghosterfan.qalam
omarchy plugin enable io.github.ghosterfan.qalam --section right
```

If the bar does not show the widget immediately, restart the shell (the bar
blinks for a second; running apps are untouched):

```bash
omarchy restart shell
```

## Use

- Click the keyboard icon in the bar to open the card.
- Flip **Standard Persian layout** on or off.
- Use `Alt` + `Shift` to switch between English and Persian.

The icon is the filled keyboard glyph Omarchy already uses for layout changes.
Right-clicking the bar icon toggles it without opening the card.

![The card open on the bar](docs/card.png)

## What it changes

The helper (`bin/qalam.py`) edits only the **last** (effective) `kb_layout` /
`kb_variant` / `kb_options` assignment in `~/.config/hypr/input.lua`:

- **On**: ensures `ir` is in the layout list with no variant (the default
  `pes` variant is the standard layout), right after `us` if it is not there
  yet, and guarantees a `grp:` switch option exists (`grp:alt_shift_toggle`
  when none is set).
- **Off**: removes the `ir` entry and keeps every other layout untouched.
- The file is written atomically and every other line is preserved.
- The running Hyprland session is updated with `hyprctl keyword`, so no
  logout is needed.

State is read back from the same file, so the toggle always shows what
Hyprland will use — including changes made by `omarchy setup keyboard`.

## Requirements

- Omarchy with the Lua Hyprland configuration (`~/.config/hypr/input.lua`).
- `python3` (already present on Omarchy).

## Uninstall

```bash
omarchy plugin remove io.github.ghosterfan.qalam
```

Removing the plugin does **not** rewrite your keyboard configuration; flip the
toggle off first if you want the Persian layout removed as well.

## License

MIT
