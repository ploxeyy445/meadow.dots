function cmatrix --wraps cmatrix
    # Use Kitty's default background for cmatrix's black cells only.
    if test "$TERM" = xterm-kitty; and test -d "$HOME/.local/share/cmatrix/terminfo"
        set -lx TERMINFO "$HOME/.local/share/cmatrix/terminfo"
        command cmatrix $argv
    else
        command cmatrix $argv
    end
end
