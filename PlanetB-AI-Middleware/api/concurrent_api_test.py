import json
import time
import threading
import urllib.request
import urllib.error

BASE_URL = "http://127.0.0.1:8000"

def request(endpoint, data=None):
    body = None

    if data is not None:
        body = json.dumps(data).encode("utf-8")

    req = urllib.request.Request(
        BASE_URL + endpoint,
        data=body,
        headers={"Content-Type": "application/json"}
    )

    try:
        with urllib.request.urlopen(req, timeout=180) as response:
            return response.status, json.loads(response.read())

    except urllib.error.HTTPError as error:
        return error.code, json.loads(error.read())

results = {}

def run_scan():
    print("\nStarting map scan request...", flush=True)

    start = time.perf_counter()

    code, response = request("/map/scan", {
        "start_x": 919,
        "start_y": 469,
        "end_x": 1019,
        "end_y": 569,
        "step": 25,
        "check_interval": 10
    })

    results["scan"] = {
        "code": code,
        "response": response,
        "duration": time.perf_counter() - start
    }

    print("\nScan response:", results["scan"], flush=True)

def run_action():
    print("\nStarting camera action request...", flush=True)

    start = time.perf_counter()

    code, response = request("/action", {
        "action": "press_key",
        "key": "w"
    })

    results["action"] = {
        "code": code,
        "response": response,
        "duration": time.perf_counter() - start
    }

    print("\nAction response:", results["action"], flush=True)

if __name__ == "__main__":

    print("========== CONCURRENT API TEST ==========")

    scan_thread = threading.Thread(target=run_scan)
    scan_thread.start()

    print("\nWaiting 20 seconds before camera request...")
    time.sleep(20)

    if not scan_thread.is_alive():
       print("TEST INCONCLUSIVE: Scan already completed!")
       exit(1)

    action_thread = threading.Thread(target=run_action)
    action_thread.start()

    scan_thread.join()
    action_thread.join()

    print("\n========== TEST RESULTS ==========")

    for name, result in results.items():
        print(f"\n{name.upper()}:")
        print("HTTP status:", result["code"])
        print("Duration:", round(result["duration"], 2), "seconds")
        print("Response:", result["response"])

    print("\n========== FINAL SCREEN MODEL ==========")

    code, status = request("/map/status")
    print("HTTP status:", code)
    print(status)

    print("\n========== FINAL TILE ACCESS ==========")

    code, response = request("/map/tiles")
    print("HTTP status:", code)
    print(response)