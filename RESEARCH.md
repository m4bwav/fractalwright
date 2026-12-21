# Research: fractalwright

Findings that back [skills/fractalwright/SKILL.md](skills/fractalwright/SKILL.md). Changes they caused are logged in [CHANGELOG.md](CHANGELOG.md); procedural lessons live in [LEARNINGS.md](LEARNINGS.md); test runs and their evidence in [TESTS.md](TESTS.md); schedule and state in `evergreen.json`. Protocol: MAINTENANCE.md.

Topic: Fractal rendering, deep zoom, colouring, measuring and audio-reactive visuals: tools, renderers and methods. Tier `moderate`. Last refresh 2026-12-21; next due date in `evergreen.json`.

## Current understanding

- The creation pass ran as Step A of the build (2026-11-14): eleven reference files under [references/](references/) with dated sources. They are the research record; this file indexes them.
- Escape-time maths and smooth colouring are settled (references/02). Deep zoom past ~1e13 needs perturbation with series approximation or bilinear approximation (references/03); fw.py stops at float64.
- Render core measured in [ai-docs/plans/design.md](ai-docs/plans/design.md): NumPy float64 is the reference; headless Edge WebGL2 and moderngl are optional accelerators; float32 fails at width 1e-4.
- Known measuring values and their honest error bars: references/08. Proven in tests: Sierpinski, Koch, Mandelbrot area, mirror symmetry, Kronecker grids, decoys (spiral, random discs), lacunarity pair, fBm profile and surface H (TESTS.md).
- Moving: AI styling models (references/10), audio-visual tools and MilkDrop successors (references/09), renderer releases (references/11).

## Open questions

- Resolved: neighbours (cellular automata, reaction-diffusion, tilings) shipped as Step 2f (references/12).
- Would a reference orbit computed on the GPU, as mandelbrot-webgpu does, remove the explorer's round trip to `/orbit`? WebGPU only, and headless WebGPU is untested here.
- moderngl 6 drops `create_standalone_context()` (its porting notes), so once 6.0 is stable `fw.py doctor` will report "installed, no context: AttributeError". Move the probe to `loader(headless=True)` then, and test it against a real install.

## Search plan

Four tracks; every refresh runs at least one query on each (scope each to the period since the last refresh; add the year). Protocol §4 explains the tracks and how tooling, practice and testing findings are judged.

Subject:

- Releases since the last check, through `gh release list` and `gh api repos/<r>`: `mattsaccount364/FractalShark`, `hrkalona/Fractal-Zoomer`, `5E-324/Imagina`, `GBillotey/Fractalshades`, `buddhi1980/mandelbulber2`, `xaos-project/XaoS`, `thargor6/JWildfire`, `projectM-visualizer/projectm`, `jberg/butterchurn`, `moderngl/moderngl`, `pygfx/wgpu-py`, `librosa/librosa`
- `mandelbrot deep zoom` and `fractal` as GitHub repository searches, created or updated since the last check, by stars
- `"mandelbrot" perturbation OR BLA renderer <month> <year>`
- Forums: https://fractalforums.org/ (renderer announcements and maths threads); GitHub Discussions of the tools above. mathr.co.uk for Kalles Fraktaler and Fraktaler 3 (code.mathr.co.uk answers 403)

Tooling:

- `path:SKILL.md "mandelbrot"`, `"fractal dimension"` and `"shadertoy"` on GitHub code search; skills.sh for shader skills
- `https://registry.modelcontextprotocol.io/v0/servers?search=mandelbrot` (`fractal` returns only name collisions)
- Supersession sweep: archive flag and licence of every tool in references/11, `tarpetos/fractique` first

Practice:

- `hn.algolia.com/api/v1/search_by_date?query=mandelbrot` and `fractal`, stories since the last check
- `audio reactive visualizer shader agent skill <year>`; `generative art "claude code" OR codex <year>`

Testing:

- `"fractal dimension" box-counting validation OR benchmark <year>`; arXiv `"box-counting"` by date
- WCAG three-flash rule and photosensitivity analysis tools: any change to the thresholds in references/09

