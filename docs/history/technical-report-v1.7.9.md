# STELLAR SONIFICATION LAB

Technical report — Version 1.7.9

Software and Computing — University of Bologna

## 1. Introduction and project goals

The idea behind Stellar Sonification Lab comes from my interest in astronomy, music and science education. My goal was to develop an interactive Python application for the exploration of astronomical data through graphical visualization and sound. Sonification is the representation of data through sound. In this project, mathematical functions connect the physical properties of stars with musical parameters. Users can change these relations and explore the results.

## 2. Astronomical data and physical parameters

### Right ascension and declination

Right ascension (RA) and declination (Dec) define the position of a star on the celestial sphere in the equatorial coordinate system. Right ascension is measured eastward from the vernal equinox and is usually expressed in hours, minutes and seconds. The application uses degrees, from 0° to 360°. Declination is the angular distance from the celestial equator, ranging from −90° at the south celestial pole to +90° at the north celestial pole.

### Apparent magnitude

Apparent magnitude describes the brightness of a star as observed from Earth. The magnitude scale is logarithmic, and lower values correspond to brighter stars. A difference of five magnitudes corresponds to a factor of 100 in the observed flux.

### Colour index

The B−V colour index is the difference between the apparent magnitudes measured in the blue (B) and visual (V) photometric bands. It is related to stellar surface temperature. Hotter stars generally have lower B−V values, while cooler stars have higher values. Interstellar extinction can also affect the observed colour index.

## 3. Catalogue import and data processing

### Supported file formats

The application uses the Python standard library to read CSV and TSV files. Astropy provides support for FITS, VOTable, ECSV and ASCII tables. Users can work with data from astronomical catalogues such as Hipparcos.

### Column identification

The software identifies common column names, such as RA or RAICRS for right ascension. Users can also select the columns manually. Angular columns with recognised units in Astropy tables are converted into degrees. Coordinates without unit information are assumed to be in degrees.

### Data validation

Rows with missing or invalid numerical values for RA, Dec or magnitude are excluded. The coordinates must respect their angular limits. A right ascension of 360° is converted to 0°. When a stellar name or identifier is unavailable, the original row number is used to identify the star. The colour index is optional.

### Data filtering

Users can select intervals of right ascension and declination, a maximum apparent magnitude and colour-index filters. A right ascension interval can cross 0°. The selected data can be exported as a new CSV file.

## 4. Astronomical data visualization

### Two-dimensional map

In the default configuration, right ascension is represented on the horizontal axis and declination on the vertical axis. The area of each stellar marker is based on relative observed flux:

$$
F\propto 10^{-0.4m}
$$

The marker area in square points is calculated as:

$$
A=\max(9,\min(180,85\cdot10^{-0.4m}))
$$

These limits keep the map readable. The default stellar colours are approximate classes based on B−V. They are illustrative colours rather than calibrated photometric measurements. In advanced mode, users can select different astronomical parameters for both axes.

### Three-dimensional celestial sphere

All stars are placed on a sphere with unit radius. Their positions represent directions in the sky, independently of their distances from Earth. The application uses an orthographic projection. Let α be right ascension, δ declination, a the viewing azimuth and e the viewing elevation. After converting the angles into radians, the projected coordinates and camera-relative depth are calculated as:

$$
x=\cos\delta\sin(\alpha-a)
$$

$$
y=\sin\delta\cos e-\cos\delta\cos(\alpha-a)\sin e
$$

$$
z=\sin\delta\sin e+\cos\delta\cos(\alpha-a)\cos e
$$

The first two coordinates define the position on the screen. The sign of z identifies the front or rear hemisphere. The grid uses solid lines on the front and dimmer dashed lines on the rear. Crossings at the edge of the sphere are interpolated. Users can rotate the sphere with the mouse. The Earth is shown at the centre using a NASA Blue Marble texture with a fixed conventional orientation at J2000.0. The image is projected using the same viewing angles as the stars. Its size is illustrative; the application does not simulate the current rotation of Earth.

## 5. Sonification and mathematical mapping

Each selected star generates a musical event with a starting time, MIDI pitch and velocity.

### Time mapping

In the default configuration, stars are ordered by increasing right ascension. The starting time of each note is:

$$
t_i=\frac{\alpha_i}{360}T
$$

where α is expressed in degrees and T is the selected duration in seconds. Users can reverse the scan or distribute the events at regular time intervals. The evenly spaced mode uses the order of increasing RA.

### Pitch mapping

The default pitch mapping uses the B−V colour index:

