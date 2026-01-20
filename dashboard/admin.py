import streamlit as st
import pandas as pd
import requests
import time
from datetime import date, datetime, timedelta
import altair as alt

API_URL = "http://127.0.0.1:8000"

st.set_page_config(page_title="Face Attendance Admin", layout="wide", page_icon="🔐")

import sys
import os
# Add parent dir to import client
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from client.attendance_taker import AttendanceClient

st.markdown("""
<style>
    /* --- GLOBAL LAYOUT --- */
    .block-container {
        max-width: 1280px;
        padding-top: 2rem;
        padding-bottom: 2rem;
    }
    
    /* Smooth Scroll (Lenis style) */
    html {
        scroll-behavior: smooth;
    }
    
    /* --- THEME BACKGROUND (Deep Space / Dark Mode) --- */
    .stApp {
        background-color: #0a0a0a;
        background-image: 
            radial-gradient(circle at 15% 50%, rgba(76, 29, 149, 0.15), transparent 25%), 
            radial-gradient(circle at 85% 30%, rgba(56, 189, 248, 0.15), transparent 25%);
        color: #ffffff;
    }

    /* --- TYPOGRAPHY --- */
    h1, h2, h3, h4 {
        font-family: 'Inter', system-ui, -apple-system, sans-serif !important;
        letter-spacing: -0.02em;
        color: white !important;
        text-shadow: 0 0 40px rgba(255,255,255,0.1);
    }
    
    p, label, span, div {
        color: #e2e8f0 !important;
    }

    /* --- LIQUID GLASS CARDS (Metrics & Forms) --- */
    div.stMetric, div.stForm, div[data-testid="stSidebar"] {
        background: rgba(255, 255, 255, 0.03) !important;
        backdrop-filter: blur(16px) saturate(1.8) !important;
        -webkit-backdrop-filter: blur(16px) saturate(1.8) !important;
        border: 1px solid rgba(255, 255, 255, 0.08) !important;
        border-radius: 20px !important;
        box-shadow: 0 4px 30px rgba(0, 0, 0, 0.1) !important;
        transition: transform 0.4s ease, box-shadow 0.4s ease, border-color 0.4s ease;
        overflow: hidden;
    }

    div.stMetric:hover, div.stForm:hover {
        transform: translateY(-5px) scale(1.01);
        box-shadow: 0 20px 40px rgba(0, 0, 0, 0.4) !important;
        border-color: rgba(255, 255, 255, 0.2);
    }
    
    /* Sidebar Specific */
    [data-testid="stSidebar"] {
        background-color: rgba(10, 10, 10, 0.8) !important;
        border-right: 1px solid rgba(255, 255, 255, 0.05);
    }

    /* --- LIQUID GLASS BUTTONS --- */
    .stButton > button {
        background: rgba(255, 255, 255, 0.05) !important;
        border: 1px solid rgba(255, 255, 255, 0.1) !important;
        color: white !important;
        border-radius: 12px !important;
        padding: 0.6rem 1.25rem !important;
        font-weight: 500 !important;
        letter-spacing: 0.5px !important;
        transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1) !important;
        backdrop-filter: blur(10px) !important;
        box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1), 0 2px 4px -1px rgba(0, 0, 0, 0.06) !important;
    }

    .stButton > button:hover {
        background: rgba(255, 255, 255, 0.1) !important;
        box-shadow: 0 0 20px rgba(255, 255, 255, 0.3) !important;
        transform: translateY(-2px);
        border-color: rgba(255, 255, 255, 0.3) !important;
    }
    
    /* Primary Action Buttons (Neon Glow) */
    .stButton > button:active {
        transform: translateY(0);
        box-shadow: inset 0 2px 4px 0 rgba(0, 0, 0, 0.06);
    }

    /* --- GLITCH HEADER EFFECT (Applied to Titles) --- */
    @keyframes glitch-anim {
        0% { clip-path: inset(50% 0 30% 0); transform: translate(-5px,0); }
        20% { clip-path: inset(10% 0 60% 0); transform: translate(5px,0); }
        40% { clip-path: inset(40% 0 10% 0); transform: translate(-5px,0); }
        60% { clip-path: inset(80% 0 5% 0); transform: translate(5px,0); }
        80% { clip-path: inset(10% 0 40% 0); transform: translate(-5px,0); }
        100% { clip-path: inset(50% 0 30% 0); transform: translate(0,0); }
    }
    
    h1:hover {
        animation: glitch-anim 0.3s cubic-bezier(.25, .46, .45, .94) both infinite;
        color: #00ffff !important;
        text-shadow: 2px 2px #ff00c1;
    }

    /* --- FADE IN ANIMATION --- */
    @keyframes fadeInUp {
        from { opacity: 0; transform: translateY(20px); }
        to { opacity: 1; transform: translateY(0); }
    }
    
    .element-container {
        animation: fadeInUp 0.8s cubic-bezier(0.2, 0.8, 0.2, 1) forwards;
    }

    /* --- DATAFRAME STYLING --- */
    [data-testid="stDataFrame"] {
        background: transparent !important;
        border: 1px solid rgba(255,255,255,0.1);
        border-radius: 10px;
        overflow: hidden;
    }
</style>
""", unsafe_allow_html=True)

