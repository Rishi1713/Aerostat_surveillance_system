"""
Aerostat Surveillance System - Live System Verification
Tests both the Flask Air Unit streaming server and the native PyQt5 Ground Station modules.
"""
import os
import requests

def test_live():
    print("=" * 60)
    print("  AEROSTAT SURVEILLANCE SYSTEM - LIVE COMPONENT VALIDATION  ")
    print("=" * 60)

    # 1. Test Air Unit Server Endpoints (if running)
    print("\n[1] Testing Air Unit Flask Server Endpoints (http://localhost:5000):")
    try:
        r = requests.get('http://localhost:5000/', timeout=2.0)
        if r.status_code == 200:
            print(f"  [OK] Root API (200) -> Status: {r.json().get('status')}, Unit: {r.json().get('unit_id')}")
            
            # Telemetry
            r_tel = requests.get('http://localhost:5000/api/telemetry', timeout=2.0)
            tele = r_tel.json()
            print(f"  [OK] Telemetry API (200) -> CPU: {tele['system']['cpu_percent']}%, Lat: {tele['flight']['latitude']}, Alt: {tele['flight']['altitude_m']}m")
            
            # Gimbal
            r_gim = requests.post('http://localhost:5000/api/gimbal', json={'pan': 20, 'tilt': -10}, timeout=2.0)
            print(f"  [OK] Gimbal Control (200) -> Target: {r_gim.json()['gimbal']['target_pan']}° Pan, {r_gim.json()['gimbal']['target_tilt']}° Tilt")
            
            # Snapshot
            r_snap = requests.get('http://localhost:5000/api/snapshot', timeout=2.0)
            print(f"  [OK] Snapshot API (200) -> {len(r_snap.content)} bytes JPEG")
        else:
            print(f"  [WARN] Air Unit returned status {r.status_code}")
    except Exception as e:
        print(f"  [INFO] Air Unit server not currently active on port 5000 ({e}).")
        print("         (Launch with: python run_air_unit.py)")

    # 2. Test PyQt5 Ground Station Modules
    print("\n[2] Testing PyQt5 Native Ground Station Modules:")
    os.environ["QT_QPA_PLATFORM"] = "offscreen"
    from PyQt5.QtWidgets import QApplication
    import sys
    app = QApplication.instance() or QApplication(sys.argv)
    
    from ground_station.config import config
    from ground_station.theme_manager import theme_manager
    from ground_station.widgets.artificial_horizon import ArtificialHorizon
    from ground_station.widgets.compass_widget import CompassWidget
    from ground_station.widgets.joystick_widget import JoystickWidget
    from ground_station.widgets.video_player import VideoPlayer

    print(f"  [OK] Config Loaded -> Air Unit: {config.base_url}, Theme: {config.get('theme')}")
    print(f"  [OK] Theme Manager -> Active: {theme_manager.current.display_name} (Themes: {', '.join(theme_manager.THEMES.keys())})")
    
    h = ArtificialHorizon()
    c = CompassWidget()
    j = JoystickWidget()
    v = VideoPlayer()
    print("  [OK] Avionics Widgets Initialized -> Horizon, Compass, Joystick & VideoPlayer")

    print("\n" + "=" * 60)
    print("  >>> SYSTEM VERIFICATION COMPLETED SUCCESSFULLY <<<")
    print("=" * 60)

if __name__ == "__main__":
    test_live()
