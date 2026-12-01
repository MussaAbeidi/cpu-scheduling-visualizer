import random
from typing import Dict, List, Optional

from src.models import Process
from src.schedulers.base import BaseScheduler


class LotteryScheduler(BaseScheduler):
    name = "Lottery"

    def __init__(self, quantum: int = 2, seed: int = 42) -> None:
        # 1. check quantum is at least 1
        if quantum < 1:
            raise ValueError("Quantum must be at least 1")
        
        self.quantum = quantum
        self.rng = random.Random(seed)
        self.ready: List[Process] = []            # plain list, no ordering needed
        self.ticks_this_turn: Dict[str, int] = {}

    def on_arrival(self, proc: Process, tick: int) -> None:
        # 2. check proc.tickets is at least 1, then add proc to the list
        if proc.tickets < 1:
            raise ValueError("Process must have at least 1 ticket")
        self.ready.append(proc)

    def select_next(self, tick: int) -> Optional[Process]:
        if not self.ready:
            return None

        total = sum(proc.tickets for proc in self.ready)
        draw = self.rng.randint(0, total - 1)

        count = 0
        winner = None
        for proc in self.ready:
            count += proc.tickets
            if count > draw:
                winner = proc
                break

        self.ready.remove(winner)
        self.ticks_this_turn[winner.pid] = 0
        return winner
    
        
    def on_tick_run(self, proc: Process, tick: int) -> None:
        # 4. add 1 to its counter
        self.ticks_this_turn[proc.pid] += 1


    def should_preempt(self, running: Process, tick: int) -> bool:
        # 5. same as RR
        if not self.ready:
            return False
        
        if self.ticks_this_turn[running.pid] < self.quantum:
            return False

        # CHANGED: was missing, so Lottery never preempted. The engine requeues via on_arrival.
        return True

    def get_ready_pids(self) -> List[str]:
        # 6. return the pids in the list
        return [proc.pid for proc in self.ready]