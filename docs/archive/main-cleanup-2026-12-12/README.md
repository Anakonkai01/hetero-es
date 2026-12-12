# Files moved off `main` on 2026-12-12

These files were removed from `main` in the 2026-12-12 cleanup because a newer record replaced them. They are kept here
unchanged, at the same paths relative to `docs/`.

| Here | Why it left `main` |
| --- | --- |
| `acceptance/STATUS-src-*.md` | Acceptance reports of older source trees. The final tree `src-e1f1527a…` (commit `472ef70f`, 27/11) has its report in `docs/acceptance/STATUS.md` on `main`. |
| `acceptance/receipts/*.json` | Receipts of those older source trees (52 files). A report only merges receipts of its own tree, so the final report on `main` does not use them. `main` keeps the five receipts of `src-e1f1527a…`. |
| `REVIEW-PLAN.md` | The October review plan. The review it planned is finished; its findings stay on `main` in `docs/review/`. |
| `RELEASE-NOTES-2026-10-28.md` | Notes of the 28/10 lab release (`10457f9a`). The lab has been redeployed since. |

Links inside these files are relative to their old place on `main` and may no longer resolve here.
