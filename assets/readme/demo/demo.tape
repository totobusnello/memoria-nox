# demo.tape: the README demo of nox-mem (VHS, charmbracelet). Run through record.sh,
# which builds a throwaway HOME with the notes in ~/notes and the package on PATH.

Output demo.gif

Set Shell "bash"
Set FontSize 20
Set Width 1100
Set Height 640
Set Theme "Catppuccin Mocha"
Set TypingSpeed 45ms
Set Padding 28

Hide
Type `export HOME="$DEMO_HOME" PS1='$ ' && cd ~ && clear`
Enter
Show
Sleep 500ms

# 1. the installed version
Type "nox-mem --version"
Enter
Sleep 1500ms

Hide
Type "clear"
Enter
Show
Sleep 300ms

# 2. hybrid search over ~/notes (FTS5 BM25 + semantic, fused by RRF)
Type 'nox-mem search "salience formula" --limit 3'
Enter
Sleep 5s

Hide
Type "clear"
Enter
Show
Sleep 300ms

# 3. grounded answer with citations
Type 'nox-mem answer "how is salience computed, and does it change the ranking?"'
Enter
Sleep 10s

Hide
Type "clear"
Enter
Show
Sleep 300ms

# 4. the same memory over HTTP
Type "nox-mem-api >/dev/null 2>&1 &"
Enter
Sleep 2500ms
Type "curl -s localhost:18802/api/health | jq '{chunks: .chunks.total, vectorCoverage}'"
Enter
Sleep 5s
