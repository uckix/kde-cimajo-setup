# cimajo Bash configuration
[[ $- != *i* ]] && return

export PATH="$HOME/.local/bin:$HOME/.cargo/bin:$PATH"
export EDITOR="micro"
export VISUAL="micro"
export BAT_THEME="base16"
export FZF_DEFAULT_OPTS="--color=bg+:#202326,bg:#0c0e11,spinner:#8ecdd6,hl:#94b8dc --color=fg:#f2f4f8,header:#94b8dc,info:#dfa665,pointer:#ffffff --color=marker:#65b884,fg+:#ffffff,prompt:#94b8dc,hl+:#94b8dc --color=border:#4c4e51 --border=rounded --prompt='❯ ' --pointer='▸' --height=45% --layout=reverse"

if command -v eza >/dev/null 2>&1; then
  alias ls="eza --icons=auto --group-directories-first"
  alias ll="eza -lh --icons=auto --group-directories-first --git"
  alias la="eza -lah --icons=auto --group-directories-first --git"
  alias lt="eza --tree --level=2 --icons=auto"
else
  alias ls='ls --color=auto'
fi
if command -v bat >/dev/null 2>&1; then
  alias catp="bat --paging=never --style=plain"
fi
alias grep='grep --color=auto'
alias ff='fastfetch'
alias cls='clear'

PS1='[\u@\h \W]\$ '
