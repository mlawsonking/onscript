"""The onscript-data root: machine-specific bulk and private data that lives OUTSIDE the repo.

One setting, `ONSCRIPT_DATA_ROOT`, default `H:\\onscript-data` (the operator's pooled, parity-protected
volume; the earlier X: drive failed on 2026-11-30). Subfolders:

  raw, state, releases     targets of the data/ junctions (pipeline.config follows those junctions)
  reference                machine-local reference material
  drafts, drafts/staged    editorial drafts; NEVER enter the repo
  evidence                 search/analysis evidence outputs; NEVER enter the repo
  replay                   replay inputs and outputs
  crec, bills, elections, academic_archive, alexandria, ...   the deep-archive lanes

Stdlib only. Importing this module touches no disk: DATA_ROOT is a pure path.
"""
from __future__ import annotations

import os
from pathlib import Path

DATA_ROOT = Path(os.environ.get("ONSCRIPT_DATA_ROOT") or r"H:\onscript-data")
