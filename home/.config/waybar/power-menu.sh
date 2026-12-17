#!/bin/bash
set -u
menu() {
    fuzzel --dmenu --only-match --width 22 --placeholder="" --lines "$1" --prompt "$2"
}
action=$(printf '%s\n' 'Log out' 'Reboot' 'Shut down' | menu 3 'Power  ›  ') || exit 0
case "$action" in
    'Log out') command=(mmsg dispatch quit) ;;
    Reboot) command=(systemctl reboot) ;;
    'Shut down') command=(systemctl poweroff) ;;
    *) exit 0 ;;
esac
confirm=$(printf '%s\n' Cancel "$action" | menu 2 'Confirm  ›  ') || exit 0
[[ "$confirm" == "$action" ]] || exit 0
"${command[@]}" || notify-send 'Power menu' "$action failed"
