import streamlit as st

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

# using mock data (Demo mode) for now until engine.py is ready and we are connecting the other files and merging to main
st.caption(f"Mock Data (settings selected: {algorithm}, {num_cores} cores, {workload}, {num_tasks} tasks)")
result = get_mock_result(algorithm)

tab1, tab2, tab3 = st.tabs(["Simulator", "Compare Alogirthms", "Process Details"])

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

with tab2:
    st.info("Algorithm comparison pending")

with tab3:
    st.info("Per-process metrics table pending")