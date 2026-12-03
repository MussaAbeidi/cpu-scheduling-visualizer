# Detailed Functionality Document
**Course:** COMP 3659 — Operating Systems (Fall 2026)  
**Project:** Programming Project 2 — CPU Scheduling Algorithm Visualizer  
**Team Members:** Mussa Abeidi, Ebi Obuma, Parth Satikumar  


## 1. Purpose & Project Overview

Our CPU Scheduling Algorithm Visualizer is an interactive Python application built using Streamlit for us to be able to demonstrate how an operating system (OS) schedules process across a X amount of CPU cores. We do this by using Gantt charts, showcasing a live process lifecycle viewer, and comparing an alogirtm against another on specific metrics. Additionally, we showcase how processes move from the different states. From creation (**New**), into the **Ready Queue**, onto a CPU core (**Running**), and finally to **Terminated**.

The goal for this project was to make the theoretical concepts we learned in OS such as context switching, multi-core parallelism, scheduling fairness algorithms visible and experiment with which makes it much easier to understand it. Since Python handles the low-level memory management for us, we put more of a focus towards building a modular tick based simulation engine and supporting a variety of scheduling algorithm and comparing them across varied workloads.



## 2. Core System Functionality

### 2.1 User Adjustable Settings and Workload Presets

Our application provides a interactive web interface built using Streamlit and Plotly (specific files: `app.py`, `src/visualizer.py`). As opposed to testing on a stingle static settings, we have added sidebar settings for the user to be able to change and test CPU visualizer. We have added:

* **Scheduling Algorithm:** Select a specific algorithm and/or multiple for when you are comparing them.
* **Number of CPU Cores:** You can change the number of cores from `1` to `8` cores to demonstrate both single-core concurrency and multi-core parallelism.
* **Workload Presets (Task Lengths & Arrival Patterns):** We also make it so that rather than manually typicing burst times for every task, the user can pick from four presets:
  * `short_heavy`: Heavy amount of short CPU bursts (1–5 ticks) arriving over ticks 0–20.
  * `long_heavy`: Heavy amount of long CPU bursts (10–30 ticks) arriving over ticks 0–20.
  * `mixed`: 70% short, higher-priority tasks (burst 1–4, `nice = -5`, `tickets = 20`) and 30% long, lower-priority tasks (burst 15–30, `nice = 5`, `tickets = 5`).
  * `staggered`: Bursty arrivals in waves of 3 tasks every 10 ticks (burst 2–12).
* **Number of Tasks:** Can be adjusted from `3` to `20` tasks per simulation.
* **Time Quantum:** Can be adjusted from `1` to `10` ticks when using algorithms that require the quantum value (Round Robin and Lottery).
* **Execution Playback Speed:** Can be adjusted from `1` to `10` ticks per second for the step-by-step lifecycle animation.

### 2.2 Core Scheduling Algorithms


### 2.3 Simulation Engine

### 2.4 Visualizations & Output Views
Our GUI showcases three seperate tabs:


* **Tab 1 Simulator:** This tab displays the top level summary metrics, showcases a color coded multi-core Gantt chart with hover tooltips, and the **Process Lifecycle Viewer**. Additionally, users can either chose a specific tick they wish to see and the states each process is in or let it play out live so the user can see the progression from start to end.

* **Tab 2 Compare Algorithms:** This tab runs all of the algorithms chosen by the user on the same exact workload (which has been seperated and isolated through the use of `copy.deepcopy` and fresh scheduler instances in `src/runner.py`) to prevent data from one process going onto the next one. Then it will display a comparison table of the algorithms.

* **Tab 3 Process Details:** This tab will showcase a per-process breakdown table (PID, Arrival, Burst, Nice, Tickets, Start, Finish, Turnaround, Wait, Proportional Fairness). Additionally, it has a CSV download option, to be able to download it.

### 2.5 Summary Metrics & Fairness Definition
Metrics are calculated in `src/metrics.py` at the end of every run:

* **Turnaround Time:** Calculted as `finish_time - arrival_time`. Total time from the moment it arrives to when it finishes.

* **Wait Time:** Calculated as `turnaround_time - burst_time`. The time it takes waiting for the CPU to run the task.

* **Proportional Fairness (Slowdown):** Calculated as `turnaround_time / burst_time`. Both the average and the max were calculated and showcased.
* **Response Time Assumption:** Because simulated tasks are purely CPU-bound with no interactive I/O replies, **response time is treated as equal to turnaround time**, and proportional fairness serves as our primary fairness indicator across mixed job lengths.
* **CPU Utilization & Context Switches:** CPU utilization measures the percentage of total available core-ticks spent executing processes rather than sitting `IDLE`. As for context switches, it counts how many times a core switches from one PID to a different PID.


## 3. Optional Additional Features

For things that were listed outside of our scope (concept memo), it will be listed in a seperate section. These features are:


* **Lottery Scheduling (`src/schedulers/lottery.py`):** 
We implemented lottery scheduling as our sixth algorithm. It is a proportional-share scheduler: instead of always picking the process at the front of a queue, it picks the next process by random draw.

* **Multi Algorithm Comparison Dashboard & CSV Export:** We added the ability to compare multiple algorithms all against each other to give the users a better understanding of the CPU scheduling. As well as having the ability to download a a CSV file of the per process breakdown that we made on Tab 3 of our GUI.

### Time-Permitting Optional Features Not Yet Gotten To: 

* **Multithreading within Scheduled Tasks:** This feature has not been implemented as our simulated unit is modeled as a single threaded process that uses one core at a time.
* **Configurable Serial vs. Parallel Task Portions:** As an addition to multithreading, we wanted to add this feature. However, this was not implemented as we wanted to spend the time making sure our main algorithms + our additional one (lottery) worked correctly and cleanly.



## 4. Known Limitations

* **No Waiting / Blocked State (CPU-Bound Only):** We do not have or track a **WAITING** state for when there is. an I/O interrupt or lock waits. Thisis because our simulator models only CPU-bound bursts with no interrupts so only the other four states are shown (**New, Ready, Running, Terminated**) are needed.
* **Zero-Cost Context Switches & No Core Affinity:** For context switches, they are counted and displayed as a metric, however switching processes does not consume any extra ticks and a preempted task can resume on any core that is free without cost.

* **Live View:** When clicking on the **View Live** replay in Tab 1, if the user were to change any sidebar setting slider mid run, it would re run the app as that is a part of Streamlit's execution model. Where if a user interacts with an interactable feature it reruns the code from top to bottom. 