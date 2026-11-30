# ARGUS Vision — Changelog

**ARGUS Intelligence** · *Intelligence through observation.*

A complete development history of ARGUS Vision, from the first camera-tracking prototype to the current Windows application.

> [!NOTE]
> This log records changes committed to the codebase. Some entries describe work that was pending Windows or hardware verification at the time of the change. Notes about testing refer to that version's original release status, not necessarily its current status.

---

## Release overview

| Series | Focus | Versions |
| :--- | :--- | :--- |
| **1.0** | Windows application, branding and startup | 1.0.0 → 1.0.1 previews |
| **Startup design** | Optical Awakening animation concepts | 0.1 → 0.3.1 |
| **0.9** | Interface redesign, restoration and layout refinements | 0.9.0 → 0.9.0.3 |
| **0.8** | Smart alerts and event history | 0.8.0 → 0.8.1 |
| **0.7** | Face analysis, anonymous tracking and privacy | 0.7.0 → 0.7.3 |
| **0.6** | Multi-camera workspace and performance controls | 0.6.0 → 0.6.5 |
| **0.5** | Spatial analytics and calibration | 0.5.0 |
| **0.4** | Imported video analysis and export | 0.4.0 |
| **0.3** | Movement heatmaps | 0.3.0 |
| **0.2** | Live tracking dashboard | 0.2.0 |
| **0.1** | Initial application and camera orientation | 0.1.0 → 0.1.1 |

## Version history

### GitHub Releases

#### v1.0.2 — Official Windows distribution — 2026-11-30

- Add a manual-only release workflow that tests the frozen Windows application and packaged AI model inference before publishing.
- Publish an installer EXE and complete, extractable portable Windows ZIP together under the v1.0.2 GitHub Release.
- Update installer/version metadata, About version, release notes and README; maintain the existing installer ID and saved settings path.
- Production build and publication require the GitHub workflow to succeed; runtime verification remains pending.

### About ARGUS Vision

#### v1.0.1 About window visual correction — 2026-11-30

- Remove inherited opaque label backgrounds that caused striped rectangles across the About window; retain the intended version badge and founder icon panel.
- Increase DEVELOPED BY and FOUNDER & DEVELOPER headings to 14px while leaving the remaining information layout unchanged.

#### v1.0.1 About window refinement — 2026-11-30

- Refined company credit with the subtitle Computer Vision & Intelligent Systems.
- Added an original vector-drawn person icon in a dark rounded square beside Thomas Melody and Founder & Lead Developer.
- Retained the version, technical details, GitHub repository and changelog links beneath the credits.

#### v1.0.1 About window — 2026-11-30

- Added a matching About button to the main camera and multi-camera windows without changing tracking controls.
- Created a scrollable About dialog with ARGUS Vision logo, version, company and founder/developer credit, platform, YOLO26n, ByteTrack, YuNet, and working GitHub and changelog links.
- Kept the application identity and camera functionality unchanged. Windows visual verification pending.

### Windows application, ARGUS branding & startup

#### v1.0.1 layout fix — 2026-11-30

- Prevent live pixmap size hints from expanding the camera widget into statistics and tracking table space.
- Add resizable vertical splitter between feed and tracking panel, compact metric cards, minimum 165px object table with 25px rows, and scrollable main workspace for smaller displays.
- Keep spatial picking aligned with the displayed image content rectangle.

#### v1.0.1 startup integration preview — 2026-11-30

- Integrate approved Optical Awakening 0.3.1 animation into normal startup, before heavy vision imports.
- Report real resource inspection, packaged model presence, dependency imports and workspace readiness; retain separate packaged inference test.
- Run dependency checks in a QThread and create GUI on the main thread. Keep standalone preview and production camera functionality.

#### v1.0.1 branding preview — 2026-11-30

- Rename application, window titles, executable and installer to ARGUS Vision; publisher ARGUS Intelligence.
- Add cropped grayscale original eye artwork for Windows icon and application branding.
- Preserve installer ID, installation directory and settings. Remove obsolete executable and desktop shortcut on upgrade. Animated startup integration pending.

### Other

#### Startup preview v0.3.1 — 2026-11-30

- Add subtle PRESENTS subtitle to the opening company title. Preserve the approved animation and timing.

#### Startup preview v0.3 — 2026-11-30

- Redesign startup concept: rotating ASCII optical sphere morphs into a segmented eye; remove rocket and stacked wordmark.
- Use understated single-line Segoe UI branding and minimal progress indicator. Stop repaint timer after completion; restart on replay. Visual quality and FPS pending Windows testing.

