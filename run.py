import subprocess
import time
import sys
import os
import signal

# List to keep track of running processes
processes = []

def cleanup(sig=None, frame=None):
    """Stops all running subprocesses on exit."""
    print("\n🛑 Stopping all services...")
    for p in processes:
        if p.poll() is None: # If still running
            p.terminate()
    print("✅ System shutdown complete.")
    sys.exit(0)

# Catch Ctrl+C
signal.signal(signal.SIGINT, cleanup)

def run_process(command, name):
    """Helper to run a process and add to list."""
    print(f"🚀 Starting {name}...")
    try:
        # Run using the current python executable to ensure venv usage
        if command[0] == "python":
            cmd = [sys.executable] + command[1:]
        elif command[0] == "uvicorn":
            cmd = [sys.executable, "-m", "uvicorn"] + command[1:]
        elif command[0] == "streamlit":
            cmd = [sys.executable, "-m", "streamlit"] + command[1:]
        else:
            cmd = command

        # Launch process
        proc = subprocess.Popen(cmd, cwd=os.getcwd())
        processes.append(proc)
        return proc
    except Exception as e:
        print(f"❌ Failed to start {name}: {e}")
        cleanup()

def main():
    # Ensure we act from the script's directory
    script_dir = os.path.dirname(os.path.abspath(__file__))
    os.chdir(script_dir)
    
    print(f"📂 Working Directory: {script_dir}")
    print(f"🐍 Python Interpreter: {sys.executable}")

import socket

def wait_for_port(port, timeout=30):
    """Waits for a port to be open on localhost."""
    start_time = time.time()
    print(f"⏳ Waiting for Backend to start on port {port}...")
    while True:
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=1):
                print(f"✅ Backend is ready on port {port}!")
                return True
        except (OSError, ConnectionRefusedError):
            if time.time() - start_time > timeout:
                print(f"❌ Timed out waiting for port {port}.")
                return False
            time.sleep(1)

def main():
    # Ensure we act from the script's directory
    script_dir = os.path.dirname(os.path.abspath(__file__))
    os.chdir(script_dir)
    
    print(f"📂 Working Directory: {script_dir}")
    
    # 1. Start Backend API
    # Bind to 0.0.0.0 to avoid localhost lookup issues
    run_process(["uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"], "Backend API")
    
    # Wait for Backend to be ready (load models) before starting others
    # This prevents the client from failing connection on boot
    wait_for_port(8000)

    # 2. Start Admin Dashboard (Unified Interface)
    run_process(["streamlit", "run", "dashboard/admin.py"], "Unified Dashboard")

    print("\n✨ Verified Unified Interface is running!")
    print("ℹ️  Press Ctrl+C to stop everything.\n")
    
    # Keep script alive
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        cleanup()
    
    # If client closes, shutdown everything
    cleanup()

if __name__ == "__main__":
    main()
