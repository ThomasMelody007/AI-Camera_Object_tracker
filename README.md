# ARGUS Vision

**Intelligence through observation.**

A Windows desktop application by **ARGUS Intelligence**, founded and developed by Thomas Melody. ARGUS Vision combines real-time AI object detection, anonymous tracking, video analysis, multiple camera feeds and on-device analytics.

**Latest planned release:** v1.0.2 · [Releases](https://github.com/ThomasMelody007/AI-Camera_Object_tracker/releases) · [Full changelog](CHANGELOG.md)

## Download for Windows

Visit the [ARGUS Vision Releases page](https://github.com/ThomasMelody007/AI-Camera_Object_tracker/releases/latest) when the v1.0.2 build is published. There will be **two equivalent Windows distributions**:

| Download | How to run | Best for |
| --- | --- | --- |
| `ARGUS-Vision-Setup-v1.0.2.exe` | Double-click the installer. Follow setup and launch ARGUS Vision. | Normal installation with Start menu and optional desktop shortcut |
| `ARGUS-Vision-Portable-v1.0.2.zip` | Extract **the entire ZIP**; inside the `ARGUS Vision` folder run `ARGUS Vision.exe`. | Running without installation or comparing builds |

Both versions bundle the required CPU AI runtime, YOLO26n and YuNet model files. **Neither requires you to install Python.** The portable version is folder-portable, not one-file or fully self-contained: it needs all files in its `_internal` folder and uses your regular Windows user settings directory. Windows SmartScreen may warn about unsigned executables. Review the source before running software you do not trust.

**Requirements:** 64-bit Windows 10/11 and sufficient disk space and RAM for PyTorch-based AI inference. Webcam access, imported videos and IP/RTSP streams require appropriate permissions and a working source. Camera FPS and detection performance vary with hardware.

**Existing installation compatibility:** the installer keeps the previous installer ID and installation directory so existing installations can upgrade. Configuration remains under `%USERPROFILE%\.ai_camera_tracker\`. Back up this folder before experimenting with different versions; installed and portable builds share the same settings.

## Main features

- **Camera and video inputs:** USB webcams, camera indexes, network/IP streams (HTTP(S), RTSP and RTMP), and local video files.
- **Object detection:** Ultralytics YOLO26n; ByteTrack provides temporary, best-effort object IDs, class labels, confidence scores, bounding boxes and trails.
- **Single and multi-camera workspaces:** up to four independent feeds with configurable capture and detection options, layouts, presets and recordings.
- **Movement and analytics:** movement direction and duration, cumulative heatmaps, ground-plane calibration, estimated speeds, finite line-crossing and quadrilateral-zone counting.
- **Face analysis:** local YuNet face detection, anonymous geometric face tracking, optional image quality metrics and blur/pixelate/blackout controls. **No face identity recognition.**
- **Smart alerts:** per-camera event/count/stationary/spatial rules, notifications and optional post-trigger screenshots or clips.
- **Outputs:** screenshots, opt-in annotated MP4 recording, in-memory entry/exit logging with CSV export and performance statistics.
- **Startup:** Optical Awakening animation and application checks; About window with version and developer credits.

**Privacy and accuracy:** Tracking IDs are temporary and may change after occlusions. Masking can miss undetected faces. Spatial speed estimates require careful calibration and should not be used for enforcement. Network stream URLs and camera profiles may be stored locally in plaintext. Event logging, recording and alert media are opt-in; check local privacy laws and consent requirements before recording people.

## Source-code development

The green **Code → Download ZIP** button downloads **source files**, not the compiled Windows app.

1. Install Python **3.12** (3.11 is supported by the source installer).
2. Extract the source ZIP and run `install.bat` once to create `.venv` and install Python dependencies.
3. Run `start.bat` to launch ARGUS Vision. Use `preview_startup.bat` for the standalone intro animation.
4. Run `python -m unittest test_core.py` from the installed environment for basic tests; `diagnose.bat` reports environment information.

Source mode can download model weights on first use. CUDA is available only with a compatible source PyTorch environment; the official Windows build currently bundles CPU-focused dependencies.

## Windows build and releases

Development builds use `build_windows.bat`, which creates `dist\ARGUS Vision\ARGUS Vision.exe` and its supporting `_internal` folder. `installer.iss` creates the Inno Setup installer.

The [Windows application build workflow](.github/workflows/windows-build.yml) is **manual-only**: GitHub → **Actions** → **Windows application build** → **Run workflow**. The release workflow builds and tests the frozen executable and AI models first. If successful, it produces an installer and full portable ZIP, then publishes both to the GitHub release tagged `v1.0.2`. If that tag already has a release, publication stops instead of silently replacing it.

The build may take time because PyTorch, Torchvision, model files and native libraries must be packaged. The installer is not digitally signed. Windows-specific release builds require GitHub Actions or a compatible Windows machine.

## Project guide

| File | Responsibility |
| --- | --- |
| `main.py`, `startup_runtime.py`, `startup_animation.py` | Application launch, checks and animation |
| `interface.py`, `multicam.py`, `about_dialog.py` | Single/multi-camera UI and About dialog |
| `camera.py`, `detector.py`, `tracker.py`, `movement.py` | Input, object inference, drawing and tracking history |
| `face_analysis.py`, `face_quality.py` | Face detection and non-identity analysis |
| `analytics.py`, `smart_alerts.py`, `performance.py`, `event_log.py` | Spatial analytics, alerting, performance and logs |
| `settings.py` | Saved local settings |
| `build_windows.bat`, `installer.iss`, `prepare_models.py`, `packaging_hooks/` | Windows packaging |

For release history and detailed limitations, see **[CHANGELOG.md](CHANGELOG.md)**.

© 2026 ARGUS Intelligence. All rights reserved. Third-party dependencies and model weights retain their own licences.