st.title("🔐 Face Attendance HQ")

# ... [Keep helper functions like get_attendance unchanged] ...

# Function to fetch data
def get_attendance(start_date, end_date):
    # API currently supports filtering by exact date_str. 
    # For a range, we might need to filter client-side or upgrade API.
    # Let's fetch all and filter client side for now to keep API simple, 
    # dependent on data size. For now, fetch ALL is risky if huge data.
    # Let's add a robust query param to API later? 
    # Actually, let's just loop days or fetch all. Fetching all specific to "attendance" 
    # isn't optimized, but for this scale, client-side filtering is okay.
    
    # Actually, fetching by calling GET /attendance with no date returns ALL history?
    # Checking API implementation... YES.
    try:
        r = requests.get(f"{API_URL}/attendance")
        if r.status_code == 200:
            data = r.json()
            df = pd.DataFrame(data)
            if not df.empty:
                # Convert to datetime
                df['timestamp'] = pd.to_datetime(df['timestamp'])
                df['date'] = df['timestamp'].dt.date
                
                # Filter
                mask = (df['date'] >= start_date) & (df['date'] <= end_date)
                return df.loc[mask]
        return pd.DataFrame()
    except Exception as e:
        st.error(f"API Connection Error: {e}")
        return pd.DataFrame()

# Function to fast-check if backend is online
def is_backend_online():
    try:
        requests.get(f"{API_URL}/", timeout=1)
        return True
    except:
        return False

# Sidebar
with st.sidebar:
    st.markdown("## 🎛️ Control Panel")
    app_mode = st.radio("Navigation", ["🔴 Live Scanner", "Dashboard", "Attendance Log", "User Registry"])
    
    st.markdown("---")
    st.markdown("### 📅 Date Filter")
    # Date Range
    col1, col2 = st.columns(2)
    start_date = col1.date_input("Start", date.today() - timedelta(days=7))
    end_date = col2.date_input("End", date.today())
    
    st.markdown("---")
    if st.button("❌ Close App", type="secondary", use_container_width=True):
        import os, signal, sys
        try:
            # Unix-like shutdown of process group
            os.killpg(os.getpgid(os.getpid()), signal.SIGINT)
        except AttributeError:
            # Windows fallback
            os.kill(os.getpid(), signal.SIGTERM)
        except Exception:
            # Final fallback
            sys.exit(0)

    st.markdown("---")
    st.markdown("""
        <div style="text-align: center; color: #64748b; font-size: 0.8rem;">
            Developed by <b>Rashad Ahmed</b>
        </div>
    """, unsafe_allow_html=True)

# --- PAGE: LIVE SCANNER (Unified Client) ---
if app_mode == "🔴 Live Scanner":
    st.title("🔴 Live Attendance Scanner")
    st.markdown("The system is scanning for faces. Please look at the camera.")
    
    # Check Backend Status First
    if not is_backend_online():
        st.warning("⏳ Backend is starting up... Please wait (approx 2 mins).")
        progress_bar = st.progress(0)
        for i in range(100):
            time.sleep(1.2) # simulates ~2 min wait if it actually takes that long, but we break early if up
            progress_bar.progress(i + 1)
            if is_backend_online():
                progress_bar.progress(100)
                st.success("Backend Online!")
                time.sleep(0.5)
                st.rerun()
        st.error("Backend connection timed out. Please check if run.py is running.")
        st.stop()
    
    # Layout: Center the video and make it smaller (e.g. 60% width)
    c1, c2, c3 = st.columns([1, 2, 1])
    
    with c2:
        # Placeholder for video
        video_placeholder = st.empty()
        st.markdown("<br>", unsafe_allow_html=True)
    
    if "client_active" not in st.session_state:
        st.session_state.client_active = True

    if st.session_state.client_active:
        # Show Stop Button Only
        with c2:
            if st.button("⏹️ Stop Scanner", use_container_width=True, key="stop_main"):
                st.session_state.client_active = False
                st.rerun()

        try:
            # Initialize Client (Cached to avoid reloading models every rerun)
            if 'attendance_client' not in st.session_state:
                with st.spinner("Initializing AI Models..."):
                    st.session_state.attendance_client = AttendanceClient()
            
            # Run Loop
            client = st.session_state.attendance_client
            
            for frame in client.get_video_frame():
                video_placeholder.image(frame, channels="RGB", use_container_width=True)
                pass

        except Exception as e:
            st.error(f"Scanner Error: {e}")
            st.session_state.client_active = False
            st.rerun()
    else:
        # Show Start Button Only
        with c2:
            st.info("Scanner is stopped.")
            if st.button("▶️ Start Scanner", use_container_width=True, key="start_main"):
                st.session_state.client_active = True
                st.rerun()

