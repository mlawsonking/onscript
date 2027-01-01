"""Governance guard: a PreToolUse hook enforcing the CLAUDE.md standing rules.

This script is the mechanical form of rules that previously lived only as prose.
Prose rules depend on every session reading and obeying them; this hook makes the
harness refuse or confirm instead. It runs on every Bash, PowerShell, and file-edit
tool call in a Claude Code session (wired in .claude/settings.json).

Decisions, strongest wins:
  deny  A hard invariant. The call is refused with the rule and its source cited.
  ask   A release act or a guarded surface. The operator confirms in the session.
  None  No rule applies; the normal permission flow decides.

Rules enforced, each citing its source:
  1. Never git add -A, --all, or bare "git add ." (CLAUDE.md standing rules;
     AGENTS.md and tests/_tmp_watchdog/ stay untracked).
  2. Bare python is a 0-byte stub on the Windows operator machine; the interpreter
     there is C:/ProgramData/miniconda3/python.exe (CLAUDE.md, local development).
     The rule applies on Windows only: everywhere else python3 is the interpreter.
  3. git push, pull request merges, workflow dispatch, release assets, repository
     variables and secrets, other GitHub API writes, and deploys are release acts and
     belong to Michael; sessions get a confirm prompt, never a silent pass (CLAUDE.md;
     docs/27). Force pushes are refused outright.
  4. Staging or committing site/public or data/derived gets a confirm prompt:
     never regenerated as a side effect of validation (CLAUDE.md standing rules).
  5. Changes to pipeline/prompts/ (prompt bytes are versioned runtime behavior,
     docs/25 section 2), pipeline/config.py (flags and thresholds; flips are
     Michael's), docs/06-CONSTITUTION.md (Article XV process), and this guard and its
     wiring get a confirm prompt, whether an edit tool or a shell command writes them.
  6. During the election freeze, Oct 15 through Nov 10 (Constitution Article
     VIII), changes to prompts, config, and workflows are refused, as are gh
     workflow/variable/secret commands. This enforces the mechanical subset of
     the freeze; the constitutional scope is wider and still binds.

How commands are read: a small shell reader splits on separators outside quotes,
removes VAR=x prefixes and wrappers (env, sudo, timeout, xargs...), follows cd, and
looks inside subshells, $(...), bash -c, and here-documents fed to an interpreter.

What this is not: a security boundary. Text a program builds at run time, a script
file, or an unlisted tool can still do any of these things without matching a rule.
The guard catches the forms a cooperating session writes. What must hold against
everything else belongs on the server (the main ruleset, repository secrets).

Failure posture: the guard fails to a QUESTION. If it cannot parse its input, or its
interpreter cannot start, the call is put to the operator with the reason. It used to
fail open, and on every machine without the Windows interpreter path that meant no
guard at all, silently: Claude Code treats a hook that cannot start as a non-blocking
error and runs the tool. It does not fail to a refusal either, because a guard that
blocks every tool call on its own defect is an authored outage (docs/37 rule 4).
"""

import fnmatch
import json
import posixpath
import re
import sys
from datetime import date

MINICONDA = "C:/ProgramData/miniconda3/python.exe"

FREEZE_START = (10, 15)
FREEZE_END = (11, 10)

_DC = "mcp__plugin_desktop-commander_desktop-commander__"

COMMAND_TOOLS = {
    "Bash",
    "PowerShell",
    "mcp__Windows-MCP__PowerShell",
    _DC + "start_process",
    _DC + "interact_with_process",
    "Monitor",
    "mcp__terminal__run_in_terminal",
}

# Tools whose target always runs on the Windows operator machine.
WINDOWS_TOOLS = {"mcp__Windows-MCP__PowerShell", "mcp__terminal__run_in_terminal"}
# These run PowerShell, where a backslash is a path separator.
PS_TOOLS = {"PowerShell", "mcp__Windows-MCP__PowerShell", "mcp__terminal__run_in_terminal"}

# Vercel's connector can deploy without any command. Its server name differs per installation, so the tools are
# known by their last part. Reading tools are not here.
SERVICE_TOOLS = re.compile(
    r"mcp__.+__(create_deployment|request_promote|request_rollback|assign_alias|update_project|pause_project|unpause_project"
    r"|create_project_env|edit_project_env|add_project_domain|create_record|update_record|remove_record"
    r"|replace_domain_dns_records|approve_rolling_release_stage|complete_rolling_release|start_rolling_release)")

