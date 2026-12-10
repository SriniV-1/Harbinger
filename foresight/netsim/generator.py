"""Random but realistic enterprise networks, reproducible by seed.

Layout follows a common AD-style enterprise: an internet-facing DMZ, user
workstations, a server tier, and domain controllers. Admin rights are
clustered (helpdesk admins on workstations, server admins on servers), and
privileged users leave cached credentials on machines they log into, which is
what lateral movement feeds on. Service exploitability can be seeded from the
code-horizon forecast via `exploit_bias`.
"""
from __future__ import annotations

import numpy as np

from .model import Account, Host, Network, Service

ZONE_REACH = {
    "internet": {"dmz"},
    "dmz": {"server"},
    "workstation": {"server", "dc", "workstation"},
    "server": {"dc", "server"},
    "dc": {"server", "workstation", "dc"},
}

SERVICE_TYPES = {
    "dmz": [("http", 0.25, 0.15), ("ssh", 0.05, 0.2)],
    "workstation": [("smb", 0.08, 0.1), ("rdp", 0.05, 0.15)],
    "server": [("smb", 0.1, 0.1), ("http", 0.15, 0.1), ("db", 0.12, 0.1), ("rdp", 0.05, 0.15)],
    "dc": [("ldap", 0.02, 0.3), ("smb", 0.04, 0.3)],
}


def generate(
    seed: int = 0,
    n_workstations: int = 40,
    n_servers: int = 12,
    n_dmz: int = 3,
    n_dc: int = 2,
    n_users: int = 40,
    n_helpdesk: int = 3,
    n_server_admins: int = 3,
    n_domain_admins: int = 2,
    vuln_rate: float = 0.35,
    exploit_bias: dict[str, float] | None = None,
) -> Network:
    """Build a network. exploit_bias multiplies exploit_p per service name (e.g. from forecasts)."""
    rng = np.random.default_rng(seed)
    bias = exploit_bias or {}
    hosts: list[Host] = []

    def add(zone: str, name: str, value: float = 0.0) -> int:
        svcs = []
        for sname, p, noise in SERVICE_TYPES[zone]:
            if rng.random() < 0.7:
                vulnerable = rng.random() < vuln_rate
                ep = float(np.clip(p * bias.get(sname, 1.0) * rng.uniform(0.5, 1.5), 0, 0.95)) if vulnerable else 0.0
                svcs.append(Service(sname, ep, noise))
        hid = len(hosts)
        hosts.append(Host(hid, name, zone, svcs, value))
        return hid

    dmz = [add("dmz", f"web{i:02d}") for i in range(n_dmz)]
    ws = [add("workstation", f"ws{i:03d}") for i in range(n_workstations)]
    srv = [add("server", f"srv{i:02d}") for i in range(n_servers)]
    dc = [add("dc", f"dc{i:02d}", value=10.0) for i in range(n_dc)]
    # Crown jewels on the server tier: a database and a file server with sensitive data.
    for j, hid in enumerate(rng.choice(srv, size=min(2, len(srv)), replace=False)):
        hosts[hid].value = 5.0
        hosts[hid].name = ["finance-db", "hr-files"][j]

    accounts: list[Account] = []

    def acct(name: str, admin_on: set[int], da: bool = False) -> int:
        aid = len(accounts)
        accounts.append(Account(aid, name, admin_on, da))
        return aid

    users = []
    for i in range(n_users):
        home = int(ws[i % len(ws)])
        users.append(acct(f"user{i:03d}", {home}))  # local admin on own workstation
    helpdesk = [acct(f"helpdesk{i}", set(int(h) for h in ws)) for i in range(n_helpdesk)]
    sadmins = [acct(f"srvadmin{i}", set(int(h) for h in rng.choice(srv, size=max(2, len(srv) // 2), replace=False)))
               for i in range(n_server_admins)]
    dadmins = [acct(f"da{i}", set(), da=True) for i in range(n_domain_admins)]

    sessions: dict[int, set[int]] = {h.id: set() for h in hosts}
    for i, u in enumerate(users):
        sessions[int(ws[i % len(ws)])].add(u)
    for a in helpdesk:  # helpdesk logs into a handful of workstations
        for h in rng.choice(ws, size=min(5, len(ws)), replace=False):
            sessions[int(h)].add(a)
    for a in sadmins:  # server admins log into their servers and their own workstation
        for h in list(accounts[a].admin_on)[:3]:
            sessions[h].add(a)
        sessions[int(rng.choice(ws))].add(a)
    for a in dadmins:  # the classic mistake: a DA session on a server or workstation
        sessions[int(rng.choice(dc))].add(a)
        if rng.random() < 0.6:
            sessions[int(rng.choice(srv + ws[:5]))].add(a)
    for h in dmz:  # a web app service account that is admin on one internal server
        svc = acct(f"svc-web-{h}", {int(rng.choice(srv))})
        sessions[h].add(svc)

    entry = [int(h) for h in rng.choice(ws, size=3, replace=False)] + dmz
    return Network(hosts, accounts, {k: set(v) for k, v in ZONE_REACH.items()}, sessions, entry, seed)
