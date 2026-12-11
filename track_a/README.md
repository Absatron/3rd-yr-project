# Track A — S12 reproduction gate (MIRAGE notebooks)

**Authority:** Kneeland et al. MIRAGE notebook code path at pinned fork `7dbc13fb888df0845ea40c4a8c7375cf0bce626f` (registry D7).

## Scope

- **Setting A**, **combined** condition only
- Subjects **1, 2, 5, 7**
- Authoritative metrics: `artifacts/reproduction_gate/mirage_notebook/`

## Notebooks

| File | Upstream source |
|------|-----------------|
| `Train.ipynb` | `third_party/MIRAGE/src/Train.ipynb` |
| `recon_inference_mi.ipynb` | `third_party/MIRAGE/src/recon_inference_mi.ipynb` |
| `final_evaluations_multi_mi.ipynb` | `third_party/MIRAGE/src/final_evaluations_mi_multi.ipynb` |

Notebook **logic is unchanged** from upstream at vendoring time. Provenance: `track_a/VENDORED.json`.

## Configuration

- Data and scratch paths: `configs/track_a/paths.yaml`
- Environment: `~/scratch/comp30030-mirage-ablation/envs/track_a` (create via `scripts/csf/create_track_a_env.sbatch`)
- Gate driver: `scripts/track_a_gate.sh`

## Fidelity rules

- Do not edit notebook cells for ablation or Track B convenience.
- Path overrides only via `configs/track_a/paths.yaml` and CSF job wrappers (TA.2+).
- `third_party/MIRAGE` submodule SHA must match `mirage_fork_commit` in `runs/registry.yaml`.