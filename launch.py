"""Local launcher: reuse this app if running; otherwise open a free local port."""
import json
from pathlib import Path
import socket
import subprocess
import sys
import time
import urllib.request
import webbrowser

ROOT = Path(__file__).resolve().parent
STATE = ROOT / ".launcher.json"


def healthy(url):
    try:
        # Ignore system HTTP proxy for the local health probe.
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with opener.open(url + "/_stcore/health", timeout=1) as response:
            return response.status == 200 and response.read().strip() == b"ok"
    except Exception:
        return False


def main():
    if STATE.exists():
        try:
            state = json.loads(STATE.read_text())
            url = "http://127.0.0.1:" + str(int(state["port"]))
            if healthy(url):
                webbrowser.open(url)
                print("已打开正在运行的界面：" + url)
                return 0
        except (ValueError, KeyError, OSError):
            pass
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    url = f"http://127.0.0.1:{port}"
    process = subprocess.Popen([
        sys.executable, "-m", "streamlit", "run", str(ROOT / "app.py"),
        "--server.address", "127.0.0.1", "--server.port", str(port),
        "--server.headless", "true", "--browser.gatherUsageStats", "false",
    ], cwd=ROOT)
    STATE.write_text(json.dumps({"port": port, "pid": process.pid}))
    try:
        for _ in range(60):
            if process.poll() is not None:
                return process.returncode or 1
            if healthy(url):
                webbrowser.open(url)
                print(f"界面已启动：{url}\n保持此终端窗口打开。按 Ctrl+C 停止服务。", flush=True)
                break
            time.sleep(0.5)
        else:
            print("启动超过 30 秒，请查看终端日志。", flush=True)
        return process.wait()
    except KeyboardInterrupt:
        process.terminate()
        process.wait(timeout=10)
        return 0
    finally:
        if process.poll() is None:
            process.terminate()
        try:
            if json.loads(STATE.read_text()).get("pid") == process.pid:
                STATE.unlink()
        except (OSError, ValueError):
            pass


if __name__ == "__main__":
    raise SystemExit(main())
