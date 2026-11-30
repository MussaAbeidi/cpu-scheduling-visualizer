import streamlit as st
import time 
from src.mock_data import get_mock_result
from src.visualizer import build_gantt_chart

# setting the browser tab name and telling streamlit to use the full width of the screen instead of squeezing content onto small section of the page
st.set_page_config(page_title="CPU Scheduling Visualizer", layout="wide")

st.title("CPU Scheduling Algorithm Visualizer")

# adding the side bar controls for the simulation settings
st.sidebar.header("Settings")

algorithm = st.sidebar.selectbox(
    "Scheduling Algorithm", # title
    ["FCFS", "SJF", "SRTF", "CFS", "RR", "Lottery"] # options
)

# number of cores slider, default value is 2
num_cores = st.sidebar.slider("CPU Cores", min_value = 1, max_value = 8, value = 2)

# running our comparisons under varied workloads rather than a single static workload
workload = st.sidebar.selectbox(
    "Workload Presets",
    ["short_heavy", "long_heavy", "mixed", "staggered"]
)

# number of tasks the user wishes to run, default value is 10
num_tasks = st.sidebar.slider("Number of Tasks", min_value = 3, max_value = 20, value = 10)

# only showing the quantum slider when round robin is chosen
# declared quantum outside of if statement as it can be used for tab2 (comparison), and will crash if doesn't exist
quantum = 2
if algorithm == "RR":
    quantum = st.sidebar.slider("Time Quantum (Ticks)", min_value = 1, max_value = 10, value = 2)

# this controls the speed (ticks per second) during the step by step animation that is playing
speed = st.sidebar.slider("Playback Speed (Ticks/Sec)", min_value = 1, max_value = 10, value = 2)

# using mock data (Demo mode) for now until engine.py is ready and we are connecting the other files and merging to main
st.caption(f"Mock Data (settings selected: {algorithm}, {num_cores} cores, {workload}, {num_tasks} tasks)")
result = get_mock_result(algorithm)

# drawing a one tick freeze-frame showing all 4 process states side by side
# process is needed in order to find out what pid is in the NEW state
def show_snapshot(snap, processes):
    st.subheader(f"Tick {snap.tick}")

    # collect pids currently on a core so we can figure out which tasks are still NEW
    running_pids = []
    for pid in snap.running.values():
        if pid is not None:
            running_pids.append(pid)

    new_pids = []
    for p in processes:
        # if not in RUNNING, READY or TERMINATED then it is in the NEW state
        if p.pid not in running_pids and p.pid not in snap.ready_queue and p.pid not in snap.terminated:
            new_pids.append(p.pid)

    c1, c2, c3, c4 = st.columns(4)

    with c1:
        st.markdown("**New**")
        st.write(", ".join(new_pids) if new_pids else "None")

    with c2:
        st.markdown("**Ready**")
        st.write(", ".join(snap.ready_queue) if snap.ready_queue else "Empty")

    with c3:
        st.markdown("**Running**")
        for core_id, pid in snap.running.items():
            label = pid if pid is not None else "IDLE"
            st.write(f"Core {core_id}: {label}")

    with c4:
        st.markdown("**Terminated**")
        st.write(", ".join(snap.terminated) if snap.terminated else "None")

tab1, tab2, tab3 = st.tabs(["Simulator", "Compare Algorithms", "Process Details"])

with tab1:
    # placing the 4 main summary metrics side by side in one row for the user
    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Average Turnaround Time", f"{result.metrics['avg_turnaround']:.2f} ticks")
    col2.metric("Average Wait Time", f"{result.metrics['avg_wait']:.2f} ticks")
    col3.metric("Average Proportional Fairness", f"{result.metrics['avg_prop_fairness']:.2f}")
    col4.metric("CPU Utilization", f"{result.metrics['cpu_utilization'] * 100:.1f}%")

    # Given for concept memo feedback
    st.caption("Proportional Fairness = Turnaround Time / Burst Time (1.0 is ideal). Response time equals turnaround time.")

    gantt_fig = build_gantt_chart(result)
    st.plotly_chart(gantt_fig, use_container_width=True)

    st.divider()
    st.subheader("Process Lifecycle Viewer") 

    if result.snapshots:
        max_tick = len(result.snapshots) - 1

        # streamlit sliders will end up crashing if the min_value equals the max_value (max_value = 0 edge case), so to prevent this we guard for 1 - tick runs
        if max_tick > 0:
            selected_tick = st.slider("Inspect Tick", min_value=0, max_value=max_tick, value=0)
        else:
            selected_tick = 0

        play_clicked = st.button("View Live")

        # single reusable slot so each tick replaces the last one instead of stacking down the page
        snapshot_box = st.empty()

        if play_clicked:
            for snap in result.snapshots:
                # opening Streamlit container (st.empty()) to place elements inside of it (will be indented)
                with snapshot_box.container():
                    show_snapshot(snap, result.processes)
                time.sleep(1.0 / speed)
        else:
            with snapshot_box.container():
                show_snapshot(result.snapshots[selected_tick], result.processes)

with tab2:
    st.info("Algorithm comparison pending")

with tab3:
    st.info("Per-process metrics table pending")