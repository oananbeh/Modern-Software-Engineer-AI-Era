#!/bin/sh
# Check out StockRoom as it stood at the end of a chapter, next to this script.
#
#   sh checkpoint.sh ch05    ->  stockroom-ch05            (Chapters 1 to 5)
#   sh checkpoint.sh ch06    ->  stockroom-ch06, stockroom-ch06-fixed
#   sh checkpoint.sh ch07    ->  stockroom-ch07, stockroom-ch07-agent, stockroom-ch07-incident
#   sh checkpoint.sh ch08    ->  stockroom-ch08            (run npm install in its dashboard/ once;
#                                                     the installed packages survive a rebuild)
#
# Each checkpoint is a clone of stockroom.bundle at the tag of that name, so the listings of
# a chapter can be rerun against exactly the code they were produced from. Rerunning the
# command rebuilds the checkpoint from scratch; anything edited inside it is discarded.
set -e
cd "$(dirname "$0")"
tag=${1:?usage: sh checkpoint.sh ch05|ch06|ch07|ch08}
[ -f stockroom.bundle ] || { echo "stockroom.bundle is missing" >&2; exit 1; }
dest="stockroom-$tag"
keep=".node_modules-$tag"                                       # npm packages are slow to reinstall
[ -d "$dest/dashboard/node_modules" ] && mv "$dest/dashboard/node_modules" "$keep"
for d in "$dest" "$dest-fixed" "$dest-agent" "$dest-incident"; do   # this checkpoint and its worktrees only
  [ -d "$d/.git" ] || [ -f "$d/.git" ] || continue
  rm -rf "$d"
done
git clone -q stockroom.bundle "$dest"
ref=$tag
git -C "$dest" rev-parse -q --verify "refs/tags/$tag" >/dev/null || ref="origin/$tag"   # a tag, or a branch
git -C "$dest" checkout -q -B main "$ref" 2>/dev/null || { echo "no checkpoint named $tag" >&2; rm -rf "$dest"; exit 1; }   # the chapter's state is this clone's main
for b in $(git -C "$dest" for-each-ref --format='%(refname:lstrip=3)' refs/remotes/origin); do
  case "$b" in HEAD|main) ;; *) git -C "$dest" branch -q -f "$b" "origin/$b" ;; esac
done
case "$tag" in
  ch06) git -C "$dest" worktree add -q --detach "../$dest-fixed" ch06-fixed ;;
  ch07) git -C "$dest" worktree add -q --detach "../$dest-agent" agent/returns
        git -C "$dest" worktree add -q --detach "../$dest-incident" incident-reorder ;;
esac
[ -d "$keep" ] && mv "$keep" "$dest/dashboard/node_modules"
git -C "$dest" worktree list
