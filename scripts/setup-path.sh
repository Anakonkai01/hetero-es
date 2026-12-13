# The installer is a child shell. Show the parent shell command even if the owner saves it for future shells.
case ":$PATH:" in
  *":$BIN_DIR:"*) ;;
  *)
    printf -v path_line 'export PATH=%q:"$PATH"' "$BIN_DIR"
    printf 'For this terminal, run:\n  %s\n' "$path_line"
    case "${SHELL:-}" in
      */zsh) rc="$HOME/.zshrc" ;;
      */bash) rc="$HOME/.bashrc" ;;
      *) rc="" ;;
    esac
    if [ -n "$rc" ] && [ -z "${HETEROES_SKIP_SETUP:-}" ] && [ -t 1 ] && { : </dev/tty; } 2>/dev/null &&
       ! grep -Fqx "$path_line" "$rc" 2>/dev/null; then
      printf 'Add this PATH entry to %s for new terminals? [y/N] ' "$rc"
      if read -r reply </dev/tty && [[ "$reply" =~ ^([Yy]|[Yy][Ee][Ss])$ ]]; then
        printf '\n%s\n' "$path_line" >> "$rc"
      fi
    fi
    export PATH="$BIN_DIR:$PATH"
    ;;
esac
