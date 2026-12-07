import time
from watchdog.events import FileSystemEventHandler, FileModifiedEvent, FileCreatedEvent
from watchdog.observers import Observer

DEBOUNCE_TIME = 0.3


class FileModificationHandler(FileSystemEventHandler):

    # To handle debounce based on the file's previous timestamp
    timestamp_tracker = {}

    def on_any_event(self, event):
        is_required_event = isinstance(event, (FileModifiedEvent, FileCreatedEvent))
        curr_timestamp = time.monotonic()
        prev_timestamp = self.timestamp_tracker.get(event.src_path)

        if prev_timestamp is None:
            is_debounce = False
        else:
            is_debounce = (curr_timestamp - prev_timestamp) < DEBOUNCE_TIME

        if (not is_debounce) and is_required_event:
            self.timestamp_tracker[event.src_path] = curr_timestamp
            print(f"[Handled] Event: {event.event_type} - File: {event.src_path}")
        else:
            reason = "Event Type Not Required" if not is_required_event else "Debounce"
            print(
                f"[Ignored] Event: {event.event_type} - File: {event.src_path} - Reason: {reason}"
            )


file_handler = FileModificationHandler()
files_observer = Observer()

files_observer.schedule(file_handler, "edge_logs", recursive=True)

try:
    with files_observer:
        while True:
            time.sleep(1)

except KeyboardInterrupt:
    # Terminates the observer thread
    files_observer.stop()
    # Makes the main thread wait until the observer thread terminates.
    files_observer.join()
