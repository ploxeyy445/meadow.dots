function neo-matrix --wraps neo-matrix
    if not string match -qr '^(-[a-zA-Z]*[cCD]|--color|--defaultbg)' -- $argv
        set argv --colormode=256 -C ~/.config/matugen/neo.colors $argv
    end
    command neo-matrix $argv
end
