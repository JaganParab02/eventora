"""Opt-in full-stack browser test. Run pytest backend/tests/browser_journeys.py."""

import os
import shutil
import socket
import subprocess
import threading
import time
from contextlib import ExitStack
from datetime import datetime, timedelta
from pathlib import Path
from secrets import token_urlsafe
from urllib.error import URLError
from urllib.request import urlopen

import pytest
import uvicorn
from click.testing import CliRunner
from playwright.sync_api import expect, sync_playwright
from sqlalchemy.orm import Session

from app import cli
from app.db import ROOT, get_session
from app.main import app


def wait_for(url, process_alive):
    deadline = time.monotonic() + 20
    while process_alive() and time.monotonic() < deadline:
        try:
            with urlopen(url, timeout=1) as response:
                if response.status == 200:
                    return
        except (URLError, TimeoutError):
            time.sleep(0.15)
    raise RuntimeError("Local browser test service did not start")


@pytest.fixture
def browser_site(db, monkeypatch):
    def session():
        with Session(db) as value:
            yield value

    monkeypatch.setitem(app.dependency_overrides, get_session, session)
    monkeypatch.setenv("JWT_SECRET", token_urlsafe(48))
    monkeypatch.setattr(cli, "development_engine", lambda: db)
    password = token_urlsafe(24)
    email = "operator@example.org"
    result = CliRunner().invoke(cli.cli, ["create-admin", "--name", "Operator", "--email", email],
                                input=f"{password}\n{password}\n")
    assert result.exit_code == 0
    with ExitStack() as stack:
        sock = stack.enter_context(socket.socket())
        sock.bind(("127.0.0.1", 0))
        api = f"http://127.0.0.1:{sock.getsockname()[1]}"
        server = uvicorn.Server(uvicorn.Config(app, log_level="error", access_log=False))
        thread = threading.Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
        thread.start()
        stack.callback(thread.join, 5)
        stack.callback(setattr, server, "should_exit", True)
        wait_for(api + "/health", thread.is_alive)
        frontend = ROOT / "frontend"
        vite = subprocess.Popen(
            [shutil.which("node"), "node_modules/vite/bin/vite.js", "--port", "5173", "--strictPort"],
            cwd=frontend, env={**os.environ, "VITE_API_BASE_URL": api},
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        stack.callback(vite.wait, 5)
        stack.callback(vite.terminate)
        site = "http://localhost:5173"
        wait_for(site, lambda: vite.poll() is None)
        yield site, email, password


def login(page, email, password):
    page.get_by_label("Email", exact=True).fill(email)
    page.get_by_label("Password", exact=True).fill(password)
    page.get_by_role("button", name="Sign in").click()


@pytest.mark.parametrize("width", [1280, 390])
def test_booking_and_admin_journeys(browser_site, width):
    site, email, password = browser_site
    with sync_playwright() as playwright:
        edge = Path(os.environ.get("ProgramFiles(x86)", "")) / "Microsoft/Edge/Application/msedge.exe"
        browser = playwright.chromium.launch(executable_path=str(edge) if edge.is_file() else None)
        admin = browser.new_page(viewport={"width": width, "height": 850})
        user = browser.new_page(viewport={"width": width, "height": 850})
        admin.goto(site + "/admin/events/new")
        login(admin, email, password)
        start = (datetime.now() + timedelta(days=5)).strftime("%Y-%m-%dT18:00")
        fields = {"Event name": "Night Music", "Event code": "LIVE", "Venue": "Forum",
                  "Category": "Music", "Start time": start, "Ticket price": "12.50", "Available seats": "0"}
        for label, value in fields.items():
            admin.get_by_label(label, exact=True).fill(value)
        admin.get_by_role("button", name="Create event").click()
        admin.get_by_role("link", name="Edit", exact=True).click()
        admin.get_by_label("Event name", exact=True).fill("Evening Music")
        admin.get_by_role("button", name="Save changes").click()
        user.goto(site + "/register")
        user.get_by_label("Name", exact=True).fill("Customer")
        user.get_by_label("Email", exact=True).fill("customer@example.org")
        user.get_by_label("Password", exact=True).fill(token_urlsafe(24))
        user.get_by_role("button", name="Create account").click()
        expect(user.get_by_role("button", name="Sold out")).to_be_disabled()
        expect(user.get_by_role("link", name="Manage events")).to_have_count(0)
        admin.get_by_role("button", name="Add seats").click()
        admin.get_by_label("Additional seats").fill("4")
        admin.get_by_role("button", name="Confirm seats").click()
        expect(admin.get_by_text("4 available", exact=True)).to_be_visible()
        user.get_by_label("Event name").fill("evening")
        user.get_by_role("button", name="Search", exact=True).click()
        user.get_by_role("button", name="Book tickets").click()
        user.get_by_label("Tickets", exact=True).fill("2")
        user.get_by_role("button", name="Confirm booking").click()
        expect(user.get_by_text("Booked · Total 25.00")).to_be_visible()
        admin.get_by_role("button", name="Delete", exact=True).click()
        admin.get_by_role("button", name="Delete event").click()
        expect(admin.get_by_text("Event has confirmed bookings")).to_be_visible()
        user.get_by_role("link", name="My bookings").click()
        expect(user.get_by_text("25.00", exact=True)).to_be_visible()
        if os.environ.get("EVENTORA_CAPTURE_SCREENSHOTS") == "1":
            directory = ROOT / "docs" / "screenshots"
            directory.mkdir(parents=True, exist_ok=True)
            user.screenshot(path=directory / f"bookings-{width}.png", full_page=True)
        user.get_by_role("button", name="Cancel booking").click()
        user.get_by_role("button", name="Confirm cancellation").click()
        expect(user.get_by_text("cancelled", exact=True)).to_be_visible()
        user.get_by_role("link", name="Discover").click()
        expect(user.get_by_text("4 available", exact=False)).to_be_visible()
        if os.environ.get("EVENTORA_CAPTURE_SCREENSHOTS") == "1":
            user.screenshot(path=directory / f"discovery-{width}.png", full_page=True)
        for page in (admin, user):
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        admin.get_by_role("button", name="Delete", exact=True).click()
        admin.get_by_role("button", name="Delete event").click()
        expect(admin.get_by_text("No upcoming events")).to_be_visible()
        browser.close()
