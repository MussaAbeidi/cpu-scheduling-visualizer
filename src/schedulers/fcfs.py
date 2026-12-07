"""
FCFS.py - Logic implementation of FCFS algorithm. 
"""
from collections import deque
from typing import List, Optional
from src.models import Process
from src.schedulers.base import BaseScheduler

class FCFSScheduler(BaseScheduler):
    name = "FCFS"

    """Automatical constructor """
    def __init__(self) -> None:
        """
        deque() instead of List because of faster push/pop operations.
        Create a brand new queue.
        """
        self.ready_queue = deque()

    """Populate processes in the queue"""
    def on_arrival(self, proc: Process, tick: int) -> None:
        """Convention is older process is on the right of the newer one"""
        self.ready_queue.appendleft(proc)


    def select_next (self, tick: int) -> Optional[Process]:
        if (len(self.ready_queue) == 0): #Empty queue
            return None
        else:
            return self.ready_queue.pop() #right most item dequeued
    
    def get_ready_pids(self) -> List[str]:
        waiting_pids = []
        for proc in reversed(self.ready_queue):
            waiting_pids.append(proc.pid)

        return waiting_pids