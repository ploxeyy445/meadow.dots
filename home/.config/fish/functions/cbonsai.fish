function cbonsai --wraps cbonsai
    if not string match -qr '^(-[a-zA-Z]*k|--color)' -- $argv
        set argv -k 2,8,10,7 $argv
    end
    command cbonsai $argv
end
