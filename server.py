#!/usr/bin/env python3
"""
AI Approval Deck — Lightweight local approval server for Antigravity & Codex hooks.
Zero external dependencies (Python 3 stdlib only).
"""

import ctypes
import json
import os
import ssl
import sys
import threading
import time
import uuid
from datetime import datetime
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

HOST = os.environ.get("APPROVAL_DECK_HOST", "0.0.0.0")
PORT = int(os.environ.get("APPROVAL_DECK_PORT", "8768"))
HTTPS_PORT = int(os.environ.get("APPROVAL_DECK_HTTPS_PORT", "8769"))
CLIENT_ACTIVE_WINDOW_SEC = float(os.environ.get("APPROVAL_DECK_ACTIVE_WINDOW", "8"))
DECISION_TIMEOUT_SEC = float(os.environ.get("APPROVAL_DECK_TIMEOUT", "90"))
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
INDEX_HTML_PATH = os.path.join(BASE_DIR, "index.html")
TRACKPAD_HTML_PATH = os.path.join(BASE_DIR, "trackpad.html")
CERT_PATH = os.path.join(BASE_DIR, "cert.pem")
KEY_PATH = os.path.join(BASE_DIR, "key.pem")
ALLOWLIST_PATH = os.path.join(BASE_DIR, "allowlist.json")


class CGPoint(ctypes.Structure):
    _fields_ = [("x", ctypes.c_double), ("y", ctypes.c_double)]


class MacTrackpad:
    """Zero-dependency macOS CoreGraphics mouse & scroll controller."""

    def __init__(self):
        self.lock = threading.Lock()
        self.cg = ctypes.CDLL("/System/Library/Frameworks/CoreGraphics.framework/CoreGraphics")
        self.app_svc = ctypes.CDLL("/System/Library/Frameworks/ApplicationServices.framework/ApplicationServices")

        self.cg.CGEventCreate.argtypes = [ctypes.c_void_p]
        self.cg.CGEventCreate.restype = ctypes.c_void_p
        self.cg.CGEventGetLocation.argtypes = [ctypes.c_void_p]
        self.cg.CGEventGetLocation.restype = CGPoint
        self.cg.CGEventCreateMouseEvent.argtypes = [ctypes.c_void_p, ctypes.c_uint32, CGPoint, ctypes.c_uint32]
        self.cg.CGEventCreateMouseEvent.restype = ctypes.c_void_p
        self.cg.CGEventCreateScrollWheelEvent.argtypes = [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_int32, ctypes.c_int32]
        self.cg.CGEventCreateScrollWheelEvent.restype = ctypes.c_void_p
        self.cg.CGEventCreateKeyboardEvent.argtypes = [ctypes.c_void_p, ctypes.c_uint16, ctypes.c_bool]
        self.cg.CGEventCreateKeyboardEvent.restype = ctypes.c_void_p
        self.cg.CGEventSetFlags.argtypes = [ctypes.c_void_p, ctypes.c_uint64]
        self.cg.CGEventSetFlags.restype = None
        self.cg.CGEventSetIntegerValueField.argtypes = [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_int64]
        self.cg.CGEventSetIntegerValueField.restype = None
        self.cg.CGEventPost.argtypes = [ctypes.c_uint32, ctypes.c_void_p]
        self.cg.CGEventPost.restype = None
        self.cg.CFRelease.argtypes = [ctypes.c_void_p]
        self.cg.CFRelease.restype = None

        self.app_svc.AXIsProcessTrusted.argtypes = []
        self.app_svc.AXIsProcessTrusted.restype = ctypes.c_bool

    def is_trusted(self):
        try:
            return bool(self.app_svc.AXIsProcessTrusted())
        except Exception:
            return False

    def _get_pos(self):
        ev = self.cg.CGEventCreate(None)
        if not ev:
            return CGPoint(0.0, 0.0)
        pt = self.cg.CGEventGetLocation(ev)
        self.cg.CFRelease(ev)
        return pt

    def _post_mouse(self, ev_type, pt, button=0, click_state=None):
        ev = self.cg.CGEventCreateMouseEvent(None, ev_type, pt, button)
        if not ev:
            return
        if click_state is not None:
            # kCGMouseEventClickState = 1
            self.cg.CGEventSetIntegerValueField(ev, 1, click_state)
        self.cg.CGEventPost(0, ev)
        self.cg.CFRelease(ev)

    def _post_key(self, keycode, flags=0):
        for down in (True, False):
            ev = self.cg.CGEventCreateKeyboardEvent(None, keycode, down)
            if not ev:
                continue
            if flags:
                self.cg.CGEventSetFlags(ev, flags)
            self.cg.CGEventPost(0, ev)
            self.cg.CFRelease(ev)

    def handle(self, op, dx=0.0, dy=0.0):
        # macOS virtual keycodes & modifier flags
        CTRL = 0x40000
        CMD = 0x100000
        with self.lock:
            pt = self._get_pos()
            if op == "move":
                new_pt = CGPoint(max(0.0, pt.x + dx), max(0.0, pt.y + dy))
                self._post_mouse(5, new_pt, 0)  # kCGEventMouseMoved
            elif op == "drag":
                new_pt = CGPoint(max(0.0, pt.x + dx), max(0.0, pt.y + dy))
                self._post_mouse(6, new_pt, 0)  # kCGEventLeftMouseDragged
            elif op == "left_down":
                self._post_mouse(1, pt, 0, 1)  # LeftMouseDown
            elif op == "left_up":
                self._post_mouse(2, pt, 0, 1)  # LeftMouseUp
            elif op == "click":
                self._post_mouse(1, pt, 0, 1)  # LeftMouseDown
                self._post_mouse(2, pt, 0, 1)  # LeftMouseUp
            elif op == "dblclick":
                self._post_mouse(1, pt, 0, 1)
                self._post_mouse(2, pt, 0, 1)
                self._post_mouse(1, pt, 0, 2)
                self._post_mouse(2, pt, 0, 2)
            elif op == "rclick":
                self._post_mouse(3, pt, 1, 1)  # RightMouseDown
                self._post_mouse(4, pt, 1, 1)  # RightMouseUp
            elif op == "scroll":
                # kCGScrollEventUnitPixel = 0, wheelCount = 2 (vertical, horizontal)
                ev = self.cg.CGEventCreateScrollWheelEvent(None, 0, 2, int(round(dy)), int(round(dx)))
                if ev:
                    self.cg.CGEventPost(0, ev)
                    self.cg.CFRelease(ev)
            elif op == "mission_control":
                self._post_key(126, CTRL)  # Control + Up
            elif op == "app_expose":
                self._post_key(125, CTRL)  # Control + Down
            elif op == "space_left":
                self._post_key(123, CTRL)  # Control + Left
            elif op == "space_right":
                self._post_key(124, CTRL)  # Control + Right
            elif op == "show_desktop":
                self._post_key(103, 0)     # F11
            elif op == "spotlight":
                self._post_key(49, CMD)    # Command + Space