_FILESYSTEM = "mcp__Windows-MCP__FileSystem"
EDIT_TOOLS = {"Edit", "Write", "MultiEdit", "NotebookEdit", _FILESYSTEM,
              _DC + "write_file", _DC + "edit_block", _DC + "move_file"}
PATH_FIELDS = ("file_path", "notebook_path", "path", "source", "destination")

GENERATED_TREES = ("site/public/", "data/derived/")
GUARD_PATHS = (".claude/hooks/", ".claude/settings.json", ".claude/settings.local.json")


def in_freeze(today=None):
    """Constitution Article VIII: Oct 15 through Nov 10, inclusive, any year."""
    t = today or date.today()
    return FREEZE_START <= (t.month, t.day) <= FREEZE_END


# --- reading a shell command -----------------------------------------------------------------

class _Cmd:
    """One simple command: its words, the files it redirects into, and any here-document."""

    def __init__(self):
        self.words, self.writes, self.heredocs = [], [], []


def _read_shell(text, ps=False):
    """Split `text` into simple commands. Returns (commands, nested command strings).

    Quote-aware on purpose: a separator inside quotes is prose (a commit message that says
    "git push"), and a separator outside them is a new command. PowerShell differs in one way
    that matters here: a backslash is a path separator there, not an escape.
    """
    cmds, nested, pending = [_Cmd()], [], []
    word, state = None, {"redirect": False}
    escape = "`" if ps else "\\"
    i, n = 0, len(text)

    def end_word():
        nonlocal word
        if word is None:
            return
        if state["redirect"]:
            cmds[-1].writes.append(word)
            state["redirect"] = False
        else:
            cmds[-1].words.append(word)
        word = None

    def end_cmd():
        end_word()
        state["redirect"] = False
        if cmds[-1].words or cmds[-1].writes:
            cmds.append(_Cmd())

    def substitution(start):
        """`start` is the index after "$(". Record the body; return the index after ")"."""
        depth, j = 1, start
        while j < n and depth:
            depth += {"(": 1, ")": -1}.get(text[j], 0)
            j += 1
        nested.append(text[start:j - 1] if depth == 0 else text[start:])
        return j

    while i < n:
        c = text[i]
        if c == escape and i + 1 < n:
            if text[i + 1] == "\n":          # line continuation
                i += 2
                continue
            word = (word or "") + text[i + 1]
            i += 2
        elif c == "'":
            j = text.find("'", i + 1)
            j = n if j < 0 else j
            word = (word or "") + text[i + 1:j]
            i = j + 1
        elif c == '"':
            word, i = word or "", i + 1
            while i < n and text[i] != '"':
                if text[i] == escape and i + 1 < n:
                    word += text[i + 1]
                    i += 2
                elif text.startswith("$(", i):
                    j = substitution(i + 2)
                    word += text[i:j]
                    i = j
                elif text[i] == "`" and not ps:
                    j = text.find("`", i + 1)
                    j = n if j < 0 else j
                    nested.append(text[i + 1:j])
                    i = j + 1
                else:
                    word += text[i]
                    i += 1
            i += 1
        elif text.startswith("$(", i):
            j = substitution(i + 2)
            word = (word or "") + text[i:j]
            i = j
        elif c == "`":
            j = text.find("`", i + 1)
            j = n if j < 0 else j
            nested.append(text[i + 1:j])
            word = (word or "") + text[i:j + 1]
            i = j + 1
        elif c == "#" and word is None:
            j = text.find("\n", i)
            i = n if j < 0 else j
        elif c == "<" and text.startswith("<<", i) and not text.startswith("<<<", i) and not ps:
            m = re.compile(r"<<(-?)\s*(['\"]?)([^\s'\";&|<>()]+)\2").match(text, i)
            end_word()
            if not m:
                i += 2
                continue
            pending.append((cmds[-1], m.group(3), bool(m.group(1))))
            i = m.end()
        elif c == ">":
            if word is not None and word.isdigit():
                word = None                   # a file descriptor, as in 2>file
            end_word()
            i += 1
            while i < n and text[i] in ">|":
                i += 1
            if i < n and text[i] == "&":      # 2>&1 duplicates a descriptor, it names no file
                i += 1
                while i < n and (text[i].isdigit() or text[i] == "-"):
                    i += 1
            else:
                state["redirect"] = True
        elif c == "&" and text.startswith("&>", i):
            end_word()
            i += 1
        elif c in ";&|\n(){}" and not (c in "{}" and word is not None):
            if c in "{}" and i + 1 < n and not text[i + 1].isspace() and text[i + 1] not in ";&|)":
                word = (word or "") + c       # brace expansion, not a group
                i += 1
                continue
            end_cmd()
            i += 1
            if c == "\n" and pending:
                for owner, tag, strip in pending:
                    body = []
                    while i < n:
                        j = text.find("\n", i)
                        j = n if j < 0 else j
                        line, i = text[i:j], j + 1
                        if (line.lstrip("\t") if strip else line) == tag:
                            break
                        body.append(line)
                    owner.heredocs.append("\n".join(body))
                pending = []
        elif c.isspace():
            end_word()
            i += 1
        else:
            word = (word or "") + c
            i += 1
    end_cmd()
    return [x for x in cmds if x.words or x.writes], nested


