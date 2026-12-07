import time
from watchdog.events import FileSystemEventHandler
from watchdog.observers import Observer

class FileModificationHandler(FileSystemEventHandler):
	def on_modified(self, event):
		print(event)

file_handler = FileModificationHandler()
files_observer = Observer()
files_observer.schedule(file_handler,"logs",recursive=True)

with files_observer:
	while True:
		time.sleep(1)
