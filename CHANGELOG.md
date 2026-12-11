# Version history

Historical development notes. Earlier features may have changed in later versions.

- 0.5: B−V color filters.
- 0.6–0.6.4: synchronized audio playback, background rendering, glass bells, responsive Stop, vectorized WAV synthesis and caching.
- 0.7: configurable sonification mappings shared by WAV and MIDI.
- 0.8–0.8.1: Basic and Advanced modes, zoom, marker scaling, typography and MIDI export in both modes.
- 0.8.2: simplified GUI controls and shared duration validation; reused musical events for audio and synchronization.
- 0.8.3: midnight blue map background option.
- 0.8.4: collapsible Advanced sections, shared MIDI button and macOS launcher.
- 0.8.5: English interface, messages, mapping labels, launcher and documentation.



- 0.8.6: Cache both timbres, switch during playback at the current offset, and reduce plot refresh frequency.

- 0.8.7: Highlight the nearest star on hover; click to inspect its data.

- 0.8.8: Show live stellar data in a hover tooltip; retain click selection.

- 0.8.9: Undo settings changes and reset defaults without unloading the catalog. Restoring settings stops playback.
- 0.9.0: Visual changes preserve playback; audio changes resume from the previous elapsed time when possible.

- 0.9.1: Remove single-step undo and its state tracking; retain Reset to defaults without unloading the catalog.

- 0.9.2: Optional catalog names and identifiers; unnamed entries display their original row number. The example catalog contains no names.

- 0.9.3: Reordered Advanced sections and reduced spacing; renamed the apply button.
- 0.9.4: Added transport symbols to the audio player buttons.

- 0.9.6: Keep clicked stars selected and center zoom on them.
- 0.9.7: Click empty sky to clear the star selection without changing zoom.
- 0.9.5: Moved zoom and reset-view controls below the sky map.

- 0.9.8: Combined Play/Pause and Restart transport controls.

- 0.9.9: Four oscillator timbres; render and cache timbres on demand. Non-sinusoidal waves use up to 12 harmonics below Nyquist.

- 1.0.0: Reuse playback artists and cache the static map with Matplotlib blitting.

- 1.0.1: Use a native radio menu for timbre selection; hovering does not change the sound.

- 1.0.2: Prepare remaining timbres sequentially in the background during playback; discard stale cache results.

### Projects (1.1.0)
Use File → Load CSV Catalog… to select a CSV anywhere on disk. Save Project or Save Project As creates a portable `.sslproj` JSON file containing the original catalog data, column mappings, filters, sound and map settings. Open Project restores the configuration without the original CSV. Audio cache and playback position are not stored. New Project clears the session. Unsaved changes prompt before replacement or closing.

- 1.1.1: Removed the duplicate catalog import command from the File menu; use Load Catalog in the main interface.

- 1.1.2: Moved the File menu into the application window above the main controls.

- 1.1.3: Centered the application title above the map, moved catalog loading into File, and enlarged interface typography and controls.

- 1.1.4: Enlarged sidebar typography and controls in Basic and Advanced modes.

- 1.1.5: Unified sidebar background, hid unnecessary scrollbar, and clarified stellar selection labels.
- 1.2.0: Independent visualization axes; missing color values are omitted from the plot, not audio. The RA playback cursor is shown only for RA-based time mappings on an RA horizontal axis. Existing projects default to RA/Dec.

- 1.2.1: Native selection menus and blinking pending-settings reminder.

- 1.2.2: Blink the Apply Changes button itself; remove the separate pending label.

- 1.2.3: Use a theme-independent Apply Changes control with consistent solid colors.

### 1.3.0 — astronomical catalog import
CSV and TSV work without extra dependencies. For FITS tables, VOTable, ECSV and supported named-column ASCII tables, install the optional extra with `python3 -m pip install '.[astronomy]'`. The importer uses scalar columns and converts explicit angular units to degrees. Other values are stored as strings; metadata are not retained. Select appropriate RA, Dec, magnitude and color columns manually when needed. Headerless fixed-width catalogs (including raw BSC5), sexagesimal coordinates, FITS images and multi-table selection are not supported automatically.

### 1.3.1 — catalog recognition fix

Recognize Hipparcos RAICRS/DEICRS and RAdeg/DEdeg; report missing mappings and empty selections.

### 1.4.0 — audio export and file selection

Export Audio (WAV) saves the complete sonification with the selected timbre and applied mappings in both modes. Audio retains the playback engine’s native 22,050 Hz mono 16-bit PCM format, including the note decay tail. Opening catalogs no longer offers an All files filter; project opening remains restricted to .sslproj.

