# Tests: fractalwright

Test runs for [skills/fractalwright/SKILL.md](skills/fractalwright/SKILL.md). Cases live in `evals/evals.json`. A failure that taught something is a lesson in [LEARNINGS.md](LEARNINGS.md); a fix it caused is logged in [CHANGELOG.md](CHANGELOG.md) with `because: T-...`; research it triggered is in [RESEARCH.md](RESEARCH.md); counts and the failing list are in `evergreen.json` under `tests`. Rules: MAINTENANCE.md (testing section) and the plugin's `protocol/TESTING.md`.

A test passes on evidence (a tool call in the trace, a file, a marker, a log line), never on the transcript's claim that something was done.

Entry shape: `### T-YYYYMMDD-n · date · harness · env · passed/total`, then one line per failing case (`id · kind · class · what the evidence showed`), then `led to:` (L-, C-, R- ids or none). Newest first. Budget 150 lines; archive older runs to `TESTS-ARCHIVE.md`.

## Runs

### T-20261204-19 · 2026-12-04 · unittest (tests/) · Windows, Python 3.11, numpy · 165/167; the same 2 test_fw.Video failures as on origin/main
- tests/test_extra.py `Fill` (2 new): a walled bowl has 9 interior sinks and 0 after filling, heights only rise, outlets unchanged; seed 1 at 128 px, 50 steps: outlet share 0.0437 without fill (bar below 0.2), 1.0000 with fill (bar above 0.999), 0 sinks, max slope still at most 35.15 deg.
- held-out: seed 7, 256 px, not used in tuning: outlet share 0.0478 before, 1.0000 after; interior sinks 456 before, 0 after.
- led to: C-20261204-32

### T-20261203-18 · 2026-12-03 · unittest (tests/) · Windows, Python 3.11.9, numpy · 163/165; the 2 failures (test_fw.Video sheet and mp4: argparse refuses values starting with '-') fail the same on origin/main
- tests/test_extra.py `Erode` (5 new): area-histogram log-log slope below -1.5 (measured -1.91 to -2.05, seeds 0-2); max free slope after talus at most 35.15 deg (measured 35.077, stop rule 0.002 cell heights); no-erode PNG and .npy sha256 equal to the pre-change output; sea cells unchanged with `sea=True`.
- held-out: seed 7, 256 px, not used in tuning: cells with area > 100 0.0066 before, 0.0204 after; max slope 35.10 deg.
- led to: C-20261203-31

### T-20261115-16 · 2026-11-15 · unittest (tests/) · Windows, Playwright + Edge headless · 156/156 (157/157 after rebase on 0.10.0)
- Explorer progressive preview (320x240, it 3000, widths 1e-10 and 1e-30, pan 24x16 px and zoom x0.5): first pixel 24-42 ms (exact draw after /orbit) -> 3-6 ms (coarse preview); coarse vs exact 1.03-1.04x the block-sampling floor (bar 1.25); full-res preview vs exact mean 0.188-0.232 levels (bar 0.5), 0.23-0.28% of pixels off by > 8 levels. Two back-to-back moves abort one request and draw once.
- led to: C-20261115-27

### T-20261114-17 · 2026-11-14 · unittest (tests/) · Windows, Python 3.14.6, numpy 2.5.2, Playwright + Edge headless (ANGLE D3D11, RTX 5060 Ti) · 135/135 in 125 s (7 new); 140/140 in 132 s after rebase on 0.4.0 (path tracing)
- GPU deep vs CPU fw_deep, 512x512, escape-count mismatch % (largest blob), float32 -> double-float: 1e-6 3.46 (24) -> 0.09 (2); 1e-10 8.27 (26) -> 0.24 (2); 1e-20 12.68 (24) -> 0.38 (2); 1e-30 8.67 (24) -> 0.24 (2); 1e-50 11.87 (30) -> 0.37 (2); 1e-60 0 -> 0 (DEEP50 centre at 1e-60, 5000 it: CPU and GPU agree everywhere); Julia 1e-30 18.70 (84) -> 1.02 (3). Per call (orbit, upload, draw, readback): float32 0.18-0.25 s (draw 6-16 ms), df 0.24-0.30 s (draw 30-89 ms); CPU 10-55 s.
- Compiler traps on ANGLE D3D11: with only a `* u_one` guard, two-sum returned error 0 (the compiler rewrote (s - a) as b) and the product error terms were contracted, so df gave 8-19% like float32. A `fence()` (XOR of the float bits with a uniform 0u) on each rounded sum and product fixed it: probe errors exact (dmul rel err 7e-16).
- Second cause: df deltas below about 1e-30 lose their lo half (denormal flush), so the scaled phase now converts at 1e-20 (`SWITCH_DF`), capped by `W_MAX` 1e33 pixel units. At 64 px this took 1e-30 from 3.52% to 0.27% and Julia from 9.55% to 1.03%.
- Explorer: page with a 1e-30 hash draws via POST /orbit, canvas equals fw_gpudeep (mean diff 0.000); zoomAt keeps the centre to 1e-42 of the exact Decimal answer; /orbit refuses tricorn, width 1e-70 and 900000 iterations with 400.
- led to: C-20261114-19

