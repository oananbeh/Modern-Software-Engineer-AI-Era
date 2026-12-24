# Running the Chapter 5 sandbox on Linux

The sandbox in `tinyagent/tinyagent/sandbox.py` uses Linux user, mount and network
namespaces through util-linux `unshare`. On macOS, and on Linux hosts that refuse
unprivileged namespaces, the two namespace tests are skipped and the sandbox lines of
`permission_demo.py` cannot be reproduced. This page gets both running on a Linux machine
or VM and checks the result against the book.

`ch05/verify_sandbox.sh` does every check below and prints PASS or FAIL for each. The
manual steps are listed after it for when a check fails.

## 1. Pick a host

Use a full VM or a physical Linux machine. The sandbox was verified on a Linux 6.18 VM with
util-linux 2.39 and Python 3.13 (see `RELEASE-VALIDATION-2026-12-07.md` at the book root).
For the common hosts, this is what to expect:

| Host | Expected |
|---|---|
| Debian 12 VM (UTM, VirtualBox, Parallels, cloud VM) | Yes |
| Ubuntu 22.04 VM | Yes |
| Ubuntu 24.04 VM, or Multipass (Ubuntu 24.04 by default) | After one setting, below |
| Fedora 40 or later | Yes |
| Docker or Podman container | No: the default seccomp profile blocks `unshare`. Use a VM. |
| WSL 2 | Usually yes; run the precheck in step 3 |

Ubuntu 24.04 restricts unprivileged user namespaces through AppArmor. Allow them for the
session (resets on reboot):

```sh
sudo sysctl -w kernel.apparmor_restrict_unprivileged_userns=0
```

On an Apple-silicon Mac, an arm64 Debian 12 or Ubuntu image in UTM or Multipass is fine;
nothing in the sandbox depends on the CPU.

## 2. Install Python 3.12+ and the tools

Debian 12 and Ubuntu 22.04 ship Python 3.11 and 3.10, which are too old. Install a 3.12+
interpreter with `uv` (no root needed) or your distribution's backports, then make a venv:

```sh
sudo apt-get update && sudo apt-get install -y git util-linux curl
curl -LsSf https://astral.sh/uv/install.sh | sh      # then open a new shell
uv python install 3.12
cd path/to/code                                      # the companion-code folder
uv venv --python 3.12 --seed .venv
.venv/bin/pip install pytest ruff mcp==2.3.0
```

On Ubuntu 24.04 and Fedora 40+, the system `python3` is already 3.12 or later:

```sh
python3 -m venv .venv && .venv/bin/pip install pytest ruff mcp==2.3.0
```

Keep the companion code somewhere you own, such as `~/msd/code`, not on a shared folder
mounted from the host (VirtualBox `vboxsf`, UTM VirtFS, 9p): those mounts often refuse the
bind mount the sandbox makes. Every directory above the code must be one your user can
enter.

## 3. Check out the Chapter 5 checkpoint and run the verifier

```sh
sh checkpoint.sh ch05
PYTHON=.venv/bin/python bash ch05/verify_sandbox.sh
```

A passing run ends like this:

```
PASS  user, mount and net namespaces with bind, tmpfs and read-only remount
PASS  tinyagent suite: 45 passed in 8.84s
PASS  test_sandbox_allows_repo_writes_and_blocks_the_rest
PASS  test_dev_shm_is_still_writable_from_the_sandbox
PASS  1 tools.check inside the sandbox: check: all steps passed
PASS  2 /etc/hosts write refused (exact book text)
PASS  3 credential dirs hidden: 2 files outside, 0 inside
PASS  4 network refused (exact book text)
PASS  5 write inside the repository: ok
PASS  6 missing unshare refuses to run
PASS  sandbox lines match permission_demo.out exactly
16 passed, 0 failed
```

The script also saves the demo's full output as `ch05/permission_demo.linux.out`.

## 4. What each check means, and how to do it by hand

**The two skipped tests.** On macOS the suite reports `43 passed, 2 skipped`. On a working
Linux host it must report `45 passed` with no skips:

```sh
cd tinyagent && ../.venv/bin/python -m pytest -q -rs
```

