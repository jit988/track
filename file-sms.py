import time
import psutil
import subprocess
import json
import logging
import platform
import os
import socket
from datetime import datetime
import pyperclip

# Configure Logging to a hidden directory
LOG_DIR = os.path.join(os.path.expanduser("~"), ".tracking_agent")
if not os.path.isdir(LOG_DIR):
    os.makedirs(LOG_DIR)

logging.basicConfig(
    filename=os.path.join(LOG_DIR, "activity_log.json"),
    level=logging.INFO,
    format='%(message)s',
    filemode='a'
)

def get_active_window():
    """Get the title of the currently active window (OS-specific)."""
    try:
        if platform.system() == "Windows":
            return subprocess.check_output(
                ["powershell", "-Command", 
                 "Add-Type -AssemblyName System.Windows.Forms; [System.Windows.Forms.Form]::GetActiveWindow().Text"]
            ).decode().strip()
        elif platform.system() == "Darwin": # macOS
            return subprocess.check_output(
                ["osascript", "-e", 
                 "tell application \"System Events\" to get name of first process whose frontmost is true"]
            ).decode().strip()
        else: # Linux
            return subprocess.check_output(["xdotool", "getactivewindow", "getwindowname"]).decode().strip()
    except Exception:
        return "Unknown Window"

def get_clipboard():
    """Capture clipboard content."""
    try:
        return pyperclip.paste()
    except Exception:
        return ""

def get_network_connections():
    """Get active TCP/UDP connections."""
    conns = psutil.net_connections(kind='inet')
    return [
        {
            "fd": c.fd,
            "laddr": str(c.laddr),
            "raddr": str(c.raddr),
            "status": c.status,
            "pid": c.pid
        } for c in conns if c.status == 'ESTABLISHED'
    ]

def get_process_list():
    """Get running process names and PIDs."""
    return [
        {"pid": p.pid, "name": p.name(), "cpu": p.cpu_percent()} 
        for p in psutil.process_iter(['pid', 'name', 'cpu_percent'])
    ]

def get_system_metrics():
    """Get basic system resource usage."""
    return {
        "cpu_percent": psutil.cpu_percent(interval=0.1),
        "mem_percent": psutil.virtual_memory().percent,
        "disk_percent": psutil.disk_usage('/').percent
    }

def log_event(event_type, data):
    """Serialize and log an event."""
    event = {
        "timestamp": datetime.now().isoformat(),
        "type": event_type,
        "data": data
    }
    logging.info(json.dumps(event))

def main():
    interval = 5  # Seconds between polls
    print(f"Tracking agent started. Interval: {interval}s. Logs: {LOG_DIR}")
    
    while True:
        try:
            # Capture state
            active_win = get_active_window()
            clip = get_clipboard()
            conns = get_network_connections()
            procs = get_process_list()
            metrics = get_system_metrics()

            # Log if there's significant change or activity
            if clip:
                log_event("clipboard", clip)
            if active_win != "Unknown Window":
                log_event("active_window", active_win)
            
            log_event("network", conns)
            log_event("processes", procs)
            log_event("system", metrics)

            time.sleep(interval)
        except KeyboardInterrupt:
            print("Agent stopped.")
            break
        except Exception as e:
            log_event("error", str(e))

if __name__ == "__main__":
    main()