### T-20261114-16 · 2026-11-14 · unittest (tests/) · Windows, Python 3.14.6, numpy 2.5.2, Playwright + Edge headless (ANGLE D3D11, RTX 5060 Ti) · 128/128 (9 new)
- GPU perturbation vs CPU fw_deep (float64), 512x512, escape-count mismatches / RGB pixels off by > 8 / largest mismatch blob / mean RGB diff: 1e-6 9062 (3.5%) / 8026 / 24 / 2.5; 1e-10 29602 (11.3%) / 26312 / 21 / 8.1; 1e-20 32557 (12.4%) / 28776 / 28 / 8.9; 1e-30 22730 (8.7%) / 20123 / 24 / 6.2; 1e-50 31123 (11.9%) / 27576 / 30 / 8.4; 1e-60 31227 (11.9%) / 27583 / 31 / 8.5; Julia 1e-30 49018 (18.7%) / 44554 / 84 / 14.4. Every pixel escapes in these views (counts 1100-3900), the worst case for float32.
- Cause check: a NumPy float32 copy of the algorithm at 1e-30 128 px differs from CPU float64 on 1493 pixels and from the GPU on 1513; GPU vs CPU 1413. So the drift is float32 rounding, not a shader error. Against direct Decimal at 24x16 1e-30: GPU 42/384 wrong, CPU 0.
- Speed 512x512: CPU 31-136 s, GPU 0.20-0.25 s per call including orbit, upload and readback (draw 11-17 ms). Same recipe twice: identical pixels on every view.
- Depth limit: the switch threshold 1e-30 / pixel spacing must fit float32, so spacing > ~3e-69; GPU_MIN_WIDTH 1e-60.
- `rd --size 40` works; test_serve deep-view test now expects the GPU route.
- led to: C-20261114-18

### T-20261114-15 · 2026-11-14 · unittest (tests/) · Windows, Python 3.14.6, numpy 2.5.2 · 119/119 in 98.8 s (5 new)
- tests/test_ai.py: --ai-prompt/--ai-denoise/--ai-seed parse and land in all 4 img2img graphs sent to the fake ComfyUI and in the _ai.json ai_pass; denoise 0 and 1.2 refused; audio parser has the flags. No GPU.
- tests/test_neighbours.py: rd palette (grey default byte-identical to the 0.2.0 formula; fire and ocean differ); --video 96x96, 1000 steps, 10 frames: ffprobe counts 10, frames byte-identical across two runs with seed 3, flashcheck pass, recipe has palette and animation.
- Measured: Gray-Scott at 64 px dies out (B max 2e-33 at 600 steps, the seed squares are only 3 px); 96 px keeps B max 0.375 at 1000 steps.
- led to: C-20261114-16

### T-20261114-14 · 2026-11-14 · unittest (tests/) · Windows, Python 3.14.6, numpy 2.5.2, Playwright + Edge headless · 114/114 (3 new in tests/test_3d.py)
- Quaternion Julia DE (c = -0.2+0.6i+0.2j, 12 it, as deQJulia): 400 rays marched to DE < 1e-4; true first hit from the 64-iteration inside test sampled every 0.0005. 394/400 rays have a true hit within 0.05 past the stop; overshoot max 0.0126, p99 0.0039 (bars 0.02 and 0.006). The refs/07 3.2 formula is now checked numerically for the quaternion form.
- Default remedies are exactly shadow, ao, camera. Hybrid evaluated at p*2.5 fits inside radius 2 (unscaled it reaches 4.74).
- Mandelbox: scale -1.5 read as a plain cube from outside at every view tried; scale 2.0 with whole (distance 15) and close ([4,4,4], 5) views shows the folds (looked at, not judged).
- led to: C-20261114-14

