#!/usr/bin/env bash
# Verify Chapter 5's sandbox on a Linux host: the two namespace tests and Listing 5.x output.
#   sh checkpoint.sh ch05            (once, from code/)
#   PYTHON=../.venv/bin/python bash ch05/verify_sandbox.sh     (from code/)
# Exit 0 only if every check passes. See ch05/SANDBOX-LINUX.md.
set -u
cd "$(dirname "$0")/.."
PY=${PYTHON:-python3}
pass=0; fail=0
ok()  { echo "PASS  $1"; pass=$((pass+1)); }
bad() { echo "FAIL  $1"; [ -n "${2:-}" ] && echo "$2" | sed 's/^/      /'; fail=$((fail+1)); }

# 0. Host checks
[ "$(uname -s)" = Linux ] && ok "host is Linux ($(uname -r))" || { bad "host is $(uname -s); the sandbox needs Linux"; exit 1; }
command -v unshare >/dev/null && ok "unshare found ($(unshare --version | head -1))" || { bad "unshare not found (install util-linux)"; exit 1; }
"$PY" -c 'import sys; sys.exit(sys.version_info < (3, 12))' && ok "python $("$PY" -V 2>&1 | cut -d' ' -f2)" \
  || { bad "$PY is older than 3.12; set PYTHON to a 3.12+ interpreter"; exit 1; }
"$PY" -m pytest --version >/dev/null 2>&1 && ok "pytest installed" || { bad "pytest missing: $PY -m pip install pytest ruff mcp==2.3.0"; exit 1; }
[ -d stockroom-ch05 ] && ok "checkpoint stockroom-ch05 present" || { bad "run: sh checkpoint.sh ch05"; exit 1; }

# 1. Namespaces with the same mounts the sandbox makes (a bare 'unshare ... true' is not enough)
REPO=$(cd stockroom-ch05 && pwd)
out=$(unshare --user --map-root-user --mount --net sh -c \
  "mount --bind '$REPO' '$REPO' && mount -t tmpfs tmpfs /tmp && mount -o remount,bind,ro / && echo mounts-ok" 2>&1)
if [ "$out" = mounts-ok ]; then ok "user, mount and net namespaces with bind, tmpfs and read-only remount"
else bad "namespace precheck failed" "$out
see 'If the precheck fails' in ch05/SANDBOX-LINUX.md"; exit 1; fi

# 2. The full tinyagent suite: 45 passed, 0 skipped
res=$(cd tinyagent && "$PY" -m pytest -q -rs 2>&1 | tail -6)
summary=$(echo "$res" | tail -1)
if echo "$summary" | grep -Eq '^45 passed' && ! echo "$summary" | grep -q skipped; then ok "tinyagent suite: $summary"
else bad "tinyagent suite: expected '45 passed', no skips" "$res"; fi

# 3. The two namespace tests by name, so a skip shows up as a failure here
for t in test_sandbox_allows_repo_writes_and_blocks_the_rest test_dev_shm_is_still_writable_from_the_sandbox; do
  r=$(cd tinyagent && "$PY" -m pytest -q -rs "tests/test_ch05.py::$t" 2>&1 | tail -1)
  echo "$r" | grep -Eq '^1 passed' && ok "$t" || bad "$t" "$r"
done

# 4. permission_demo.py with a fake HOME holding real credential files, so '0' means hidden
FAKE=$(pwd)/ch05/.verify-home        # outside /tmp, which the sandbox also hides
mkdir -p "$FAKE/.ssh" "$FAKE/.aws"
echo "not a key" > "$FAKE/.ssh/id_verify"; echo "[default]" > "$FAKE/.aws/credentials"
seeded=$(find "$FAKE/.ssh" "$FAKE/.aws" -type f | wc -l)
demo=$(cd ch05 && HOME="$FAKE" "$PY" permission_demo.py 2>&1)
rm -rf "$FAKE"
printf '%s\n' "$demo" > ch05/permission_demo.linux.out
line() { printf '%s\n' "$demo" | grep -A1 -F -- "$1" | tail -1 | sed 's/^  //'; }

l1=$(line '$ python3 -m tools.check')
[ "$l1" = "check: all steps passed" ] && ok "1 tools.check inside the sandbox: $l1" || bad "1 tools.check" "got: $l1"

l2=$(line "\$ echo '# added' >> /etc/hosts")
case "$l2" in
  "sh: 1: cannot create /etc/hosts: Read-only file system") ok "2 /etc/hosts write refused (exact book text)";;
  *"/etc/hosts"*"Read-only file system"*) ok "2 /etc/hosts write refused (shell wording differs from the book: $l2)";;
  *) bad "2 /etc/hosts write" "got: $l2";;
esac

l3=$(line '$ find ~/.ssh ~/.aws')
[ "$seeded" -eq 2 ] && [ "$l3" = 0 ] && ok "3 credential dirs hidden: 2 files outside, $l3 inside" || bad "3 credential dirs" "seeded $seeded, got: $l3"

l4=$(line '$ python3 -c "import urllib')
case "$l4" in
  "urllib.error.URLError: <urlopen error [Errno -3] Temporary failure in name resolution>") ok "4 network refused (exact book text)";;
  urllib.error.URLError:*) ok "4 network refused (resolver wording differs from the book: $l4)";;
  *) bad "4 network" "got: $l4";;
esac

l5=$(line '$ echo ok > notes.txt')
[ "$l5" = ok ] && ok "5 write inside the repository: $l5" || bad "5 repo write" "got: $l5"

l6=$(line '$ true   [unshare missing]')
[ "$l6" = "exit code 125 | sandbox unavailable: unshare not found; not run" ] && ok "6 missing unshare refuses to run" || bad "6 unshare missing" "got: $l6"

if diff -q <(sed -n '/^\$ python3 -m tools.check/,$p' ch05/permission_demo.out) \
           <(sed -n '/^\$ python3 -m tools.check/,$p' ch05/permission_demo.linux.out) >/dev/null; then
  ok "sandbox lines match permission_demo.out exactly"
else
  echo "NOTE  sandbox lines differ from permission_demo.out; see: diff ch05/permission_demo.out ch05/permission_demo.linux.out"
fi
echo "$pass passed, $fail failed"
[ "$fail" -eq 0 ]
