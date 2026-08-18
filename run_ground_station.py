"""
Aerostat Surveillance System - Ground Control Station (GCS) Launcher
Launches the native PyQt5 Tactical Aerospace Command & Control application.
"""
import sys
import os

# Ensure project root is in sys.path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from ground_station.app import main

if __name__ == "__main__":
    print("=" * 65)
    print("    AEROSTAT SURVEILLANCE SYSTEM - GROUND CONTROL STATION     ")
    print("              Native PyQt5 Aerospace C2 Interface             ")
    print("=" * 65)
    print("  [+] Subsystems: Telemetry, Video Receiver, Gimbal PWM Client")
    print("  [+] Themes    : Dark Ops, Field Daylight, NVG, Thermal, Cyber")
    print("-" * 65)
    print("  Launching GCS Application...")
    print("=" * 65)
    
    main()
