"""Tk interpreters must be finalized by their creating thread, even between tests."""
import gc
import threading


def desktop_window(test, tk):
    test.assertIs(threading.current_thread(), threading.main_thread())
    window = tk.Tk()
    # unittest cleanups are LIFO. Drain theme callbacks before destruction,
    # then reclaim widget cycles before a later HTTP worker can collect them.
    test.addCleanup(gc.collect)
    test.addCleanup(window.destroy)
    test.addCleanup(window.update_idletasks)
    return window
