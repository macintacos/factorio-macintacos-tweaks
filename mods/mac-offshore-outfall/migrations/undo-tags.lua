-- on_configuration_changed does the same, but the game doesn't call it when only the files of this mod changed.
local upgrade = require("__mac-offshore-outfall__.scripts.upgrade")

storage.removed = storage.removed or {}
upgrade.tag_mined()
