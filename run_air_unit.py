"""
Aerostat Surveillance System - Air Unit Launcher
Runs the Flask edge server for video streaming, tactical HUD rendering, gimbal servo control, and telemetry.
"""
import sys
import os
import socket

# Ensure root workspace is in sys.path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from air_unit.config import SERVER_HOST, SERVER_PORT, AIR_UNIT_ID, CALLSIGN
from air_unit.app import run_server

def get_local_ip():
    """Retrieve local LAN IP address of this machine."""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"

if __name__ == "__main__":
    local_ip = get_local_ip()
    print("=" * 65)
    print("       AEROSTAT SURVEILLANCE SYSTEM - AIR UNIT PAYLOAD       ")
    print("=" * 65)
    print(f"  [+] UNIT ID    : {AIR_UNIT_ID}")
    print(f"  [+] CALLSIGN   : {CALLSIGN}")
    print(f"  [+] LOCAL IP   : {local_ip}")
    print(f"  [+] PORT       : {SERVER_PORT}")
    print(f"  [+] STREAM URL : http://{local_ip}:{SERVER_PORT}/video_feed")
    print(f"  [+] STATUS API : http://{local_ip}:{SERVER_PORT}/api/telemetry")
    print("-" * 65)
    print("  Connect your Ground Control Station laptop to the above IP.")
    print("  Press Ctrl+C to terminate.")
    print("=" * 65)
    
    run_server(host=SERVER_HOST, port=SERVER_PORT)
