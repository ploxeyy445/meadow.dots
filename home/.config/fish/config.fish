# ─────────────────────────────────────────────
#  ~/.config/fish/config.fish — "Evergreen"
# ─────────────────────────────────────────────

# ── Environment ──────────────────────────────
set -gx EDITOR nvim
set -gx VISUAL nvim
set -gx PAGER less
set -gx LESS -R
fish_add_path -g ~/.local/bin ~/.cargo/bin

if status is-interactive

    # Matugen writes the colors in conf.d before config.fish runs.
    function __meadow_reload --on-event fish_prompt
        set -l palette "$__fish_config_dir/conf.d/matugen-colors.fish"
        if test -r "$palette"; and read -l new_id < "$palette"; and test "$new_id" != "$__meadow_palette_id"
            source "$palette"
        end
    end

    # ── Abbreviations (expand as you type) ───
    abbr -a ..    'cd ..'
    abbr -a ...   'cd ../..'
    abbr -a ....  'cd ../../..'
    abbr -a g     git
    abbr -a ga    'git add'
    abbr -a gc    'git commit -m'
    abbr -a gs    'git status -sb'
    abbr -a gp    'git push'
    abbr -a gl    'git log --oneline --graph --decorate -15'
    abbr -a v     nvim
    abbr -a sc    'sudo systemctl'
    abbr -a scu   'systemctl --user'
    abbr -a pac   'sudo pacman -S'
    abbr -a pacr  'sudo pacman -Rns'
    abbr -a pacu  'sudo pacman -Syu'
    abbr -a ys    'yay -S'
    abbr -a yu    'yay -Syu'

    # ── Aliases ──────────────────────────────
    if type -q eza
        alias ls  'eza --icons --group-directories-first'
        alias ll  'eza -l --icons --group-directories-first --git'
        alias la  'eza -la --icons --group-directories-first --git'
        alias lt  'eza --tree --level=2 --icons'
    else
        alias ll  'ls -lh --color=auto'
        alias la  'ls -lAh --color=auto'
    end
    if type -q bat
        alias cat 'bat --paging=never --style=plain'
    end
    alias grep 'grep --color=auto'
    alias df   'df -h'
    alias free 'free -h'
    alias ip   'ip -c'

    # ── Optional tools (loaded only if present) ─
    type -q zoxide; and zoxide init fish --cmd cd | source
    type -q fzf;    and fzf --fish 2>/dev/null | source
end

# ─────────────────────────────────────────────
#  Prompt
#  ╭─ user@host  ~/path  branch
#  ╰─❯
# ─────────────────────────────────────────────
function fish_prompt
    set -l last_status $status
    # top line
    set_color $fish_color_comment
    echo -n '╭─ '
    set_color $fish_color_user --bold
    echo -n $USER
    set_color $fish_color_comment
    echo -n '@'
    set_color $fish_color_host
    echo -n (prompt_hostname)
    set_color normal

    set_color $fish_color_cwd
    echo -n '  '(prompt_pwd --full-length-dirs 2)
    set_color normal

    # git branch
    set -l vcs (fish_vcs_prompt ' %s')
    if test -n "$vcs"
        set_color $fish_color_comment
        echo -n '  '
        set_color normal
        echo -n (string trim -- $vcs)
    end

    # venv indicator
    if set -q VIRTUAL_ENV
        set_color $fish_color_comment
        echo -n '  '
        set_color $fish_color_host
        echo -n (basename $VIRTUAL_ENV)
    end
    echo

    # bottom line
    set_color $fish_color_comment
    echo -n '╰─'
    if test $last_status -eq 0
        set_color $fish_color_user --bold
    else
        set_color $fish_color_error --bold
    end
    echo -n '❯ '
    set_color normal
end

# right side: last command duration + time
function fish_right_prompt
    set_color $fish_color_comment
    if test $CMD_DURATION -gt 2000
        set -l secs (math --scale=1 "$CMD_DURATION / 1000")
        echo -n "took $secs""s  "
    end
    echo -n (date +%H:%M)
    set_color normal
end

# ── Handy functions ──────────────────────────
function mkcd --description 'mkdir and cd into it'
    mkdir -p $argv[1]; and cd $argv[1]
end

function extract --description 'extract any archive'
    switch $argv[1]
        case '*.tar.gz' '*.tgz'; tar xzf $argv[1]
        case '*.tar.bz2';        tar xjf $argv[1]
        case '*.tar.xz';         tar xJf $argv[1]
        case '*.tar.zst';        tar --zstd -xf $argv[1]
        case '*.zip';            unzip $argv[1]
        case '*.7z';             7z x $argv[1]
        case '*.rar';            unrar x $argv[1]
        case '*';                echo "don't know how to extract $argv[1]"
    end
end

# clear screen and re-run the greeting
function cf --description 'clear + fastfetch'
    clear
    type -q fastfetch; and fastfetch
end