### 1.4.1 — project validation refactoring

Project validation now runs independently of Tkinter. Shared option definitions keep the interface and validator consistent. Four regression tests cover valid projects, invalid settings, legacy axis defaults and invalid column mappings.

### 1.4.2 — audio transport refactoring

WAV trimming and macOS audio process management are now independent of Tkinter in `stellar_lab/audio_transport.py`. Five additional unit tests cover the extracted operations. No intended user-facing changes.

## 1.5.0 — Interactive seeking and asynchronous export

The timeline accepts pointer clicks and drags, pausing audio during scrubbing and resuming on release if previously playing. Sidebar wheel events are scoped to the sidebar. WAV export snapshots applied settings, reuses a valid cached WAV via an open file handle, or renders on a worker thread. A queue delivers completion to Tk; a temporary file is atomically replaced at the destination. Native macOS pointer and playback behavior require manual regression testing.

## 1.6.0 experimental timeline
The upper ruler supports loop boundary dragging and moving the region. Loop playback restarts the macOS player; WAV and MIDI export offer full or selected range. Loop settings are stored in projects. macOS playback and zoom alignment require manual validation.

## 1.6.1

Timeline and loop editing work without a loaded catalog. Loop edges show directional resize cursors; the center shows a move cursor. Audio playback and export still require data.

## 1.6.2

Magnetic loop edges follow visible ruler ticks within six pixels. Hold Option (macOS) or Alt (X11) for free movement. Wider edge hit areas and thicker bracket cursors improve editing. Moving a region preserves its duration.

## 1.6.3

Added a digital position display below the map (MM:SS.mmm). It follows the timeline; the playback refresh interval is unchanged.

## 1.6.4

The digital display includes a persistent LOOP indicator, yellow when enabled and gray otherwise. It also follows project loading and reset.

## 1.6.5
- Space toggles transport before native button bindings, except in text fields and menus.
- Loop restart handles player errors and restores the playback position.

## 1.6.7

Click the interior of the loop region to toggle looping. Drag at least four pixels to move or resize without toggling. The inactive region remains visible in muted colors. Enable Loop below the map shares the same state.

## Empty-project transport (1.6.7)
Play/Pause, seeking and cycle playback work without a catalog. The monotonic transport clock advances silently without launching an audio process. Export still requires selected stars.

## 1.7.0 — experimental celestial sphere

Choose 2D Stellar Map or 3D Celestial Sphere. The latter uses an orthographic projection of unit-radius celestial coordinates, with drag rotation and zoom. The central Earth is schematic, not a geographic model; near and far stars are both projected. View changes do not remap audio. The digital clock refreshes independently every 25 ms. Sphere view and orientation are not persisted in this prototype.

## 1.7.1 — geographic Earth
NASA Blue Marble Next Generation texture (from Basemap data, resized), projected using the same orthographic camera as the stars. Earth is a spherical illustration with a fixed conventional Greenwich sidereal angle of 280.46061837 degrees at J2000.0 (UT1 approximation); no live Earth rotation, precession or catalog frame conversion. The equators and polar axes share the same geometry. Texture credit: NASA Earth Observatory, Blue Marble Next Generation.

## 1.7.2 — depth-aware celestial grid
The front grid and playback meridian use solid lines; rear segments use dimmer dashed lines. The split uses camera-relative depth, with interpolated limb crossings and NaN breaks to avoid connecting disconnected arcs. The coordinate transform and audio engine are unchanged.

## 1.7.4 — Nebula Ambient

Single synthesized timbre, cached note waveforms, no background preparation of alternate timbres. Older projects open with Nebula Ambient replacing their saved timbre. WAV remains mono 22,050 Hz PCM16.

## 1.7.5 — Brighter Nebula Ambient

Adjusted harmonic balance for a brighter tone. Note mapping, duration, cache and transport remain unchanged.

## 1.7.6–1.7.8 — Transport interface

Grouped playback controls, loop control and digital counter in a single transport panel. Updated the timeline and button appearance.

## 1.7.9 — Automatic parameter updates

Removed Apply Changes. Numerical settings are confirmed with Return or when leaving the input field; selection menus apply changes automatically. Invalid numerical values return to their previous valid values.

- 1.8.0 (audit candidate): remove positional column fallback, reject known incompatible Gaia photometric column names and incompatible explicit units on identified coordinates; add regression tests.

