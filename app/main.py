import sys


def main():
    # TODO: Uncomment the code below to pass the first stage
    sys.stdout.write("$ ")
    command = input()

    while command:
        sys.stdout.write(f"{command}: command not found\n")
        sys.stdout.write("$ ")
        command = input()

    pass


if __name__ == "__main__":
    main()
