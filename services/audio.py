import glob
import os
import time
import threading

from config import MAX_AUDIO_FILE_AGE, AUDIO_CLEANUP_INTERVAL, TEMP_AUDIO_DIR

def start_audio_cleanup_thread(directory=None):
    """Starts a background thread to begin cleanup of old audio files."""
    if directory is None:
        directory = TEMP_AUDIO_DIR
    
    def _cleanup():
        print(f"[Audio] Starting cleanup thread for {directory}...")
        while True:
            try:
                files = glob.glob(f"{directory}/*.wav")
                now = time.time()
                for f in files:
                    if now - os.path.getmtime(f) > MAX_AUDIO_FILE_AGE:
                        os.remove(f)
                        print(f"[Audio] Deleted old file: {f}")
                time.sleep(AUDIO_CLEANUP_INTERVAL)
            except Exception as e:
                print(f"[Audio Error] {e}")
                time.sleep(60)
    
    thread = threading.Thread(target=_cleanup, daemon=True)
    thread.start()