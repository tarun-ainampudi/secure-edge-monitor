import time
from collections import deque
from watchdog.events import FileSystemEventHandler, FileModifiedEvent, FileCreatedEvent
from watchdog.observers import Observer

DEBOUNCE_TIME = 0.3


class FileModificationHandler(FileSystemEventHandler):

    def __init__(self):
        super().__init__()
        # To handle debounce based on the file's previous timestamp
        self.timestamp_tracker = {}
        # To pass event's to watcher
        self.events = deque()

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
            self.events.append(event.src_path)
            print(f"[Handled] Event: {event.event_type} - File: {event.src_path}")
        else:
            reason = "Event Type Not Required" if not is_required_event else "Debounce"
            print(
                f"[Ignored] Event: {event.event_type} - File: {event.src_path} - Reason: {reason}"
            )


class FileObserver:

    def __init__(self, path):
        self.handler = FileModificationHandler()
        self.observer = Observer()
        self.path = path
        self.running = False
    
    def start(self):
        if self.running:
            return
        print(f"[Info] Watcher on {self.path} is started....")
        self.observer.schedule(self.handler, self.path, recursive=True)
        try:
            self.observer.start()
            self.running = True
        except Exception as e:
            print(f"[Error] At starting the watcher. {e}")

    def get_event(self):
        if len(self.handler.events) > 0:
            return self.handler.events.popleft()
        else:
            return None

    def listen(self, callback, timeout = 1):
        if not self.running:
            self.start()

        try:
            while self.running:
                event = self.get_event()
                if event:
                    try:
                        callback(event)
                    except Exception as e:
                        print(f"[Error] Callback failed: {e}")
                time.sleep(timeout)
        except KeyboardInterrupt:
            self.stop()

    def stop(self):
        if not self.running:
            return
        
        # Terminates the observer thread
        self.observer.stop()
        # Makes the main thread wait until the observer thread terminates.
        self.observer.join()

        self.running = False
        print(f"[Info] Watcher on {self.path} is stopped.")