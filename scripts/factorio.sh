# shellcheck shell=bash
# Where Factorio is on this machine. Source it, then use the variables it exports:
#   FACTORIO_BINARY   the game itself
#   FACTORIO_DATA     the data that comes with it, such as the base mod
#   FACTORIO_MODS     the folder it loads your mods from
# Set any of them yourself if yours is somewhere else.

find_factorio() {
	local steam="steamapps/common/Factorio" support app game binary

	case "$(uname -s)" in
	Darwin)
		support="$HOME/Library/Application Support"
		app="$support/Steam/$steam/factorio.app"
		[[ -d $app ]] || app="/Applications/factorio.app"
		: "${FACTORIO_BINARY:=$app/Contents/MacOS/factorio}"
		: "${FACTORIO_DATA:=$app/Contents/data}"
		: "${FACTORIO_MODS:=$support/factorio/mods}"
		;;
	*)
		game="$HOME/.local/share/Steam/$steam"
		[[ -d $game ]] || game="$HOME/.factorio"
		# Some installs keep the real binary here, behind a wrapper with the usual name.
		binary="$game/bin/x64_/factorio"
		[[ -x $binary ]] || binary="$game/bin/x64/factorio"
		: "${FACTORIO_BINARY:=$binary}"
		: "${FACTORIO_DATA:=$game/data}"
		: "${FACTORIO_MODS:=$HOME/.factorio/mods}"
		;;
	esac
	export FACTORIO_BINARY FACTORIO_DATA FACTORIO_MODS
}

find_factorio
unset -f find_factorio
