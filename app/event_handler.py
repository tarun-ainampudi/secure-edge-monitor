import json
from database import insert_event
from file_observer import FileObserver
from models import Event

LOG_DIR = "edge_logs"
INVALID_ROW_FILE = "data/dead_letter.jsonl"


class EventHandler:
    file_tracker = {}
    handler_stats = {"valid_events": 0, "invalid_events": 0}
    rejection_reasons = {}

    def handle_jsonl_line(self, line):
        obj, reason = Event.validate_event(line)
        if reason:
            # Write to dead file
            self.write_invalid_line(line, reason)
            print(f"[Dead File] Reason: {reason}")
        else:
            # Write to db
            insert_event(obj)
            print(f"[DB] Obj: {obj}")
            self.handler_stats["valid_events"] += 1

    def handle_file_events(self, file_path):
        cursor_position = self.file_tracker.get(file_path, 0)
        with open(file_path, "r") as file:
            file.seek(cursor_position)
            while True:
                line = file.readline()
                if not line:
                    self.file_tracker[file_path] = file.tell()
                    break
                if not line.endswith("\n"):
                    break
                self.handle_jsonl_line(line)

    def handle_api_events(self, events):
        for event in events:
            self.handle_jsonl_line(json.dumps(event))

    def write_invalid_line(self, log_line, reason):

        self.rejection_reasons[reason] = self.rejection_reasons.get(reason, 0) + 1
        self.handler_stats["invalid_events"] += 1

        try:
            data = json.loads(log_line)
        except json.JSONDecodeError:
            data = log_line

        data = {"data": data, "reason": reason}
        with open(INVALID_ROW_FILE, "a") as file:
            file.write(json.dumps(data) + "\n")
