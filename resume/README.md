# Resume

One source of truth (`resume.yaml`) rendered into three artifacts:

| File | Use it for |
| --- | --- |
| `out/resume.pdf` | The version you actually send to people. |
| `out/resume.html` | Reviewing changes in a browser; also the source of the PDF. |
| `out/resume.md` | Pasting into application forms and ATS text boxes, and for reviewing diffs. |

## Quick start

```bash
cd resume
pip install -r requirements.txt
python3 build.py
```

Edit `resume.yaml`, re-run `python3 build.py`, refresh `out/resume.html`. Never edit
files in `out/` — they are overwritten on every build.

Useful flags:

```bash
python3 build.py --strict    # exit non-zero while any TODO placeholder remains
python3 build.py --no-pdf    # skip the browser step
python3 build.py --outdir /tmp/preview
```

The PDF is printed with headless Chrome (`google-chrome`, `chromium` or `msedge`, whichever
is on `PATH`). If none is installed the Markdown and HTML are still written, and you can
open `out/resume.html` and use the browser's "Save as PDF" with margins set to Default and
headers/footers turned off.

## Editing `resume.yaml`

Every section is optional: delete it or leave it empty and it disappears from the output.
Entries render in the order you list them, so put the most recent and most relevant first.

- Dates accept `2024-07` (rendered as `Jul 2024`), a bare `2024`, or `present`.
- Anything containing `TODO` is reported at the end of each build so nothing ships half-written.
- `layout` controls page size (`letter` or `a4`), body font size and accent colour. If you
  are just over one page, drop `font_size_pt` to `10` before you start cutting content.

## Writing notes

The template's placeholder text carries the guidance inline; the short version:

- One page unless you have more than roughly ten years of experience.
- Every bullet is an outcome, not a duty. Lead with the verb, end with a number:
  "Cut checkout p99 latency from 1.4s to 260ms by batching inventory reads."
- Tailor the `label` and `summary` to each application. That is usually 90% of the tailoring
  that matters, and reordering `skills` and bullets covers most of the rest.
- Drop anything you would not want to be interviewed on.
- When you need to claw back space, look for bullets that wrap with one or two words alone
  on the second line. Trimming ten characters there buys a whole line for free.

Because the content is a plain text file in git, you can branch per application
(`git checkout -b resume/acme`) and keep a history of what you sent where.
