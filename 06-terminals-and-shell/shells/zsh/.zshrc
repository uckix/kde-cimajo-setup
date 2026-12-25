# Unified cimajo Zsh configuration
export PATH="$HOME/.local/bin:$HOME/.cargo/bin:$HOME/.bun/bin:/usr/local/bin:$PATH"
export EDITOR="micro"
export VISUAL="micro"
export BAT_THEME="base16"
export FZF_DEFAULT_OPTS="--color=bg+:#202326,bg:#0c0e11,spinner:#8ecdd6,hl:#94b8dc --color=fg:#f2f4f8,header:#94b8dc,info:#dfa665,pointer:#ffffff --color=marker:#65b884,fg+:#ffffff,prompt:#94b8dc,hl+:#94b8dc --color=border:#4c4e51 --border=rounded --prompt='❯ ' --pointer='▸' --height=45% --layout=reverse"

export ZSH="$HOME/.oh-my-zsh"
ZSH_THEME="robbyrussell"
DISABLE_UNTRACKED_FILES_DIRTY="true"

plugins=(git zsh-autosuggestions zsh-syntax-highlighting)

HISTSIZE=20000
SAVEHIST=20000
setopt HIST_IGNORE_ALL_DUPS
setopt HIST_REDUCE_BLANKS
setopt SHARE_HISTORY
setopt AUTO_CD

if [[ -f "$ZSH/oh-my-zsh.sh" ]]; then
  source "$ZSH/oh-my-zsh.sh"
fi

ZSH_AUTOSUGGEST_STRATEGY=(history completion)
ZSH_AUTOSUGGEST_HIGHLIGHT_STYLE="fg=#686b6f"

# Clean cimajo Steel Prompt
PROMPT='%(?:%F{#65b884}❯ :%F{#d9656e}❯ )%B%F{#c8ccd4}%c%f%b $(git_prompt_info)'
ZSH_THEME_GIT_PROMPT_PREFIX="%F{#686b6f}("
ZSH_THEME_GIT_PROMPT_SUFFIX="%F{#686b6f})%f "
ZSH_THEME_GIT_PROMPT_DIRTY=" %F{#dfa665}•%f"
ZSH_THEME_GIT_PROMPT_CLEAN=""

# Modern CLI Aliases
if command -v eza >/dev/null 2>&1; then
  alias ls="eza --icons=auto --group-directories-first"
  alias ll="eza -lh --icons=auto --group-directories-first --git"
  alias la="eza -lah --icons=auto --group-directories-first --git"
  alias lt="eza --tree --level=2 --icons=auto"
fi
if command -v bat >/dev/null 2>&1; then
  alias catp="bat --paging=never --style=plain"
fi
alias ff="fastfetch"
alias cls="clear"
