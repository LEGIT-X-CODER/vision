"""
pi_deploy.py — Upload a script to Pi and run it, showing live output.
Usage:
  python pi_deploy.py <local_script.py> [extra_ssh_cmd]
  python pi_deploy.py --cmd "shell command here"
"""
import sys
import io
import paramiko

HOST = "192.168.137.55"
USER = "pi"
PASS = "asdfghjkl;'"
PROJECT_DIR = "/home/pi/raspi-Grocehnn"


def get_client():
    c = paramiko.SSHClient()
    c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    c.connect(HOST, username=USER, password=PASS, timeout=10)
    return c


def upload_and_run(local_path, remote_path=None, cwd=PROJECT_DIR, timeout=120):
    """Upload a Python script and run it on the Pi."""
    client = get_client()
    sftp = client.open_sftp()

    if remote_path is None:
        import os
        remote_path = f"/tmp/{os.path.basename(local_path)}"

    sftp.put(local_path, remote_path)
    sftp.close()
    print(f"[+] Uploaded {local_path} -> {remote_path}")

    cmd = f"cd {cwd} && python3 {remote_path}"
    stdin, stdout, stderr = client.exec_command(cmd, timeout=timeout)

    out = stdout.read().decode()
    err = stderr.read().decode()
    code = stdout.channel.recv_exit_status()
    client.close()

    if out:
        try:
            print(out, end='')
        except UnicodeEncodeError:
            print(out.encode('ascii', errors='replace').decode('ascii'), end='')
    if err:
        try:
            print(err, end='', file=sys.stderr)
        except UnicodeEncodeError:
            print(err.encode('ascii', errors='replace').decode('ascii'), end='', file=sys.stderr)
    return code


def run_cmd(cmd, cwd=PROJECT_DIR, timeout=120):
    """Run a shell command on the Pi."""
    client = get_client()
    full_cmd = f"cd {cwd} && {cmd}"
    print(f"[+] Running: {full_cmd}")
    stdin, stdout, stderr = client.exec_command(full_cmd, timeout=timeout)
    out = stdout.read().decode()
    err = stderr.read().decode()
    code = stdout.channel.recv_exit_status()
    client.close()
    if out:
        try:
            print(out, end='')
        except UnicodeEncodeError:
            print(out.encode('ascii', errors='replace').decode('ascii'), end='')
    if err:
        try:
            print(err, end='', file=sys.stderr)
        except UnicodeEncodeError:
            print(err.encode('ascii', errors='replace').decode('ascii'), end='', file=sys.stderr)
    return code


def upload_file(local_path, remote_path):
    """Upload any file to Pi."""
    client = get_client()
    sftp = client.open_sftp()
    # Ensure remote dir exists
    import os
    remote_dir = os.path.dirname(remote_path)
    try:
        sftp.makedirs(remote_dir)
    except Exception:
        pass
    sftp.put(local_path, remote_path)
    sftp.close()
    client.close()
    print(f"[+] Uploaded {local_path} -> {remote_path}")


if __name__ == "__main__":
    args = sys.argv[1:]
    if not args:
        print("Usage: python pi_deploy.py <script.py> | --cmd <command>")
        sys.exit(1)

    if args[0] == "--cmd":
        sys.exit(run_cmd(" ".join(args[1:])))
    else:
        sys.exit(upload_and_run(args[0]))
