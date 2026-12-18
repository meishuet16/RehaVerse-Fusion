"""Playwright smoke test for the empty registry and isolated synthetic evidence."""

import os
import re
import secrets
import socket
import subprocess
import tempfile
import time
import urllib.request
from pathlib import Path

from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[3]
output = root / "ml/data"
output.mkdir(parents=True, exist_ok=True)
password = secrets.token_urlsafe(24)
flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
python = root / "backend/.venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return str(s.getsockname()[1])


def ready(url):
    for _ in range(200):
        try:
            with urllib.request.urlopen(url, timeout=2):
                return
        except OSError:
            time.sleep(0.5)
    raise RuntimeError(url)


with tempfile.TemporaryDirectory(dir=output) as temp, sync_playwright() as p:
    browser = p.chromium.launch(channel="chrome", headless=True)
    for mode in ("central", "synthetic"):
        back, front = port(), port()
        target = "http://127.0.0.1:" + back
        base = "http://127.0.0.1:" + front
        procs = []
        try:
            procs.append(
                subprocess.Popen(
                    [
                        python,
                        Path(__file__).with_name("research_lab_server.py"),
                        str(Path(temp) / "api.db"),
                        back,
                        mode,
                    ],
                    cwd=root / "backend",
                    env={**os.environ, "P2_TEST_PASSWORD": password},
                    creationflags=flags,
                )
            )
            ready(target + "/api/v1/health/ready")
            procs.append(
                subprocess.Popen(
                    [
                        "node",
                        "node_modules/vite/bin/vite.js",
                        "--host",
                        "127.0.0.1",
                        "--strictPort",
                        "--port",
                        front,
                    ],
                    cwd=root / "frontend",
                    env={**os.environ, "VITE_BACKEND_URL": target, "VITE_API_BASE_URL": "/api/v1"},
                    creationflags=flags,
                )
            )
            ready(base)
            for login, expected in [(None, 401), ("demo", 403), ("supervisor", 403), ("evaluator", 200)]:
                ctx = p.request.new_context(base_url=target, timeout=60000)
                if login:
                    assert (
                        ctx.post(
                            "/api/v1/auth/login",
                            data={"login": login + "@rehaverse.local", "password": password},
                        ).status
                        == 200
                    )
                listing = ctx.get("/api/v1/benchmark/runs")
                detail = ctx.get("/api/v1/benchmark/runs/unknown/logreg")
                print(login, listing.status, detail.status, flush=True)
                assert listing.status == expected and detail.status == (404 if expected == 200 else expected)
                if expected == 200:
                    assert len(listing.json()["data"]) == (3 if mode == "synthetic" else 0)
                ctx.dispose()
            for w, h in [(1440, 960), (390, 844), (820, 1080)]:
                page = browser.new_page(viewport={"width": w, "height": h})
                page.set_default_timeout(90000)
                page.goto(base + "/research", timeout=90000)
                page.locator("#signin-email").fill("evaluator@rehaverse.local")
                page.locator("#signin-password").fill(password)
                with page.expect_response("**/api/v1/benchmark/runs", timeout=90000) as pending:
                    page.locator('form[aria-label="Sign in"] button[type=submit]').click()
                assert pending.value.status == 200
                page.get_by_role("tab", name=re.compile("UI-PRMD")).click()
                page.get_by_text(
                    "Synthetic test fixture" if mode == "synthetic" else "Publication disabled", exact=True
                ).wait_for()
                page.evaluate("document.fonts.ready")
                assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
                out = output / f"phase-f-{mode}-{w}.png"
                page.screenshot(path=str(out), full_page=True, animations="disabled")
                print(w, mode, flush=True)
                if mode == "synthetic":
                    assert page.locator(".rv-matrix").count() == 3
                    assert page.locator(".rv-recall__table td, .rv-matrix td, .rv-matrix th").evaluate_all(
                        "cells=>cells.every(c=>c.scrollWidth<=c.clientWidth+1)"
                    )
                    with page.expect_response("**/api/v1/benchmark/runs/synthetic_demo/*") as detail:
                        page.get_by_role("button", name=re.compile("Details for")).first.click()
                    assert detail.value.status == 200
                    page.get_by_role("dialog").get_by_text("Run record").wait_for()
                    page.keyboard.press("Escape")
                page.close()
        finally:
            for proc in reversed(procs):
                proc.terminate()
                proc.wait()
    browser.close()
