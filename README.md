# Zomato-style Scheduling System

A production-quality Scheduling System implemented in Python, designed to assign non-overlapping time slots to delivery riders, customers, or general appointments.

## Problem Statement & Approach

The challenge is to maximize the number of served requests given limited resource windows while honoring strict constraints: no overlaps, fulfilling the targeted duration, and applying user precedence.

### Algorithm (Greedy Heuristic)
This problem conceptually maps to a variant of the **Interval Scheduling (Activity Selection) problem**. 
We implemented a Greedy constraint satisfaction model:
1. **Sort by Priority:** VIP users are scheduled first.
2. **Sort by Deadline (Earliest End Time):** We attempt to slot tasks that have earliest completion deadlines relative to their requested windows.
3. **Earliest-First Packing:** We sequentially fit each request at the *earliest possible gap* to pack the timeline tightly and preserve as much contiguous free space as possible.

This wait-time minimization is heavily optimized over linear bounded lists and guarantees near-optimal utility performance.
- **Time Complexity:** $O(N \log N)$ (for sorting requests) + $O(N \cdot K)$ where $K$ is scheduled slots for placing. Worst case runs in $O(N^2)$ efficiently without complex Interval Tree overheads.
- **Space Complexity:** $O(N)$ for capturing tracking references.

## Features
- **Conflict Handling:** Automatically detects gaps and gracefully bounces unfeasible overlaps.
- **Priority Rules:** Handles `VIP` classification overrides effectively.
- **Rescheduling & Cancellation:** In-built lifecycle handlers.
- **Metric Extraction:** Computes real-time system and utilization percentages.
- **Interactive UI:** Features a Notebook layout combined with an automated Streamlit generator `app.py`.

## Example Usage

```python
# Create Engine active from 09:00 (540 mins) to 21:00 (1260 mins)
scheduler = Scheduler(op_start=540, op_end=1260)

# Stage requests
req = Request("Varshil", start_time=540, end_time=600, duration=30, is_vip=True)
scheduler.add_request(req)

# Build state
scheduler.build_schedule()
print(scheduler.get_metrics())
```

## Setup & Running Locally

1. Install requirements:
```bash
pip install nbformat jupyter streamlit pandas
```

2. Open the comprehensive notebook:
```bash
jupyter notebook Scheduling_System.ipynb
```

3. Launch the visual Web Interface:
Run the very last cell in the Notebook. It will automatically generate an `app.py` script.
Then start it from your terminal:
```bash
streamlit run app.py
```