TRACKPAD = MacTrackpad() if sys.platform == "darwin" else None

DANGEROUS_PATTERNS = (
    "rm ", "rm\t", "sudo ", " --force", " -f ", "git push", "git reset --hard",
    "chmod 777", "mkfs", "dd if=", "drop table", "drop database", "kill -9", "pkill -9",
)


def is_dangerous_command(detail):
    low = " " + str(detail or "").lower() + " "
    return any(pat in low for pat in DANGEROUS_PATTERNS)


def load_allowlist():
    try:
        with open(ALLOWLIST_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
            if isinstance(data, list):
                return set(str(x) for x in data if x)
    except Exception:
        pass
    return set()


def save_allowlist(items):
    try:
        with open(ALLOWLIST_PATH, "w", encoding="utf-8") as f:
            json.dump(sorted(items), f, ensure_ascii=False, indent=2)
    except Exception:
        pass


def extract_rule_key(source, tool_name, detail):
    """Derive a stable prefix key like 'antigravity:run_command:git status' for 'Always Allow'."""
    if tool_name == "run_command" or source == "codex":
        parts = str(detail or "").strip().split()
        if len(parts) >= 2 and parts[0] in ("git", "npm", "pnpm", "yarn", "brew", "docker", "kubectl", "python3", "python", "open", "launchctl"):
            prefix = f"{parts[0]} {parts[1]}"
        elif parts:
            prefix = parts[0]
        else:
            prefix = tool_name
        return f"{source}:{tool_name}:{prefix}"
    return f"{source}:{tool_name}"


class ApprovalState:
    def __init__(self):
        self.lock = threading.Lock()
        self.last_client_seen = 0.0
        self.pending = {}  # id -> dict
        self.events = {}   # id -> threading.Event
        self.results = {}  # id -> str ("allow" | "deny" | "ask")
        self.history = []  # recent resolved items (newest first)
        self.allowlist = load_allowlist()

    def is_allowed(self, rule_key):
        with self.lock:
            return rule_key in self.allowlist

    def add_allow_rule(self, rule_key):
        with self.lock:
            if rule_key:
                self.allowlist.add(rule_key)
                save_allowlist(self.allowlist)

    def touch_client(self):
        with self.lock:
            self.last_client_seen = time.time()

    def client_online(self):
        with self.lock:
            return (time.time() - self.last_client_seen) <= CLIENT_ACTIVE_WINDOW_SEC

    def create_request(self, source, payload):
        req_id = uuid.uuid4().hex[:10]
        item = build_display_item(req_id, source, payload)
        ev = threading.Event()
        with self.lock:
            self.pending[req_id] = item
            self.events[req_id] = ev
        return req_id, item, ev

    def resolve(self, req_id, decision):
        with self.lock:
            item = self.pending.pop(req_id, None)
            ev = self.events.pop(req_id, None)
            if item is None:
                return False
            if decision == "always":
                rk = item.get("ruleKey")
                if rk and not item.get("dangerous"):
                    self.allowlist.add(rk)
                    save_allowlist(self.allowlist)
                actual = "allow"
            else:
                actual = decision
            self.results[req_id] = actual
            item["decision"] = decision
            item["resolvedAt"] = datetime.now().strftime("%H:%M:%S")
            self.history.insert(0, item)
            self.history = self.history[:20]
            if ev is not None:
                ev.set()
            return True

    def pop_result(self, req_id, default="ask"):
        with self.lock:
            if req_id in self.pending:
                item = self.pending.pop(req_id, None)
                self.events.pop(req_id, None)
                if item is not None:
                    item["decision"] = default
                    item["resolvedAt"] = datetime.now().strftime("%H:%M:%S")
                    self.history.insert(0, item)
                    self.history = self.history[:20]
            return self.results.pop(req_id, default)

    def snapshot(self):
        with self.lock:
            now = time.time()
            pending_list = []
            for x in sorted(self.pending.values(), key=lambda i: i["createdTs"]):
                copy_item = dict(x)
                copy_item["remainingSec"] = max(0, int(round(x.get("expiresTs", now) - now)))
                pending_list.append(copy_item)
            return {
                "online": (now - self.last_client_seen) <= CLIENT_ACTIVE_WINDOW_SEC,
                "serverTime": datetime.now().strftime("%H:%M:%S"),
                "dateText": datetime.now().strftime("%m月%d日"),
                "pending": pending_list,
                "history": list(self.history),
            }


STATE = ApprovalState()


def build_display_item(req_id, source, payload):
    tool_name = "unknown"
    summary = ""
    detail = ""
    cwd = ""

    if isinstance(payload, dict):
        cwd = str(payload.get("cwd") or "")
        if source == "antigravity":
            tc = payload.get("toolCall") or {}
            tool_name = str(tc.get("name") or payload.get("tool_name") or "tool")
            args = tc.get("args") or {}
            if isinstance(args, dict):
                if tool_name == "run_command":
                    summary = str(args.get("toolSummary") or "执行终端命令")
                    detail = str(args.get("CommandLine") or json.dumps(args, ensure_ascii=False, indent=2))
                    if args.get("BypassSandbox"):
                        summary = "[绕过沙盒] " + summary
                elif tool_name in ("write_file", "edit_file"):
                    path = str(args.get("Path") or "")
                    summary = ("写入文件: " if tool_name == "write_file" else "编辑文件: ") + os.path.basename(path)
                    detail = path or json.dumps(args, ensure_ascii=False, indent=2)
                else:
                    summary = str(payload.get("lastUserInput") or tool_name)[:80]
                    detail = json.dumps(args, ensure_ascii=False, indent=2)
            else:
                detail = str(args)
        else:
            # Codex PermissionRequest or generic hook payload
            tool_name = str(payload.get("tool_name") or payload.get("toolName") or payload.get("name") or "codex_action")
            tool_input = payload.get("tool_input") or payload.get("input") or payload.get("args") or payload
            if isinstance(tool_input, dict):
                cmd = tool_input.get("command") or tool_input.get("cmd") or tool_input.get("CommandLine")
                if cmd:
                    summary = "执行命令"
                    detail = cmd if isinstance(cmd, str) else " ".join(str(x) for x in cmd)
                else:
                    summary = str(payload.get("message") or tool_name)[:80]
                    detail = json.dumps(tool_input, ensure_ascii=False, indent=2)
            else:
                summary = tool_name
                detail = str(tool_input)

    if len(detail) > 1500:
        detail = detail[:1500] + "\n... (已截断)"

    session_label = ""
    if isinstance(payload, dict):
        raw_input = str(payload.get("lastUserInput") or payload.get("session_title") or payload.get("title") or "").strip()
        raw_input = " ".join(raw_input.split())
        if raw_input:
            session_label = raw_input[:24] + ("…" if len(raw_input) > 24 else "")
        else:
            conv_id = str(payload.get("conversationId") or payload.get("session_id") or "").strip()
            if conv_id:
                session_label = "#" + conv_id[:6]

    now_ts = time.time()
    dangerous = is_dangerous_command(detail)
    return {
        "id": req_id,
        "source": source,
        "tool": tool_name,
        "summary": summary or tool_name,
        "detail": detail or "(无附加参数)",
        "ruleKey": extract_rule_key(source, tool_name, detail),
        "sessionLabel": session_label,
        "dangerous": dangerous,
        "cwd": os.path.basename(cwd.rstrip("/")) if cwd else "",
        "createdAt": datetime.now().strftime("%H:%M:%S"),
        "createdTs": now_ts,
        "expiresTs": now_ts + DECISION_TIMEOUT_SEC,
    }


def format_hook_response(source, decision):
    if source == "antigravity":
        if decision == "allow":
            return {"decision": "allow"}
        if decision == "deny":
            return {"decision": "deny", "reason": "Denied from iPhone Approval Deck"}
        return {"decision": "ask"}
    # Codex PermissionRequest response format
    if decision == "allow":
        return {
            "hookSpecificOutput": {
                "hookEventName": "PermissionRequest",
                "decision": {"behavior": "allow"},
            }
        }
    if decision == "deny":
        return {
            "hookSpecificOutput": {
                "hookEventName": "PermissionRequest",
                "decision": {
                    "behavior": "deny",
                    "message": "Denied from iPhone Approval Deck",
                },
            }
        }
    return {}


def should_auto_allow_antigravity(payload):
    """Auto-allow sandboxed commands that Antigravity itself auto-approves; only prompt the phone for BypassSandbox commands."""
    if not isinstance(payload, dict):
        return False
    tc = payload.get("toolCall") or {}
    if tc.get("name") != "run_command":
        return True
    args = tc.get("args") or {}
    if not isinstance(args, dict):
        return False
    return not bool(args.get("BypassSandbox"))


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        # Keep stdout clean for launchd logs
        pass

    def _send_json(self, obj, status=HTTPStatus.OK):
        raw = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(raw)

    def _read_json(self):
        length = int(self.headers.get("Content-Length") or "0")
        if length <= 0:
            return {}
        raw = self.rfile.read(length)
        try:
            return json.loads(raw.decode("utf-8"))
        except Exception:
            return {"raw": raw.decode("utf-8", errors="replace")}

    def do_OPTIONS(self):
        self.send_response(HTTPStatus.NO_CONTENT)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def do_GET(self):
        parsed = urlparse(self.path)
        clean_path = parsed.path.rstrip("/") or "/"
        if clean_path in ("/", "/index.html", "/trackpad", "/trackpad.html"):
            target_file = TRACKPAD_HTML_PATH if clean_path.startswith("/trackpad") else INDEX_HTML_PATH
            try:
                with open(target_file, "rb") as f:
                    body = f.read()
                self.send_response(HTTPStatus.OK)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                self.wfile.write(body)
            except Exception as exc:
                self._send_json({"error": str(exc)}, HTTPStatus.INTERNAL_SERVER_ERROR)
            return

        if parsed.path == "/api/trackpad/status":
            self._send_json({"trusted": TRACKPAD.is_trusted() if TRACKPAD else False, "supported": TRACKPAD is not None})
            return

        if parsed.path == "/api/state":
            STATE.touch_client()
            self._send_json(STATE.snapshot())
            return

        if parsed.path == "/api/health":
            self._send_json({"ok": True, "online": STATE.client_online()})
            return

        self._send_json({"error": "not found"}, HTTPStatus.NOT_FOUND)

    def do_POST(self):
        parsed = urlparse(self.path)

        if parsed.path in ("/api/hooks/antigravity/permission", "/api/hooks/codex/permission"):
            source = "antigravity" if "antigravity" in parsed.path else "codex"
            payload = self._read_json()

            # Auto-allow sandboxed commands that Antigravity itself auto-approves
            if source == "antigravity" and should_auto_allow_antigravity(payload):
                self._send_json(format_hook_response(source, "allow"))
                return

            # Auto-allow previously saved "Always Allow" rules (never bypass dangerous commands)
            preview = build_display_item("check", source, payload)
            if not preview.get("dangerous") and STATE.is_allowed(preview.get("ruleKey")):
                self._send_json(format_hook_response(source, "allow"))
                return

            # Fail-open immediately to desktop if iPhone is not actively open
            if not STATE.client_online():
                self._send_json(format_hook_response(source, "ask"))
                return

            req_id, _, ev = STATE.create_request(source, payload)
            ev.wait(timeout=DECISION_TIMEOUT_SEC)
            decision = STATE.pop_result(req_id, default="ask")
            self._send_json(format_hook_response(source, decision))
            return

        if parsed.path == "/api/trackpad":
            if TRACKPAD is None:
                self._send_json({"error": "trackpad is macOS only"}, HTTPStatus.NOT_IMPLEMENTED)
                return
            body = self._read_json()
            op = str(body.get("op") or "")
            dx = float(body.get("dx") or 0.0)
            dy = float(body.get("dy") or 0.0)
            if op in (
                "move", "drag", "left_down", "left_up", "click", "dblclick", "rclick", "scroll",
                "mission_control", "app_expose", "space_left", "space_right", "show_desktop", "spotlight",
            ):
                TRACKPAD.handle(op, dx, dy)
                self._send_json({"ok": True, "trusted": TRACKPAD.is_trusted()})
            else:
                self._send_json({"error": "invalid op"}, HTTPStatus.BAD_REQUEST)
            return

        if parsed.path == "/api/decide":
            body = self._read_json()
            req_id = str(body.get("id") or "")
            decision = str(body.get("decision") or "ask")
            if decision not in ("allow", "always", "deny", "ask"):
                self._send_json({"error": "invalid decision"}, HTTPStatus.BAD_REQUEST)
                return
            ok = STATE.resolve(req_id, decision)
            self._send_json({"ok": ok})
            return

        if parsed.path == "/api/test":
            sample = {
                "cwd": os.path.expanduser("~/project/demo"),
                "lastUserInput": "测试手机端授权审批卡片",
                "toolCall": {
                    "name": "run_command",
                    "args": {
                        "toolSummary": "模拟测试：提交代码变更",
                        "CommandLine": "git status && git diff --stat",
                    },
                },
            }
            req_id, item, _ = STATE.create_request("antigravity", sample)
            self._send_json({"ok": True, "id": req_id, "item": item})
            return

        self._send_json({"error": "not found"}, HTTPStatus.NOT_FOUND)


def main():
    http_server = ThreadingHTTPServer((HOST, PORT), Handler)
    http_server.daemon_threads = True
    print(f"AI Approval Deck HTTP listening on http://{HOST}:{PORT}", flush=True)

    if os.path.isfile(CERT_PATH) and os.path.isfile(KEY_PATH):
        https_server = ThreadingHTTPServer((HOST, HTTPS_PORT), Handler)
        https_server.daemon_threads = True
        ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        ctx.load_cert_chain(certfile=CERT_PATH, keyfile=KEY_PATH)
        https_server.socket = ctx.wrap_socket(https_server.socket, server_side=True)
        t = threading.Thread(target=https_server.serve_forever, daemon=True)
        t.start()
        print(f"AI Approval Deck HTTPS listening on https://{HOST}:{HTTPS_PORT}", flush=True)

    http_server.serve_forever()


if __name__ == "__main__":
    main()
