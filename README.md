# AI Camera Object Tracker

**[View the complete ARGUS Vision changelog](CHANGELOG.md)**

A Windows-first, Python desktop application for **real-time AI object detection and multi-object tracking** using Ultralytics YOLO, ByteTrack, OpenCV, and PySide6. The application displays object classes, confidences, persistent (best-effort) tracking IDs, trails, directions, and visible durations.

> **Current status:** v0.6.5 multi-camera workspace. New multi-camera code has not been runtime tested, but Windows webcam, GUI, and real-model end-to-end testing must be completed on a user's device. Do not treat it as production-validated software yet.

## Features in v0.6.5

- System-wide CPU and RAM usage sampled every second in both workspaces via psutil. Last AI tracking call duration includes detection/tracking overhead, not just neural inference. Multi-camera tiles show people, vehicles, moving, stationary, peak and unique tracks (all classes except visible count). Camera settings dialog now has Camera, Detection and Performance tabs. Single-camera settings layout is unchanged. Spatial tabs, saved geometry and automatic optimisation are deferred.

- Live flip, rotation and AI toggle in both workspaces; multi-camera confidence, filters, palette, trails, labels, presets and heatmap apply without disconnecting. Orientation or AI state changes reset tracking, event history, heatmap and spatial calibration and may briefly interrupt processing while the model reloads. Rotation that changes frame dimensions ends an active recording to protect the file. Source, capture resolution/FPS and processor changes still require stopping. Runtime testing pending.

- Each multi-camera tile has Settings: flip, rotation, requested resolution/FPS, confidence, category, palette, trails, labels, AI enable and display-only centre zoom. Press OK to apply live settings; resolution and requested capture FPS require stopping the feed. AI-off skips model loading. Network cameras may ignore requested capture settings.
- Screenshot saves full annotated frame; double-click or Enlarge switches to individual view; Start visible starts nonempty visible sources. Save profiles persists these options. Spatial calibration, zones and system CPU/RAM monitoring remain deferred.

- Open multi-camera workspace from the main settings panel. Four independent live camera workers, single/dual/quad views, independent start/pause/stop, presets, heatmaps and recording. Hidden feeds continue running; stop unused feeds to save resources.
- Save profiles locally (names, URLs, presets, heatmap and retry preferences). URLs are stored in plaintext; avoid embedded credentials. Calibration and zones remain in the single-camera workspace and are not persisted.
- Optional network reconnect retries five seconds after a worker exits; blocked network reads may delay reconnect. Reconnect resets track IDs and analytics. Combined counts are not deduplicated. Use distinct recording paths.
- Start with two lightweight feeds; four simultaneous feeds are hardware dependent.

- Spatial analytics: choose Calibration, Crossing line or Detection zone, then Draw / calibrate on feed during tracking. Select two endpoints or four ordered corners. One mode at a time; changing geometry resets counters.
- Calibration: enter actual rectangle width and depth in metres, click its four ground-plane corners in order. Speed and distance labels apply inside that rectangle only. Use a fixed camera; estimates are not enforcement-grade. Track gaps reset distance.
- Crossing counts use the finite line; zone counts use bottom-centre points and observed transitions, not disappearance. Counts cover all classes.
- OctoStream on iPhone was successfully tested by the project owner: same Wi-Fi, start RTSP server, paste its URL into Live camera mode.
- New spatial features have not yet been runtime tested. Saved profiles and automatic reconnect remain deferred.

- Select Video file, Import video, choose playback speed or Fast, and Start Tracking. Pause/resume or stop and start to replay. Progress and source timestamps appear below the feed.
- Optional annotated MP4 export from the beginning, at source FPS, without audio. Codec support depends on OpenCV. Playback may be slower than requested due to inference.
- Video movement durations use source time. CSV event timestamps remain wall-clock processing time. Seeking and source-timestamp CSV are deferred.

- Optional session movement heatmap, accumulating moving object centres on processed frames while enabled; resets on restart.
- Moving, stationary and peak object counts across all detected classes, independent of display filters.
- Live bounding box colour presets. Movement is an image-space heuristic, not physical speed; camera motion can affect results.

