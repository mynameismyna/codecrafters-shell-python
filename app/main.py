import sys
import os
import shutil
import contextlib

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
        directories = path_env.split(os.pathsep)
        for directory in directories:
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
        directories = path_env.split(os.pathsep)
        for directory in directories:
            full_path = os.path.join(directory, cmd)
            if os.path.isfile(full_path) and os.access(full_path, os.X_OK):
                print(f"{cmd} is {full_path}")
                return
    print(f"{cmd}: not found")

def extract_redirections(args):
    out_file = None
    err_file = None
    cleaned = []
    i = 0
    while i < len(args):
        tok = args[i]
        if tok in (">", "1>"):
            if i + 1 < len(args):
                out_file = args[i + 1]
                i += 2
                continue
            i += 1
            continue
        if tok == "2>":
            if i + 1 < len(args):
                err_file = args[i + 1]
                i += 2
                continue
            i += 1
            continue
        cleaned.append(tok)
        i += 1
    return cleaned, out_file, err_file

BUILTINS = {
    "exit": lambda code=0, *_: sys.exit(int(code)),
    "echo": lambda *args: print(" ".join(args)),
    "type": lambda cmd: type_command(cmd),
    "pwd": lambda: print(os.getcwd()),
    "cd": cd_command,
}

def main():
    while True:
        sys.stdout.write("$ ")
        sys.stdout.flush()

        line = input()
        usr_input = parse_input(line)
        if not usr_input:
            continue

        cmd = usr_input[0]
        args = usr_input[1:]
        args, out_file, err_file = extract_redirections(args)

        if cmd in BUILTINS:
            if out_file is not None or err_file is not None:
                out_cm = contextlib.nullcontext()
                err_cm = contextlib.nullcontext()
                if out_file is not None:
                    out_cm = contextlib.redirect_stdout(open(out_file, "w"))
                if err_file is not None:
                    err_cm = contextlib.redirect_stderr(open(err_file, "w"))
                with out_cm as _:
                    with err_cm as __:
                        BUILTINS[cmd](*args)
                if out_file is not None:
                    out_cm.__exit__(None, None, None)
                if err_file is not None:
                    err_cm.__exit__(None, None, None)
            else:
                BUILTINS[cmd](*args)
        else:
            exec_path = find_exec(cmd)
            if exec_path:
                pid = os.fork()
                if pid == 0:
                    if out_file is not None:
                        fd = os.open(out_file, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o666)
                        os.dup2(fd, 1)
                        os.close(fd)
                    if err_file is not None:
                        fd2 = os.open(err_file, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o666)
                        os.dup2(fd2, 2)
                        os.close(fd2)
                    os.execv(exec_path, [cmd] + args)
                else:
                    os.waitpid(pid, 0)
            else:
                print(f"{cmd}: command not found")

if __name__ == "__main__":
    main()
