import streamlit as st
import pandas as pd
from dataclasses import dataclass
from typing import List, Optional
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@dataclass
class Request:
    user_id: str
    start_time: int
    end_time: int
    duration: int
    is_vip: bool = False

@dataclass
class TimeSlot:
    request: Request
    start_time: int
    end_time: int

def time_to_minutes(time_str: str) -> int:
    try:
        hours, minutes = map(int, time_str.strip().split(":"))
        if not (0 <= hours <= 23 and 0 <= minutes <= 59):
            raise ValueError("Invalid time bounds")
        return hours * 60 + minutes
    except (ValueError, TypeError):
        raise ValueError(f"Invalid time format: {time_str}. Use HH:MM in 24-hour format.")

def minutes_to_time(minutes: int) -> str:
    hours = (minutes // 60) % 24
    mins = minutes % 60
    return f"{hours:02d}:{mins:02d}"

class Scheduler:
    def __init__(self, op_start: int, op_end: int):
        if op_start >= op_end:
            raise ValueError("Operating start time must be before end time.")
        self.op_start = op_start
        self.op_end = op_end
        self.all_requests: List[Request] = []
        self.schedule: List[TimeSlot] = []
        self.rejected: List[Request] = []

    def add_request(self, request: Request) -> None:
        self.all_requests.append(request)

    def cancel_request(self, user_id: str) -> bool:
        initial_len = len(self.all_requests)
        self.all_requests = [r for r in self.all_requests if r.user_id != user_id]
        return len(self.all_requests) < initial_len

    def build_schedule(self) -> None:
        self.schedule.clear()
        self.rejected.clear()
        
        sorted_requests = sorted(
            self.all_requests,
            key=lambda r: (-1 if r.is_vip else 0, r.end_time)
        )
        
        for req in sorted_requests:
            slot = self._find_available_slot(req)
            if slot:
                self.schedule.append(slot)
                self.schedule.sort(key=lambda s: s.start_time)
            else:
                self.rejected.append(req)

    def _find_available_slot(self, req: Request) -> Optional[TimeSlot]:
        start_bound = max(req.start_time, self.op_start)
        end_bound = min(req.end_time, self.op_end)
        
        if end_bound - start_bound < req.duration:
            return None
            
        current_time = start_bound
        
        for slot in self.schedule:
            if slot.end_time <= current_time:
                continue
                
            gap = slot.start_time - current_time
            if gap >= req.duration:
                if current_time + req.duration <= end_bound:
                    return TimeSlot(req, current_time, current_time + req.duration)
            
            current_time = max(current_time, slot.end_time)
            if current_time + req.duration > end_bound:
                return None

        if end_bound - current_time >= req.duration:
            return TimeSlot(req, current_time, current_time + req.duration)
            
        return None

    def get_metrics(self) -> dict:
        total = len(self.all_requests)
        accepted = len(self.schedule)
        total_sys_mins = self.op_end - self.op_start
        total_used_mins = sum(s.end_time - s.start_time for s in self.schedule)
        
        return {
            "total_requests": total,
            "accepted_requests": accepted,
            "rejected_requests": len(self.rejected),
            "acceptance_rate_pct": round((accepted / total) * 100, 2) if total > 0 else 0.0,
            "system_utilization_pct": round((total_used_mins / total_sys_mins) * 100, 2) if total_sys_mins > 0 else 0.0
        }

# --- STREAMLIT UI CODE ---
st.set_page_config(page_title="Zomato-style Scheduling System", layout="wide")
st.title("Zomato-style Delivery Scheduling System")

st.markdown('''
This application schedules delivery slots dynamically based on a greedy heuristic 
prioritizing VIP requests, followed by the tightest deadlines to maximize utilization.
''')

# Initializer
if 'scheduler' not in st.session_state:
    st.session_state.scheduler = Scheduler(540, 1260) # 9 AM to 9 PM

with st.sidebar:
    st.header("Add a Request")
    user_id = st.text_input("Delivery ID or User Name")
    start_time_str = st.text_input("Start Time (HH:MM)", value="09:00")
    end_time_str = st.text_input("End Time (HH:MM)", value="10:00")
    duration = st.number_input("Duration (minutes)", min_value=5, max_value=720, value=30)
    is_vip = st.checkbox("VIP Priority")
    
    if st.button("Submit Request"):
        try:
            start_mins = time_to_minutes(start_time_str)
            end_mins = time_to_minutes(end_time_str)
            req = Request(user_id, start_mins, end_mins, duration, is_vip)
            st.session_state.scheduler.add_request(req)
            st.session_state.scheduler.build_schedule()
            st.success(f"Request for {user_id} staged and schedule rebuilt!")
        except Exception as e:
            st.error(f"Error: {e}")

    st.markdown("---")
    if st.button("Clear All Schedule Data"):
        st.session_state.scheduler = Scheduler(540, 1260)
        st.rerun()

st.header("Assigned Schedule")
scheduler = st.session_state.scheduler

if scheduler.schedule:
    data = []
    for slot in scheduler.schedule:
        data.append({
            "User": slot.request.user_id,
            "VIP": '⭐' if slot.request.is_vip else '',
            "Start": minutes_to_time(slot.start_time),
            "End": minutes_to_time(slot.end_time),
            "Duration (mins)": slot.request.duration
        })
    df = pd.DataFrame(data)
    st.dataframe(df, use_container_width=True)
else:
    st.info("No active schedules yet.")

col1, col2 = st.columns(2)
with col1:
    st.subheader("Rejected Requests")
    if scheduler.rejected:
        rej_data = []
        for r in scheduler.rejected:
            rej_data.append({
                "User": r.user_id,
                "VIP": r.is_vip,
                "Requested Window": f"{minutes_to_time(r.start_time)} - {minutes_to_time(r.end_time)}",
                "Duration": r.duration
            })
        st.table(pd.DataFrame(rej_data))
    else:
        st.success("No rejected requests!")

with col2:
    st.subheader("Metrics Dashboard")
    metrics = scheduler.get_metrics()
    st.metric("Total Requests", metrics["total_requests"])
    st.metric("Accepted", metrics["accepted_requests"], f"{metrics['acceptance_rate_pct']}% Rate", delta_color="off")
    st.metric("System Utilization", f"{metrics['system_utilization_pct']}%")
