"""macOS audio process and offset WAV handling, independent of Tkinter."""
import os
import subprocess
import tempfile
import threading
import wave
from pathlib import Path


def trimmed_wav(source, offset, end=None):
    """Create a temporary WAV starting at offset seconds; caller owns the file."""
    if offset < 0:
        raise ValueError('Offset must be non-negative')
    fd, path = tempfile.mkstemp(prefix='stellar_offset_', suffix='.wav')
    os.close(fd)
    try:
        with wave.open(str(source), 'rb') as original:
            with wave.open(path, 'wb') as trimmed:
                trimmed.setparams(original.getparams())
                original.setpos(min(original.getnframes(), int(offset * original.getframerate())))
                remaining = original.getnframes()-original.tell() if end is None else max(0,min(original.getnframes(),int(end*original.getframerate()))-original.tell())
                while remaining:
                    frames = original.readframes(min(32768,remaining))
                    remaining -= len(frames)//(original.getsampwidth()*original.getnchannels())
                    if not frames:
                        break
                    trimmed.writeframes(frames)
    except Exception:
        Path(path).unlink(missing_ok=True)
        raise
    return path


def start_player(path):
    """Launch the macOS player without blocking the caller."""
    return subprocess.Popen(['afplay', path], stdout=subprocess.DEVNULL,
                            stderr=subprocess.DEVNULL)


def stop_player(process):
    """Terminate playback and reap the process outside the GUI thread."""
    if process is None or process.poll() is not None:
        return
    try:
        process.terminate()
    except OSError:
        pass

    def reap():
        try:
            process.wait(timeout=1.0)
        except subprocess.TimeoutExpired:
            try:
                process.kill()
                process.wait(timeout=1.0)
            except (OSError, subprocess.TimeoutExpired):
                pass
        except OSError:
            pass

    threading.Thread(target=reap, daemon=True).start()
