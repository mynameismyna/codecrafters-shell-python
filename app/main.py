import sys
import os
import shutil
import contextlib

try:
    import readline
except Exception:
    readline = None

HISTORY = []
_HISTORY_APPEND_MARK = {}
_HISTFILE = None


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


def _history_file_prepare_for_append(path):
    try:
        with open(path, "rb+") as f:
            data = f.read()
            stripped = data.rstrip(b"\r\n")
            f.seek(0)
            f.truncate(0)
            f.write(stripped)
            if len(stripped) > 0:
                f.write(b"\n")
    except FileNotFoundError:
        try:
            with open(path, "wb") as f:
                pass
        except OSError:
            pass
    except OSError:
        pass


def _history_load_file(path):
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            for line in f:
                line = line.rstrip("\n")   
                if line == "":
                    continue
                HISTORY.append(line)
                if readline is not None:
                    try:
                        readline.add_history(line)
                    except Exception:
                        pass
    except OSError:
        pass


def _history_write_file(path):

    try:
        with open(path, "w", encoding="utf-8", errors="replace") as f:
            for cmd in HISTORY:
                f.write(cmd + "\n")
    except OSError:
        pass

def _history_append_on_exit(path):
    start = _HISTORY_APPEND_MARK.get(path, 0)
    if start < 0 or start > len(HISTORY):
        start = 0

    _history_file_prepare_for_append(path)

    try:
        with open(path, "a", encoding="utf-8", errors="replace") as f:
            for cmd in HISTORY[start:]:
                f.write(cmd + "\n")
    except OSError:
        pass

    _HISTORY_APPEND_MARK[path] = len(HISTORY)


def exit_command(code=0, *_):
    global _HISTFILE
    if _HISTFILE:
        _history_append_on_exit(_HISTFILE)
    try:
        sys.exit(int(code))
    except Exception:
        sys.exit(0)


def history_command(*args):
    if len(args) >= 2 and args[0] == "-r":
        _history_load_file(args[1])
        return

    if len(args) >= 2 and args[0] == "-w":
        path = args[1]
        _history_write_file(path)
        return

    if len(args) >= 2 and args[0] == "-a":
        path = args[1]
        start = _HISTORY_APPEND_MARK.get(path, 0)
        if start < 0 or start > len(HISTORY):
            start = 0
        _history_file_prepare_for_append(path)
        try:
            with open(path, "a", encoding="utf-8", errors="replace") as f:
                for cmd in HISTORY[start:]:
                    f.write(cmd + "\n")
        except OSError:
            pass
        _HISTORY_APPEND_MARK[path] = len(HISTORY)
        return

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
    "exit": exit_command,
    "echo": lambda *args: print(" ".join(args)),
    "type": lambda cmd: type_command(cmd),
    "pwd": lambda: print(os.getcwd()),
    "cd": cd_command,
    "history": history_command,
}


def apply_child_streams(out_file, out_mode, err_file, err_mode, stdin_fd=None, stdout_fd=None):
    if stdin_fd is not None:
        os.dup2(stdin_fd, 0)
    if stdout_fd is not None:
        os.dup2(stdout_fd, 1)

    if out_file:
        flags = os.O_WRONLY | os.O_CREAT
        flags |= os.O_APPEND if out_mode == "a" else os.O_TRUNC
        fd = os.open(out_file, flags, 0o666)
        os.dup2(fd, 1)
        os.close(fd)

    if err_file:
        flags2 = os.O_WRONLY | os.O_CREAT
        flags2 |= os.O_APPEND if err_mode == "a" else os.O_TRUNC
        fd2 = os.open(err_file, flags2, 0o666)
        os.dup2(fd2, 2)
        os.close(fd2)

    sys.stdin = os.fdopen(0, "r", closefd=False)
    sys.stdout = os.fdopen(1, "w", closefd=False)
    sys.stderr = os.fdopen(2, "w", closefd=False)


