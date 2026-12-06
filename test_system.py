"""
Comprehensive SIH26191 Verification Test Suite
"""

import urllib.request
import json

def run_tests():
    tests = [
        ('Root Health Check', 'http://127.0.0.1:8000/'),
        ('Dashboard Summary', 'http://127.0.0.1:8000/api/dashboard'),
        ('Locations List (45 Hubs)', 'http://127.0.0.1:8000/api/locations'),
        ('Location Detail (LOC-UK-001)', 'http://127.0.0.1:8000/api/locations/LOC-UK-001'),
        ('River Network GIS GeoJSON', 'http://127.0.0.1:8000/api/locations/gis/rivers'),
        ('Risk Model Factors & Meta', 'http://127.0.0.1:8000/api/risk/factors'),
        ('Shelter Carrying Capacity', 'http://127.0.0.1:8000/api/shelters/capacity'),
        ('Active Alerts Stream', 'http://127.0.0.1:8000/api/alerts'),
        ('GLOF Lakes Inventory', 'http://127.0.0.1:8000/api/glof/lakes'),
        ('Frontend Vite Server', 'http://127.0.0.1:5173/')
    ]

    passed = 0
    print("=" * 70)
    print("SIH26191 AUTOMATED PROTOTYPE VERIFICATION")
    print("=" * 70)

    for name, url in tests:
        try:
            req = urllib.request.Request(url)
            with urllib.request.urlopen(req, timeout=5) as res:
                if res.status == 200:
                    print(f"[PASS] {name:32s} -> HTTP 200 OK")
                    passed += 1
                else:
                    print(f"[FAIL] {name:32s} -> HTTP {res.status}")
        except Exception as e:
            print(f"[ERROR] {name:32s} -> {e}")

    print("-" * 70)
    print("TESTING POST ENDPOINTS:")

    # 1. Custom Risk Predict
    try:
        predict_payload = json.dumps({
            'rainfall': 260.0,
            'river_level': 6.5,
            'slope': 38.0,
            'distance_to_river': 0.2,
            'historical_flood_count': 6,
            'historical_landslide_count': 5,
            'elevation': 1200.0,
            'soil_saturation_index': 0.92,
            'population': 4500,
            'road_access': 'Cut-off Risk'
        }).encode('utf-8')
        req = urllib.request.Request(
            'http://127.0.0.1:8000/api/risk/predict',
            data=predict_payload,
            headers={'Content-Type': 'application/json'}
        )
        with urllib.request.urlopen(req) as res:
            data = json.loads(res.read())
            print(f"[PASS] POST /api/risk/predict           -> Score: {data.get('risk_score')}/100 | Tier: {data.get('risk_level')} | {data.get('relocation_priority_label')}")
            passed += 1
    except Exception as e:
        print(f"[ERROR] POST /api/risk/predict -> {e}")

    # 2. What-If Simulation
    try:
        sim_payload = json.dumps({
            'rainfall_delta_pct': 40.0,
            'river_level_delta_m': 2.0,
            'apply_to_all': True
        }).encode('utf-8')
        req = urllib.request.Request(
            'http://127.0.0.1:8000/api/simulate',
            data=sim_payload,
            headers={'Content-Type': 'application/json'}
        )
        with urllib.request.urlopen(req) as res:
            data = json.loads(res.read())
            summary = data.get('summary', {})
            print(f"[PASS] POST /api/simulate               -> Base Avg: {summary.get('baseline_avg_risk')} -> Sim Avg: {summary.get('simulated_avg_risk')} (+{round(summary.get('simulated_avg_risk')-summary.get('baseline_avg_risk'), 1)} pts)")
            print(f"       Critical Red Zones Delta:        +{summary.get('critical_zones_delta')} Habitations")
            print(f"       Additional Population at Risk:   +{summary.get('population_at_critical_risk_delta')} citizens")
            passed += 1
    except Exception as e:
        print(f"[ERROR] POST /api/simulate -> {e}")

    print("=" * 70)
    total_tests = len(tests) + 2
    print(f"SMOKE CHECK RESULT: {passed}/{total_tests} checks passed")
    print("=" * 70)
    if passed != total_tests:
        raise SystemExit(1)

if __name__ == "__main__":
    run_tests()
