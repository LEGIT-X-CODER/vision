"""Helper script to run commands on Pi via SSH."""
import sys
import paramiko

HOST = "192.168.137.55"
USER = "pi"
PASS = "asdfghjkl;'"

def run(cmd, timeout=60):
    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    client.connect(HOST, username=USER, password=PASS, timeout=10)
    stdin, stdout, stderr = client.exec_command(cmd, timeout=timeout)
    out = stdout.read().decode()
    err = stderr.read().decode()
    code = stdout.channel.recv_exit_status()
    client.close()
    if out: print(out, end='')
    if err: print(err, end='', file=sys.stderr)
    return code

if __name__ == "__main__":
    cmd = " ".join(sys.argv[1:]) if len(sys.argv) > 1 else "echo connected"
    sys.exit(run(cmd))
