import sys


def main():
    while True:
        # TODO: Uncomment the code below to pass the first stage
        sys.stdout.write("$ ")
        valid_commands = ["echo", "exit", "help", "clear", "cd", "ls"]
        command = input()
        if command is not None and command not in valid_commands:
            print(f"{command}: command not found")
        elif command == "exit":
            break

        
if __name__ == "__main__":
    main()