_KEYWORDS = {"if", "then", "else", "elif", "do", "while", "until", "!", "time", "command",
             "builtin", "exec", "nohup", "noglob"}
_WRAPPERS = {"env", "sudo", "doas", "nice", "ionice", "timeout", "stdbuf", "setsid", "xargs",
             "watch", "caffeinate", "busybox", "start-process", "parallel"}
_WRAPPER_VALUE_FLAGS = {"-u", "-g", "-n", "-I", "-L", "-P", "-s", "-k", "-C", "-S", "-c",
                        "--signal", "--kill-after", "--user", "--chdir", "--unset"}
_SHELLS = {"sh", "bash", "zsh", "dash", "ksh", "pwsh", "powershell", "cmd"}
_INTERPRETERS = re.compile(r"(python|python3|py|node|perl|ruby|deno|bun)[0-9.]*$")
_ASSIGN = re.compile(r"[A-Za-z_]\w*\+?=")


def _name(word):
    base = word.replace("\\", "/").rsplit("/", 1)[-1].lower()
    return re.sub(r"\.(exe|cmd|bat|ps1)$", "", base)


def _unwrap(words):
    """Drop assignments, keywords and wrappers, so words[0] is the program that runs."""
    words = list(words)
    while words:
        name = _name(words[0])
        if _ASSIGN.match(words[0]) or words[0] in _KEYWORDS:
            words.pop(0)
        elif name in _WRAPPERS:
            words.pop(0)
            while words and (words[0].startswith("-") or _ASSIGN.match(words[0])
                             or re.fullmatch(r"\d+(\.\d+)?[smhd]?", words[0])):
                flag = words.pop(0)
                if flag in _WRAPPER_VALUE_FLAGS and words and name != "xargs":
                    words.pop(0)
        elif name in ("npx", "bunx", "pnpx") or (
                name in ("npm", "pnpm", "yarn") and words[1:2] and words[1] in ("exec", "dlx", "x")):
            words = words[1:] if name in ("npx", "bunx", "pnpx") else words[2:]
            while words and words[0].startswith("-"):
                words.pop(0)
            if words:
                words[0] = re.sub(r"(?<=.)@[^/]*$", "", words[0])
        else:
            break
    return words


def _strongest(found):
    found = [d for d in found if d]
    return next((d for d in found if d[0] == "deny"), found[0] if found else None)


def _check_command(command, today=None, windows=None, ps=False, cwd="", depth=0):
    if depth > 6:
        return ("ask", "The command nests too deeply for the governance guard to read. Confirm it.")
    commands, nested = _read_shell(command, ps=ps)
    ctx = {"today": today, "windows": windows, "ps": ps, "depth": depth, "cwd": cwd}
    found = [_check_command(text, today, windows, ps, cwd, depth + 1) for text in nested]
    values, before = {}, None
    for cmd in commands:
        cmd.words = [_expand(word, values) for word in cmd.words]
        for word in cmd.words:                # g=git; $g push
            held = re.fullmatch(r"\$?([A-Za-z_]\w*)=(.*)", word, re.DOTALL)
            if not held:
                break
            values[held.group(1)] = held.group(2)
        found.append(_check_simple(cmd, ctx))
        if before and "|" in command and _reads_stdin(cmd):
            if _name(before.words[0]) in ("echo", "printf", "write-output"):     # echo 'git push' | sh
                found.append(_check_command(" ".join(before.words[1:]), today, windows, ps, cwd, depth + 1))
            elif _name(before.words[0]) in ("curl", "wget"):
                found.append(("ask", "This runs a script straight from the internet, unread. Confirm it."))
        before = cmd if cmd.words else None
    if ps and re.search(r"\bIO\.File\]::", command):
        found.append(_check_inline(command, today))
    return _strongest(found)