### T-20261114-13 · 2026-11-14 · unittest (tests/) · Windows, Python 3.14.6, numpy 2.5.2, Playwright + Edge headless · 111/111 after rebase on AI styling and neighbours
- Julia deep zoom (fw_deep.py, c = -0.8+0.156i, 24x16, 3000 iterations): 1e-20 382/384 pixels equal direct Decimal counts, 1e-30 381/384 (bar 99%, largest wrong blob 1, bar 4). Direct Decimal at prec 45 and 120 agree; the misses are float64 rounding after rebasing. At 1e-5 (32x24) perturbation 5/768 wrong vs plain float64 19/768, so the old "mean diff vs plain" bar does not fit Julia boundaries.
- flashcheck WCAG area rule: 16x20 px square blinking at 12 Hz in 192x144 frames covers 10.4% of a 10-degree field, passes (its cells flash 12/s); 40x40 square 52.1% fails; full-frame strobe 100% fails; red vs equal-luminance grey 0 general, 100% red, fails; one slow change passes.
- JS flash limiter (page/audio.html limitedDraw, headless Edge): 30 Hz strobe at a simulated 60 fps for 5 s, raw 60 swings/s, shown 2 swings/s (bar 3), 145 frames held.
- Lorenz `fw.py attractor lorenz` prints D2 with its fit range 0.01-0.1 (bar 2.05 +- 0.1).
- led to: C-20261114-13

### T-20261114-12 · 2026-11-14 · unittest (tests/) · Windows, Python 3.14.6, numpy 2.5.2 · 104/104 (11 new in tests/test_neighbours.py)
- Rule 90, 1023 steps: box D 1.5409, error -0.044 against log3/log2 over 2.11 decades (bar 0.06); 255 steps hold exactly 3^8 cells.
- Apollonian gasket, circles to half a pixel: 2048 px D 1.30664 (+0.0010), 1024 px 1.30728 (+0.0016) against 1.3056867 (bar 0.01).
- Tilings at 1024 px: verdict "not fractal" for square (spread 0.65), triangle (0.76), hex (0.70), penrose (0.79); slope drifts ~1.0 to 1.66-1.89.
- Penrose thick:thin ratio within 0.01 of phi at 8 steps. Grandma ta = tb = 2: commutator trace -2 to 1e-9.
- Gray-Scott: same seed identical array, other seed differs; recipe JSON redraws identical PNG bytes; 128 px 5000 steps B std 0.142/0.117/0.143 (bar > 0.05). B = 1 seeds gave NaN at 64 px: seeds now A 0.5 B 0.25.
- led to: C-20261114-12

### T-20261114-11 · 2026-11-14 · unittest (tests/) + live smoke · Windows, Python 3.14.6, ComfyUI on loopback 8199 (RTX 5060 Ti) · 93/93
- tests/test_ai.py: workflow builder (seed, denoise, cfg 1, 9 steps, wiring, no Krea or SAM 3, bad denoise refused); residual smoothing (alpha 1 = identity, constant offset kept, flicker cut on noise); no-host fallback with FW_COMFY_HOSTS=""; fake ComfyUI echo server end to end (_ai.mp4, _ai_frames, _ai.json interpreted); broken host gives status failed and keeps the exact video.
- Live smoke: `fw.py zoom seahorse --size 512x512 --fps 12 --duration 1 --to-width 0.002`, 12 frames, Z-Image Turbo denoise 0.3 seed 7 alpha 0.5: 62.7 s total (61.7 s generate). Flicker (mean abs neighbour diff, 0-255): exact 69.0, styled raw 54.3, styled smoothed 57.3. Flashcheck on smoke_ai.mp4: 2 swings/s, pass.
- led to: C-20261114-11

