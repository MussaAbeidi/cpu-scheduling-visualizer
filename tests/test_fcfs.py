# From root, run command: python3 -m testing_files.test_fcfs

from src.models import Process
from src.schedulers.fcfs import FCFSScheduler

s = FCFSScheduler()
s.on_arrival(Process("P1", 5, 5), 0)
s.on_arrival(Process("P2", 5, 3), 0)
print(s.get_ready_pids())       # ['P1', 'P2']
print(s.select_next(0).pid)     # P1  (first in, first out)
print(s.get_ready_pids())       # ['P2']
s.select_next(0)
print(s.select_next(0))         # None (empty queue must not crash)