def _expand(word, values):
    return re.sub(r"\$\{?([A-Za-z_]\w*)\}?", lambda m: values.get(m.group(1), m.group(0)), word) if values else word


def _reads_stdin(cmd):
    words = _unwrap(cmd.words)
    return bool(words) and _name(words[0]) in _SHELLS and all(w in ("-s", "-", "-e", "-x") for w in words[1:])


# Scripts of this repository that post, announce, push to main or replace the public data release.
_RELEASE_SCRIPTS = re.compile(r"(^|[/.])(post_bluesky|announce|push_main)(\.py)?$")


def _runs_release_script(args):
    for index, arg in enumerate(args):
        if arg == "-m":
            arg = (args[index + 1:] or [""])[0]
        elif arg.startswith("-"):
            continue
        arg = arg.replace("\\", "/")
        return bool(_RELEASE_SCRIPTS.search(arg)) or (
            re.search(r"(^|[/.])release_state(\.py)?$", arg) is not None and "publish" in args)
    return False


def _patched_paths(names, bodies, cwd):
    """The files a patch changes, read from the patch. A patch that cannot be opened names none."""
    for name in names:
        try:
            with open(_join(cwd, name), encoding="utf-8", errors="replace") as handle:
                bodies = [*bodies, handle.read(4_000_000)]
        except OSError:
            continue
    return [m.group(1) for body in bodies for m in re.finditer(r"(?m)^(?:\+\+\+|---) (?:[ab]/)?([^\t\n\r]+)", body)
            if m.group(1) != "/dev/null"]


def _check_simple(cmd, ctx):
    today = ctx["today"]

    def again(text, ps=None):
        return _check_command(text, today, ctx["windows"], ctx["ps"] if ps is None else ps,
                              ctx["cwd"], ctx["depth"] + 1)

    found = [_check_write(path, ctx) for path in cmd.writes]
    words = _unwrap(cmd.words)
    if not words:
        return _strongest(found)
    name, args = _name(words[0]), words[1:]
    flags = [a for a in args if a.startswith("-")]
    plain = [a for a in args if not a.startswith("-")]

    if name in ("cd", "pushd", "set-location", "chdir"):
        ctx["cwd"] = _join(ctx["cwd"], plain[0] if plain else "")
    elif name in _SHELLS:
        for index, arg in enumerate(args):
            if (re.fullmatch(r"-[a-z]*c", arg) or arg.lower() in ("/c", "/k", "-command")):
                rest = args[index + 1:]
                is_ps = name in ("pwsh", "powershell")
                found.append(again(" ".join(rest) if is_ps or name == "cmd" else (rest or [""])[0],
                                   ps=is_ps or None))
                break
        found += [again(body) for body in cmd.heredocs]
    elif name in ("eval", "iex", "invoke-expression"):
        found.append(again(" ".join(args)))
    elif name == "find" and any(a in ("-exec", "-execdir", "-ok") for a in args):
        at = next(i for i, a in enumerate(args) if a in ("-exec", "-execdir", "-ok"))
        inner = _Cmd()
        inner.words = [args[0] if a == "{}" else a for a in args[at + 1:]]
        found.append(_check_simple(inner, ctx))
    elif name == "git":
        found.append(_check_git(args, ctx))
        if "apply" in args or "am" in args:
            found += [_check_write(path, ctx) for path in _patched_paths(plain, cmd.heredocs, ctx["cwd"])]
    elif name == "patch":
        found += [_check_write(path, ctx) for path in _patched_paths(plain, cmd.heredocs, ctx["cwd"])]
    elif name == "gh":
        found.append(_check_gh(args, today))
    elif name == "vercel":
        found.append(("ask", "Deploys are release acts and belong to Michael (CLAUDE.md)."))
    elif name in ("curl", "wget", "invoke-restmethod", "invoke-webrequest", "irm", "iwr"):
        found.append(_check_http(args, ctx))
    elif _INTERPRETERS.match(name):
        if ctx["windows"] and re.fullmatch(r"python3?(\.exe)?", words[0]):
            found.append(("deny",
                          "Bare python is a 0-byte stub on this machine (CLAUDE.md). "
                          "Use " + MINICONDA + " instead."))
        if _runs_release_script(args):
            found.append(("ask", "This script posts, announces, pushes to main or replaces the public data release. "
                                 "Those are release acts (CLAUDE.md; docs/27). Confirm it was explicitly delegated."))
        for index, arg in enumerate(args):
            if re.fullmatch(r"-[A-Za-z]*[ceE]|--eval|-pe", arg) and index + 1 < len(args):
                found.append(_check_inline(args[index + 1], today))
        found += [_check_inline(body, today) for body in cmd.heredocs]
        if name.startswith(("perl", "ruby")) and any(re.match(r"-\w*i", f) for f in flags):
            found += [_check_write(a, ctx) for a in plain]
    found += [_check_write(path, ctx) for path in _written_paths(name, args, flags, plain)]
    return _strongest(found)