### T-20261114-10 · 2026-11-14 · evergreen-tester (routing proxy: subagent picks from a 9-skill catalog file; not the main loop) · Windows · 12/13, 13/13 after fix
- trigger-visualizer · trigger · undertrigger · picked none: description listed stills only; zoom and flame picked fractalwright on the bare words "animate" and "wallpaper" (testers flagged both as weak).
- Passed: triggers zoom, identify, coastline, flame; decoys shader, master, mesh, critique, image (1 run each, routing proxy). After the description fix: visualizer (reworded prompt) picks fractalwright; new decoy-musicvideo picks comfyui-gen.
- action-zoom-video, with skill: h264 320x240 3.000 s (ffprobe re-run by the caller), seahorse-zoom.json with animation keyframes, flashcheck 2 swings/s pass. Baseline: own script, same mp4, no recipe JSON, no flash check: FAIL.
- outcome-coastline-d, with skill: D 1.23 (1.2318, 2.00 decades, slope drift reported, descriptor not identification): PASS. Baseline: own box count D 1.36, outside 1.17-1.33: FAIL.
- Baseline delta: value cases 2/2 with, 0/2 without. 1 run per case (moderate budget), not a 3-run proof.
- worth lite: UNPROVEN (listing ~198 tokens per session, body ~1,928 per use, 0 uses in 60 days); the A/B above points to KEEP; a --heavy run would record it.
- not covered: main-loop Skill tool firing (plugin not installed here), 3 runs per case, other OS (untested elsewhere).
- led to: C-20261114-10, L-20261114-10

### T-20261114-18 · 2026-11-14 · unittest (tests/) · Windows, Python 3.14.6, numpy 2.5.2, Playwright + Edge headless (ANGLE D3D11, RTX 5060 Ti) · 89/89 after rebase on audio
- tests/test_3d.py: recipe -> JSON -> recipe and uniforms identical for 5 formulas x 2 views; composed camera in the 35-50 mm band and below the subject; unknown formula and remedy refused.
- Mandelbulb DE lower bound (NumPy float64, same formula as the shader): 400 rays marched at fudge 1, 6 samples per step tested for set membership (24 iterations): 4 of 82,806 inside = 0.00005 (bar 0.01).
- Determinism: each formula with every remedy at 96x64, rendered, another recipe rendered, then rendered again: identical bytes.
- Gate: 54 renders at 768x512 in 3.44 s total GPU plus readback (0.01-0.11 s each).
- led to: C-20261114-24

### T-20261114-9 · 2026-11-14 · unittest (tests/) · Windows, Python 3.14.6, numpy 2.5.2, ffmpeg, musicwright 0.1.34 mw.py · 84/84 after rebase on batch 4c (8 new in test_audio.py)
- Sine sweep 40 Hz to 8 kHz, 4 s, 30 fps: the dominant driver steps bass to mid to treble only forward, switching at frames 48 and 104 (internal envelopes) and 47 and 102 (musicwright).
- Silence, 1.5 s at 12 fps, 64x36: per-pixel variance over time 0.0 (bar 1e-6); limiter damped 0 frames.
- Click track, 120 bpm, 30 fps: 7 beat accents, each 0 frames from its click with both envelope sources (bar 1 frame).
- Flash: white-noise bursts at 10 Hz, intensity 1.0, julia-pulse 64x36: 1 swing/s (the mapping alone stays under). Black/white frame strobe: 30 swings/s raw, 2 after the limiter (28 of 60 frames damped; bar 3).
- A/V: 1.5 s song at 12 fps gives 18 frames; video and audio streams within one frame of 18/12 s (3 s clip: 3.000 and 3.000). Two runs wrote byte-identical PNG frames.
- Live page: served on loopback at /audio with the analyser, smoothing 0, raw microphone constraints and the limiter; its mapping constants match fw_audio.py. The JS limiter itself is not run in a browser by the tests.
- led to: C-20261114-9
### T-20261114-8 · 2026-11-14 · unittest (tests/) · Windows, Python 3.14.6, numpy 2.5.2 · 76/76 (13 new in test_gen.py)
- Flame: same seed gives identical pixels (64x64, supersample 2), seed 4 differs. Sierpinski flame (3 linear xforms, 3M points, 1024 px): D - log3/log2 = -0.021 (bar 0.05). All 12 variations stay finite. Recipe JSON redraws byte-identical PNG. Random search seed 0, 12 tries: best score 0.312, coverage 0.39, 0.3 s.
- L-system: Koch n 7 at 2048 px D - log4/log3 = -0.022 (n 6: -0.033; bar 0.05). Hilbert order 2-6 visits all 4^n cells once, span 2^n - 1.
- Lorenz (RK4 dt 0.01, 60k points, 3000 subset): D2 2.045, 2.047 at fit 0.01-0.1 (bar 2.05 +- 0.1); 1.955 at 0.02-0.25 and 2.07 at 0.005-0.05. Clifford 128 px: deterministic, coverage over 0.1. Clifford, de Jong, two icons bounded over 50k points.
- led to: C-20261114-8

