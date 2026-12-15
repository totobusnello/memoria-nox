# demo.tape: the README demo of nox-mem (VHS, charmbracelet). Run through record.sh, which installs the
# package, prepares ~/notes in a throwaway HOME and exports DEMO_HOME.

Output demo.gif

Set Shell "bash"
Set FontSize 20
Set Width 1100
Set Height 640
Set Theme "Catppuccin Mocha"
Set TypingSpeed 45ms
Set Padding 28

# Replace the shell vhs started with a clean one: no rc files, only the variables the demo needs.
Hide
Type `exec env -i HOME="$DEMO_HOME" PATH="$DEMO_PATH" TERM="$TERM" GEMINI_API_KEY="$GEMINI_API_KEY" PS1='$ ' bash --norc --noprofile`
Enter
Sleep 1s
Type "cd ~ && clear"
Enter
Sleep 500ms
Show

# 1. the installed version
Type "nox-mem --version"
Enter
Wait@15s /^\$$/
Sleep 1500ms

Hide
Type "clear"
Enter
Show
Sleep 300ms

# 2. hybrid search over ~/notes (FTS5 BM25 + semantic, fused by RRF)
Type 'nox-mem search "salience formula" --limit 3'
Enter
Wait@30s /^\$$/
Sleep 4s

Hide
Type "clear"
Enter
Show
Sleep 300ms

# 3. grounded answer with citations
Type 'nox-mem answer "how is salience computed, and does it change the ranking?"'
Enter
Wait@60s /^\$$/
Sleep 5s

Hide
Type "clear"
Enter
Show
Sleep 300ms

# 4. the same memory over HTTP (record.sh checked that port 18802 was free)
Type "nox-mem-api >/dev/null 2>&1 &"
Enter
Sleep 2500ms
Type "curl -s localhost:18802/api/health | jq '{chunks: .chunks.total, vectorCoverage}'"
Enter
Wait@15s /^\$$/
Sleep 4s
