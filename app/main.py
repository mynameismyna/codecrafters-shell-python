import sys
import os
import shutil
import contextlib
import io

try:
    import readline
except Exception:
    readline = None

HISTORY = []

def iter_path_executables(prefix):
    path_env = os.environ.get("PATH", "")
    for directory in path_env.split(os.pathsep):
        if not directory or not os.path.isdir(directory):
            continue
        try:
            for name in os.listdir(directory):
                if not name.startswith(prefix):
                    continue
                full_path = os.path.join(directory, name)
                if os.path.isfile(full_path) and (os.access(full_path, os.X_OK) or os.name == "nt"):
                    yield name
        except OSError:
            continue

def longest_common_prefix(strings):
    if not strings:
        return ""
    a = min(strings)
    b = max(strings)
    i = 0
    n = min(len(a), len(b))
    while i < n and a[i] == b[i]:
        i += 1
    return a[:i]

_last_tab_buf = None
_last_tab_text = None
_tab_armed = False
_tab_matches = []

def builtin_completer(text, state):
    global _tab_armed, _last_tab_buf, _last_tab_text, _tab_matches

    if readline is None:
        return None

    buf = readline.get_line_buffer()
    beg = readline.get_begidx()

    if " " in buf[:beg]:
        return None

    if state == 0:
        candidates = set()

        for w in ("echo", "exit", "history", "type", "pwd", "cd"):
            if w.startswith(text):
                candidates.add(w)

        for name in iter_path_executables(text):
            candidates.add(name)

        matches = sorted(candidates)

        if not matches:
            _tab_armed = False
            _last_tab_buf = None
            _last_tab_text = None
            _tab_matches = []
            return None

        if len(matches) == 1:
            _tab_armed = False
            _last_tab_buf = None
            _last_tab_text = None
            _tab_matches = [matches[0] + " "]
        else:
            lcp = longest_common_prefix(matches)
            if len(lcp) > len(text):
                _tab_armed = False
                _last_tab_buf = None
                _last_tab_text = None
                _tab_matches = [lcp]
            else:
                if _tab_armed and _last_tab_buf == buf and _last_tab_text == text:
                    sys.stdout.write("\n" + "  ".join(matches) + "\n$ " + buf)
                    sys.stdout.flush()
                    _tab_armed = False
                    _last_tab_buf = None
                    _last_tab_text = None
                else:
                    sys.stdout.write("\x07")
                    sys.stdout.flush()
                    _tab_armed = True
                    _last_tab_buf = buf
                    _last_tab_text = text
                _tab_matches = []

    if state < len(_tab_matches):
        return _tab_matches[state]
    return None

def split_pipeline_parts(line):
    parts = []
    in_single = False
    in_double = False
    start = 0
    i = 0

    while i < len(line):
        ch = line[i]
        if ch == "\\":
            i += 2
            continue
        if ch == "'" and not in_double:
            in_single = not in_single
            i += 1
            continue
        if ch == '"' and not in_single:
            in_double = not in_double
            i += 1
            continue
        if ch == "|" and not in_single and not in_double:
            seg = line[start:i].strip()
            parts.append(seg)
            start = i + 1
            i += 1
            continue
        i += 1

    last = line[start:].strip()
    parts.append(last)

    if len(parts) <= 1:
        return None
    if any(p == "" for p in parts):
        return None
    return parts

def parse_input(line):
    args = []
    current = ""
    in_single = False
    in_double = False
    i = 0

    while i < len(line):
        ch = line[i]

        if ch == "\\" and not in_single and not in_double:
            if i + 1 >= len(line):
                current += "\\"
                i += 1
                continue
            i += 1
            current += line[i]
            i += 1
            continue

        if ch == "\\" and in_double:
            if i + 1 < len(line) and line[i + 1] in ['"', '\\']:
                i += 1
                current += line[i]
                i += 1
                continue
            current += "\\"
            i += 1
            continue

        if ch == "'" and not in_double:
            in_single = not in_single
            i += 1
            continue

        if ch == '"' and not in_single:
            in_double = not in_double
            i += 1
            continue

        if ch.isspace() and not in_single and not in_double:
            if current != "":
                args.append(current)
                current = ""
            i += 1
            continue

        current += ch
        i += 1

    if current != "":
        args.append(current)

    return args