#### Startup preview v0.2 — 2026-11-29

- Replace static logo reveal with a persistent ASCII eye, tapered eyelids, segmented reticle and animated silver shading.
- Increase projected samples from 1,400 to 2,400; smooth burst from final rocket coordinates into the eye. Fade in software name without replacing the eye. FPS not measured.

#### Startup preview v0.1 — 2026-11-29

- Independent ARGUS Intelligence to ASCII rocket, launch, particle burst and ARGUS Vision reveal concept. 1,400 projected character samples; 16 ms repaint target, not measured FPS. No integration with production startup.

### Windows application, ARGUS branding & startup

#### v1.0.0.1 — 2026-11-29

- Fix missing torchvision native NMS operator: pin matching CPU Torch 2.9.1 / Torchvision 0.24.1, explicitly collect native extensions and DLLs, and test NMS before and after packaging.
- Build retry: automated tests exit without modal error dialogs, log model loading stages, allow five minutes for inference and upload diagnostic logs.
- Fix first-camera startup model download failure (HTTP 416) by bundling YOLO26n and YuNet.
- Download and validate both models at build time; test packaged inference before installer creation.
- Two runtime model downloads removed for the default Windows configuration. No measured FPS change claimed.
- Existing UI, settings and source launch retained. Build and real camera verification pending.

#### v1.0.0 — 2026-11-29

- Add Windows executable build, per-user installer, icon, shortcuts, startup splash and rotating startup logs.
- CPU-first packaging; CUDA remains available through source installation. Existing camera functionality retained.
- Windows build and runtime verification pending.

### Interface updates

#### v0.9.0.3 — 2026-11-29

- Target clipped letter descenders in input fields and dropdowns: minimum content height 22px, vertical padding 6px to 4px.
- Windows rendering verification pending.

#### v0.9.0.2 — 2026-11-29

- Protect multi-camera input heights during resize/maximize; decouple preview pixmap size from layout and allow workspace scrolling.
- Windows maximize behavior requires user verification.

#### v0.9.0.1 — 2026-11-29

- Restore v0.8.1 layout and styling; move multi-camera workspace button to the header.
- Retain all v0.8.1 functionality. Windows runtime testing pending.

#### v0.9.0 — 2026-11-29

- Replace long single-camera settings scroll with four dedicated navigation pages.
- Resizable/collapsible settings panel, persistent capture controls and unified dark styling across both workspaces.
- Existing separate multi-camera window retained; Windows runtime testing pending.

### Alerts and event management

#### v0.8.1 — 2026-11-29

- Expand from 1 to 8 simultaneous alert rules per feed (8x rule capacity), severity, sound, dashboard and multi-camera profile persistence.
- Optional annotated screenshots and post-trigger clips; media off by default.
- Windows runtime testing pending; no measured performance claim.

#### v0.8.0 — 2026-11-29

- Per-feed smart alerts, category filters, cooldown, live history and CSV export.
- Spatial alerts reuse existing analytics and run on inference frames.
- Windows runtime testing pending.

### Face analysis and privacy

#### v0.7.3 — 2026-11-29

- Independent multi-camera face analysis, statistics, focus and privacy settings with profile persistence.
- Serialize initial YuNet model download across workers; retain 64-pixel blur optimisation (97.44% fewer Gaussian blur input pixels for a 400 x 400 mask).

#### v0.7.2.1 — 2026-11-29

- Reduce Gaussian blur computation using bounded-resolution face regions.
- Example: a 400 x 400 face region previously blurred 160,000 pixels; the optimised 64 x 64 region blurs 4,096 pixels (97.44% fewer, approximately 39.06 times fewer pixels).
- This measures pixels entering Gaussian blur, not overall processing time or measured FPS improvement; actual savings depend on mask dimensions.

#### v0.7.2 — 2026-11-29

- Live face privacy modes, strength and coverage, annotated output masking and detector-error blackout.

#### v0.7.1 — 2026-11-29

- Anonymous geometric face tracking, trails, focus and live statistics.


#### v0.7.0 — 2026-11-29

- Optional local YuNet face detection, face count, confidence and landmarks in single-camera and imported video modes. No identity matching or privacy masking yet. Runtime testing pending.

### Multi-camera and performance

#### v0.6.5 — 2026-11-29

- Optional per-feed CPU-based inference skipping, priority thresholds, inline performance alerts and rolling five-minute graphs in both workspaces. Session-local controls; runtime testing pending.

