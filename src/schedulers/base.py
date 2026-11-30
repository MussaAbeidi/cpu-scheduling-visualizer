"""
base.py - The interface every scheduler must follow. It defines the contract
every algorith must follow. 
"""
from typing import List, Optional
from src.models import Process

"""
Parent class for all algorithms.
"""
class BaseScheduler:
    name: str = "BASE"

    """
    Put a process into the ready queue. 
    """
    def on_arrival(self, proc: Process, tick: int)->None:
        """not yet implemented"""

    """
    Remove and return the process that should run next or None if queue is empty.
    """
    def select_next(self, tick: int) -> Optional[Process]:
        """not yet implemented"""

    """
    Return true if the running process should be kicked off its core.
    """
    def should_preempt(self, running: Process, tick: int) -> bool:
        """not yet implemented"""

    """
    Record one tick of a running process
    """
    def on_tick_run(self, proc: Process, tick:int) -> None:
        """not yet implemented"""
        
    """
    Return the order of waiting pids in queued order
    """
    def get_ready_pids(self) -> List[str]:
        """not yet implemented"""