def cd_command(*args):
    target = args[0] if len(args) > 0 else os.path.expanduser("~")
    target = os.path.expanduser(target)
    try:
        os.chdir(target)
    except FileNotFoundError:
        print(f"cd: {target}: No such file or directory")
    except NotADirectoryError:
        print(f"cd: {target}: Not a directory")
    except PermissionError:
        print(f"cd: {target}: Permission denied")

def find_exec(cmd):
    return shutil.which(cmd)

def type_command(cmd):
    if cmd in BUILTINS:
        print(f"{cmd} is a shell builtin")
        return
    exec_path = find_exec(cmd)
    if exec_path:
        print(f"{cmd} is {exec_path}")
        return
    print(f"{cmd}: not found")

def extract_redirections(args):
    stdout_file = None
    stdout_mode = None
    stderr_file = None
    stderr_mode = None
    cleaned = []
    i = 0

    while i < len(args):
        tok = args[i]

        if tok in (">", "1>"):
            stdout_file = args[i + 1] if i + 1 < len(args) else None
            stdout_mode = "w"
            i += 2
            continue

        if tok in (">>", "1>>"):
            stdout_file = args[i + 1] if i + 1 < len(args) else None
            stdout_mode = "a"
            i += 2
            continue

        if tok == "2>":
            stderr_file = args[i + 1] if i + 1 < len(args) else None
            stderr_mode = "w"
            i += 2
            continue

        if tok == "2>>":
            stderr_file = args[i + 1] if i + 1 < len(args) else None
            stderr_mode = "a"
            i += 2
            continue

        cleaned.append(tok)
        i += 1

    return cleaned, stdout_file, stdout_mode, stderr_file, stderr_mode

def history_command(*args):
    total = len(HISTORY)
    if len(args) > 0:
        try:
            n = int(args[0])
        except ValueError:
            n = total
    else:
        n = total

    if n < 0:
        n = 0
    start_idx = max(0, total - n)
    for idx in range(start_idx, total):
        print(f"{idx+1:5d}  {HISTORY[idx]}")

BUILTINS = {
    "exit": lambda code=0, *_: sys.exit(int(code)),
    "echo": lambda *args: print(" ".join(args)),
    "type": lambda cmd: type_command(cmd),
    "pwd": lambda: print(os.getcwd()),
    "cd": cd_command,
    "history": history_command,
}

def _run_builtin_capture(cmd, args):
    out = io.StringIO()
    err = io.StringIO()
    try:
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            BUILTINS[cmd](*args)
        return out.getvalue().encode(), err.getvalue().encode(), 0
    except SystemExit as e:
        code = int(getattr(e, "code", 0) or 0)
        return out.getvalue().encode(), err.getvalue().encode(), code
    except Exception:
        return out.getvalue().encode(), err.getvalue().encode(), 1

