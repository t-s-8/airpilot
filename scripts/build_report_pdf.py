#!/usr/bin/env python3
"""Render the exact 2-page A4 AirPilot project report PDF using local headless Chrome.

Also renders each PDF page to PNG via macOS Quartz/PDFKit so both pages can be
visually inspected before committing or delivering.
"""

from __future__ import annotations

import argparse
import html
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CHROME = Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")


def build_html(commit_sha: str, repo_url: str, tests_summary: str) -> str:
    short_sha = commit_sha[:12]
    safe_repo = html.escape(repo_url)
    safe_sha = html.escape(short_sha)
    safe_full = html.escape(commit_sha)
    safe_tests = html.escape(tests_summary)

    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<title>AirPilot — Technical Project Report</title>
<style>
  @page {{
    size: A4;
    margin: 12mm 13mm 12mm 13mm;
  }}
  * {{
    box-sizing: border-box;
  }}
  html, body {{
    margin: 0;
    padding: 0;
    background: #ffffff;
    color: #181917;
    font-family: -apple-system, BlinkMacSystemFont, "SF Pro Text", "Helvetica Neue", Arial, sans-serif;
    font-size: 9.1pt;
    line-height: 1.38;
  }}
  .page {{
    page-break-after: always;
    break-after: page;
  }}
  .page:last-child {{
    page-break-after: auto;
    break-after: auto;
  }}
  header {{
    border-bottom: 1.5px solid #181917;
    padding-bottom: 6px;
    margin-bottom: 10px;
  }}
  h1 {{
    margin: 0 0 2px 0;
    font-size: 17pt;
    font-weight: 700;
    letter-spacing: -0.02em;
  }}
  .subtitle {{
    font-family: "SF Mono", Menlo, ui-monospace, monospace;
    font-size: 8.5pt;
    color: #464942;
  }}
  h2 {{
    font-size: 10.2pt;
    font-weight: 700;
    margin: 11px 0 4px 0;
    padding-bottom: 2px;
    border-bottom: 0.75px solid #c9ccc3;
    letter-spacing: -0.005em;
  }}
  p {{
    margin: 0 0 6px 0;
  }}
  ol {{
    margin: 4px 0 7px 0;
    padding-left: 17px;
  }}
  li {{
    margin-bottom: 3.5px;
  }}
  code, .mono {{
    font-family: "SF Mono", Menlo, ui-monospace, monospace;
    font-size: 8.2pt;
    background: #f3f4f0;
    padding: 0.5px 3px;
    border-radius: 2px;
  }}
  .worked-box {{
    border: 0.75px solid #b8bcb2;
    background: #f7f8f5;
    padding: 6px 8px;
    margin: 6px 0 8px 0;
    font-size: 8.6pt;
    break-inside: avoid;
  }}
  table {{
    width: 100%;
    border-collapse: collapse;
    margin: 5px 0 8px 0;
    font-size: 8.3pt;
    line-height: 1.3;
  }}
  th, td {{
    border: 0.6px solid #c9ccc3;
    padding: 3.5px 5px;
    text-align: left;
    vertical-align: top;
  }}
  th {{
    background: #f1f2ee;
    font-weight: 600;
    color: #181917;
  }}
  tr {{
    break-inside: avoid;
  }}
  .decision {{
    margin-bottom: 7px;
    break-inside: avoid;
  }}
  .decision strong {{
    color: #111210;
  }}
  .meta-footer {{
    margin-top: 8px;
    padding-top: 4px;
    border-top: 0.6px solid #d7dad2;
    font-family: "SF Mono", Menlo, ui-monospace, monospace;
    font-size: 7.5pt;
    color: #5a5d55;
    display: flex;
    justify-content: space-between;
  }}
  .note-grid {{
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 8px;
    margin-top: 4px;
  }}
  .note-card {{
    border: 0.6px solid #c9ccc3;
    padding: 5.5px 7px;
    break-inside: avoid;
  }}
  .note-card h3 {{
    margin: 0 0 3px 0;
    font-size: 8.7pt;
    font-weight: 700;
  }}
</style>
</head>
<body>

