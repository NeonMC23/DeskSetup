# DFAudioMonitor local QML plugin

Small local QML extension plugin used by the Dark Forest top-bar media
visualizer.

## Data source

- Connects a narrow PipeWire capture stream with `stream.capture.sink=true` and
  `stream.monitor=true`.
- WirePlumber links it to the default sink's monitor ports and follows default
  sink changes through its normal linking rescan. It never targets a microphone
  or source node.
- Audio is processed in the worker thread with independent left/right channel
  pipelines. Each channel is split into eight fixed band-pass RMS levels
  (63 Hz, 125 Hz, 250 Hz, 500 Hz, 1 kHz, 2 kHz, 4 kHz, 8 kHz) plus
  attack/release envelopes.
- Stereo input keeps left and right channels separate; mono input is applied
  identically to both channels. Only sixteen normalized scalar levels are sent
  to QML. Samples are never saved, logged, transmitted, or exposed to QML.

## Lifecycle

- `active` is bound to the center applet's visibility so playback from MPRIS
  players and non-MPRIS sources (games, browsers) is monitored without hiding
  the visualizer behind the MPRIS-only media module.
- When the center applet is hidden or destroyed, the PipeWire stream is
  disconnected and levels reset to zero.
- A single 100 ms watchdog clears levels if no buffers arrive for 300 ms.
- Destruction stops the thread loop and releases all PipeWire resources.

## Build

Uses only installed development interfaces (`Qt6Qml` and `libpipewire-0.3`):

```sh
./build.sh
```

The compiled module is loaded through the adjacent `qmldir` as `DFAudio` 1.0.
