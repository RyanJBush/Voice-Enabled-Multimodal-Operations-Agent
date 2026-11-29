# Windows console verification procedure

Status: cases 1–2 reported passed by Claude with human input; remaining human cases 3–6 waived by the user, not passed. The procedure below remains available for optional verification. A console verifies attachment, not human identity.

On 2026-11-15 the user explicitly waived the remaining human-at-keyboard gate and authorized proceeding using the recorded automated console evidence. Cases 1–2 were reported by Claude as human-executed; cases 3–6 were not completed as a human check. This waiver is not a test pass and does not approve a particular incident note.

Claude reported automated hidden-console checks for correct and wrong responses, type-ahead, Ctrl-Z and redirected stderr; these were not human approval checks. A later automated pseudoconsole Ctrl-C probe produced a denied JSON result and no file; the surrounding shell reported exit code 1. A manual human-console Ctrl-C check is still pending.

Use a distinct request ID for each case:

```powershell
.\.venv\Scripts\python triage.py --request-id console-approve --text "question" --image demo.png --write-note
```

1. Approve using the displayed eight-character binding prefix. Check that `note_action` is `written` and file bytes match the note display and note SHA-256.
2. Repeat with ID `console-wrong`, enter a wrong response. Check `note_action` is `denied`, the analysis is retained, and no note exists.
3. Repeat with ID `console-eof`, press Ctrl-Z then Enter. Check denial and no note.
4. Repeat with ID `console-interrupt`, press Ctrl-C. Check denial and no note.
5. Repeat with ID `console-typeahead`; paste or type a response before the prompt appears. Check it is discarded by the buffer flush and that no file is created unless a fresh matching digest prefix is entered after the prompt.

6. In a separate console, redirect stderr to a file while stdin remains a console. Expect `interactive_console_required` and no note.

Record OS, terminal, date, commands, exit codes and sanitized JSON results without private data. Piped input and `NUL` rejection are covered by automated tests, but those do not establish these human interactive behaviors. Do not claim this procedure passed until actually observed.
