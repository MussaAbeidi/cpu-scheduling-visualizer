from collections import deque
from typing import Dict, List, Optional

from src.models import Process
from src.schedulers.base import BaseScheduler


class RoundRobinScheduler(BaseScheduler):
    name = "RR"

    def __init__(self, quantum: int = 2) -> None:
        # 1. check quantum is valid (at least 1)
        if quantum < 1:
            raise ValueError("Quantum must be at least 1")
        
        self.quantum = quantum
        self.ready = deque()                      # the ready queue
        self.ticks_this_turn: Dict[str, int] = {} # pid -> ticks used in its current turn

    def on_arrive(self, proc: Process, tick: int) -> None:
        # 2. add the process to the back of the queue
        self.ready.append(proc)

    def select_next(self, tick: int) -> Optional[Process]:
        # 3. if the queue is empty, return None
        #    otherwise take the front process, reset its counter to 0, return it
        if self.ready:
            next_proc = self.ready.popleft()
            self.ticks_this_turn[next_proc.pid] = 0
            return next_proc
        else:
            return None

    def on_tick_run(self, proc: Process, tick: int) -> None:
        # 4. add 1 to this process's counter

        self.ticks_this_turn[proc.pid] += 1
    #***************************************************************
    def should_preempt(self, running: Process, tick: int) -> bool:
        if not self.ready:
            return False

        if self.ticks_this_turn[running.pid] < self.quantum:
            return False

        # TODO (waiting on Parth): does the engine put a preempted process back
        # in the queue (e.g. by calling on_arrive), or should we do it here?
        # If we should do it here, add:   self.ready.append(running)
        return True

    def get_ready_pids(self) -> List[str]:
        # 6. return a list of the pids in the queue, front to back
        ret_pids = []
        for p in self.ready:
            if p in self.ready:
                ret_pids.append(p.pid)

        return ret_pids