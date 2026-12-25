# cimajo Fish configuration
if test -f /usr/share/cachyos-fish-config/cachyos-config.fish
    source /usr/share/cachyos-fish-config/cachyos-config.fish
end

# Keep terminal startup clean; run `ff` on demand
function fish_greeting
end

for p in "$HOME/.local/bin" "$HOME/.cargo/bin" "$HOME/.bun/bin"
    if test -d "$p"
        fish_add_path -g "$p"
    end
end

set -gx EDITOR micro
set -gx VISUAL micro
set -gx BAT_THEME base16
set -gx FZF_DEFAULT_OPTS "--color=bg+:#202326,bg:#0c0e11,spinner:#8ecdd6,hl:#94b8dc --color=fg:#f2f4f8,header:#94b8dc,info:#dfa665,pointer:#ffffff --color=marker:#65b884,fg+:#ffffff,prompt:#94b8dc,hl+:#94b8dc --color=border:#4c4e51 --border=rounded --prompt='❯ ' --pointer='▸' --height=45% --layout=reverse"

if command -q eza
    alias ls="eza --icons=auto --group-directories-first"
    alias ll="eza -lh --icons=auto --group-directories-first --git"
    alias la="eza -lah --icons=auto --group-directories-first --git"
    alias lt="eza --tree --level=2 --icons=auto"
end
if command -q bat
    alias catp="bat --paging=never --style=plain"
end
alias ff="fastfetch"
alias cls="clear"
