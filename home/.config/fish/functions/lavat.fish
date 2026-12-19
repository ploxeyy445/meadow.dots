function lavat --wraps lavat
    set -l palette ~/.config/matugen/lavat-colors
    if test -r "$palette"; and not string match -qr '^-[a-zA-Z]*[cgkp]' -- $argv
        read -l body rim < "$palette"
        if string match -qr '^[0-9A-Fa-f]{6} [0-9A-Fa-f]{6}$' -- "$body $rim"
            command lavat -g -c "$body" -k "$rim" $argv
            return $status
        end
    end
    command lavat $argv
end
