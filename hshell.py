from sys import exec_prefix
from time import sleep

from serial import Serial


class hshell:
    def __init__(self) -> None:
        self.ser: Serial = Serial()

    def connect_serial(self, port: str = "/dev/ttyUSB0", baudrate: int = 115200):
        self.ser.port = port
        self.ser.baudrate = baudrate
        self.ser.open()
        return self.ser.is_open

    def check_at_shell(self):
        """Check if we are in a terminal"""
        _ = self.ser.write(b"\n\n")  # two enters to check if we're in a terminal
        while self.ser.in_waiting == 0:
            sleep(0.1)
        resp = bytearray()
        while self.ser.in_waiting > 0:
            resp = resp + self.ser.read()
        return bytearray(b"\r\n/ # \r\n/ # ") == bytearray(resp)

    def run_cmd(self, cmd: str, expect: int = -1) -> bytearray:
        """Run a command, and return output"""
        cmd_done_str: bytes = b'printf "" ###hshellFGetDone...'
        cmd_b: bytes = (cmd + "\r\n").encode("utf-8")
        if expect == -1:
            _ = self.ser.write(cmd_b + cmd_done_str + b"\n")
        else:
            _ = self.ser.write(cmd_b + b"\n")
        while self.ser.in_waiting == 0:
            sleep(0.1)
        resp = bytearray()
        while cmd_done_str not in resp or (expect != -1 and len(resp) < expect):
            while self.ser.in_waiting > 0:
                resp += self.ser.read()
        if expect == -1:
            resp = (
                resp.replace(cmd_done_str, b"")
                .replace(cmd_b, b"", 1)
                .replace(self.pwd().encode() + b" #", b"")
            )
        else:
            resp = resp.replace(cmd_b, b"", 1).replace(self.pwd().encode() + b" #", b"")
        return resp

    def pwd(self) -> str:
        """print the workdir"""
        cmd_b: bytes = b"pwd\r\n"
        _ = self.ser.write(cmd_b + b"\n")
        sleep(0.1)
        resp = bytearray()
        while self.ser.in_waiting > 0:
            resp += self.ser.read()
        resp_a = resp.split(b"\r\n")
        return resp_a[1].decode()

    def get_file(self, file: str):
        """Get the contents of a file as bytes"""
        resp: bytes = self.run_cmd("cat " + file)
        try:
            str = resp.decode("utf-8")
            if str.startswith("cat: can't open '") and str.endswith(
                "': No such file or directory"
            ):
                raise FileNotFoundError(str)
            else:
                return resp
        except Exception:
            return resp

    def get_file_string(self, fc: bytes):
        """Turn the bytes of a file into a string"""
        try:
            str = fc.decode("utf-8")
            if str.startswith("cat: can't open '") and str.endswith(
                "': No such file or directory"
            ):
                raise FileNotFoundError(str)
            else:
                return str
        except Exception as e:
            raise TypeError(f"Could not decode to string, got {e}")

    def ls(self, dir: str):
        if not self.ser.is_open:
            raise ConnectionError
        if self.get_path_type(dir) == "file":
            raise TypeError(f"{dir} is not a directory")
        raw: bytearray = self.run_cmd(f"ls {dir} -a -w 1")
        straw: str = raw.decode("utf-8")
        if straw.startswith("ls: ") and straw.endswith(": No such file or directory"):
            raise FileNotFoundError(str)
        else:
            return raw.decode("utf-8").split("\r\n")

    def get_path_type(self, path: str):
        if not self.ser.is_open:
            raise ConnectionError
        lastdir: str = self.pwd()
        raw: bytearray = self.run_cmd(f"cd {path}")
        straw: str = raw.decode("utf-8")
        if straw.startswith("/bin/sh: cd: can't cd to"):
            if self.run_cmd(f"cat {path}", expect=16).startswith(
                b"cat: can't open "
            ):  # len(b"cat: can't open ") = 16
                _ = self.run_cmd(f"cd {lastdir}")  # put us back to where we were
                raise FileNotFoundError
            else:
                _ = self.run_cmd(f"cd {lastdir}")  # put us back to where we were
                return "file"
        else:
            _ = self.run_cmd(f"cd {lastdir}")  # put us back to where we were
            return "dir"