else:
    # If not on Live Scanner page, ensure we deactivate state so it restarts fresh when we come back
    st.session_state.client_active = False

# --- PAGE: DASHBOARD ---
if app_mode == "Dashboard":
    st.header("📊 System Analytics")
    
    df = get_attendance(start_date, end_date)
    
    if not df.empty:
        # Metrics
        total_attendance = len(df)
        unique_users = df['user_id'].nunique()
        avg_confidence = df['confidence'].mean()
        
        m1, m2, m3 = st.columns(3)
        m1.metric("Total Visits", total_attendance)
        m2.metric("Unique People", unique_users)
        m3.metric("Avg. Confidence", f"{avg_confidence:.2%}")
        
        st.markdown("### 📈 Attendance Trends")
        
        # Daily Count
        daily_counts = df.groupby('date_str').size().reset_index(name='count')
        
        chart = alt.Chart(daily_counts).mark_bar().encode(
            x=alt.X('date_str', title='Date'),
            y=alt.Y('count', title='Attendance Count'),
            color=alt.value("#4c78a8"),
            tooltip=['date_str', 'count']
        ).properties(height=300)
        
        st.altair_chart(chart, use_container_width=True)
        
        st.markdown("### 🕒 Peak Hours")
        df['hour'] = df['timestamp'].dt.hour
        hourly_counts = df.groupby('hour').size().reset_index(name='count')
        
        chart_line = alt.Chart(hourly_counts).mark_line(point=True).encode(
            x=alt.X('hour', title='Hour of Day'),
            y=alt.Y('count', title='Visits'),
            tooltip=['hour', 'count']
        ).properties(height=300)
        
        st.altair_chart(chart_line, use_container_width=True)
        
    else:
        st.info("No data found for the selected date range.")

# --- PAGE: ATTENDANCE LOG ---
elif app_mode == "Attendance Log":
    st.header("📝 Attendance Records")
    
    df = get_attendance(start_date, end_date)
    
    if not df.empty:
        # Filtering
        user_list = ["All"] + list(df['name'].unique())
        selected_user = st.selectbox("Filter by User", user_list)
        
        if selected_user != "All":
            df = df[df['name'] == selected_user]
            
        st.dataframe(df[['name', 'timestamp', 'status', 'confidence', 'liveness_score']].sort_values(by='timestamp', ascending=False), use_container_width=True)
        
        # Export
        csv = df.to_csv(index=False).encode('utf-8')
        st.download_button("📥 Download CSV", csv, "attendance_report.csv", "text/csv")
    else:
        st.info("No records found.")

# --- PAGE: USER REGISTRY ---
elif app_mode == "User Registry":
    st.header("👥 Team Members")
    
    tabs = st.tabs(["View Users", "Register New"])
    
    with tabs[0]:
        try:
            r = requests.get(f"{API_URL}/users")
            if r.status_code == 200:
                users = r.json()
                if users:
                    cols = st.columns(3)
                    for i, user in enumerate(users):
                        with cols[i % 3]:
                            with st.container():
                                st.markdown(f"""
                                <div style="background:rgba(255,255,255,0.05); border-radius:15px; padding:15px; margin-bottom:15px; text-align:center;">
                                    <h3 style="margin:0;">{user['name']}</h3>
                                    <p style="color:#94a3b8; font-size:0.8rem; margin:5px 0;">{user['_id']}</p>
                                </div>
                                """, unsafe_allow_html=True)
                                
                                if st.button("🗑️ Delete User", key=f"del_{user['_id']}", type="secondary"):
                                    try:
                                        del_r = requests.delete(f"{API_URL}/users/{user['_id']}")
                                        if del_r.status_code == 200:
                                            st.success("Deleted!")
                                            time.sleep(0.5)
                                            st.rerun()
                                    except: st.error("Failed to delete")
                else:
                    st.info("No users registered yet.")
        except Exception as e:
            st.error(f"Backend offline: {e}")
            
    with tabs[1]:
        st.subheader("Onboard New Personnel")
        with st.form("reg_form", clear_on_submit=True):
            name = st.text_input("Full Name")
            photo = st.file_uploader("Face Photo", type=['jpg', 'png', 'jpeg'])
            
            submitted = st.form_submit_button("Register User")
            
            if submitted:
                if not name or not photo:
                    st.error("Please provide both Name and Photo.")
                else:
                    with st.spinner("Processing face embedding..."):
                        try:
                            # Send to API
                            files = {"file": photo.getvalue()}
                            params = {"name": name}
                            r = requests.post(f"{API_URL}/users/register", params=params, files={"file": photo.getvalue()})
                            
                            if r.status_code == 200:
                                st.success(f"Successfully registered **{name}**! ✅")
                                time.sleep(1)
                                st.rerun()
                            else:
                                st.error(f"Failed: {r.json().get('detail', 'Failed')}")
                        except Exception as e:
                            st.error(f"Error: {e}")