def _written_paths(name, args, flags, plain):
    """The paths a file command changes. Reading a guarded file is never a finding."""
    if name in ("sed", "gsed") and any(re.match(r"-[a-zA-Z]*i|--in-place", f) for f in flags):
        return plain
    if name in ("cp", "copy", "copy-item", "install", "rsync", "ln", "cpi"):
        dest = plain[-1:]
        for index, arg in enumerate(args[:-1]):
            if arg.lower() in ("-t", "-destination"):
                dest = [args[index + 1]]
        return dest + [posixpath.join(d.replace("\\", "/"), s.replace("\\", "/").rstrip("/").rsplit("/", 1)[-1])
                       for d in dest for s in plain if s not in dest]
    if name in ("mv", "move", "move-item", "mi", "ren", "rename-item"):
        return plain + [posixpath.join(d, s.replace("\\", "/").rsplit("/", 1)[-1])
                        for d in plain[-1:] for s in plain[:-1]]
    if name in ("tee", "tee-object", "rm", "del", "rd", "rmdir", "erase", "unlink", "shred", "truncate",
                "remove-item", "ri", "patch", "set-content", "add-content", "clear-content",
                "out-file", "new-item", "sc", "ac"):
        return plain
    if name == "dd":
        return [a[3:] for a in args if a.startswith("of=")]
    return []


def _check_write(path, ctx):
    return _check_file(_join(ctx["cwd"], path), today=ctx["today"], shell=True)


def _join(cwd, path):
    path = path.replace("\\", "/")
    if re.match(r"([A-Za-z]:)?/|~", path) or not cwd:
        return path
    return posixpath.join(cwd, path)


# Enough to tell open(path, "w") from open(path): reading a guarded file is never a finding.
_WRITES_AFTER = re.compile(
    r"\s*,\s*(mode\s*=\s*)?['\"][wax]|[\s)]*\.(write|unlink|rename|touch|open\(\s*['\"][wax])")
_WRITES_BEFORE = re.compile(
    r"(shutil\.\w+|os\.(replace|rename|remove|unlink|truncate)|writeFile\w*|unlinkSync|rmSync"
    r"|(Write|Append)All\w+|IO\.File\]::(Delete|Move|Copy|Replace|Create|OpenWrite)"
    r"|(Set|Add|Clear)-Content|Remove-Item)\b[^;\n]*$")


def _check_inline(code, today):
    """Code handed to an interpreter. Matched as text, so the answer is a question at most,
    except where the freeze already refuses the file it names."""
    found = []
    if re.search(r"\bgit\b\W{1,8}(\S+\W+){0,4}push\b", code) or re.search(
            r"\bgh\b\W{1,8}(workflow|release|variable|secret)\b", code) or "/dispatches" in code:
        found.append(("ask", "This inline code appears to push, dispatch, or change repository "
                             "state, which is a release act (CLAUDE.md; docs/27). Confirm it."))
    for match in re.finditer(r"['\"]([^'\"\n]*[/\\.][^'\"\n]*)['\"]", code):
        before, after = code[max(0, match.start() - 80):match.start()], code[match.end():match.end() + 80]
        names = re.findall(r"(\w+)\s*=\s*[^=\n]*$", before)
        if _WRITES_AFTER.match(after) or _WRITES_BEFORE.search(before) or any(
                re.search(r"\b" + name + r"\.(write|unlink|rename|touch)|open\(\s*" + name + r"\s*,\s*['\"][wax]",
                          code) for name in names):
            found.append(_check_file(match.group(1), today=today, shell=True))
    return _strongest(found)


