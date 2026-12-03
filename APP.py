from flask import Flask, request, redirect, render_template_string, flash, abort
import sqlite3
import subprocess
import re
import ipaddress
import os
import platform
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "hotspot_manager.db")
HOTSPOT_SUBNET = os.environ.get(
    "HOTSPOT_SUBNET", "192.168.137.0/24"
)

app = Flask(__name__)
app.secret_key = os.environ.get(
    "FLASK_SECRET", "local-dashboard-change-this"
)

# Template HTML Modern (Dark Mode Network Dashboard)
HTML = """
<!DOCTYPE html>
<html lang="id" class="dark">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Hotspot Command Center</title>
    <script src="https://cdn.tailwindcss.com/3.4.17"></script>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap" rel="stylesheet">
    <style>
        body { font-family: 'Inter', sans-serif; background-color: #09090b; color: #fafafa; }
        .mono { font-family: 'JetBrains Mono', monospace; }
        /* Custom scrollbar */
        ::-webkit-scrollbar { width: 6px; height: 6px; }
        ::-webkit-scrollbar-track { background: #18181b; }
        ::-webkit-scrollbar-thumb { background: #3f3f46; border-radius: 3px; }
        ::-webkit-scrollbar-thumb:hover { background: #52525b; }
    </style>
</head>
<body class="min-h-screen flex flex-col antialiased selection:bg-indigo-500 selection:text-white">

    <!-- Top Navigation Bar -->
    <nav class="sticky top-0 z-50 border-b border-zinc-800/80 bg-zinc-950/80 backdrop-blur-md">
        <div class="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
            <div class="flex items-center gap-3">
                <div class="w-9 h-9 rounded-xl bg-indigo-600/20 border border-indigo-500/30 flex items-center justify-center text-indigo-400">
                    <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8.111 16.404a5.5 5.5 0 017.778 0M12 20h.01m-7.08-7.071c3.904-3.905 10.236-3.905 14.141 0M1.394 9.393c5.857-5.857 15.355-5.857 21.213 0"></path></svg>
                </div>
                <div>
                    <h1 class="font-semibold text-base tracking-tight text-white leading-none">NetPulse</h1>
                    <span class="text-xs text-zinc-400 mono">Subnet: {{ subnet }}</span>
                </div>
            </div>

            <div class="flex items-center gap-3">
                <form action="/open-hotspot-settings" method="POST" class="hidden sm:block">
                <button type="submit" class="inline-flex items-center gap-2 px-3.5 py-2 rounded-lg text-xs font-medium text-zinc-300 bg-zinc-900 hover:bg-zinc-800 border border-zinc-800 transition cursor-pointer">
                    <svg class="w-4 h-4 text-zinc-400" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M10.325 4.317c.426-1.756 2.924-1.756 3.35 0a1.724 1.724 0 002.573 1.066c1.543-.94 3.31.826 2.37 2.37a1.724 1.724 0 001.065 2.572c1.756.426 1.756 2.924 0 3.35a1.724 1.724 0 00-1.066 2.573c.94 1.543-.826 3.31-2.37 2.37a1.724 1.724 0 00-2.572 1.065c-.426 1.756-2.924 1.756-3.35 0a1.724 1.724 0 00-2.573-1.066c-1.543.94-3.31-.826-2.37-2.37a1.724 1.724 0 00-1.065-2.572c-1.756-.426-1.756-2.924 0-3.35a1.724 1.724 0 001.066-2.573c-.94-1.543.826-3.31 2.37-2.37.996.608 2.296.07 2.572-1.065z"></path><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M15 12a3 3 0 11-6 0 3 3 0 016 0z"></path></svg>
                    Pengaturan Windows
                </button>
                </form>
                <form action="/scan" method="POST">
                    <button type="submit" class="inline-flex items-center gap-2 px-4 py-2 rounded-lg text-xs font-medium text-white bg-indigo-600 hover:bg-indigo-500 shadow-lg shadow-indigo-500/20 transition cursor-pointer">
                        <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15"></path></svg>
                        Scan Jaringan
                    </button>
                </form>
            </div>
        </div>
    </nav>

    <!-- Main Content -->
    <main class="flex-1 max-w-7xl w-full mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-8">
        
        <!-- Flash Notifications -->
        {% with messages = get_flashed_messages() %}
            {% if messages %}
                <div class="space-y-2">
                {% for message in messages %}
                    <div class="flex items-center justify-between px-4 py-3 rounded-xl bg-indigo-950/50 border border-indigo-500/30 text-indigo-200 text-sm">
                        <div class="flex items-center gap-3">
                            <span class="w-2 h-2 rounded-full bg-indigo-400 animate-pulse"></span>
                            <span>{{ message }}</span>
                        </div>
                        <button onclick="this.parentElement.remove()" class="text-indigo-400 hover:text-white text-xs">Tutup</button>
                    </div>
                {% endfor %}
                </div>
            {% endif %}
        {% endwith %}

        <!-- Overview Metrics -->
        <div class="grid grid-cols-1 sm:grid-cols-3 gap-4">
            <div class="p-5 rounded-2xl bg-zinc-900/50 border border-zinc-800/80 flex items-center justify-between">
                <div>
                    <p class="text-xs font-medium text-zinc-400 uppercase tracking-wider">Perangkat Aktif (ARP)</p>
                    <p class="text-3xl font-bold text-white mt-1">{{ devices|length }}</p>
                </div>
                <div class="w-12 h-12 rounded-xl bg-blue-500/10 border border-blue-500/20 flex items-center justify-center text-blue-400">
                    <svg class="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9.75 17L9 20l-1 1h8l-1-1-.75-3M3 13h18M5 17h14a2 2 0 002-2V5a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z"></path></svg>
                </div>
            </div>

            <div class="p-5 rounded-2xl bg-zinc-900/50 border border-zinc-800/80 flex items-center justify-between">
                <div>
                    <p class="text-xs font-medium text-zinc-400 uppercase tracking-wider">Ditandai Allow</p>
                    <p class="text-3xl font-bold text-emerald-400 mt-1">{{ allow_count }}</p>
                </div>
                <div class="w-12 h-12 rounded-xl bg-emerald-500/10 border border-emerald-500/20 flex items-center justify-center text-emerald-400">
                    <svg class="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z"></path></svg>
                </div>
            </div>

            <div class="p-5 rounded-2xl bg-zinc-900/50 border border-zinc-800/80 flex items-center justify-between">
                <div>
                    <p class="text-xs font-medium text-zinc-400 uppercase tracking-wider">Ditandai Block</p>
                    <p class="text-3xl font-bold text-rose-400 mt-1">{{ block_count }}</p>
                </div>
                <div class="w-12 h-12 rounded-xl bg-rose-500/10 border border-rose-500/20 flex items-center justify-center text-rose-400">
                    <svg class="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M18.364 18.364A9 9 0 005.636 5.636m12.728 12.728A9 9 0 015.636 5.636m12.728 12.728L5.636 5.636"></path></svg>
                </div>
            </div>
        </div>

        <!-- Main Grid Layout -->
        <div class="grid grid-cols-1 lg:grid-cols-3 gap-8">
            
            <!-- Left Column: Connected Devices & Saved Policies (2 cols wide) -->
            <div class="lg:col-span-2 space-y-8">
                
                <!-- Active Devices Section -->
                <section class="rounded-2xl bg-zinc-900/40 border border-zinc-800/80 overflow-hidden">
                    <div class="px-6 py-4 border-b border-zinc-800/80 flex items-center justify-between">
                        <div>
                            <h2 class="text-base font-semibold text-white">Perangkat Terdeteksi</h2>
                            <p class="text-xs text-zinc-400 mt-0.5">Daftar perangkat di tabel ARP lokal saat ini</p>
                        </div>
                        <span class="text-xs text-zinc-500 mono">Update: {{ now.split(' ')[1] }}</span>
                    </div>

                    {% if devices %}
                    <div class="overflow-x-auto">
                        <table class="w-full text-left border-collapse">
                            <thead>
                                <tr class="border-b border-zinc-800/80 text-xs uppercase tracking-wider text-zinc-400 bg-zinc-900/60">
                                    <th class="py-3 px-6 font-medium">Alamat IP</th>
                                    <th class="py-3 px-6 font-medium">MAC Address</th>
                                    <th class="py-3 px-6 font-medium">Status</th>
                                    <th class="py-3 px-6 font-medium text-right">Aksi Cepat</th>
                                </tr>
                            </thead>
                            <tbody class="divide-y divide-zinc-800/60 text-sm">
                                {% for d in devices %}
                                <tr class="hover:bg-zinc-800/30 transition">
                                    <td class="py-3.5 px-6 mono text-zinc-200">{{ d.ip }}</td>
                                    <td class="py-3.5 px-6 mono text-zinc-400">{{ d.mac }}</td>
                                    <td class="py-3.5 px-6">
                                        {% if d.policy == 'allow' %}
                                            <span class="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-xs font-medium bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">Ditandai Allow</span>
                                        {% elif d.policy == 'block' %}
                                            <span class="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-xs font-medium bg-rose-500/10 text-rose-400 border border-rose-500/20">Ditandai Block (belum diblokir)</span>
                                        {% else %}
                                            <span class="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-xs font-medium bg-zinc-800 text-zinc-400">Netral</span>
                                        {% endif %}
                                    </td>
                                    <td class="py-3.5 px-6 text-right">
                                        <div class="inline-flex items-center gap-2">
                                            <form action="/policy" method="POST" class="inline">
                                                <input type="hidden" name="mac" value="{{ d.mac }}">
                                                <input type="hidden" name="policy" value="allow">
                                                <button type="submit" class="px-2.5 py-1 rounded-md text-xs font-medium bg-emerald-500/10 hover:bg-emerald-500/20 text-emerald-400 border border-emerald-500/20 transition cursor-pointer">Allow</button>
                                            </form>
                                            <form action="/policy" method="POST" class="inline">
                                                <input type="hidden" name="mac" value="{{ d.mac }}">
                                                <input type="hidden" name="policy" value="block">
                                                <button type="submit" class="px-2.5 py-1 rounded-md text-xs font-medium bg-rose-500/10 hover:bg-rose-500/20 text-rose-400 border border-rose-500/20 transition cursor-pointer">Block</button>
                                            </form>
                                        </div>
                                    </td>
                                </tr>
                                {% endfor %}
                            </tbody>
                        </table>
                    </div>
                    {% else %}
                    <div class="p-10 text-center">
                        <p class="text-sm text-zinc-400">Belum ada perangkat terdeteksi di jaringan hotspot.</p>
                        <p class="text-xs text-zinc-500 mt-1">Pastikan Mobile Hotspot Windows aktif dan klik "Scan Jaringan".</p>
                    </div>
                    {% endif %}
                </section>

                <!-- Saved Policies Section -->
                <section class="rounded-2xl bg-zinc-900/40 border border-zinc-800/80 overflow-hidden">
                    <div class="px-6 py-4 border-b border-zinc-800/80">
                        <h2 class="text-base font-semibold text-white">Kebijakan Tersimpan</h2>
                        <p class="text-xs text-zinc-400 mt-0.5">Catatan perangkat yang sudah dilabeli di database lokal</p>
                    </div>

                    {% if policies %}
                    <div class="overflow-x-auto">
                        <table class="w-full text-left border-collapse">
                            <thead>
                                <tr class="border-b border-zinc-800/80 text-xs uppercase tracking-wider text-zinc-400 bg-zinc-900/60">
                                    <th class="py-3 px-6 font-medium">Label / Perangkat</th>
                                    <th class="py-3 px-6 font-medium">MAC Address</th>
                                    <th class="py-3 px-6 font-medium">Kebijakan</th>
                                    <th class="py-3 px-6 font-medium text-right">Hapus</th>
                                </tr>
                            </thead>
                            <tbody class="divide-y divide-zinc-800/60 text-sm">
                                {% for p in policies %}
                                <tr class="hover:bg-zinc-800/30 transition">
                                    <td class="py-3.5 px-6 font-medium text-zinc-200">{{ p.label or 'Tanpa Label' }}</td>
                                    <td class="py-3.5 px-6 mono text-zinc-400">{{ p.mac }}</td>
                                    <td class="py-3.5 px-6">
                                        {% if p.policy == 'allow' %}
                                            <span class="text-emerald-400 text-xs font-medium">● Allow</span>
                                        {% else %}
                                            <span class="text-rose-400 text-xs font-medium">● Block</span>
                                        {% endif %}
                                    </td>
                                    <td class="py-3.5 px-6 text-right">
                                        <form action="/remove" method="POST" class="inline">
                                            <input type="hidden" name="mac" value="{{ p.mac }}">
                                            <button type="submit" class="text-zinc-500 hover:text-rose-400 transition p-1 cursor-pointer" title="Hapus Kebijakan">
                                                <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16"></path></svg>
                                            </button>
                                        </form>
                                    </td>
                                </tr>
                                {% endfor %}
                            </tbody>
                        </table>
                    </div>
                    {% else %}
                    <div class="p-8 text-center text-sm text-zinc-500">
                        Belum ada aturan MAC address yang disimpan.
                    </div>
                    {% endif %}
                </section>
            </div>

            <!-- Right Column: Add Policy Form & Activity Log -->
            <div class="space-y-8">
                
                <!-- Manual Policy Form -->
                <section class="p-6 rounded-2xl bg-zinc-900/40 border border-zinc-800/80">
                    <h2 class="text-base font-semibold text-white">Tambah Aturan Manual</h2>
                    <p class="text-xs text-zinc-400 mt-1 mb-5">Daftarkan MAC address baru beserta label pemiliknya.</p>

                    <form action="/policy" method="POST" class="space-y-4">
                        <div>
                            <label class="block text-xs font-medium text-zinc-300 mb-1.5">MAC Address</label>
                            <input type="text" name="mac" placeholder="AA:BB:CC:DD:EE:FF" required
                                class="w-full px-3.5 py-2 rounded-lg bg-zinc-950 border border-zinc-800 text-sm text-white mono placeholder-zinc-600 focus:outline-none focus:border-indigo-500 transition">
                        </div>

                        <div>
                            <label class="block text-xs font-medium text-zinc-300 mb-1.5">Label Perangkat (Opsional)</label>
                            <input type="text" name="label" placeholder="Misal: HP Budi, Laptop Kerja"
                                class="w-full px-3.5 py-2 rounded-lg bg-zinc-950 border border-zinc-800 text-sm text-white placeholder-zinc-600 focus:outline-none focus:border-indigo-500 transition">
                        </div>

                        <div>
                            <label class="block text-xs font-medium text-zinc-300 mb-1.5">Tindakan</label>
                            <div class="grid grid-cols-2 gap-3">
                                <label class="cursor-pointer">
                                    <input type="radio" name="policy" value="allow" class="peer sr-only" checked>
                                    <div class="text-center py-2 px-3 rounded-lg border border-zinc-800 bg-zinc-950 text-xs font-medium text-zinc-400 peer-checked:border-emerald-500/50 peer-checked:bg-emerald-500/10 peer-checked:text-emerald-400 transition">
                                        Allow (Izinkan)
                                    </div>
                                </label>
                                <label class="cursor-pointer">
                                    <input type="radio" name="policy" value="block" class="peer sr-only">
                                    <div class="text-center py-2 px-3 rounded-lg border border-zinc-800 bg-zinc-950 text-xs font-medium text-zinc-400 peer-checked:border-rose-500/50 peer-checked:bg-rose-500/10 peer-checked:text-rose-400 transition">
                                        Block (Blokir)
                                    </div>
                                </label>
                            </div>
                        </div>

                        <button type="submit" class="w-full py-2.5 px-4 rounded-lg bg-zinc-100 hover:bg-white text-zinc-950 font-semibold text-xs transition cursor-pointer mt-2">
                            Simpan Kebijakan
                        </button>
                    </form>
                </section>

                <!-- Activity Feed -->
                <section class="p-6 rounded-2xl bg-zinc-900/40 border border-zinc-800/80">
                    <h2 class="text-base font-semibold text-white mb-4">Log Aktivitas</h2>
                    
                    {% if logs %}
                    <div class="space-y-4 relative before:absolute before:inset-0 before:ml-2 before:-translate-x-px before:h-full before:w-0.5 before:bg-zinc-800">
                        {% for log in logs %}
                        <div class="relative flex items-start gap-3.5 pl-6">
                            <span class="absolute left-0 top-1.5 w-4 h-4 rounded-full bg-zinc-900 border-2 border-indigo-500"></span>
                            <div class="flex-1 min-w-0">
                                <p class="text-xs font-medium text-zinc-200">{{ log.details }}</p>
                                <div class="flex items-center gap-2 mt-0.5">
                                    <span class="text-[10px] font-semibold uppercase tracking-wider text-indigo-400">{{ log.action }}</span>
                                    <span class="text-[11px] text-zinc-500 mono">{{ log.created_at.split(' ')[1] }}</span>
                                </div>
                            </div>
                        </div>
                        {% endfor %}
                    </div>
                    {% else %}
                    <p class="text-xs text-zinc-500">Belum ada aktivitas tercatat.</p>
                    {% endif %}
                </section>

            </div>
        </div>
    </main>

</body>
</html>
"""

