from flask import jsonify


def api_response(data=None, message="Success", status=200):
    payload = {"status": "success", "message": message, "data": data or {}}
    return jsonify(payload), status


def error_response(message, status=500, details=None):
    payload = {"status": "error", "message": message, "details": details or {}}
    return jsonify(payload), status
