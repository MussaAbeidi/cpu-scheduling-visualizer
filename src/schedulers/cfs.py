import heapq
from typing import Dict, List, Optional

from src.models import Process
from src.schedulers.base import BaseScheduler


def nice_to_weight(nice: int) -> float:
    # 1. check nice is between -20 and 19, then return 1024 / (1.25 ** nice)
    if nice < -20 or nice > 19:
        raise ValueError("Nice value must be between -20 and 19")

    return 1024 / (1.25 ** nice)

class CFSScheduler(BaseScheduler):
    name = "CFS"

    def __init__(self, min_granularity: int = 2) -> None:
        # 2. check min_granularity is at least 1
        if min_granularity < 1:
            raise ValueError("min_granularity must be at least 1")
        
        self.min_granularity = min_granularity
        self.ready = []                           # min-heap of (vruntime, pid, proc)
        self.ticks_this_turn: Dict[str, int] = {} # pid -> ticks run in its current turn

    def on_arrival(self, proc, tick) -> None:
        # 3. set proc.vruntime to the lowest vruntime in the heap (0.0 if empty)
        #    then push (proc.vruntime, proc.pid, proc) onto the heap
        if self.ready:
            lowest_vruntime = self.ready[0][0]
        else:
            lowest_vruntime = 0.0

        # CHANGED: keep a preempted process's own vruntime (the engine requeues it through on_arrival)
        proc.vruntime = max(proc.vruntime, lowest_vruntime)
        heapq.heappush(self.ready, (proc.vruntime, proc.pid, proc))
        

    def select_next(self, tick: int) -> Optional[Process]:
        # 4. if the heap is empty, return None
        #    otherwise pop the smallest, reset its turn counter to 0, return the process
        if not self.ready:
            return None

        vr, pid, proc = heapq.heappop(self.ready)   # take the lowest-vruntime one
        self.ticks_this_turn[proc.pid] = 0
        return proc


    def on_tick_run(self, proc: Process, tick: int) -> None:
        # 5. add 1024 / weight to proc.vruntime, and 1 to its turn counter
        weight = nice_to_weight(proc.nice)
        proc.vruntime += 1024 / weight
        self.ticks_this_turn[proc.pid] += 1

    def should_preempt(self, running: Process, tick: int) -> bool:
        # 6. heap empty                                 -> False
        #    ran fewer than min_granularity ticks       -> False
        #    lowest waiting vruntime < running.vruntime -> True  (the engine requeues it via on_arrival)
        #    otherwise                                  -> False
        if not self.ready:
            return False
        elif self.ticks_this_turn[running.pid] < self.min_granularity:
            return False
        elif self.ready[0][0] < running.vruntime:
            return True
        
        return False

    def get_ready_pids(self) -> List[str]:
        # 7. return the pids in vruntime order
        return [pid for (_, pid, _) in sorted(self.ready)]