#### v0.6.4 — 2026-11-29

- Per-camera spatial analytics tab, live point selection, speed units and saved geometry in multi-camera profiles. Single-camera geometry unchanged. Runtime testing pending.

#### v0.6.3 — 2026-11-29

**Added**

- System CPU/RAM monitoring in both workspaces, per-feed AI tracking call timing and multi-camera statistics.
- Multi-camera settings tabs: Camera, Detection and Performance.
**Notes**

- New psutil dependency; run install.bat. Single-camera settings layout unchanged. Spatial controls and automatic optimisation deferred. Runtime testing pending.

#### v0.6.2 — 2026-11-29

**Added**

- Live orientation, AI enable and multi-camera detection settings without reopening capture; single-camera rotation and AI toggle.
**Notes**

- Orientation/AI changes reset tracking, event history and spatial calibration. Dimension changes end recordings. Capture source/resolution/FPS and processor remain restart-only. Runtime testing pending.

#### v0.6.1 — 2026-11-29

**Added**

- Per-camera orientation, capture and detection settings, AI-off mode, display zoom, screenshots, enlarge and start-visible controls; profile persistence.
**Notes**

- Capture/inference settings apply on restart; zoom is display-only. Spatial controls and system monitoring deferred. Runtime testing pending.

#### v0.6.0 — 2026-11-29

**Added**

- Separate four-feed workspace, single/dual/quad layouts, independent workers, presets, heatmaps, recording and local profiles.
- Optional network retry after worker exit and combined detection counts.
**Notes**

- Runtime testing pending; calibration persistence and multi-camera spatial controls deferred. Profiles store URLs locally in plaintext.

### Spatial analytics

#### v0.5.0 — 2026-11-28

**Added**

- Interactive four-point ground-plane calibration, estimated speed and distance labels, finite crossing line and quadrilateral zone counters.
- OctoStream iPhone setup documented following successful user test.
**Notes**

- One spatial mode at a time; fixed camera required for calibration. Runtime testing pending. Profiles and reconnection deferred.

### Video analysis

#### v0.4.0 — 2026-11-28

**Added**

- Local video input, playback pacing, fast analysis, progress and source timestamps.
- Optional annotated MP4 export from start, with source-file overwrite guard.
- Source-time movement durations for imported footage.
**Notes**

- Seeking and source-timestamp CSV deferred; exports omit audio. Windows codec and GUI testing pending.

### Movement heatmaps

#### v0.3.0 — 2026-11-28

**Added**

- Optional cumulative movement heatmap and moving/stationary/peak counts.
- Live bounding box colour presets.
**Notes**

- Heatmap uses processed-frame samples, not calibrated physical movement. Resets each session.
- Crossing lines and regions remain future work. Windows integration testing pending.

### Tracking dashboard

#### v0.2.0 — 2026-11-28

**Added**

- Live object table, selected-ID highlighting, category display filters and session timer.
- Live confidence, inference size, frame interval, trails, labels and box thickness controls.
- Performance presets, fullscreen window and scrollable settings.
**Notes**

- Orientation remains a between-session setting; heatmaps and custom colours are deferred.
- Windows integration testing of these changes is pending.

### Foundation

#### v0.1.1 — 2026-11-28

**Added**

- Camera orientation selector: off, horizontal, vertical and both-axis flip.
- Apply orientation before detection to keep annotations and recordings aligned.
- Save orientation in local settings; change between tracking sessions.

#### v0.1.0 — 2026-11-28

**Added**

- First implementation of the Windows desktop application using PySide6.
- YOLO26 nano object detection with ByteTrack tracking identities.
- Local webcam and IP/phone-stream camera input, adjustable size and frame rate.
- Live overlays for bounding boxes, object classes, IDs, confidence, movement trails, directions, and time visible.
- Live dashboard showing FPS, active objects, people, vehicles and unique tracked identities.
- Camera selection, start/stop, pause, lightweight processing options, and configurable detection confidence.
- Opt-in in-memory entry/exit event logging, CSV export, screenshots and MP4 recording.
- Windows install/start/diagnostic scripts and full README documentation.

**Known limitations**

- Windows camera/model end-to-end integration remains to be verified on a real device.
- Physical speed calibration and verified region-entry/exit logic are future features.
- IDs may change after occlusions; recorded video resolution depends on negotiated camera output.

---

**Repository:** [ARGUS Vision source code](https://github.com/ThomasMelody007/AI-Camera_Object_tracker) · **Maintained by:** ARGUS Intelligence
