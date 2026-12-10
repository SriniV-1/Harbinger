"""Enterprise network model for attack simulation.

A network is a set of hosts in zones, accounts with credentials, and the
relationships attackers abuse: which zones can reach which, which services run
where (and how exploitable they are), where privileged sessions leave reusable
credentials, and which accounts are admins on which hosts. Decoys are hosts or
credentials that no legitimate user touches: any attacker interaction with one
is a detection.
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Service:
    name: str              # e.g. "smb", "http", "rdp"
    exploit_p: float       # chance one exploit attempt gives a foothold (0 = not vulnerable)
    noise: float           # chance an attempt is detected by ordinary monitoring


@dataclass
class Host:
    id: int
    name: str
    zone: str
    services: list[Service] = field(default_factory=list)
    value: float = 0.0     # crown jewels > 0
    decoy: bool = False


@dataclass
class Account:
    id: int
    name: str
    admin_on: set[int] = field(default_factory=set)     # host ids where this account is local admin
    domain_admin: bool = False
    decoy: bool = False


@dataclass
class Network:
    hosts: list[Host]
    accounts: list[Account]
    zone_reach: dict[str, set[str]]            # zone -> zones it can open connections to
    sessions: dict[int, set[int]]              # host id -> account ids with cached credentials there
    entry_hosts: list[int]                     # where attacks start (phished workstation, exposed server)
    seed: int = 0

    def can_reach(self, src: int, dst: int) -> bool:
        a, b = self.hosts[src].zone, self.hosts[dst].zone
        return a == b or b in self.zone_reach.get(a, set())

    def admin_hosts(self, account_id: int) -> set[int]:
        acc = self.accounts[account_id]
        if acc.domain_admin:
            return {h.id for h in self.hosts}
        return set(acc.admin_on)

    @property
    def crown_jewels(self) -> list[int]:
        return [h.id for h in self.hosts if h.value > 0 and not h.decoy]

    def add_decoy_host(self, zone: str, like: int, name: str | None = None) -> int:
        """A honey host that copies the services of `like` (so it looks real), placed in `zone`."""
        tmpl = self.hosts[like]
        hid = len(self.hosts)
        svcs = [Service(s.name, max(s.exploit_p, 0.5), s.noise) for s in tmpl.services] or [Service("smb", 0.5, 0.1)]
        self.hosts.append(Host(hid, name or f"decoy-{hid}", zone, svcs, value=0.0, decoy=True))
        self.sessions[hid] = set()
        return hid

    def add_decoy_credential(self, on_host: int, admin_on: set[int], name: str | None = None) -> int:
        """A honey credential cached on `on_host` that claims admin rights on `admin_on`."""
        aid = len(self.accounts)
        self.accounts.append(Account(aid, name or f"svc-backup-{aid}", set(admin_on), decoy=True))
        self.sessions.setdefault(on_host, set()).add(aid)
        return aid