### T-20261114-7 · 2026-11-14 · unittest (tests/) · Windows, Python 3.14.6, numpy 2.5.2 · 63/63 (after rebase on batch 4a; 12 new in test_extra.py)
- Logistic: 1, 2, 4, 8 branches at r 2.8, 3.2, 3.5, 3.56; Lyapunov r = 4 0.9999995 bits (bar 0.01), r 3.2 negative. Henon (1.4, 0.3): L 0.6036 bits (bar 0.603 +- 0.02), D2 1.201 and 1.195 on two subsets (bar 1.21 +- 0.05). Search: 5 hits in 177 tries, 1.1 s.
- IFS: unequal tiles 8x8 histogram cv 0.014 with |det| p, 1.049 with equal p (bars 0.05, 0.5). Ball cover: max distance / R 1.0 Sierpinski, 0.973 fern, 0.995 worst of 20 random 3-map IFS (bar 1). Start 50 units away: 8 of 50 points outside without discard, 0 with 20.
- Terrain crease ratio (n/8 lines): diamond-square 1.188, 1.177, 1.174; spectral 1.000, 0.983, 0.990 (bars > 1.10 and 1 +- 0.04).
- FIF: d = 0 equals the line join (error 0); passes through all points (1e-12); semivariogram D vs 1 + log(sum|d|)/log 4: 1.524/1.5, 1.604/1.632, 1.374/1.339, 1.745/1.743 (bar 0.05).
- Mariani-Silver (not shipped): 800x600, max_iter 200-5000, full Mandelbrot and a rotated view differ by 0-10 pixels (slow-escaping pixels inside rectangles whose border never escaped); seahorse, two Julias and multibrot-3 identical. Speed x2.4-3.0 on interior-heavy views, x0.25-0.77 on views with little interior.
- Multi-scroll sine-Chua (not shipped): recalled parameters (alpha 10.814, beta 14, a 1.3, b 0.11) diverged at c = 1 and 3 and gave one broad lobe at c = 2.
- led to: C-20261114-7

### T-20261114-6 · 2026-11-14 · unittest (tests/) · Windows, Python 3.14.6, numpy 2.5.2, Playwright + Edge headless (ANGLE D3D11, RTX 5060 Ti) · 51/51
- Browser route vs NumPy, 320x240 full views, 300 iterations, mean abs diff per channel: mandelbrot 0.144, julia 0.023, tricorn 0.052, multibrot-3 0.148 (bar 1.0); burning ship 2.726 (bar 3.0), because NumPy itself run in float32 differs from float64 by 2.628 on the same view (abs folds amplify rounding).
- Page: zoom 4x about a point and pan by script, hash read, Export over POST, NumPy render of the exported recipe vs the page canvas: 0.251 (bar 1.5). Hash -> recipe -> hash identical for 6 hashes, including a 33-digit centre and rotation.
- Routing: seahorse (width 1e-4) with `--route browser` at 96x64 goes to NumPy (the first rule, pixel under 1e-6 of the coordinate, let it through at 96 px; the width rule 1e-3 catches it). Server refuses 0.0.0.0, a LAN address, a hostname and ""; `fw.py serve --host 0.0.0.0` exits 2.
- led to: C-20261114-6

