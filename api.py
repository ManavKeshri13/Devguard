"""
api.py
------
Flask REST API — global pipeline + project-specific pipeline.

Global endpoints
----------------
GET  /api/health
GET  /api/scan
GET  /api/analyze
GET  /api/recommend
POST /api/fix           body: { confirmed: true, tools: [...] }

Project endpoints
-----------------
GET  /api/projects                      list registered projects
POST /api/projects                      body: { path: "..." }  add project
DELETE /api/projects/<id>               remove project
GET  /api/projects/<id>/recommend       scan vs project rules
POST /api/projects/<id>/fix            body: { confirmed: true, tools: [...] }

Project init helper
-------------------
POST /api/projects/init                 body: { path: "..." }  create starter devguard.json
"""

from flask import Flask, jsonify, request
from flask_cors import CORS
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))

from scanner.system_scan import run_scan
from analyzer.analyzer import analyze, load_rules
from ai_engine.recommender import generate_recommendations
from fixer.auto_fix import run_fixes
from projects.project_manager import (
    list_projects,
    add_project,
    remove_project,
    get_project,
    get_project_rules,
    init_project_config,
    export_snapshot,
)


def create_app() -> Flask:
    app = Flask(__name__)
    CORS(app)

    # ------------------------------------------------------------------ #
    # Helpers                                                              #
    # ------------------------------------------------------------------ #

    def _run_pipeline(rules: dict | None = None) -> dict:
        """Run scan → analyze → recommend with optional custom rules."""
        scan     = run_scan()
        analysis = analyze(scan, custom_rules=rules)
        recs     = generate_recommendations(analysis)
        return {"scan": scan, "analysis": analysis, "data": recs}

    # ------------------------------------------------------------------ #
    # Global health                                                        #
    # ------------------------------------------------------------------ #

    @app.route("/api/health")
    def health():
        return jsonify({"status": "ok", "service": "devguard-api"})

    # ------------------------------------------------------------------ #
    # Global scan / analyze / recommend                                    #
    # ------------------------------------------------------------------ #

    @app.route("/api/scan")
    def api_scan():
        try:
            return jsonify({"success": True, "data": run_scan()})
        except Exception as exc:
            return jsonify({"success": False, "error": str(exc)}), 500

    @app.route("/api/analyze")
    def api_analyze():
        try:
            scan = run_scan()
            analysis = analyze(scan)
            return jsonify({"success": True, "data": analysis, "scan": scan})
        except Exception as exc:
            return jsonify({"success": False, "error": str(exc)}), 500

    @app.route("/api/recommend")
    def api_recommend():
        try:
            result = _run_pipeline()
            return jsonify({"success": True, **result})
        except Exception as exc:
            return jsonify({"success": False, "error": str(exc)}), 500

    # ------------------------------------------------------------------ #
    # Global fix                                                           #
    # ------------------------------------------------------------------ #

    @app.route("/api/fix", methods=["POST"])
    def api_fix():
        body = request.get_json(silent=True) or {}
        if not body.get("confirmed"):
            return jsonify({"success": False,
                            "error": "Must send { confirmed: true } to execute fixes."}), 400
        requested_tools = body.get("tools")
        try:
            result = _run_pipeline()
            recs = result["data"]
            if requested_tools:
                recs = [r for r in recs if r["tool"] in requested_tools]
            results = run_fixes(recs, auto_approve=True)
            return jsonify({"success": True, "results": results})
        except Exception as exc:
            return jsonify({"success": False, "error": str(exc)}), 500

    # ------------------------------------------------------------------ #
    # Projects — CRUD                                                      #
    # ------------------------------------------------------------------ #

    @app.route("/api/projects", methods=["GET"])
    def api_list_projects():
        try:
            return jsonify({"success": True, "data": list_projects()})
        except Exception as exc:
            return jsonify({"success": False, "error": str(exc)}), 500

    @app.route("/api/projects", methods=["POST"])
    def api_add_project():
        body = request.get_json(silent=True) or {}
        path = body.get("path", "").strip()
        if not path:
            return jsonify({"success": False, "error": "Missing 'path' in request body."}), 400
        try:
            proj = add_project(path)
            return jsonify({"success": True, "data": proj})
        except FileNotFoundError as exc:
            return jsonify({"success": False, "error": str(exc)}), 404
        except Exception as exc:
            return jsonify({"success": False, "error": str(exc)}), 500

    @app.route("/api/projects/<project_id>", methods=["DELETE"])
    def api_remove_project(project_id):
        try:
            removed = remove_project(project_id)
            if not removed:
                return jsonify({"success": False, "error": "Project not found."}), 404
            return jsonify({"success": True})
        except Exception as exc:
            return jsonify({"success": False, "error": str(exc)}), 500

    # ------------------------------------------------------------------ #
    # Projects — scan against project rules                                #
    # ------------------------------------------------------------------ #

    @app.route("/api/projects/<project_id>/recommend", methods=["GET"])
    def api_project_recommend(project_id):
        try:
            proj = get_project(project_id)
            if not proj:
                return jsonify({"success": False, "error": "Project not found."}), 404
            rules = get_project_rules(project_id)
            result = _run_pipeline(rules=rules)
            return jsonify({"success": True, "project": proj, **result})
        except Exception as exc:
            return jsonify({"success": False, "error": str(exc)}), 500

    @app.route("/api/projects/<project_id>/fix", methods=["POST"])
    def api_project_fix(project_id):
        body = request.get_json(silent=True) or {}
        if not body.get("confirmed"):
            return jsonify({"success": False,
                            "error": "Must send { confirmed: true } to execute fixes."}), 400
        requested_tools = body.get("tools")
        try:
            proj = get_project(project_id)
            if not proj:
                return jsonify({"success": False, "error": "Project not found."}), 404
            rules = get_project_rules(project_id)
            result = _run_pipeline(rules=rules)
            recs = result["data"]
            if requested_tools:
                recs = [r for r in recs if r["tool"] in requested_tools]
            results = run_fixes(recs, auto_approve=True)
            return jsonify({"success": True, "results": results})
        except Exception as exc:
            return jsonify({"success": False, "error": str(exc)}), 500

    # ------------------------------------------------------------------ #
    # Project init helper — write a starter devguard.json                 #
    # ------------------------------------------------------------------ #

    @app.route("/api/projects/init", methods=["POST"])
    def api_init_project():
        body = request.get_json(silent=True) or {}
        path = body.get("path", "").strip()
        if not path:
            return jsonify({"success": False, "error": "Missing 'path' in request body."}), 400
        try:
            created = init_project_config(path)
            return jsonify({"success": True, "file": created})
        except FileExistsError as exc:
            return jsonify({"success": False, "error": str(exc)}), 409
        except Exception as exc:
            return jsonify({"success": False, "error": str(exc)}), 500

    # ------------------------------------------------------------------ #
    # Export — POST /api/export                                            #
    # Body: { "path": "...", "name": "...", "description": "...",         #
    #         "overwrite": false }                                         #
    # ------------------------------------------------------------------ #

    @app.route("/api/export", methods=["POST"])
    def api_export():
        body = request.get_json(silent=True) or {}
        path = body.get("path", "").strip()
        if not path:
            return jsonify({"success": False, "error": "Missing 'path' in request body."}), 400
        try:
            scan = run_scan()
            created = export_snapshot(
                scan_result=scan,
                folder_path=path,
                project_name=body.get("name", ""),
                project_description=body.get("description", ""),
                overwrite=body.get("overwrite", False),
            )
            return jsonify({
                "success": True,
                "file": created,
                "scan": scan,
                "message": (
                    f"Snapshot written to {created}. "
                    "Share devguard.json with your team."
                ),
            })
        except FileExistsError as exc:
            return jsonify({"success": False, "error": str(exc)}), 409
        except Exception as exc:
            return jsonify({"success": False, "error": str(exc)}), 500

    return app


if __name__ == "__main__":
    app = create_app()
    print("DevGuard API running on http://localhost:5000")
    app.run(debug=True, port=5000)
