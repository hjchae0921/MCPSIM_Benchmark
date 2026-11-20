"""Execute caller-selected work kept in memory; persist only actual work artifacts."""
from concurrent.futures import ThreadPoolExecutor, as_completed
import fcntl
import json
import os
from pathlib import Path
import sys
import threading

from check import inspect
from engine.api import now, write
from execute import execute


def work(selection, state_file, lock_file, lock_descriptor=None, workers=4):
    stop = threading.Event()
    guard = os.fdopen(lock_descriptor, 'a') if lock_descriptor is not None else Path(lock_file).open('a')
    with guard:
        fcntl.flock(guard, fcntl.LOCK_EX | fcntl.LOCK_NB)
        state = {'status': 'starting', 'pid': os.getpid(), 'started_at': now()}
        write(state_file, state)
        try:
            inspect()
            state['status'] = 'running'
            write(state_file, state)

            def perform(item):
                if stop.is_set():
                    return
                try:
                    result = execute(item['case'], item['method'], item['model'])
                except BaseException:
                    stop.set()
                    raise
                if result.get('status') in {'pipeline_error', 'interrupted'}:
                    stop.set()

            with ThreadPoolExecutor(max_workers=workers) as pool:
                futures = [pool.submit(perform, item) for item in selection]
                for future in as_completed(futures):
                    future.result()
            state.update(status='needs_attention' if stop.is_set() else 'finished', finished_at=now())
            write(state_file, state)
        except BaseException:
            stop.set()
            state.update(status='needs_attention', finished_at=now())
            write(state_file, state)
            raise


if __name__ == '__main__':
    message = json.loads(sys.stdin.read())
    work(message['selection'], message['state_file'], message['lock_file'], message.get('lock_descriptor'), message.get('workers', 4))
