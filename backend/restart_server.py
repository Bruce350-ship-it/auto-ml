#!/usr/bin/env python
"""
Restart script for the backend server.
This will kill the existing uvicorn process and start a new one.
"""
import os
import sys
import subprocess
import psutil
import time

def kill_uvicorn_processes():
    """Kill all running uvicorn processes"""
    killed = False
    for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
        try:
            # Check if it's uvicorn or python running uvicorn
            if proc.info['name'] in ['uvicorn.exe', 'uvicorn']:
                print(f"Killing uvicorn process {proc.info['pid']}...")
                proc.kill()
                killed = True
            elif proc.info['name'] in ['python.exe', 'python']:
                cmdline = proc.info.get('cmdline', [])
                if cmdline and any('uvicorn' in str(arg) for arg in cmdline):
                    print(f"Killing python/uvicorn process {proc.info['pid']}...")
                    proc.kill()
                    killed = True
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
            pass
    
    if killed:
        print("Waiting for processes to terminate...")
        time.sleep(2)
    else:
        print("No uvicorn processes found running.")
    
    return killed

if __name__ == "__main__":
    print("=" * 60)
    print("Backend Server Restart Script")
    print("=" * 60)
    
    # Kill existing processes
    kill_uvicorn_processes()
    
    # Start new server
    print("\nStarting new uvicorn server...")
    print("Command: uvicorn main:app --reload --host 0.0.0.0 --port 8000")
    print("\nPress Ctrl+C to stop the server\n")
    print("=" * 60)
    
    try:
        # Start uvicorn
        subprocess.run([
            sys.executable, "-m", "uvicorn",
            "main:app",
            "--reload",
            "--host", "0.0.0.0",
            "--port", "8000"
        ], cwd=os.path.dirname(__file__))
    except KeyboardInterrupt:
        print("\n\nServer stopped by user.")
