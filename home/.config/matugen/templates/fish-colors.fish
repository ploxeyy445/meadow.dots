# {{colors.primary.default.hex_stripped}} {{colors.secondary.default.hex_stripped}} {{colors.tertiary.default.hex_stripped}} {{colors.surface.default.hex_stripped}}
if status is-interactive
    set -l mint {{colors.primary.default.hex_stripped}}
    set -l green {{colors.secondary.default.hex_stripped}}
    set -l teal {{colors.tertiary.default.hex_stripped}}
    set -l fg {{colors.on_surface.default.hex_stripped}}
    set -l pink {{colors.tertiary.default.hex_stripped}}
    set -l blue {{colors.secondary.default.hex_stripped}}
    set -l muted {{colors.outline.default.hex_stripped}}
    set -l orange {{colors.error.default.hex_stripped}}
    set -l yellow {{colors.primary_fixed.default.hex_stripped}}
    set -l sel {{colors.surface_variant.default.hex_stripped}}
    # ── Syntax highlighting ──────────────────
    set -g fish_color_normal            $fg
    set -g fish_color_command           $mint
    set -g fish_color_keyword           $pink
    set -g fish_color_quote             $yellow
    set -g fish_color_redirection       $teal
    set -g fish_color_end               $pink
    set -g fish_color_error             $orange
    set -g fish_color_param             $fg
    set -g fish_color_option            $blue
    set -g fish_color_comment           $muted
    set -g fish_color_operator          $teal
    set -g fish_color_escape            $teal
    set -g fish_color_autosuggestion    $muted
    set -g fish_color_cwd               $green
    set -g fish_color_user              $mint
    set -g fish_color_host              $teal
    set -g fish_color_valid_path        --underline
    set -g fish_color_selection         --background=$sel
    set -g fish_color_search_match      --background=$sel
    set -g fish_pager_color_prefix      $mint --bold
    set -g fish_pager_color_completion  $fg
    set -g fish_pager_color_description $muted
    set -g fish_pager_color_progress    $muted
    set -g fish_pager_color_selected_background --background=$sel

    # ── Git prompt bits ──────────────────────
    set -g __fish_git_prompt_showdirtystate yes
    set -g __fish_git_prompt_showuntrackedfiles yes
    set -g __fish_git_prompt_showupstream informative
    set -g __fish_git_prompt_char_dirtystate '✚'
    set -g __fish_git_prompt_char_untrackedfiles '…'
    set -g __fish_git_prompt_char_upstream_ahead '↑'
    set -g __fish_git_prompt_char_upstream_behind '↓'
    set -g __fish_git_prompt_color_branch $teal
    set -g __fish_git_prompt_color_dirtystate $yellow
    set -g __fish_git_prompt_color_untrackedfiles $orange
    set -g __fish_git_prompt_color_upstream $blue


    # ── fzf theme (if installed) ─────────────
    set -gx FZF_DEFAULT_OPTS "\
--height=40% --layout=reverse --border=rounded --prompt='❯ ' --pointer='▶' --marker='✓' \
--color=bg+:#$sel,bg:-1,spinner:#$mint,hl:#$yellow \
--color=fg:#$fg,header:#$yellow,info:#$teal,pointer:#$mint \
--color=marker:#$mint,fg+:#$fg,prompt:#$mint,hl+:#$yellow,border:#$green"

    read -g __meadow_palette_id < (status filename)
end
