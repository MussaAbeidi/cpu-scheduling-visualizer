"""
srtf.py - Shortest Remaining Time First. Preemptive. On a free core, the 
        job in the ready queue with the shortest remaining time will run first.
"""

from src.models import Process
from src.schedulers.sjf import SJFScheduler


class SRTFScheduler(SJFScheduler):
    name = "SRTF"

    def job_length (self, proc: Process) -> int:
        return proc.remaining_time

    def should_preempt(self, running: Process, tick:int) -> bool:

        """"Interrupt the running job if someone waiting has shorter remaining time than the running job"""
        shortest = self.find_shortest(self.waiting_processes)
        if (shortest is None):
            return False 
        return shortest.remaining_time < running.remaining_time