def run_pipeline(parts):
    import subprocess

    stages = []
    for seg in parts:
        tokens = parse_input(seg)
        if not tokens:
            return
        cmd = tokens[0]
        args = tokens[1:]
        args, out_file, out_mode, err_file, err_mode = extract_redirections(args)
        stages.append((cmd, args, out_file, out_mode, err_file, err_mode))

    n = len(stages)
    procs = []
    prev_proc = None
    prev_builtin_out = None

    for idx, (cmd, args, out_file, out_mode, err_file, err_mode) in enumerate(stages):
        is_last = idx == n - 1

        if cmd in BUILTINS:
            in_bytes = None
            if prev_proc is not None:
                out_b, _ = prev_proc.communicate()
                in_bytes = out_b
                prev_proc = None
            elif prev_builtin_out is not None:
                in_bytes = prev_builtin_out
                prev_builtin_out = None

            out_b, err_b, code = _run_builtin_capture(cmd, args)
            if in_bytes:
                pass

            if err_file:
                with open(err_file, err_mode or "w") as f:
                    f.write(err_b.decode(errors="replace"))
            else:
                if err_b:
                    sys.stderr.write(err_b.decode(errors="replace"))
                    sys.stderr.flush()

            if out_file:
                with open(out_file, out_mode or "w") as f:
                    f.write(out_b.decode(errors="replace"))
                prev_builtin_out = None
            else:
                prev_builtin_out = out_b

            if code != 0:
                return
            continue

        exec_path = find_exec(cmd)
        if not exec_path:
            print(f"{cmd}: command not found")
            if prev_proc is not None:
                prev_proc.communicate()
            return

        stdin_src = None
        if prev_proc is not None:
            stdin_src = prev_proc.stdout
        elif prev_builtin_out is not None:
            stdin_src = subprocess.PIPE

        if not is_last and not out_file:
            stdout_dest = subprocess.PIPE
        else:
            stdout_dest = open(out_file, out_mode or "w") if out_file else None

        stderr_dest = open(err_file, err_mode or "w") if err_file else None

        p = subprocess.Popen([exec_path] + args, stdin=stdin_src, stdout=stdout_dest or subprocess.PIPE, stderr=stderr_dest or subprocess.PIPE)

        if stdin_src == subprocess.PIPE:
            p.stdin.write(prev_builtin_out)
            p.stdin.close()
            prev_builtin_out = None

        if prev_proc is not None and prev_proc.stdout is not None:
            prev_proc.stdout.close()

        if stdout_dest is None and is_last:
            out_b, err_b = p.communicate()
            if err_b:
                sys.stderr.buffer.write(err_b)
                sys.stderr.flush()
            sys.stdout.buffer.write(out_b)
            sys.stdout.flush()
            prev_proc = None
        else:
            procs.append((p, stdout_dest, stderr_dest))
            prev_proc = p

    if prev_proc is not None:
        out_b, err_b = prev_proc.communicate()
        if err_b:
            sys.stderr.buffer.write(err_b)
            sys.stderr.flush()
        if out_b:
            sys.stdout.buffer.write(out_b)
            sys.stdout.flush()

    for p, stdout_dest, stderr_dest in procs:
        if stdout_dest is not None:
            stdout_dest.close()
        if stderr_dest is not None:
            stderr_dest.close()

def main():
    if readline is not None:
        readline.set_completer(builtin_completer)
        readline.set_completer_delims(" \t\n")
        try:
            readline.parse_and_bind("tab: complete")
            readline.parse_and_bind('"\\e[A": previous-history')
            readline.parse_and_bind('"\\e[B": next-history')
        except Exception:
            pass
        if hasattr(readline, "set_auto_history"):
            try:
                readline.set_auto_history(False)
            except Exception:
                pass

    while True:
        try:
            line = input("$ ")
        except EOFError:
            break
        except KeyboardInterrupt:
            sys.stdout.write("\n")
            continue

        if line is None:
            continue
        HISTORY.append(line)
        if readline is not None:
            try:
                readline.add_history(line)
            except Exception:
                pass

        parts = split_pipeline_parts(line)
        if parts:
            run_pipeline(parts)
            continue

        usr_input = parse_input(line)
        if not usr_input:
            continue

        cmd = usr_input[0]
        args = usr_input[1:]
        args, out_file, out_mode, err_file, err_mode = extract_redirections(args)

        if cmd in BUILTINS:
            stdout_cm = contextlib.nullcontext()
            stderr_cm = contextlib.nullcontext()

            with (
                open(out_file, out_mode) if out_file else contextlib.nullcontext()
            ) as out_f, (
                open(err_file, err_mode) if err_file else contextlib.nullcontext()
            ) as err_f:

                if out_file:
                    stdout_cm = contextlib.redirect_stdout(out_f)
                if err_file:
                    stderr_cm = contextlib.redirect_stderr(err_f)

                with stdout_cm, stderr_cm:
                    BUILTINS[cmd](*args)

        else:
            exec_path = find_exec(cmd)
            if exec_path:
                import subprocess
                stdout_dest = open(out_file, out_mode or "w") if out_file else None
                stderr_dest = open(err_file, err_mode or "w") if err_file else None
                try:
                    subprocess.run([exec_path] + args, stdout=stdout_dest, stderr=stderr_dest)
                finally:
                    if stdout_dest:
                        stdout_dest.close()
                    if stderr_dest:
                        stderr_dest.close()
            else:
                print(f"{cmd}: command not found")

if __name__ == "__main__":
    main()
