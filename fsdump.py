import sys

from hshell import hshell

hshell = hshell()

if not hshell.connect_serial():
    print("Failed to connect to Serial, for some reason.")
    sys.exit(-1)

if hshell.check_at_shell():
    for f in hshell.ls("/"):
        if f not in ["dev", "proc","sys"]: # exclude virtuals
            