import random
from typing import List

from src.models import Process

PRESETS = ["short_heavy", "long_heavy", "mixed", "staggered"]


def get_workload(preset: str, num_tasks: int = 10, seed: int = 42) -> List[Process]:
    # 1. check the inputs are valid
    if preset not in PRESETS:
        raise ValueError(f"Preset must be one of {PRESETS}")

    if num_tasks < 1:
        raise ValueError("num_tasks must be at least 1")
    
    if seed < 0:
        raise ValueError("seed must be non-negative")
    

    # 2. make a random number generator from the seed
    rng = random.Random(seed)

    # 3. build the list of processes for the chosen preset
    processes = []

    for i in range(num_tasks):
        pid = f"P{i + 1}"          
        arrival = 0                
        burst = 1                  
        nice = 0                   
        tickets = 10               

        if preset == "short_heavy":
            burst = rng.randint(1, 5)
            arrival = rng.randint(0, 20)
        elif preset == "long_heavy":
            burst = rng.randint(10, 30)
            arrival = rng.randint(0, 20)
        
        if preset == "mixed":
            arrival = rng.randint(0, 20)
            if rng.random() < 0.7:
                burst = rng.randint(1,4)
                nice = -5
                tickets = 20
            else:
                burst = rng.randint(15, 30)
                nice = 5
                tickets = 5
                
        if preset == "staggered":
            group = i // 3
            burst = rng.randint(2, 12)
            arrival = group * 10


        processes.append(
            Process(pid, arrival_time=arrival, burst_time=burst, nice=nice, tickets=tickets)
        )

    # 4. return them, sorted by arrival time
    processes.sort(key=lambda p: p.arrival_time)
    return processes