- Live object table; click an ID row to highlight its bounding box, or Clear focus.
- Display filters for people, vehicles and animals (inference and logging still cover all classes).
- Live confidence, inference size, processing interval, trails, label visibility and box thickness controls.
- Lightweight, Balanced and High accuracy presets; fullscreen window and elapsed session timer.

- Camera & Source > Flip video: Off, Horizontal (mirror), Vertical, or Both (180 degrees). Change orientation live; tracking and calibration reset. The selected orientation applies to detection, trails, screenshots and recordings and is saved locally.
- Windows webcam index (`0`, `1`, etc.) and HTTP(S)/RTSP/RTMP stream source; camera index scanning
- YOLO26 nano default (model weights downloaded on first use), CPU by default, optional CUDA device `0`
- ByteTrack identities, class/ID/confidence/bounding box annotations
- Movement trails, approximate 2D image-space directions, track duration
- Live FPS, number of current objects/people/vehicles and unique tracks
- Start, stop, pause, tunable confidence/image size/frame processing interval
- Optional entry/exit timeout CSV log, screenshots, opt-in MP4 recording
- Threaded inference to avoid blocking GUI during normal tracking

**Limitations:** Tracker IDs are not guaranteed across long occlusions or source restarts. Entries are first track sightings, exits are inactivity timeouts rather than geometrically verified passage through a boundary. Direction is in image coordinates; physical speed requires a fixed camera and valid ground-plane calibration. Skipped inference frames reuse the last detections, so the overlay can lag movement. Recorded video is created using the actual camera-frame dimensions, but MP4 codec availability and recording stability must still be validated on Windows. No remote camera account authentication or source URL obfuscation is included; avoid putting passwords in URL fields when screen sharing.

## Install on Windows

