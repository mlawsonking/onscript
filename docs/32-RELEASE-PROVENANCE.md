# Release provenance and environment

## Runtime pin

Production uses CPython 3.12.10. That interpreter uses Unicode Character Database 15.0.0. The
deterministic runtime has no third-party packages. `requirements.lock` pins one optional package,
Pillow, with its artifact hashes. Only the link-preview image builder (`pipeline/cards.py`) imports it,
and the daily run completes without it. Any addition needs an exact version and artifact hashes.

GitHub Actions are referenced by full commit SHA. Version comments are review hints only. Workflow
permissions are declared at workflow level and limited to the access each job needs.

## Verify release assets

`data-latest` is one rolling release: each run replaces the assets and keeps no earlier copy. From a
clean clone, download the current assets and their sidecars:

```text
gh release download data-latest --pattern "state.tar.gz*" --pattern "raw.tar.gz*" --dir release-assets
python -m pipeline.release_provenance verify release-assets/state.tar.gz release-assets/raw.tar.gz
```

Restore through the archive allowlist into the clone:

```text
python -m pipeline.archive_restore release-assets --checkout .
```

The restore command rejects absolute paths, parent traversal, links, special files, and paths outside
the runtime allowlist before copying any file into the checkout.

## Reproduce a committed subset

This command needs no network and writes no repository file:

```text
python scripts/reproduce_subset.py
```

It runs the committed surge and gold-set fixtures twice. Success requires byte-identical canonical
JSON and matching SHA-256 values.

The full raw-mirror reproduction remains:

```text
python pipeline/rebuild.py
```

That command requires the verified raw release asset restored above and the `PRIVACY_SALT` secret,
which is held only in GitHub Actions. Without the salt it stops at the privacy gate, as do
`python -m pipeline.redact --check` and the site render. With it, the command rebuilds twice and
compares the derived-tree hashes. Because the salt is held only there, the two-pass rebuild runs in the
`restore-drill` workflow and not on a local computer. The salt-free part of the drill (provenance,
allowlisted restore, byte fidelity of every restored file) runs anywhere:

```text
python scripts/quarterly_restore_drill.py release-assets --salt-free
```