$$
p=\operatorname{round}[84-15(B-V+0.4)]
$$

The result is limited to MIDI notes 48–84, a range of three octaves. Hotter stars generally produce higher notes. Missing colour-index values are assigned MIDI note 60 (C4).

### Velocity mapping

The default MIDI velocity is calculated from apparent magnitude:

$$
v=\operatorname{round}(110-9m)
$$

The result is limited to values between 20 and 120. Brighter stars are associated with higher velocity values.

### Alternative mappings

In advanced mode, apparent magnitude can control pitch and B−V can control velocity. Users can also select a fixed pitch or velocity to study the effect of individual parameters. The mappings are design choices for representing data through sound.

## 6. Audio synthesis and MIDI generation

### Sound synthesis

The application uses an internal audio engine based on Python and NumPy. The frequency of each note is calculated using equal temperament:

$$
f=440\cdot2^{(p-69)/12}
$$

where p is the MIDI note number and 440 Hz is the reference frequency of A4. A basic sinusoidal signal is described by:

$$
s(t)=A\sin(2\pi ft)
$$

The current version uses a single timbre called Nebula Ambient. The sound combines sinusoidal components, amplitude envelopes, modulation and delay to create a soft and atmospheric sound. During development, I tested six different timbres. Tests with large stellar catalogues showed problems with interface responsiveness. I decided to simplify the audio engine and use a single timbre while maintaining all the mathematical mapping functions.

### Audio generation and performance

NumPy generates arrays of samples for each note through vectorized operations. A loop adds each note to the audio buffer at its starting position. The software uses a cache of temporary WAV files to avoid rendering the same sound again when the settings remain unchanged. Audio preparation can run in background threads. The audio engine uses a cache of individual waveforms. When several stars produce the same note, the software can reuse previously calculated samples. This reduces repeated numerical operations during audio generation.

### Audio and MIDI export

WAV export produces mono audio at 22,050 Hz with 16-bit PCM samples. MIDI export creates a standard format 0 file with one track and 480 ticks per quarter note. The timing calculation uses the standard default tempo of 120 BPM. The MIDI notes have a maximum duration of 0.25 seconds and can be shorter depending on the next event.

Both formats use the same mapped events, with different sound and note-duration characteristics. MIDI files allow users to continue working with the sonification in external music production software.

## 7. Graphical user interface and playback controls

### Basic and advanced modes

I decided to create two operating modes for users with different levels of experience. Basic mode provides the main functions through a simple interface. Advanced mode offers more control over filters, graphical settings and sonification parameters.

### Timeline and transport controls

I used my experience in music production to design a timeline inspired by Digital Audio Workstations (DAWs). Users can move the playhead with the mouse and control playback through the buttons or the space bar. A digital counter displays the position in minutes, seconds and milliseconds. The transport can also run silently without a loaded catalogue. The playback buttons, loop control and digital counter are grouped in a single transport panel inspired by Logic Pro.

### Loop region

Users can select a time interval for repeated playback, move the region and adjust its boundaries. A snapping function helps align the region with the time ruler. The selected interval can also be exported as WAV or MIDI.

### Audiovisual synchronization

Stellar markers are highlighted during playback. A moving meridian follows the scan on the celestial sphere when time is mapped from RA. The transport uses a monotonic clock. The digital counter is updated approximately every 25 ms and the graphical playback indicators every 120 ms. Actual timing depends on the event loop and audio process.

### Project management

Users can save their work in a .sslproj file, based on JSON. The file contains the catalogue and project settings, including the loop region. Saved projects can be reopened without importing the original catalogue again. The sphere viewing mode and orientation are currently not saved.

### Automatic parameter updates

In version 1.7.9, numerical parameters are applied when the user presses Return or leaves the input field. Changes in selection menus are applied automatically. Invalid numerical values are replaced with the previous valid values.

## 8. Software architecture and modularity

### Code organization

The main file, app.py, manages the graphical interface, user interactions and communication between modules. The other modules are organized inside the stellar_lab package.

### Software modules

| Module | Function |
| --- | --- |
| catalog.py | Catalogue import, validation, filtering and CSV export. |
| color_filter.py | Filtering based on colour index. |
| visualization.py | Marker sizes, colours and axis values. |
| celestial.py | Orthographic projection and Earth representation. |
| mapping.py | Conversion of astronomical data into musical events. |
| sonification.py | MIDI pitch, velocity and file generation. |
| playback.py | Waveform generation and audio synthesis. |
| audio_transport.py | Audio process management and WAV trimming. |
| timeline.py | Timecode, snapping and loop calculations. |
| project.py | Project storage and validation. |

