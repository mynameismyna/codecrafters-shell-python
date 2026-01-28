import sys
import os
import shutil
import contextlib
import readline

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
                if os.path.isfile(full_path) and os.access(full_path, os.X_OK):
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

def builtin_completer(text, state):
    global _tab_armed, _last_tab_buf, _last_tab_text

    if state != 0:
        return None

    buf = readline.get_line_buffer()
    beg = readline.get_begidx()

    if " " in buf[:beg]:
        return None

    candidates = set()

    for w in ("echo", "exit"):
        if w.startswith(text):
            candidates.add(w)

    for name in iter_path_executables(text):
        candidates.add(name)

    matches = sorted(candidates)

    if not matches:
        _tab_armed = False
        _last_tab_buf = None
        _last_tab_text = None
        return None

    if len(matches) == 1:
        _tab_armed = False
        _last_tab_buf = None
        _last_tab_text = None
        return matches[0] + " "

    lcp = longest_common_prefix(matches)
    if len(lcp) > len(text):
        _tab_armed = False
        _last_tab_buf = None
        _last_tab_text = None
        return lcp

    if _tab_armed and _last_tab_buf == buf and _last_tab_text == text:
        sys.stdout.write("\n" + "  ".join(matches) + "\n$ " + buf)
        sys.stdout.flush()
        _tab_armed = False
        _last_tab_buf = None
        _last_tab_text = None
        return None

    sys.stdout.write("\x07")
    sys.stdout.flush()
    _tab_armed = True
    _last_tab_buf = buf
    _last_tab_text = text
    return None

def split_pipeline(line):
    in_single = False
    in_double = False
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
            left = line[:i].strip()
            right = line[i + 1:].strip()
            if left and right:
                return left, right
            return None
        i += 1
    return None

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
    path_env = os.environ.get("PATH")
    if path_env:
        for directory in path_env.split(os.pathsep):
            full_path = os.path.join(directory, cmd)
            if os.path.isfile(full_path) and os.access(full_path, os.X_OK):
                return full_path
    return None

def type_command(cmd):
    if cmd in BUILTINS:
        print(f"{cmd} is a shell builtin")
        return
    path_env = os.environ.get("PATH")
    if path_env:
        for directory in path_env.split(os.pathsep):
            full_path = os.path.join(directory, cmd)
            if os.path.isfile(full_path) and os.access(full_path, os.X_OK):
                print(f"{cmd} is {full_path}")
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

BUILTINS = {
    "exit": lambda code=0, *_: sys.exit(int(code)),
    "echo": lambda *args: print(" ".join(args)),
    "type": lambda cmd: type_command(cmd),
    "pwd": lambda: print(os.getcwd()),
    "cd": cd_command,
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

def main():
    readline.set_completer(builtin_completer)
    readline.set_completer_delims(" \t\n")
    readline.parse_and_bind("tab: complete")

    while True:
        sys.stdout.write("$ ")
        sys.stdout.flush()

        line = input()
        pipe_parts = split_pipeline(line)

        if pipe_parts:
            left_line, right_line = pipe_parts

            left_tokens = parse_input(left_line)
            right_tokens = parse_input(right_line)

            if not left_tokens or not right_tokens:
                continue

            lcmd, largs = left_tokens[0], left_tokens[1:]
            rcmd, rargs = right_tokens[0], right_tokens[1:]

            largs, lout_file, lout_mode, lerr_file, lerr_mode = extract_redirections(largs)
            rargs, rout_file, rout_mode, rerr_file, rerr_mode = extract_redirections(rargs)

            pr, pw = os.pipe()

            pid1 = os.fork()
            if pid1 == 0:
                os.close(pr)
                run_command_in_child(lcmd, largs, lout_file, lout_mode, lerr_file, lerr_mode, stdin_fd=None, stdout_fd=pw)

            pid2 = os.fork()
            if pid2 == 0:
                os.close(pw)
                run_command_in_child(rcmd, rargs, rout_file, rout_mode, rerr_file, rerr_mode, stdin_fd=pr, stdout_fd=None)

            os.close(pr)
            os.close(pw)
            os.waitpid(pid1, 0)
            os.waitpid(pid2, 0)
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
                print(f"{cmd}: command not found")

if __name__ == "__main__":
    main()