# Database
def connect_db():
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row

    con.execute("""
        CREATE TABLE IF NOT EXISTS policies(
            mac TEXT PRIMARY KEY,
            label TEXT DEFAULT '',
            policy TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )
    """)

    con.execute("""
        CREATE TABLE IF NOT EXISTS activity(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            action TEXT,
            details TEXT,
            created_at TEXT
        )
    """)

    con.commit()
    return con


def log_activity(action, details):
    with connect_db() as con:
        con.execute(
            "INSERT INTO activity(action,details,created_at) VALUES(?,?,?)",
            (action, details,
             datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
        )


# MAC validation
def normalize_mac(value):
    value = value.strip().upper().replace("-", ":")

    if not re.fullmatch(
        r"(?:[0-9A-F]{2}:){5}[0-9A-F]{2}", value
    ):
        raise ValueError("Format MAC address tidak valid")

    return value


# Device scanner
def parse_arp(output):
    network = ipaddress.ip_network(
        HOTSPOT_SUBNET, strict=False
    )

    found = {}

    # The ARP type column (dynamic/static) is translated on some Windows languages, so it is not matched.
    pattern = re.compile(
        r"(\d{1,3}(?:\.\d{1,3}){3})\s+"
        r"([0-9a-fA-F-]{17})"
    )

    for line in output.splitlines():
        match = pattern.search(line)
        if not match:
            continue

        try:
            ip = ipaddress.ip_address(match.group(1))
            if ip not in network:
                continue

            mac = normalize_mac(match.group(2))

            # Broadcast entries are not devices.
            if mac == "FF:FF:FF:FF:FF:FF" or ip in (
                network.network_address, network.broadcast_address
            ):
                continue

            found[mac] = str(ip)

        except ValueError:
            continue

    return [
        {"ip": ip, "mac": mac}
        for mac, ip in found.items()
    ]


def scan_neighbors():
    if platform.system() != "Windows":
        return []

    try:
        output = subprocess.check_output(
            ["arp", "-a"],
            text=True,
            errors="ignore",
            timeout=5
        )
    except (OSError, subprocess.SubprocessError):
        flash("Perintah arp gagal dijalankan.")
        return []

    return parse_arp(output)


# Block POSTs sent from other websites (CSRF)
@app.before_request
def no_cross_site():
    if request.method == "POST" and request.headers.get(
        "Sec-Fetch-Site", "same-origin"
    ) not in ("same-origin", "none"):
        abort(403)


# Dashboard
@app.route("/")
def dashboard():
    devices = scan_neighbors()

    with connect_db() as con:
        policies = con.execute(
            "SELECT * FROM policies ORDER BY updated_at DESC"
        ).fetchall()

        logs = con.execute(
            "SELECT * FROM activity ORDER BY id DESC LIMIT 10"
        ).fetchall()

    policy_map = {
        p["mac"]: p["policy"] for p in policies
    }

    for device in devices:
        device["policy"] = policy_map.get(
            device["mac"], "none"
        )

    return render_template_string(
        HTML,
        devices=devices,
        policies=policies,
        logs=logs,
        subnet=HOTSPOT_SUBNET,
        now=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        allow_count=sum(p["policy"] == "allow" for p in policies),
        block_count=sum(p["policy"] == "block" for p in policies)
    )


# Refresh
@app.post("/scan")
def refresh_scan():
    count = len(scan_neighbors())

    log_activity(
        "REFRESH",
        f"Scan ARP menemukan {count} perangkat"
    )

    flash(f"Scan selesai: {count} entri ARP ditemukan.")
    return redirect("/")


# Whitelist / Blacklist
@app.post("/policy")
def save_policy():
    try:
        mac = normalize_mac(request.form.get("mac", ""))
        policy = request.form.get("policy", "")
        label = request.form.get("label", "").strip()[:80]

        if policy not in ("allow", "block"):
            raise ValueError("Kebijakan tidak valid")

        with connect_db() as con:
            con.execute("""
                INSERT INTO policies(
                    mac,label,policy,updated_at
                )
                VALUES(?,?,?,?)
                ON CONFLICT(mac)
                DO UPDATE SET
                    label=CASE WHEN excluded.label='' THEN policies.label ELSE excluded.label END,
                    policy=excluded.policy,
                    updated_at=excluded.updated_at
            """, (
                mac,
                label,
                policy,
                datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            ))

        log_activity(
            "POLICY",
            f"{mac} diatur ke {policy.upper()}"
        )

        flash(
            f"{mac} disimpan. Catatan: Kebijakan ini hanya dicatat di database lokal, "
            "tidak memblokir otomatis di Windows Hotspot."
        )

    except ValueError as error:
        flash(str(error))

    return redirect("/")


# Remove policy
@app.post("/remove")
def remove_policy():
    try:
        mac = normalize_mac(request.form.get("mac", ""))

        with connect_db() as con:
            con.execute(
                "DELETE FROM policies WHERE mac=?",
                (mac,)
            )

        log_activity("REMOVE", f"Menghapus aturan {mac}")
        flash("Kebijakan berhasil dihapus.")

    except ValueError as error:
        flash(str(error))

    return redirect("/")


# Open Windows hotspot settings
@app.post("/open-hotspot-settings")
def open_hotspot_settings():
    if platform.system() != "Windows":
        flash("Fitur ini khusus untuk sistem operasi Windows.")
        return redirect("/")

    try:
        os.startfile(
            "ms-settings:network-mobilehotspot"
        )

        log_activity(
            "OPEN SETTINGS",
            "Membuka Pengaturan Mobile Hotspot"
        )

        flash(
            "Pengaturan Hotspot Windows dibuka. "
            "Silakan ubah SSID/password secara manual."
        )

    except OSError as error:
        flash(str(error))

    return redirect("/")


if __name__ == "__main__":
    connect_db().close()

    print("Hotspot Device Manager V2")
    print("Buka http://127.0.0.1:8765 di browser")

    app.run(host="127.0.0.1", port=8765, debug=False)
