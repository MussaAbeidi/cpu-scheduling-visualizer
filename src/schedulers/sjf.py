"""
sjf.py - Non-preemptive. On a free core, the job in the ready queue with the shortest burst time will run first.
"""

from src.models import Process
from src.schedulers.base import BaseScheduler

class SJFScheduler (BaseScheduler):
    name = "SJF"

    def __init__(self) -> None:
        """Start with an empty list of processes"""
        self.waiting_processes = []

    def job_length(self, proc: Process) -> int:
        return proc.burst_time

    def arrival_time(self, proc: Process) -> int:
        return proc.arrival_time    

    """Return true if proc_a should run before proc_b. If burst time is equal then run the older arrived job first"""
    def goes_before(self, proc_a: Process, proc_b: Process) -> bool:

        same_burst_length = self.job_length(proc_a) == self.job_length(proc_b)
        same_arrival_time = self.arrival_time(proc_a) == self.arrival_time(proc_b)
        check_proc_a_shorter_than_b = self.job_length(proc_a) < self.job_length(proc_b)
        proc_a_arrived_first = self.arrival_time(proc_a) < self.arrival_time(proc_b)

        if(not same_burst_length):
            return check_proc_a_shorter_than_b

        if(not same_arrival_time):
            return proc_a_arrived_first

        #if the same burst length and arrival time, run Process A anyways
        return True

    