# INVALID: agent-llm runs affected by the llm.py import bug

In these runs the sandboxed interpreter ran as `python -I`. That flag removes the working directory
from `sys.path`, so `import llm` failed and no sub-calls ever ran. An independent verification found
this (see `../../research/VERIFY_queue7-9.md` and the HARNESS BUG entry in `../../LAB_NOTEBOOK.md`).
`harness2.py:run_python` has been fixed since.

Do not use these files for any claim. The valid rerun is `../oolong-llmfix/`. The files moved here
from `runs/{oolong,p5,sem-smoke}/`. These old paths are still named in a few places that came before the move:
`LAB_NOTEBOOK.md`, `runs/queue6.log`, `research/VERIFY_queue7-9.md` (where the bug is documented), and
`research/verify_queue6_scripts/t10.py` and `research/verify_queue7-9_scripts/t3score.py`. To re-run
those scripts, point them at this directory.
