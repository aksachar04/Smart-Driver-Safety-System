"""Flask entry point - AI-Based Smart Driver Safety and Fatigue Monitoring System."""
from flask import Flask, Response, jsonify, render_template, request

from utils.monitor import DriverMonitor

app = Flask(__name__)
monitor = DriverMonitor()


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/video_feed")
def video_feed():
    return Response(monitor.stream(), mimetype="multipart/x-mixed-replace; boundary=frame")


@app.route("/api/state")
def api_state():
    return jsonify(monitor.get_state())


@app.route("/api/reset", methods=["POST"])
def api_reset():
    monitor.reset_session()
    return jsonify(ok=True)


@app.route("/api/mute", methods=["POST"])
def api_mute():
    muted = bool((request.get_json(silent=True) or {}).get("muted", not monitor.alarm.muted))
    monitor.alarm.set_muted(muted)
    return jsonify(muted=monitor.alarm.muted)


if __name__ == "__main__":
    monitor.start()
    # threaded=True so the MJPEG stream and the JSON API can be served simultaneously
    app.run(host="127.0.0.1", port=5000, debug=False, threaded=True)
