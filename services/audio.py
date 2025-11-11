import glob
import os
import time
import threading

MAX_FILE_AGE = 3600 # 1 hour in seconds
CLEANUP_INTERVAL = 1800 # 30 minutes in seconds

def start_audio_cleanup_thread(directory="audio_files"):
    """Starts a background thread to begin cleanup of old audio files."""
    def _cleanup():
        print(f"[Audio] Starting cleanup thread for {directory}...")
        while True:
            try:
                files = glob.glob(f"{directory}/*.wav")
                now = time.time()
                for f in files:
                    if now - os.path.getmtime(f) > MAX_FILE_AGE:
                        os.remove(f)
                        print(f"[Audio] Deleted old file: {f}")
                time.sleep(CLEANUP_INTERVAL)
            except Exception as e:
                print(f"[Audio Error] {e}")
                time.sleep(60)
    
    thread = threading.Thread(target=_cleanup, daemon=True)
    thread.start()