# --- git, gh and HTTP ------------------------------------------------------------------------

_GIT_VALUE_OPTIONS = {"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--config-env"}
_ALL_PATHSPECS = {".", "./", "..", "*", ":/", ":", "./*", "$PWD", ":/."}
_PUSH = ("ask", "git push is a release act and belongs to Michael (CLAUDE.md; docs/27). "
                "Confirm that this push was explicitly delegated for this arc.")
_FORCE = ("deny", "Force push is refused by the governance guard. History rewrites "
                  "are Michael's act, from his own terminal.")
_DISPATCH = ("ask", "Workflow dispatch is a release act (CLAUDE.md; docs/27). Also check nothing "
                    "is queued or in flight: a new run can displace a pending one.")
_DISPATCH_FROZEN = ("deny", "Workflow dispatch during the election freeze (Constitution Article VIII, "
                            "Oct 15 through Nov 10) is refused.")
_SETTINGS = ("ask", "Repository variables and secrets carry POSTING_ENABLED and the privacy salt. "
                    "Flips are Michael's (CLAUDE.md); confirm this one was delegated.")
_SETTINGS_FROZEN = ("deny", "Repository variable and secret changes during the election freeze "
                            "(Constitution Article VIII) are refused.")
_REMOTE = ("ask", "This changes the public repository or its releases, which is a release act "
                  "(CLAUDE.md; docs/27). Confirm it was explicitly delegated.")


def _short(args, letter):
    return any(re.match(r"-[A-Za-z]*" + letter, a) and not a.startswith("--") for a in args)


def _check_git(args, ctx):
    args, cwd = list(args), ctx["cwd"]
    while args and args[0].startswith("-"):
        option = args.pop(0)
        if option in _GIT_VALUE_OPTIONS and args:
            value = args.pop(0)
            if option == "-C":
                cwd = _join(cwd, value)
            if option == "-c" and value.lower().startswith("alias."):
                return ("ask", "A git alias defined on the command line hides the command it runs. "
                               "Confirm it, or run the command by its own name.")
    if not args:
        return None
    sub, args = args[0], args[1:]
    if "--help" in args or "-h" in args:
        return None
    plain = [a for a in args if not a.startswith("-")]
    ctx = dict(ctx, cwd=cwd)

    if sub in ("add", "stage"):
        if (_short(args, "A") or any(a.startswith("--al") for a in args)
                or any(a in _ALL_PATHSPECS or a.startswith(":(") for a in plain)):
            return ("deny",
                    "git add -A/--all/. is forbidden (CLAUDE.md standing rules). "
                    "Stage explicit paths; AGENTS.md and tests/_tmp_watchdog/ stay untracked.")
    if sub == "commit" and (_short([a for a in args if not a.startswith("-m")], "a") or "--all" in args):
        return ("ask", "git commit -a takes every tracked change, including generated output under "
                       "site/public and data/derived. Stage explicit paths, or confirm "
                       "(CLAUDE.md standing rules).")
    if sub in ("add", "stage", "commit"):
        for path in plain:
            for tree in GENERATED_TREES:
                if " " not in path and _covers(_canonical(_join(cwd, path)), tree):
                    return ("ask",
                            tree + " is generated output. It is never committed as a side effect "
                            "of local validation; confirm the work order requires it "
                            "(CLAUDE.md standing rules).")
        return None
    if sub in ("filter-repo", "filter-branch", "update-ref", "replace"):
        return ("ask", "This rewrites history or moves a branch by hand. History rewrites are Michael's act. Confirm it.")
    if sub == "clean" and (_short(args, "f") or "--force" in args) and not (_short(args, "n") or "--dry-run" in args):
        return ("ask", "git clean deletes untracked files for good. AGENTS.md and the intake folders are untracked and "
                       "must stay (CLAUDE.md standing rules). Confirm it.")
    if sub in ("push", "send-pack"):
        if (_short(args, "f") or any(a.startswith(("--forc", "--mirror")) for a in args)
                or any(a.startswith("+") for a in plain)):
            return _FORCE
        return _PUSH
    if sub == "config" and any(a.lower().startswith("alias.") for a in plain):
        return ("ask", "A git alias hides the command it runs from the governance guard. Confirm it.")
    if sub in ("rm", "mv") or (sub == "restore" and any(
            a.startswith(("--source", "-s")) for a in args)):
        return _strongest(_check_write(a, ctx) for a in plain)
    if sub == "checkout" and "--" in args and args.index("--") > 0 and plain:
        return _strongest(_check_write(a, ctx) for a in args[args.index("--") + 1:])
    return None


