#!/usr/bin/fish -N
set expr "$argv"
test -z "$expr"; and set expr (echo "" | fuzzel --dmenu --lines 0 --prompt "calc: ")
test -z "$expr"; and exit

# x = times, : = divide, strip anything weird
set clean (string replace -ra '[xX×]' '*' -- $expr | string replace -ra ':' '/' | string replace -ra '[^0-9+\-*/(). ]' '')

# bc does the math, trim trailing zeros
set res (printf '%s\n' "$clean" | env BC_LINE_LENGTH=0 bc -l 2>/dev/null | string replace -r '(\.[0-9]*?)0+$' '$1' | string replace -r '\.$' '' | string replace -r '^(-?)\.' '${1}0.')
if test (count $res) -ne 1; or test -z "$res"
    echo "Invalid calculation" | fuzzel --dmenu --lines 1 --prompt "$clean = " >/dev/null
    exit
end

# Enter copies the result. Escape dismisses it.
set pick (printf '%s\n' "$res" | fuzzel --dmenu --only-match --lines 1 --prompt "$clean = ")
if test "$pick" = "$res"
    printf '%s' "$res" | wl-copy
end
