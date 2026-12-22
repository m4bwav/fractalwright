# Learnings: fractalwright

Procedural lessons for [skills/fractalwright/SKILL.md](skills/fractalwright/SKILL.md). Research findings live in [RESEARCH.md](RESEARCH.md); every change is logged in [CHANGELOG.md](CHANGELOG.md); test runs in [TESTS.md](TESTS.md); state in `evergreen.json`. Format and write-time gate: MAINTENANCE.md (LEARNINGS-FORMAT). Retired entries go to LEARNINGS-ARCHIVE.md with a reason.

Write an entry the moment a real signal happens: a user correction, the same error twice, a discovered workaround, an environment fact, a stated preference, a failed test or a failure in use. Check existing entries first, by meaning (`evergreen.py search "<the lesson>" --kinds learnings` finds near-duplicates in every registered unit): add / update / retire / none. Trigger and Hypothesis are required. Promote after three confirmations; retire when harmful > helpful.

## Active

<!-- Example (delete once you have a real entry):
### L-001 · 2026-11-14 · One-line lesson in plain words
- Trigger: what happened, with dates or counts
- Hypothesis: why
- Rule: the shortest instruction that prevents the trigger
- Evidence: C-20261114-1, T-20261114-1, confirmed 2026-11-14
- Scope: skill | repo:<slug> | env:<name> | global
- Status: active · helpful 1 · harmful 0 · last_confirmed 2026-11-14
-->

### L-20261222-1 · 2026-12-22 · one-queue-file
Trigger: the AI pass queued every frame and then polled ComfyUI's `/history` with a plain request in a loop. A single poll or download that a loading server did not answer in time ended the pass, and one limit covered all frames together with the time behind other jobs. Hypothesis: such a loop looks finished after the first good run; sibling plugins had the same loop with other gaps. Queue, wait, upload and download only through `scripts/comfy_queue.py`. Its copies in the sibling plugins are kept equal, and so is its test file.
- Scope: repo:fractalwright
- Status: active · helpful 0 · harmful 0 · last_confirmed 2026-12-22

### L-20261222-1 · 2026-12-22 · rgb-frames-need-bt709
Trigger: five palette patches encoded as our videos were (PNG frames, libx264, yuv420p) came back up to 20 of 255 off at 1280x720: red (200, 40, 40) as (213, 55, 37), greys unchanged. Hypothesis: for RGB input ffmpeg uses the BT.601 matrix and writes no tag, while players read untagged HD as BT.709. Rule: every frames-to-video encode ends in `fw.RGB_TO_BT709`; check colours with flat patches, never by eye on a grey ramp. Found by harvestwright in ishandutta2007/HDGenerator, whose upscaler writes its frames the same way.
- Scope: repo:fractalwright
- Status: active · helpful 1 · harmful 0 · last_confirmed 2026-12-22

### L-20261114-11 · 2026-11-14 · df-shader-needs-bit-fence
Trigger: double-float GPU deltas measured no better than float32. Hypothesis: ANGLE/D3D11 rewrites (s - a) to b and contracts products into fma unless each rounded value passes through uintBitsToFloat(floatBitsToUint(x) ^ u_zero); a `* u_one` uniform is not enough. Probe each df op against NumPy before measuring the fractal. Also: deltas under ~1e-30 lose the lo half to denormal flush.
- Scope: repo:fractalwright
- Status: active · helpful 1 · harmful 0 · last_confirmed 2026-11-14

### L-20261114-10 · 2026-11-14 · description-lagged-features
Trigger: trigger-visualizer routed to no skill; zoom and flame matched only by luck. Hypothesis: each new command (zoom, audio, flame) must add its user phrase to the description in the same change, or routing never sees it.