def _check_api(path, text, method, today):
    """One rule for a GitHub REST or GraphQL write, whichever client sends it."""
    if "graphql" in path:
        return _REMOTE if re.search(r"\bmutation\b", text) else None
    if method in ("GET", "HEAD"):
        return None
    if re.search(r"/dispatches|/reruns?\b|rerun-failed", path):
        return _DISPATCH_FROZEN if in_freeze(today) else _DISPATCH
    if re.search(r"/(variables|secrets)\b", path):
        return _SETTINGS_FROZEN if in_freeze(today) else _SETTINGS
    if "/git/refs" in path and re.search(r"force\W{1,4}true", text):
        return _FORCE
    if "/contents/" in path:
        guarded = _check_file(path.split("/contents/", 1)[1].split("?")[0], today=today)
        if guarded and guarded[0] == "deny":
            return guarded
    return _REMOTE


def _check_gh(args, today):
    args = list(args)
    while args and args[0].startswith("-"):
        option = args.pop(0)
        if option in ("-R", "--repo", "--hostname") and args:
            args.pop(0)
    group = args[0] if args else ""
    verb = next((a for a in args[1:] if not a.startswith("-")), "")
    if "--help" in args or "-h" in args:
        return None
    if (group, verb) in (("workflow", "run"), ("workflow", "enable"), ("workflow", "disable"),
                         ("run", "rerun"), ("run", "cancel"), ("run", "delete")):
        return _DISPATCH_FROZEN if in_freeze(today) and verb in ("run", "rerun") else _DISPATCH
    if group in ("variable", "secret"):
        if verb in ("list", "get", "ls"):
            return None
        return _SETTINGS_FROZEN if in_freeze(today) else _SETTINGS
    if group == "api":
        method, sends, path, skip = None, False, "", False
        for index, arg in enumerate(args[1:], 1):
            following = args[index + 1] if index + 1 < len(args) else ""
            if skip:
                skip = False
            elif arg in ("-X", "--method"):
                method, skip = following, True
            elif arg.startswith("--method="):
                method = arg.split("=", 1)[1]
            elif re.match(r"-X\w", arg):
                method = arg[2:]
            elif re.match(r"(-f|-F|--field|--raw-field|--input)", arg):
                sends, skip = True, arg in ("-f", "-F", "--field", "--raw-field", "--input")
            elif arg in ("-H", "--header", "-q", "--jq", "-t", "--template", "--hostname", "--cache", "-p", "--preview"):
                skip = True
            elif not arg.startswith("-") and not path:
                path = arg
        return _check_api(path, " ".join(args), (method or ("POST" if sends else "GET")).upper(), today)
    if (group == "pr" and verb == "merge") or (
            group == "release" and verb not in ("list", "ls", "view", "download", "verify", "verify-asset")
    ) or (group == "repo" and verb not in ("list", "ls", "view", "clone", "set-default")):
        return _REMOTE if verb else None
    return None


def _check_http(args, ctx):
    today, text = ctx["today"], " ".join(args)
    for index, arg in enumerate(args[:-1]):
        if arg in ("-o", "-O", "--output", "--output-document", "-OutFile"):
            hit = _check_write(args[index + 1], ctx)
            if hit:
                return hit
    url = re.search(r"api\.(github|vercel)\.com(\S*)", text)
    if not url:
        return None
    method = re.search(r"(?:-X|--request|--method|-Method)[ =]?([A-Za-z]+)", text)
    sends = re.search(r"(^| )(-d|--data\S*|-F|--form|--json|--post-\S+|-T|-Body)\b", text)
    method = method.group(1).upper() if method else ("POST" if sends else "GET")
    if url.group(1) == "vercel":
        return None if method == "GET" else (
            "ask", "Deploys are release acts and belong to Michael (CLAUDE.md).")
    return _check_api(url.group(2), text, method, today)


# --- guarded files ---------------------------------------------------------------------------

def _canonical(path):
    """Forward slashes, lower case, no ./ or ../ left, always with a leading slash."""
    p = posixpath.normpath(path.replace("\\", "/").strip()).lower()
    return p if p.startswith("/") else "/" + p