### T-20261114-5 · 2026-11-14 · unittest (tests/) · Windows, Python 3.14.6, numpy 2.5.2 · 43/43 (after rebase on batch 3)
- Deep zoom (fw_deep.py, perturbation with rebasing, Decimal reference orbit): width 1e-6 at 96x64, 2000 iterations, mean diff 0.405 vs plain NumPy (bar 1.0). Width 1e-20 and 1e-30 at 24x16, 3000 iterations: 384/384 pixels give the same iteration count as direct Decimal iteration (bar 99%, no wrong blob over 4 px); counts 1164-1978 and 2078-2815.
- Timings: perturbation 0.03 s (1e-20) and 0.04 s (1e-30) for 384 px; direct Decimal 0.44 s and 0.74 s. At 1e-6, 96x64: plain 0.03 s, perturbation 0.13 s.
- Rebasing counter: at both deep views the reference orbit escapes early (1358 and 2191 iterations), so every pixel rebases at least once (384 and 374 pixels, 3316 and 2339 rebases) and counts still match exactly.
- led to: C-20261114-5
### T-20261114-4 · 2026-11-14 · unittest (tests/test_fw.py) · Windows, Python 3.14.6, numpy 2.5.2, ffmpeg on PATH · 37/37
- Video at 160x90, max_iter 200, 12 frames at 12 fps. Same recipe twice: 12/12 frame hashes identical. Loop seam (julia c circle r 0.02 + palette phase): last-to-first mean abs diff 34.35 vs median neighbour diff 35.99, ratio 0.954 (bar 1.25). Zoom 3.5 -> 0.01 over 12 frames: width ratio spread 4.4e-16 (bar 1e-9). ffprobe: zoom, loop and morph mp4 each 12 frames at 12.0 fps.
- flashcheck on the test outputs: zoom 1, loop 2, morph 1 swings per second (limit 3), mp4 and frame folder both pass; a black/white strobe decoy fails. Sheet tile 2 pixel-identical to its sidecar recipe re-rendered. AI hook: a local stub server on /system_stats gives ai_pass pending-not-implemented; no host gives the exact video with a note. Suite runtime 57 s.
- led to: C-20261114-4

### T-20261114-3 · 2026-11-14 · unittest (tests/test_fw.py) · Windows, Python 3.14.6, numpy 2.5.2 · 30/30
- Box v2 (16 sizes, 8 seeded offsets): Koch 4096 px -0.0025 (bar 0.02), 2.23 decades, fractal-like; Koch 2048 px 1.93 decades, descriptor only; chaos Sierpinski 2048 px -0.0146 (bar 0.03). Local-slope spread: fractals 0.05-0.29 (Cantor dust 0.287 worst), decoys spiral 1.02, random discs 0.53, filled disc 0.35, so SLOPE_SPREAD_MAX = 0.30. A diagonal line reads 0.931 (spread 0.280), so INTEGER_BAND = 0.10.
- Specks: 3000 on Koch 2048 moved D to 1.176; the 1-2 px filter removed 2917 and returned 1.2589 (clean 1.2581, bar 0.005). A single-pixel filter left 131 and read 1.176: pairs matter.
- Kronecker: exact (under 1e-9) with boxes 3^j; general boxes -0.05 to -0.07 (carpet -0.061, Vicsek -0.053, dust -0.058; bar 0.08). Python fallback pixel-identical.
- Lacunarity pair (5^5 px, both log16/log5): box D 1.656 vs 1.681 (bar 0.05 apart); Lambda ratio at r 32-256 is 1.14, 1.14, 1.20, 1.32 (bars 1.10 and 1.25 at r 256).
- Profiles (Davies-Harte fBm 2^16, 10 seeds, H 0.3-0.8): max |H error| spectral 0.033 (bar 0.045), semivariogram 0.055 (bar 0.07). Katz exact on a Koch polyline; 1.028 on every fBm H.
- Surfaces (spectral synthesis 1024^2, 4 seeds): radial H max error 0.015 (bar 0.025); profile cuts 0.021 (bar 0.03); radial minus profile beta 0.96-1.01 (bar 0.06). Integer-k bin averages had read H 0.04-0.05 low; per-mode least squares fixed it. Differential cube counting read D 0.1-0.3 low (reported with a warning, not tested).
- Identify: Julia connectedness right on 5 c values; cardioid and period-2 bulb hints; full Mandelbrot view mirror up-down 1.0.
- led to: C-20261114-3

### T-20261114-2 · 2026-11-14 · unittest (tests/test_fw.py) · Windows, Python 3.14.6, numpy 2.5.2 · 8/8
- Proof bars with measured errors: Mandelbrot area +0.00018 at 1024 px, 10^4 iterations (bar 0.002); Sierpinski lattice 4e-16, chaos game +0.0087 at 1024 px (bar 0.02); Koch +0.0193 at 2048 px (bar 0.04); mirror symmetry exact; same recipe gives identical pixels for all five families and through a saved recipe; pure Python fallback within 1.0 mean diff of NumPy.
- Agent evals not written yet (Step F).
- led to: none

### T-20261114-1 · 2026-11-14 · not yet run · plugin · 0/0
- Suite scaffolded; no run recorded. Write the cases in `evals/evals.json` (at least two trigger prompts, two decoys, one action case with evidence, one outcome case), run the baseline without the skill, then run with it (`evergreen-test`).
- led to: none
