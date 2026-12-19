function pipes.sh --wraps pipes.sh
    if not string match -qr '^-[a-zA-Z]*[cC]' -- $argv
        set argv -c 2 -c 6 -c 7 $argv
    end
    command pipes.sh $argv
end