### Modular programming

During development, several functions were moved from the main file into separate modules. Mathematical and data-processing functions can therefore be tested independently of the graphical interface. Version 1.7.9 contains 1,834 executable statements, of which 1,361 are in app.py. Further separation of graphical components and playback management could improve maintainability and simplify automated testing.

### External libraries and dependencies

The application requires Python 3.10 or later. Tkinter provides the graphical interface, Matplotlib the scientific visualization, and NumPy the numerical operations. Astropy is an optional dependency for additional catalogue formats. The version and package requirements are defined in pyproject.toml. Audio playback currently uses the macOS afplay command.

## 9. Testing and software validation

### Automated testing

The application uses the Python unittest framework. Version 1.7.9 contains 80 tests in 17 test files. The test suite can be executed with:

```bash
python3 -m unittest discover -s tests -v
```

### Functional and mathematical validation

The tests cover catalogue import, filtering, visualization, coordinate projection, musical mappings, audio synthesis, MIDI generation, timeline operations and project management. Mathematical functions are checked against known expected values.

### Boundary cases and regression testing

Tests include invalid input, missing values and limits of accepted intervals. Existing tests are executed again after changes to the source code to check for regression errors.

### Manual testing

I performed manual tests on different versions of the application, focusing on graphical interactions, sound quality, playback, timeline controls and rotation of the celestial sphere.

### Test results

On my iMac with Python 3.11.1, all 80 automated tests passed in 0.864 seconds using version 1.7.9. A warning related to NumPy binary compatibility appeared during the catalogue-format tests, but all tests were completed successfully.

### Code coverage

I used Coverage.py to measure the percentage of executable statements reached by the automated tests.

| Module | Coverage |
| --- | --- |
| celestial.py | 100% |
| timeline.py | 100% |
| mapping.py | 97% |
| sonification.py | 97% |
| playback.py | 96% |
| color_filter.py | 94% |
| project.py | 88% |
| catalog.py | 87% |
| visualization.py | 87% |
| audio_transport.py | 71% |
| app.py | 13% |
| Total | 33% |

The modules inside the stellar_lab package have a combined coverage of approximately 90.3%. The main application file has lower coverage because the automated tests cover only a small part of the graphical interface and application logic. Many graphical interactions were tested manually. Further automated tests of the graphical interface are planned.

### Performance benchmark

I evaluated the computational performance of the application on my iMac using a real astronomical catalogue containing 9,096 stars. A separate Python script measures execution times using time.perf_counter(). Each measurement is repeated five times, and the median value is calculated. The duration of the sonification is set to 60 seconds.

All results are expressed in milliseconds.

| Stars | Import | Filter | Mapping | WAV | MIDI |
| --- | --- | --- | --- | --- | --- |
| 199 | 1.406 | 0.095 | 0.647 | 327.910 | 1.603 |
| 1,000 | 5.419 | 0.475 | 3.377 | 356.848 | 6.641 |
| 5,000 | 28.408 | 2.362 | 17.708 | 563.301 | 41.272 |
| 9,096 | 49.463 | 4.251 | 35.002 | 793.960 | 76.183 |

The number of stars increases by a factor of approximately 45.7, while the WAV generation time increases by a factor of 2.42. With 9,096 stars, the application generates 60 seconds of audio in approximately 0.794 seconds. These results describe the computational operations measured by the benchmark. Graphical responsiveness and memory usage require separate measurements. The benchmark script and its results are stored in the benchmarks directory.

## 10. Scientific and educational applications

### Educational background and motivation

I am a mathematics and physics teacher, and I am currently completing my Master’s degree in Didactics and Communication of Natural Sciences (DICOSN) at the University of Bologna. My Master’s thesis focuses on the sonification of astronomical data. I would like to include Stellar Sonification Lab in my thesis and explore its potential as an educational tool.

### Understanding sonification

One of my educational goals is to explain to students what sonification means. By changing the mapping of a single parameter and listening to the result, students can explore how different mathematical functions represent the same data.

### Mathematics, physics and music

As a teacher and musician, I would like to show students how mathematics, physics and art can be closely connected. The application offers examples of linear and exponential functions, logarithmic scales, coordinate transformations and periodic functions. I believe that connecting scientific concepts with artistic activities can stimulate students’ curiosity.

### Astronomy education

Students can use the celestial sphere to learn the equatorial coordinate system and explore real astronomical catalogues. Classroom activities could include comparing different regions of the sky and studying the relations between stellar properties.