def _covers(p, guarded, shell=True):
    """Does the path `p` name the guarded file, a file in the guarded tree, or, for a shell
    command, the tree itself or a glob that reaches it?"""
    tail = "/" + guarded.rstrip("/")
    if guarded.endswith("/"):
        if tail + "/" in p + "/":
            return True
        sample = tail + "/x"
    else:
        if p.endswith(tail):
            return True
        sample = tail
    return shell and any(ch in p for ch in "*?[") and (
        fnmatch.fnmatch(sample, "*" + p) or fnmatch.fnmatch(sample, p))


def _check_file(path, today=None, shell=False):
    p = _canonical(path)

    if _covers(p, "pipeline/prompts/", shell) and not p.endswith("/readme.md"):
        if in_freeze(today):
            return (
                "deny",
                "Prompt edits during the election freeze (Constitution Article VIII, "
                "Oct 15 through Nov 10) are refused.",
            )
        return (
            "ask",
            "Prompt bytes are versioned runtime behavior (docs/25 section 2). A prompt "
            "edit is a product change; confirm the work order covers it.",
        )

    if _covers(p, "pipeline/config.py", shell):
        if in_freeze(today):
            return (
                "deny",
                "Config edits during the election freeze (Constitution Article VIII) "
                "are refused.",
            )
        return (
            "ask",
            "pipeline/config.py carries flags and thresholds. Flips are Michael's "
            "(CLAUDE.md); confirm this edit is inside the work order's scope.",
        )

    if in_freeze(today) and _covers(p, ".github/workflows/", shell):
        return (
            "deny",
            "Workflow edits during the election freeze (Constitution Article VIII) "
            "are refused.",
        )

    for tree in GENERATED_TREES:
        if _covers(p, tree, shell):
            return (
                "ask",
                tree + " is generated output and is never hand-edited or regenerated "
                "as a side effect of local validation (CLAUDE.md standing rules).",
            )

    if _covers(p, "docs/06-constitution.md", shell):
        return (
            "ask",
            "Constitution amendments follow the Article XV process. Confirm this edit "
            "carries that authority.",
        )

    if any(_covers(p, guarded, shell) for guarded in GUARD_PATHS):
        return (
            "ask",
            "This changes the governance guard or its wiring. A session does not loosen its "
            "own rules; confirm the work order covers it (docs/37 rule 14).",
        )

    return None


def decide(tool_name, tool_input, today=None, platform=None, cwd=""):
    """Return (decision, reason) or None. Pure function; the tests target this."""
    if tool_name in COMMAND_TOOLS:
        command = tool_input.get("command") or tool_input.get("input") or ""
        if not command:
            return None
        windows = (platform or sys.platform).startswith("win") or tool_name in WINDOWS_TOOLS
        ps = tool_name in PS_TOOLS
        found = [_check_command(command, today=today, windows=windows, ps=ps, cwd=cwd or "")]
        if tool_name == _DC + "interact_with_process":
            found.append(_check_inline(command, today))      # a line typed into a running REPL
        return _strongest(found)
    if SERVICE_TOOLS.fullmatch(tool_name):
        return ("ask", "This changes the live site, its settings or its address, which is a release act and belongs to "
                       "Michael (CLAUDE.md; docs/27). Confirm it was explicitly delegated.")
    if tool_name == _FILESYSTEM and str(tool_input.get("mode") or "").lower() in ("read", "list", "search", "info"):
        return None
    if tool_name in EDIT_TOOLS:
        return _strongest(_check_file(_join(cwd or "", tool_input[field]), today=today)
                          for field in PATH_FIELDS if tool_input.get(field))
    return None


def main():
    try:
        payload = json.load(sys.stdin)
        result = decide(payload.get("tool_name", ""), payload.get("tool_input") or {},
                        cwd=payload.get("cwd") or "")
    except Exception as exc:  # noqa: BLE001
        print("governance_guard: internal error: " + repr(exc), file=sys.stderr)
        result = ("ask", "The governance guard could not read this call (" + type(exc).__name__ +
                  "), so no rule was checked. Confirm it yourself, and repair the guard.")
    if result is None:
        return 0
    decision, reason = result
    print(
        json.dumps(
            {
                "hookSpecificOutput": {
                    "hookEventName": "PreToolUse",
                    "permissionDecision": decision,
                    "permissionDecisionReason": reason,
                }
            }
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