<section class="page">
  <header>
    <h1>AirPilot</h1>
    <div class="subtitle">{safe_repo} &nbsp;|&nbsp; commit {safe_sha} ({safe_full})</div>
  </header>

  <h2>1. What it is</h2>
  <p>
    When presenting slides, teaching, or demonstrating software away from the keyboard, reaching back for the trackpad
    breaks flow. AirPilot adds an optional, local-only hand-gesture input method using the MacBook camera already built
    into the machine. It tracks one hand in real time, runs every decision through temporal stability and an explicit
    finite state machine, and defaults to Simulation Mode so no accidental key press or click can happen at launch.
    It is not faster than a trackpad, and it makes no medical or assistive-device claims.
  </p>

  <h2>2. How it works end to end</h2>
  <ol>
    <li>
      <strong>Frame acquisition (<code>LandmarkSource</code>):</strong> Three sources emit the exact same
      <code>LandmarkFrame</code> contract (21 normalized mirrored landmarks, timestamp in ms, FPS):
      <code>CameraManager</code> (OpenCV <code>CAP_AVFOUNDATION</code>, 640×480 @ 30 fps target, horizontal flip,
      JPEG preview buffer served over <code>/preview.mjpg</code>), <code>ReplaySource</code> (JSON sequence @ 24 fps),
      and <code>SyntheticSource</code> (scripted test scenarios).
    </li>
    <li>
      <strong>Hand tracking (<code>HandTracker</code>):</strong> On camera frames, MediaPipe 1.5.0
      <code>HandLandmarker</code> runs asynchronously in <code>LIVE_STREAM</code> mode (<code>num_hands=1</code>,
      detection/presence/tracking confidence <code>0.5</code>) using the official float16 model verified by SHA-256
      (<code>fbc2a30080…</code>). Pending latency map is capped at 8 entries and timestamps strictly increase.
    </li>
    <li>
      <strong>Geometric features (<code>gesture_features.py</code>):</strong> Every distance is divided by
      <strong>palm size</strong> <code>dist(wrist[0], middle_mcp[9])</code> (floored at <code>1e-4</code>) for
      camera-distance invariance. Non-thumb finger extension requires both
      <code>dist(tip, wrist) &gt; 1.12 × dist(pip, wrist)</code> and <code>dist(tip, mcp) &gt; 0.62 × palm_size</code>.
      Thumb extension checks spread from pinky MCP and index MCP.
    </li>
    <li>
      <strong>Classification, hysteresis &amp; swipes (<code>gesture_recognizer.py</code>):</strong> Closed fist is
      checked <em>before</em> pinch so curled fingers never trigger clicks. Static poses require consecutive-frame
      stability (<code>POINT: 3</code>, <code>PINCH: 3</code>, <code>TWO_FINGER: 4</code>, <code>OPEN_PALM: 4</code>,
      <code>CLOSED_FIST: 4</code>). Pinch uses hysteresis: enter <code>&lt; 0.34</code>, exit <code>&gt; 0.44</code> for
      2 consecutive frames. Swipes evaluate a 40-sample palm-center ring buffer over <code>140..620 ms</code>, requiring
      <code>|Δx|/palm_size ≥ 0.70</code> and <code>|Δx| ≥ 1.6×|Δy|</code>, suppressed during pinch or two-finger scroll,
      with a <code>650 ms</code> post-swipe lockout.
    </li>
    <li>
      <strong>Finite state machine (<code>gesture_state_machine.py</code>):</strong> Six states:
      <code>DISARMED</code>, <code>IDLE</code>, <code>POINTING</code>, <code>PINCH_HELD</code>, <code>SCROLLING</code>,
      and <code>COOLDOWN</code>. Absent hands reset filters after <code>250 ms</code>. Pointer coordinates pass through
      calibration clamping (default <code>[0.18..0.82]</code>, min span <code>0.20</code>) and a 2D One Euro Filter
      (<code>min_cutoff=1.35</code>, <code>beta=0.08</code>, <code>d_cutoff=1.0</code>). <code>PINCH_HELD</code> is
      checked before cooldown expiration so a held pinch emits at most one click and freezes pointer drift until release;
      release triggers a settling cooldown of <code>max(200, cooldown_ms // 3)</code>. Swipes set cooldown
      <code>cooldown_ms</code> (default <code>750 ms</code>). Two-finger scroll anchors palm Y with a <code>0.015</code>
      deadzone and emits <code>-Δy × 42.0 × scroll_sensitivity</code>.
    </li>
    <li>
      <strong>Safety choke point (<code>action_router.py</code>) &amp; UI transport:</strong>
      <code>ActionRouter</code> invokes <code>MacOSQuartzAdapter</code> (<code>CGEventPost</code> on
      <code>kCGHIDEventTap</code>) only when <code>armed=True</code>, <code>control_mode=live</code>, and the individual
      action toggle is enabled. Denied Accessibility immediately disarms Live Control back to Simulation Mode.
      <code>SettingsService</code> always boots with <code>control_mode="simulation"</code>. The FastAPI server binds
      to <code>127.0.0.1</code>, checks WebSocket origins, validates <code>ClientCommand</code> with
      <code>extra="forbid"</code>, and broadcasts typed v1 JSON events to the React canvas overlay.
    </li>
  </ol>

  <div class="worked-box">
    <strong>Worked example (pointer mapping + swipe threshold):</strong>
    Suppose palm size is <code>0.16</code> (normalized frame width) and the user sweeps right from
    <code>x=0.32</code> to <code>x=0.46</code> with <code>Δy=0.03</code> in <code>280 ms</code>.
    Then <code>|Δx|/palm_size = 0.14 / 0.16 = 0.875 ≥ 0.70</code>, duration <code>280 ms ∈ [140, 620]</code>,
    and horizontal dominance <code>0.14 / 0.03 = 4.67 ≥ 1.6</code> → emits <code>SWIPE_RIGHT</code> (Next slide),
    clears the ring buffer, starts <code>650 ms</code> recognizer lockout and <code>750 ms</code> FSM cooldown.
    For pointing at raw fingertip <code>(0.66, 0.50)</code> with default zone <code>[0.18, 0.82]</code> and
    sensitivity <code>1.15</code>: <code>norm_x = (0.66 - 0.18) / 0.64 = 0.75</code>;
    <code>scaled_x = clamp(0.5 + (0.75 - 0.5) × 1.15, 0, 1) = 0.7875</code>.
  </div>

  <h2>3. Stack</h2>
  <table>
    <thead>
      <tr>
        <th style="width: 22%;">Technology</th>
        <th style="width: 39%;">Role in AirPilot</th>
        <th style="width: 39%;">Why chosen over the obvious alternative</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td><strong>Python 3.13 + uv</strong></td>
        <td>Local backend runtime and pinned virtualenv.</td>
        <td>Native arm64 macOS build; fast reproducible installs vs pip.</td>
      </tr>
      <tr>
        <td><strong>MediaPipe 1.5.0</strong></td>
        <td>Tasks API <code>HandLandmarker</code> (<code>LIVE_STREAM</code>, 21 landmarks).</td>
        <td>Ships native <code>macosx_11_0_arm64</code> wheel; <code>solutions</code> API removed in 1.x.</td>
      </tr>
      <tr>
        <td><strong>opencv-contrib-python 5.1.0</strong></td>
        <td><code>CAP_AVFOUNDATION</code> capture and JPEG encoding.</td>
        <td>Transitive dep of MediaPipe 1.5.0; avoids duplicate <code>cv2</code> package conflict.</td>
      </tr>
      <tr>
        <td><strong>NumPy 2.5.5</strong></td>
        <td>Horizontal frame mirroring and RGB conversion buffers.</td>
        <td>Zero-copy strided slicing + contiguous arrays with minimal overhead.</td>
      </tr>
      <tr>
        <td><strong>FastAPI 0.168 + Uvicorn</strong></td>
        <td>Loopback HTTP, <code>/health</code>, <code>/preview.mjpg</code>, <code>/ws</code>, static UI.</td>
        <td>Typed async WebSocket + streaming responses; lighter than Electron.</td>
      </tr>
      <tr>
        <td><strong>Pydantic 2.14.4</strong></td>
        <td>Event envelopes, settings persistence, strict command schema.</td>
        <td>Runtime validation prevents malformed WS messages reaching the engine.</td>
      </tr>
      <tr>
        <td><strong>pyobjc-framework-Quartz 13.1</strong></td>
        <td>macOS <code>CGEventPost</code> keys, cursor, click, scroll, trust check.</td>
        <td>Direct OS API with typed failure states; avoids <code>osascript</code> Automation grants.</td>
      </tr>
      <tr>
        <td><strong>React 19 + TS + Vite + Tailwind</strong></td>
        <td>Motion Instrument UI, canvas overlay, responsive layout.</td>
        <td>Fast static build mounted by FastAPI; crisp vector skeleton over MJPEG.</td>
      </tr>
      <tr>
        <td><strong>lucide-react</strong></td>
        <td>Consistent thin-stroke line icons across rail and controls.</td>
        <td>Uniform visual weight with zero emojis or remote icon CDN calls.</td>
      </tr>
      <tr>
        <td><strong>pytest / ruff / mypy / Vitest</strong></td>
        <td>Automated unit, router-spy, API/WS, lint, type, and UI checks.</td>
        <td>Enforces safety invariants in CI without needing a camera or macOS.</td>
      </tr>
    </tbody>
  </table>

  <div class="meta-footer">
    <span>AirPilot Technical Report — Page 1 of 2</span>
    <span>Local-first · Zero secrets · Zero external network calls</span>
  </div>
</section>

<section class="page">
  <header>
    <h1>AirPilot — Design Tradeoffs &amp; Verification</h1>
    <div class="subtitle">Host: macOS 27.0.1 (Apple M4, arm64) &nbsp;|&nbsp; Tests: {safe_tests}</div>
  </header>

  <h2>4. Engineering decisions worth defending</h2>

  <div class="decision">
    <strong>One Euro Filter over moving average or Kalman filter.</strong>
    Webcam landmarks jitter when a hand hovers still, yet presenters expect quick pointer response when sweeping across
    a slide. A fixed moving average forces a bad compromise—either shaky stillness or sluggish fast moves—while a full
    2D Kalman filter adds covariance matrices to tune. The One Euro Filter adapts its cutoff frequency directly to
    smoothed fingertip velocity (<code>cutoff = min_cutoff + beta × |edx|</code>), damping small tremor when still and
    tracking fast motion tightly. Whenever the hand disappears or a pinch clicks, filter state resets so re-entry never
    snaps across the screen.
  </div>

  <div class="decision">
    <strong>Explicit state machine that prevents double fires and held-pinch clicks.</strong>
    An early test caught a subtle bug: setting cooldown on the pinch press edge caused the generic cooldown check to
    overwrite <code>PINCH_HELD</code>, so holding a pinch past the cooldown window would have dropped to
    <code>IDLE</code> and clicked a second time. Checking <code>PINCH_HELD</code> <em>before</em> cooldown expiration
    fixes that structurally: a pinch emits exactly one click on entry, freezes pointer updates while held, and enters
    the bounce-settlement cooldown only after two consecutive release frames above <code>0.44</code>. Similarly, closed
    fist is classified before pinch so folded fingers never trigger a click, and a completed swipe clears the position
    ring buffer plus arms both a <code>650 ms</code> recognizer lockout and a <code>750 ms</code> FSM cooldown.
  </div>

  <div class="decision">
    <strong>MJPEG preview + WebSocket telemetry + zero-permission replay source.</strong>
    Sending base64 JPEGs inside WebSocket frames bloats payloads, mixes bulky video with latency-sensitive gesture
    events, and bakes blurry overlays into the image. Serving <code>/preview.mjpg</code> directly into an
    <code>&lt;img&gt;</code> element and streaming compact JSON landmarks over <code>/ws</code> keeps overlays crisp on
    a scaled <code>&lt;canvas&gt;</code>. Putting <code>CameraSource</code>, <code>ReplaySource</code>, and
    <code>SyntheticSource</code> behind one <code>LandmarkFrame</code> interface meant the entire gesture pipeline,
    safety router, WebSocket lifecycle, and Motion Instrument UI could be built and tested deterministically with zero
    camera permissions—while labeling the active source plainly so a replay screen cannot pass as live tracking.
  </div>

  <h2>5. Product surface &amp; safety contract</h2>
  <div class="note-grid">
    <div class="note-card">
      <h3>Simulation Mode by default</h3>
      <p>
        <code>SettingsService._load()</code> always resets <code>control_mode</code> to <code>simulation</code> on launch.
        <code>ActionRouter</code> sits as the sole choke point; unit tests prove via a spy adapter that simulation,
        paused state, and disabled per-action switches invoke zero Quartz calls.
      </p>
    </div>
    <div class="note-card">
      <h3>Stripped developer surface</h3>
      <p>
        Default screens avoid library names, port numbers, file paths, raw error codes, and generic "something went
        wrong" text. Build commit, FPS, inference time, latency, and connection state live behind a collapsed
        <code>Diagnostics</code> disclosure inside Settings (off by default).
      </p>
    </div>
    <div class="note-card">
      <h3>Permission refusal &amp; safety pause</h3>
      <p>
        Camera denial shows a distinct <code>Camera blocked</code> state with a button opening the Privacy pane; replay
        and synthetic modes remain usable. Accessibility denial keeps Live Control off. Any camera disconnect, error, or
        WebSocket failure transitions immediately to <code>paused</code>.
      </p>
    </div>
    <div class="note-card">
      <h3>Privacy &amp; loopback boundary</h3>
      <p>
        Frames are mirrored and processed in RAM only; zero video, audio, or screenshots are recorded or logged. The
        FastAPI server binds strictly to <code>127.0.0.1</code>, checks WebSocket <code>Origin</code> headers, and
        validates commands against an explicit allowlist (<code>extra="forbid"</code>).
      </p>
    </div>
  </div>

  <h2>6. What is not finished and what is not measured</h2>
  <table>
    <thead>
      <tr>
        <th style="width: 30%;">Area</th>
        <th style="width: 18%;">Status</th>
        <th style="width: 52%;">Concrete detail / measurement gap</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td><strong>Real-hand webcam FPS</strong></td>
        <td>Not measured</td>
        <td>
          Blank <code>640×480</code> frames measured <code>8.2 ms</code> (<code>IMAGE</code>) and
          <code>15/15</code> callbacks in <code>0.71 s</code> (<code>LIVE_STREAM</code>, ~21.1/s) on Apple M4 XNNPACK
          CPU. Real hand frames also run landmark regression; host Camera permission returned
          <code>status 0 (notDetermined)</code>, so live FPS with a real hand has not been measured yet.
        </td>
      </tr>
      <tr>
        <td><strong>Physical slide keys &amp; Desktop clicks</strong></td>
        <td>Not verified</td>
        <td>
          <code>AXIsProcessTrusted</code> and <code>CGPreflightPostEventAccess</code> returned <code>True</code> for
          the launcher process, and <code>ActionRouter</code>/<code>MacOSQuartzAdapter</code> pass unit tests, but live
          <code>←</code>/<code>→</code> keys in Keynote/Slides, cursor tracking, pinch-click, and two-finger scroll still
          need a physical hand check.
        </td>
      </tr>
      <tr>
        <td><strong>Camera LED release on Stop</strong></td>
        <td>Not verified</td>
        <td>
          Fake-capture tests verify <code>stop()</code> joins and releases within <code>&lt; 2.0 s</code>; physical LED
          turn-off must be confirmed on the MacBook Air hardware.
        </td>
      </tr>
      <tr>
        <td><strong>Bundled replay fixture provenance</strong></td>
        <td>Demo fixture</td>
        <td>
          <code>backend/fixtures/replay_presenter_demo.json</code> (168 frames @ 24 fps) is generated from anatomical
          synthetic poses (<code>provenance: synthetic_demo_fixture</code>). <code>scripts/record_replay.py</code> is
          included to record a real landmark-only sequence once camera access is granted.
        </td>
      </tr>
      <tr>
        <td><strong>macOS 27.0.1 Settings deep links</strong></td>
        <td>Not verified</td>
        <td>
          <code>x-apple.systempreferences:com.apple.preference.security?Privacy_Camera</code> and
          <code>?Privacy_Accessibility</code> are wired to UI buttons and should be clicked once on macOS 27.0.1.
        </td>
      </tr>
      <tr>
        <td><strong>Deferred P1 / P2 scope</strong></td>
        <td>Out of scope</td>
        <td>
          Drag-and-drop (omitted to avoid accidental drags), global OS hotkey (needs Input Monitoring; in-app
          <code>Esc</code>/<code>⌘.</code> ships instead), left/right hand preference, custom remapping editor,
          persisted session history, media/volume controls, menu bar app, login item, and notarized <code>.app</code>.
        </td>
      </tr>
    </tbody>
  </table>

  <h2>7. Key verified metrics &amp; artifact paths</h2>
  <table>
    <thead>
      <tr>
        <th style="width: 30%;">Metric / Artifact</th>
        <th style="width: 70%;">Observed value</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td>Model checksum</td>
        <td><code>hand_landmarker.task</code> (float16 v1, 7,819,105 B) — <code>fbc2a30080c3c557093b5ddfc334698132eb341044ccee322ccf8bcf3607cde1</code></td>
      </tr>
      <tr>
        <td>Automated checks</td>
        <td>{safe_tests}</td>
      </tr>
      <tr>
        <td>Live loopback artifact</td>
        <td><code>http://127.0.0.1:8765/health</code> reports commit hash, <code>static_dir</code>, <code>static_index_exists</code>, FPS, and active source.</td>
      </tr>
      <tr>
        <td>Target FPS vs measured</td>
        <td>Target: 24–30 fps live hand tracking. Measured on blank frames: ~21.1 callbacks/s (<code>LIVE_STREAM</code>, 30 fps paced input). Replay playback measured: 24.0 fps.</td>
      </tr>
    </tbody>
  </table>

  <div class="meta-footer">
    <span>AirPilot Technical Report — Page 2 of 2</span>
    <span>Commit {safe_sha} · {safe_repo}</span>
  </div>
</section>
</body>
</html>
"""


def render_pdf_to_pngs(pdf_path: Path, out_dir: Path) -> int:
    """Render every page of pdf_path to PNG using macOS Quartz PDFDocument."""
    import AppKit  # type: ignore[import-not-found]
    import Quartz  # type: ignore[import-not-found]

    url = Quartz.CFURLCreateFromFileSystemRepresentation(
        None, str(pdf_path).encode("utf-8"), len(str(pdf_path).encode("utf-8")), False
    )
    doc = Quartz.CGPDFDocumentCreateWithURL(url)
    if doc is None:
        raise RuntimeError(f"Could not open generated PDF: {pdf_path}")
    count = int(Quartz.CGPDFDocumentGetNumberOfPages(doc))
    out_dir.mkdir(parents=True, exist_ok=True)
    for page_num in range(1, count + 1):
        page = Quartz.CGPDFDocumentGetPage(doc, page_num)
        rect = Quartz.CGPDFPageGetBoxRect(page, Quartz.kCGPDFMediaBox)
        scale = 2.0
        w = int(rect.size.width * scale)
        h = int(rect.size.height * scale)
        cs = Quartz.CGColorSpaceCreateDeviceRGB()
        ctx = Quartz.CGBitmapContextCreate(
            None, w, h, 8, w * 4, cs, Quartz.kCGImageAlphaPremultipliedLast
        )
        Quartz.CGContextSetRGBFillColor(ctx, 1.0, 1.0, 1.0, 1.0)
        Quartz.CGContextFillRect(ctx, Quartz.CGRectMake(0, 0, w, h))
        Quartz.CGContextScaleCTM(ctx, scale, scale)
        Quartz.CGContextDrawPDFPage(ctx, page)
        cg_img = Quartz.CGBitmapContextCreateImage(ctx)
        rep = AppKit.NSBitmapImageRep.alloc().initWithCGImage_(cg_img)
        png_data = rep.representationUsingType_properties_(AppKit.NSBitmapImageFileTypePNG, None)
        out_path = out_dir / f"report_page_{page_num}.png"
        png_data.writeToFile_atomically_(str(out_path), True)
        print(f"Rendered {out_path} ({w}x{h})")
    return count


def main() -> int:
    parser = argparse.ArgumentParser(description="Build the 2-page A4 AirPilot report PDF.")
    parser.add_argument("--commit", required=True)
    parser.add_argument("--repo-url", default="https://github.com/t-s-8/airpilot")
    parser.add_argument("--tests-summary", default="45 backend pytest + 6 frontend Vitest passed")
    parser.add_argument("--output", type=Path, default=ROOT / "docs" / "AirPilot_Report.pdf")
    parser.add_argument("--preview-dir", type=Path, default=None)
    args = parser.parse_args()

    if not CHROME.is_file():
        print(f"ERROR: Chrome not found at {CHROME}", file=sys.stderr)
        return 1

    html_path = args.output.with_suffix(".html")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    html_path.write_text(
        build_html(args.commit, args.repo_url, args.tests_summary),
        encoding="utf-8",
    )

    try:
        subprocess.run(
            [
                str(CHROME),
                "--headless",
                "--disable-gpu",
                "--no-pdf-header-footer",
                f"--print-to-pdf={args.output}",
                html_path.as_uri(),
            ],
            check=True,
            capture_output=True,
            text=True,
        )
    finally:
        html_path.unlink(missing_ok=True)

    print(f"Wrote {args.output} ({args.output.stat().st_size} bytes)")
    if args.preview_dir is not None:
        pages = render_pdf_to_pngs(args.output, args.preview_dir)
        print(f"PDF page count: {pages}")
        if pages != 2:
            print(f"ERROR: expected exactly 2 pages, got {pages}", file=sys.stderr)
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