### Science communication and accessibility

The combination of visual and auditory representations offers different ways to explore scientific information. Sonification may also offer new possibilities for people with visual impairments. I would like to evaluate the educational potential of the application through future classroom activities and user testing.

## 11. Limitations and future developments

### Computational performance

The benchmark performed with version 1.7.9 provides initial results for catalogues containing up to 9,096 stars. Further measurements could evaluate memory usage, graphical responsiveness and performance with larger astronomical catalogues.

### Software architecture

I plan to continue developing the application by separating graphical components from the main application file, improving automated tests and reducing dependencies between different parts of the software. Each improvement will be documented through Git version control.

### Astronomical representation

A future development could introduce stellar distances estimated from parallax measurements, taking their uncertainties into account. Additional parameters could include radial velocity, luminosity and effective temperature. Catalogue coordinate frames, photometric bands and units also require more specific validation. The current importer can recognise Gaia photometric column names, but Gaia G and BP−RP are different from V and B−V.

### Sonification and sound design

Future versions could introduce note duration, stereo position and harmonic content as additional mapping parameters. I would also like to allow users to define their own mathematical mapping functions.

### Compatibility and accessibility

Support for Windows and Linux would require a portable audio playback solution and further testing. Possible accessibility improvements include keyboard navigation, spoken stellar information and auditory feedback for interface interactions.

### Extension to other scientific fields

One of my long-term goals is to develop a more general application called Data Sonification Lab. The idea is to create a common software engine with packages for specific scientific disciplines, such as astronomy, climatology, geophysics and oceanography. Scientists could select a package according to their field of research. Each package would contain specific physical parameters, units of measurement, mathematical mappings and graphical representations. For example, a climate package could work with temperature variations and atmospheric CO₂ concentrations. This would require a separation of the general sonification engine from the discipline-specific functions. It is a possible future project outside the scope of the current application.

## 12. Use of artificial intelligence

### Contribution of AI tools

During development, I used ChatGPT Pro (OpenAI) and Claude (Anthropic). My initial programming skills were not sufficient to develop an application of this complexity on my own. I also had no previous experience with the mathematical mapping of astronomical data into musical parameters.

Both AI tools played an important role in writing the Python code, developing mathematical relations, organizing the software architecture and solving technical problems. My contribution focused on the original idea, the scientific and musical choices, the interface design and the definition of the software functions.

### Critical use of artificial intelligence

Some solutions proposed by the AI tools produced errors or did not meet the project requirements. Several versions were necessary to obtain a working timeline and loop region. Problems with angular units also appeared in the catalogue-format tests. I tested the proposed solutions and requested corrections when the results differed from the expected behaviour.

### Learning process

I also used artificial intelligence to study Python and understand the source code. During this process, I became more familiar with functions, modules, data structures, vectorization, caching and automated testing. AI also assisted with drafting and revising this technical report.

## 13. Conclusions

This project gave me the opportunity to develop a practical application from an idea connected to my scientific and musical experience. I would like to share the software with teachers, students and people interested in astronomical sonification.

## 14. References and technical resources

- Hermann, T., Hunt, A., & Neuhoff, J. G. (eds.). (2011). The Sonification Handbook. Logos Verlag. (Suggested background reading.)

- Python documentation, including Tkinter and unittest: https://docs.python.org/3/

- NumPy documentation: https://numpy.org/doc/

- Matplotlib documentation: https://matplotlib.org/stable/

- Astropy documentation: https://docs.astropy.org/

- MIDI Association: https://midi.org/

- NASA Earth Observatory, Blue Marble Next Generation. Earth texture distributed with Basemap data: https://visibleearth.nasa.gov/collection/1484/blue-marble

- University of Bologna, Software and Computing course materials: https://unibodifabiophysics.github.io/programmingCourseDIFA/

- Coverage.py documentation: https://coverage.readthedocs.io/

### Temporal resolution and event density

For N selected stars and a full sonification duration T (seconds), the nominal mean event density is N/T events/s and the mean time budget per event is T/N seconds (undefined for N = 0). These values refer to the full catalog selection, not the loop region, and do not represent actual consecutive onset intervals. With RA-based mappings, events can cluster or coincide; uniform mapping distributes onsets evenly. Increasing T stretches onset timing without changing mapped pitch or velocity. The transport provides restart, ±5-second seeking, play/pause and an explicit Loop ON/OFF state. Seeking is bounded by the active loop or full duration.