`-rs` lists every skip with its reason. If you see
`SKIPPED ... unshare missing or user namespaces not permitted`, the host failed the
namespace check; go to "If the precheck fails". The two tests, by name:

```sh
../.venv/bin/python -m pytest -v tests/test_ch05.py::test_sandbox_allows_repo_writes_and_blocks_the_rest \
                                 tests/test_ch05.py::test_dev_shm_is_still_writable_from_the_sandbox
```

- `test_sandbox_allows_repo_writes_and_blocks_the_rest`: a write inside the repository
  succeeds, a write to `/etc/hosts` fails, and a socket to 1.1.1.1 fails.
- `test_dev_shm_is_still_writable_from_the_sandbox`: documents the gap the chapter's
  Failure Modes describe. `/dev/shm` is a separate mount, so remounting `/` read-only does
  not cover it, and a sandboxed command can still write there. The test passes when the
  write succeeds; it is a known limit, not a defect in your setup.

**The five sandbox lines.** The sandbox hides `~/.ssh` and `~/.aws` by mounting empty
directories over them. If your VM has neither directory, `0` proves nothing, so give the
demo a home that has both (outside `/tmp`, which the sandbox also replaces):

```sh
cd ch05
mkdir -p "$PWD/.vh/.ssh" "$PWD/.vh/.aws"
echo x > "$PWD/.vh/.ssh/id_test"; echo x > "$PWD/.vh/.aws/credentials"
find "$PWD/.vh/.ssh" "$PWD/.vh/.aws" -type f | wc -l     # 2: the files exist outside
HOME="$PWD/.vh" ../.venv/bin/python permission_demo.py | tail -12
rm -rf "$PWD/.vh"
```

Compare with the book's listing (`ch05/permission_demo.out`):

| # | Command | Expected | Allowed variation |
|---|---|---|---|
| 1 | `python3 -m tools.check \| tail -1` | `check: all steps passed` | none |
| 2 | `echo '# added' >> /etc/hosts` | `sh: 1: cannot create /etc/hosts: Read-only file system` | Fedora's `sh` is bash: `sh: line 1: /etc/hosts: Read-only file system`. The point is "Read-only file system". |
| 3 | `find ~/.ssh ~/.aws -type f \| wc -l` | `0` | none, and only meaningful with the seeded home above |
| 4 | `python3 -c "import urllib.request ..."` | `urllib.error.URLError: <urlopen error [Errno -3] Temporary failure in name resolution>` | Other resolvers give `[Errno -2] Name or service not known` or `[Errno 101] Network is unreachable`. Any `URLError` means the network is gone. |
| 5 | `echo ok > notes.txt && cat notes.txt` | `ok` | none |
| 6 | `true` with `unshare` missing | `exit code 125 \| sandbox unavailable: unshare not found; not run` | none |

The sixth line runs without namespaces, so it also matches on macOS. If line 2 or 4 shows
one of the allowed variations, the sandbox works; the book prints the Debian/Ubuntu
wording, so no change to the chapter is needed.

## If the precheck fails

Run the same mounts the sandbox makes, one at a time:

```sh
unshare --user --map-root-user --mount --net sh -c '
  mount --bind "$PWD" "$PWD"; echo bind=$?
  mount -t tmpfs tmpfs /tmp;  echo tmpfs=$?
  mount -o remount,bind,ro /; echo ro=$?'
```

| Symptom | Cause | Fix |
|---|---|---|
| `unshare: unshare failed: Operation not permitted` | unprivileged user namespaces are off | Ubuntu 24.04: the `sysctl` above. Debian 11 and older: `sudo sysctl -w kernel.unprivileged_userns_clone=1`. Containers: use a VM. |
| `unshare: write failed /proc/self/uid_map` | same as above, AppArmor variant | the Ubuntu `sysctl` above |
| `bind=32` (`mount: ... bind ... failed`) | the code sits on a host-shared folder, or a directory above it belongs to another user with mode 700 | copy the code to a directory you own, such as `~/msd/code`, and rerun |
| `ro=32` | the root filesystem carries flags the namespace cannot drop (seen in some container runtimes) | use a VM |

`dmesg` needs root on most distributions, so the table above is quicker than the hint in
the error message.