1. Install **Python 3.12 (64-bit)** from [python.org](https://www.python.org/downloads/) and optionally [Git](https://git-scm.com/downloads/win). Python 3.11 also works with the installer.
2. Clone the project with `git clone https://github.com/ThomasMelody007/AI-Camera_Object_tracker.git` or use GitHub's **Code > Download ZIP**.
3. Run **`diagnose.bat`** to inspect your local Python, Git and virtual-environment availability.
4. Run **`install.bat`**. It creates an isolated `.venv` and installs packages from `requirements.txt`.
5. Run **`start.bat`**. The first detection startup downloads `yolo26n.pt` if it has not yet been cached. This requires internet access. The AI model does not require an internet connection after its weights have been downloaded, for local camera inputs.
6. Select camera `0` for the laptop camera, `1` for another USB device, or paste an IP camera stream URL; click **Start Tracking**.

### Phone / IP camera

Use a trusted mobile camera app that exposes an MJPEG HTTP or RTSP URL. Connect phone and laptop to the same private network, paste the **full stream URL** into the camera field, then Start. An ordinary phone camera is not automatically a Windows webcam without an app/driver or stream bridge. Some apps expose only a web dashboard URL, not a raw video stream: use the video stream endpoint. Do not expose camera streams to the public internet.

### Performance

- CPU-first: select `cpu`, image size `320` or `416`, processing interval `2` or `3` for a lower-power laptop.
- GPU: install a PyTorch CUDA build compatible with your NVIDIA drivers using the [official PyTorch selector](https://pytorch.org/get-started/locally/); set device `0` in the GUI. CUDA is not available on Intel integrated graphics.
- Actual output FPS depends on hardware and camera speed. Higher resolution and heavier models cost more CPU/GPU/RAM.
- Use a short local stream and a private LAN for stable network camera performance.

### Troubleshooting

- **App closes immediately:** use `start.bat` from File Explorer to keep errors visible. Run `install.bat` first.
- **No webcam:** close Zoom/Teams, open Windows Settings > Privacy & security > Camera, enable camera access and desktop-app access, and try camera index `1`.
- **Model download fails:** verify internet access and security software; retry when connected.
- **No tracked IDs:** reduce confidence or improve lighting; not every detection is confidently tracked.
- **Slow performance:** choose `320` inference size, CPU, process every 2–3 frames, and reduce capture resolution.
- **GPU fails:** select `cpu` and restart; install a suitable CUDA-enabled PyTorch build if you have NVIDIA hardware.
- **Video doesn't play:** ensure the URL points to an actual supported video stream, not a website or login screen.

## Components

| Module | Responsibility |
|---|---|
| `main.py` | Application entry point |
| `interface.py` | Qt GUI and threaded camera/inference loop |
| `camera.py` | Camera input and device scanning |
| `detector.py` | YOLO detection and ByteTrack identities |
| `movement.py` | Motion trails/directions/durations and expired tracks |
| `tracker.py` | Annotation drawing and vehicle classes |
| `event_log.py` | Event log and CSV export |
| `settings.py` | Local GUI preferences |
| `diagnose.bat` | Inspect local Python/Git installation |
| `install.bat` | Windows virtual environment & dependency setup |
| `start.bat` | Windows launcher |

## Development roadmap

- v0.1: initial detection and tracking architecture, basic desktop GUI and Windows launcher
- v0.2: Windows hands-on fixes, robust recording and camera discovery without freezing, better track lifecycle
- v0.3: configurable crossing lines / regions, separate object-entry events, richer statistics and CSV report
- v0.4: camera calibration for speed estimates, model/device profiles, saved sessions and QA benchmarks

## Privacy and licence

Inference and log storage are local by default; third-party stream providers and initial model downloads may involve internet requests. Recording and event logging are opt-in. Check [Ultralytics licensing](https://www.ultralytics.com/license) before distributing a proprietary/commercial build and review the licences of all third-party dependencies.

### Multi-camera spatial analytics (v0.6.5)
Open Settings > Analytics on a running camera, choose mode, dimensions and units, then Draw on live feed. Click two endpoints or four ordered corners. Drawing resets zoom to 1x. Save profiles to retain geometry; reuse only if camera position is unchanged. One mode per camera; counters reset on restart. Orientation/AI changes clear geometry. Single-camera geometry remains session-local.

### Performance history (v0.6.5)
Open Performance & history (single camera) or History (each multi-camera tile). Last five minutes sampled once per second, independently scaled graph lines with latest numeric values. Automatic optimisation is off by default and session-local. High/Normal/Low priority thresholds are 95/85/75% system CPU; three consecutive high samples increase inference frame skipping, eight below 55% decrease it. Manual mode restores the configured interval. Alerts are inline only. No camera capture settings are changed.

### v0.7.0 — Face Analysis & Privacy
Single-camera live and imported video face detection using OpenCV YuNet. Enable Face Analysis, adjust confidence and optionally show five landmarks. Model downloads on first enable and is cached locally. Disable/re-enable to retry errors. No identity matching, face IDs, anonymisation or multi-camera face controls yet. Recorded annotated footage is not anonymised.

### v0.7.1 — Face Tracking & Statistics
Temporary geometric face IDs, trails, selectable focus, current/peak counts and total tracks. Visible span is elapsed time since first observation including brief gaps (up to 0.8 seconds). IDs can switch when faces overlap or re-enter; total tracks is not a count of distinct individuals. Single-camera and imported video only. No identity matching or face crops stored.

### v0.7.2 — Face Privacy Controls
Single-camera and imported footage: Normal, Blur, Pixelate, Blackout, adjustable strength and extra coverage per side. Privacy modes force face detection on and suppress landmarks. Masks are applied before the annotated frame is displayed, saved as a screenshot or written to MP4. Detector errors black out the frame while privacy is selected; return to Normal with detection off then re-enable to retry. Missed detections can expose faces; review every export before sharing. Changes apply to subsequent frames only, not previously recorded footage. Multi-camera integration is deferred.

### v0.7.2.1 — Blur Performance Fix
Gaussian blur runs on a reduced face region (maximum 64 pixels on its longest side), then scales smoothly to the original mask size. Pixelation and blackout are unchanged. Privacy remains best-effort; review outputs.

### v0.7.3 — Multi-Camera Face Integration
Each camera has a Face Analysis settings tab, independent anonymous tracks, face counts, focus, confidence, landmarks, trails and privacy modes. Apply settings with OK while running; Save profiles persists options. Each worker uses its own detector and shares only the cached model file; initial download is serialized. Dashboard face counts are not deduplicated across cameras. Optimised blur retains the 64-pixel longest-side limit. Screenshots and recordings use annotated frames; privacy changes affect subsequent frames only. Review outputs for missed faces. Multiple detectors increase CPU demand.

### v0.8.0 — Smart Alerts & Event Monitoring
Optional Smart alerts button per feed. One rule at a time: object detected, count threshold, stationary duration, zone entry/exit or line crossing. Select category and cooldown. Spatial rules require matching geometry. Session history retains up to 500 messages, exportable as CSV. Evaluated on object inference frames; imported videos use source time. Cooldown suppresses events. No external notifications or automatic recording. Rules are session-local.

### v0.8.1 — Advanced Smart Alerts
Up to eight independent rules per feed, severity labels, optional system beep, latest alert banner and all-camera history grouped by camera. Multi-camera Save profiles retains rules and sound; media must be enabled manually after reopening. Optional annotated screenshots and post-trigger MP4 clips (0–120 seconds, nominal source FPS, no audio or pre-roll) save to a chosen folder. Active clips do not extend on repeated alerts. Privacy masks follow the existing annotated pipeline; missed faces may remain visible. Single-camera rules remain session-local.

### v0.9.0.1 — Original layout restored
Restores the v0.8.1 interface and styling at user request. The multi-camera workspace button is now in the main header for easier access. All v0.8.1 features are retained.

### v0.9.0.2 — Multi-camera resize fix
Camera name, source and preset controls retain their preferred height. Feed pixmaps no longer dictate tile size; the workspace scrolls if controls cannot fit vertically. Original styling retained.

### v0.9.0.3 — Input text clipping fix
Reserve a minimum 22 logical pixel content height for input controls and reduce vertical padding from 6 to 4 pixels to accommodate font descenders. Existing colours and layout retained.

## v1.0.0 — Windows packaging
The Windows build workflow produces a CPU-only PyInstaller onedir bundle and Inno Setup installer. Download the installer artifact from a successful Actions run, extract the ZIP and run Setup. No Python is required on the target PC. First AI use requires internet for model downloads. Settings and logs are in `~/.ai_camera_tracker`. Existing source launch remains available, including GPU use with a suitable CUDA PyTorch installation. Installer is unsigned. Build locally with `build_windows.bat` (Python 3.12 required on build PC), then compile `installer.iss` with Inno Setup 6. Packaging and camera runtime verification pending.

## v1.0.0.1 — Bundled AI models
Windows builds download and validate YOLO26n and YuNet before packaging. The executable uses bundled model paths rather than downloading at camera startup. The workflow also tests inference with both packaged models before creating the installer. Source installations retain their previous model setup. Install over v1.0.0 with the same installer application ID. Windows camera testing remains required.

Automated Windows tests now exit without interactive error dialogs and preserve diagnostic logs on failure. The inference gate remains mandatory.

Windows packaging pins matching CPU Torch 2.9.1 and Torchvision 0.24.1, includes native torchvision extensions, and verifies native NMS in both the build environment and executable. Windows verification pending.

## ARGUS startup preview (experimental)
Run `preview_startup.bat` to preview the independent ASCII animation. Uses existing .venv or creates a small PySide6-only preview environment. R replays; Esc closes. The final eye is drawn entirely from ARGUS INTELLIGENCE characters; no image asset is needed. Status messages are simulated. The installed application is unchanged.

Startup preview 0.3 replaces the rocket with an optical sphere-to-eye sequence and single-line ARGUS Vision typography. R replays, Esc closes. No production startup integration.

## ARGUS Vision branding preview
ARGUS Intelligence branding and original eye icon adapted for Windows. Existing installation directory, installer ID and settings directory retained. The approved animated startup is still a separate preview.

### Integrated startup
ARGUS Vision now opens the approved Optical Awakening animation before importing the tracking workspace. Progress reports actual resource inspection, packaged model file presence, dependency imports and workspace creation. Model inference remains tested separately by --model-test. The standalone preview remains unchanged in appearance. Startup waits for both the ten-second sequence and workspace readiness.

## About ARGUS Vision

Open **About** from the main camera window or multi-camera workspace to view the ARGUS Intelligence brand, founder and developer Thomas Melody, version 1.0.1, supported platform, computer vision technologies, repository link and changelog. The About window is informational and does not affect camera tracking.