Best sources (primary first): the repositories' own releases and changelogs, PyPI JSON, arXiv. Noisy: "fractal" in the MCP registry and in SKILL.md search (crypto, agent orchestration, video prompt packs), SEO listicles.

## Findings log

Newest first. One entry per material finding; a quiet refresh gets one entry saying so. `Track` is subject, tooling, practice, or testing.

### R-20261221-1 · 2026-12-21 · A fractal MCP server exists; moderngl 6 in beta
- Summary: fractique (new since the creation pass) renders flames, 24 classic fractals and wallpapers through an app, a command line and an MCP server, under a noncommercial licence, so "no MCP server renders fractals" is no longer true. It does not measure, prove or animate. shader-skills (MIT, 1.5k stars) is a stronger general shader skill than the ones listed. moderngl 6.0 is a breaking rewrite still in beta (stable is 5.13.0). Mandelbulber 2.35 replaced its nine fractal slots with an objects tree. mandelbrot-webgpu computes the reference orbit on the GPU. librosa 1.1.0 (2026-12-14) deprecates `ref` in `onset_strength` for `S_ref`; fractalwright does not import librosa. No new release since 2026-11-14: FractalShark, Fractal Zoomer, Fractalshades, wgpu-py, projectM. Practice: small Show HN explorers only. Testing: no new method for checking box-counting dimensions, and no change found to the flash rule (not re-read this time).
- Track: tooling
- Sources: https://github.com/tarpetos/fractique, https://github.com/gokayfem/shader-skills, https://tympanus.net/codrops/discover/shader-skills/, https://github.com/moderngl/moderngl/blob/main/CHANGELOG.md, https://pypi.org/project/moderngl/, https://github.com/buddhi1980/mandelbulber2/releases/tag/2.35, https://github.com/Desarso/mandelbrot-webgpu, https://github.com/librosa/librosa/releases/tag/1.1.0
- Magnitude: moderate (0.3): a comparable tool worth pointing to
- Applied: C-20261221-34

### R-20261114-3 · 2026-11-14 · Book rules for measure and identify
- Summary: seven books read into technique-harvest notes gave the measure/identify rules built in C-20261114-3. Falconer, *Fractal Geometry* (2nd ed.): speck removal, similarity dimension as an upper bound under overlap, never identify by D alone. Mandelbrot, *The Fractal Geometry of Nature*: lacunarity as a second number. Turcotte, *Fractals and Chaos in Geology and Geophysics*: profile and heightmap path (spectral slope, semivariogram, radial spectrum), no box counting on profiles. Rosenberg, *Fractal Dimensions of Networks*: fit range in decades, two-decade minimum, 15+ sizes over random offsets, local slopes and curvature, spiral and random-disc decoys. Feldman, *Chaos and Fractals*: coarse-box bias, Julia connectedness from the orbit of 0. Steeb, *The Nonlinear Workbook*: Kronecker grid family as exact inputs. Banerjee et al., *Fractal Patterns with MATLAB*: Katz dimension.
- Track: practice
- Sources: technique-harvest ai-docs/books/<slug>/notes.md for each book (chapters cited there)
- Magnitude: moderate (new commands, verdict rules)
- Measured, not taken on trust: radial beta = profile beta + 1 and D = 3 - H held on synthetic fBm (T-20261114-3). Not built (book rule, unverified): Rosenberg's 0.8-0.9 correction and N/10 point rule, sandbox estimator, Turcotte's log-normal skew flag.
- Applied: C-20261114-3

### R-20261114-1 · 2026-11-14 · Creation pass
- Summary: Step A research subagents wrote references/01-11 (history, escape-time, deep zoom, IFS and flames, L-systems and attractors, noise, 3D, measuring, audio visuals, AI models, tools and prior art), each with dated sources; the measured render core is ai-docs/plans/design.md. Cost not recorded per track (subagent runs).
- Track: subject
- Sources: references/*.md source lists (accessed 2026-11-14)
- Magnitude: n/a (initial)
- Applied: C-20261114-1
