"""
sjf.py - Non-preemptive. On a free core, the job in the ready queue with the shortest burst time will run first.
"""


import heapq #needed for maintaining a list of processes that is sorted in ascending order order of indexes with regards to each burst time
from typing import List, Optional
from src.models import Process
from src.schedulers.base import BaseScheduler

class SJFScheduler (BaseScheduler):
    name = "SJF"

    def __init__(self) -> None:
        """initialize a min-heap for keeping a sorted list of processes by their burst time"""
        self.ready_heap = []

    def make_heap_element(self, proc: Process) -> tuple:
        return (proc.burst_time, proc. arrival_time, proc.pid, proc)

    def on_arrival(self, proc: Process, tick:int) ->  None:
        heapq.heappush(self.ready_heap, self.make_heap_entry(proc))

    def select_next(self, tick: int) -> Optional[Process]:
        if len(self.ready_heap == 0):
            return None
        sort_key, arrival_time, pid, proc = heapq.heappop(self.ready_heap)
        return proc

