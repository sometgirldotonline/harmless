import sys

from hshell import hshell

hshell = hshell()

if not hshell.connect_serial():
    print("Failed to connect to Serial, for some reason.")
    sys.exit(-1)

if hshell.check_at_shell():
    print("at shell, dumping file")
else:
    print("not at a shell, check the terminal and try again")
    sys.exit(-1)
resp: bytes = hshell.run_cmd("cat " + sys.argv[1])
if (
    resp.decode(
        "utf-8", errors="ignore"
    )  # ignore errors, we just want to check if we are hearing cat say something
    == f"cat: can't open '{sys.argv[1]}': No such file or directory"
):
    print("File not found")
    sys.exit(-1)
with open("out.dat", "wb") as f:
    _ = f.write(resp)
    f.close()
