# Tokens

Where each value lives. Change it there, never here.

## From the game

The game's style sheet is `core/prototypes/style.lua` in its data folder, and its fonts
are in `core/prototypes/fonts.lua`. Name a style from there instead of setting its values
yourself, so that a window follows the game when it changes, and any mod that restyles it.

| Role | Style |
| --- | --- |
| Window | `frame`, with the title in `frame_title` |
| Drag handle and close button | `draggable_space_header`, `frame_action_button` |
| Panel for settings | `inside_shallow_frame`, or `inside_shallow_frame_with_padding_and_vertical_spacing` in a panel beside the game's window |
| Sunken panel for a picture | `inside_deep_frame` |
| State at the top | `subheader_frame` in a mod's own window, a plain row in a panel beside the game's window |
| Section heading | `semibold_label` |
| Checkbox that turns a section on | `caption_checkbox` |
| Slot for a signal | `slot_button_in_shallow_frame`; `yellow_slot_button` for the chosen one |
| Comparison in a condition | `circuit_condition_comparator_dropdown` |
| Text field | `textbox`; `invalid_value_textfield` for what can't be read |
| Status dot | `status_image` with `utility/status_working`, `status_not_working` or `status_inactive` |
| Small button with an icon | `tool_button` |

The game's unit of space is 4 pixels, before the player's interface scale. Use multiples
of it for gaps, padding and heights.

## From the mods

| Value | Where |
| --- | --- |
| Swatches, the colored dot and the small buttons of the gauge | `mods/mac-level-gauge/prototypes/styles.lua` |
| Ready-made colors for levels | `mods/mac-level-gauge/scripts/palette.lua` |
| Colors of a new gauge | `defaults` in `mods/mac-level-gauge/scripts/settings.lua` |
| Colors of falling fluids | `TINTS` in `mods/mac-offshore-outfall/prototypes/dumping.lua` |
| Words | `locale/en/` in each mod |

A mod's own styles start with a prefix of their own, such as `mac_gauge_`, because all
mods share one style sheet.