def run_command_in_child(cmd, args, out_file, out_mode, err_file, err_mode, stdin_fd=None, stdout_fd=None):
    apply_child_streams(out_file, out_mode, err_file, err_mode, stdin_fd=stdin_fd, stdout_fd=stdout_fd)

    if cmd in BUILTINS:
        try:
            BUILTINS[cmd](*args)
            sys.stdout.flush()
            sys.stderr.flush()
            os._exit(0)
        except SystemExit as e:
            code = int(getattr(e, "code", 0) or 0)
            os._exit(code)
        except Exception:
            os._exit(1)

    exec_path = find_exec(cmd)
    if exec_path:
        os.execv(exec_path, [cmd] + args)

    sys.stderr.write(f"{cmd}: command not found\n")
    sys.stderr.flush()
    os._exit(127)


def run_pipeline(parts):
    if os.name != "posix":
        import subprocess

        procs = []
        prev = None
        for seg in parts:
            tokens = parse_input(seg)
            if not tokens:
                return
            cmd = tokens[0]
            args = tokens[1:]
            args, out_file, out_mode, err_file, err_mode = extract_redirections(args)

            if cmd in BUILTINS:
                BUILTINS[cmd](*args)
                prev = None
                continue

            exec_path = find_exec(cmd)
            if not exec_path:
                print(f"{cmd}: command not found")
                return

            p = subprocess.Popen([exec_path] + args, stdin=prev, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=False)
            if prev is not None:
                prev.close()
            prev = p.stdout
            procs.append(p)

        if procs:
            out_b, err_b = procs[-1].communicate()
            if err_b:
                sys.stderr.buffer.write(err_b)
                sys.stderr.flush()
            if out_b:
                sys.stdout.buffer.write(out_b)
                sys.stdout.flush()
        return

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
    pipes = [os.pipe() for _ in range(n - 1)]
    pids = []

    for idx, (cmd, args, out_file, out_mode, err_file, err_mode) in enumerate(stages):
        stdin_fd = pipes[idx - 1][0] if idx > 0 else None
        stdout_fd = pipes[idx][1] if idx < n - 1 else None

        pid = os.fork()
        if pid == 0:
            for (r, w) in pipes:
                if stdin_fd is None or r != stdin_fd:
                    try:
                        os.close(r)
                    except OSError:
                        pass
                if stdout_fd is None or w != stdout_fd:
                    try:
                        os.close(w)
                    except OSError:
                        pass
            run_command_in_child(cmd, args, out_file, out_mode, err_file, err_mode, stdin_fd=stdin_fd, stdout_fd=stdout_fd)
        else:
            pids.append(pid)

    for r, w in pipes:
        try:
            os.close(r)
        except OSError:
            pass
        try:
            os.close(w)
        except OSError:
            pass

    for pid in pids:
        os.waitpid(pid, 0)


def main():
    global _HISTFILE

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

    _HISTFILE = os.environ.get("HISTFILE")
    if _HISTFILE:
        _history_load_file(_HISTFILE)
        _HISTORY_APPEND_MARK[_HISTFILE] = len(HISTORY)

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
                if os.name == "posix":
                    pid = os.fork()
                    if pid == 0:
                        if out_file:
                            flags = os.O_WRONLY | os.O_CREAT
                            flags |= os.O_APPEND if out_mode == "a" else os.O_TRUNC
                            fd = os.open(out_file, flags, 0o666)
                            os.dup2(fd, 1)
                            os.close(fd)
                        if err_file:
                            flags2 = os.O_WRONLY | os.O_CREAT
                            flags2 |= os.O_APPEND if err_mode == "a" else os.O_TRUNC
                            fd2 = os.open(err_file, flags2, 0o666)
                            os.dup2(fd2, 2)
                            os.close(fd2)
                        os.execv(exec_path, [cmd] + args)
                    else:
                        os.waitpid(pid, 0)
                else:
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
