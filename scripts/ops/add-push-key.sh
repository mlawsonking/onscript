#!/usr/bin/env bash
# Make the daily push key and hand both halves to GitHub (docs/07 P15). Run once, by the owner.
#
#   1. A new SSH key pair, in a temporary folder that is deleted at the end.
#   2. The public half becomes a deploy key of this repository, with write access.
#   3. The private half becomes the Actions secret DAILY_PUSH_KEY.
# Neither half is printed, and no copy stays on this computer. To replace the key, delete the old deploy key
# in Settings > Deploy keys and run this again.
set -euo pipefail
repo="${1:-mlawsonking/onscript}"
dir="$(mktemp -d)"
trap 'rm -rf "$dir"' EXIT
if gh repo deploy-key list --repo "$repo" | grep -q "onscript daily push"; then
  echo "A deploy key named 'onscript daily push' already exists. Nothing was changed."
  exit 1
fi
ssh-keygen -q -t ed25519 -N "" -C "onscript daily push" -f "$dir/key"
gh repo deploy-key add "$dir/key.pub" --repo "$repo" --title "onscript daily push" --allow-write
gh secret set DAILY_PUSH_KEY --repo "$repo" < "$dir/key"
echo "Done: the deploy key and the DAILY_PUSH_KEY secret are both on $repo."