- 1.8.1 (audit candidate): split GUI initialization into five focused methods; preserve widget creation order and behavior.

- 1.8.2: update Stellar Properties from playback events and timeline seeking; retain manual inspection while paused.

- 1.8.3: display the stellar name in a separate, larger bold label in Stellar Properties, synchronized with playback and manual selection.

- 1.8.4: keep star names exclusively in Stellar Properties; show generic playback status in Audio Playback.

- 1.8.5: remove redundant playback labels; show mapped MIDI note, fundamental frequency and velocity alongside stellar properties; group export controls.

- 1.8.6: reserve property and musical parameter rows before playback to prevent sidebar layout shifts.

- 1.8.7: keep the celestial meridian visible while stopped or paused; move the application heading above both panels.

- 1.8.8: display the global application heading in uppercase.

- 1.8.9: increase right plot margin and soften loop region shading.

- 1.8.10: preserve the playhead position during filter changes and audio regeneration.

- 1.8.11: clicking a star seeks to its mapped onset; active playback resumes inside the loop, or pauses outside it.

- 1.8.12: replace the example catalog with the verified 199-star HYG v4.1 subset; add data attribution, license and reproducible extraction script.

- 1.8.13: show Reset to defaults only in Advanced mode; Reset view also restores the initial celestial sphere orientation.

- 1.8.14: rename the shared catalog statistics heading to Catalog Summary.

- 1.8.15: group the catalog filename and statistics under Catalog Summary in both modes.

- 1.8.16: Reuse the most recent celestial geometry and Earth projection; compute scatter coordinates once per star.

- 1.8.17: Reserve the sidebar scrollbar gutter in both modes to keep plot dimensions stable.

- 1.8.18: optional MP3 export with selectable bitrate, WAV/MP3/MIDI order, File menu spacing and catalog-first order.

- 1.8.19: aligned export buttons and added MP3 rates up to 320 kbps (44100 Hz resampling above 160 kbps).

- 1.8.20: Left-align all three export button labels with identical padding.

- 1.8.21: Keep Catalog Summary and Stellar Properties fixed across modes; place advanced controls below them.

- 1.8.22: Add a separator and Advanced Configuration heading above advanced controls.
- 1.8.23: Add six pixels of top padding to the File menu.

- 1.8.24: Adjust internal File menu label padding, restore symmetric toolbar margins and increase spacing below Mode.

- 1.8.25: Increase Mode spacing and refine File menu left alignment and internal vertical padding.

- 1.8.26: Reduce File menu label left padding and use west alignment.

- 1.8.27: Wider transport, explicit loop state, relative seeking, total duration and nominal event density statistics.

- 1.8.28: Restart icon uses a single geometrically aligned image instead of separate text glyphs.

- 1.8.29: New Project restores startup view, export bitrate and collapsed advanced controls; restart icon has a three-pixel gap.

- 1.8.30: Transport buttons fill the same vertical space; restart icon geometry centered in a 24-pixel image.

- 1.8.31: Loop toggles no longer restart playback; full remaining WAV plays until the transport reaches the loop boundary. Added loop symbol.

- 1.8.32: Larger bold repeat icon, independent of platform font glyphs.

- 1.8.33: Circular loop arrow icon.

- 1.8.34: Rounded two-arrow loop icon.

- 1.8.35: Classic circular refresh icon for loop control.

- 1.8.36: Geographic Earth reference labels and throttled 3D drag redraws to reduce GUI event starvation.

- 1.8.37: Coordinated light-blue loop indicator, timeline region and translucent map overlay.

- 1.8.38: Translucent RA loop region on the rotating celestial sphere, with cached projection.

- 1.8.39: Fix celestial loop overlay data-coordinate transform and add rendered-pixel regression test.

- 1.8.40: Fixed map axes geometry in both views; parent native open dialogs to the application window and avoid redundant timecode label updates.
- 1.8.41: Removed optional MP3 export and FFmpeg integration; retained WAV and MIDI export.

- 1.8.42: Blue hover outlines and optional quiet interface clicks, suppressed during scientific playback.

- 1.8.43: Remove interface sounds, center export labels and fit hover outlines to the native Aqua button bezel.

- 1.8.44: Exclude File, Basic/Advanced and map view selectors from hover outlines; retain native selection feedback.

- 1.8.45: Preserve MIDI scan duration and terminal events in loop exports; terminal notes may extend one tick beyond the scan.

- 1.8.46: Skip the export range prompt when Loop is OFF for both WAV and MIDI.
