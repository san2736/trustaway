"""The network: who the agents are, how they prove it, and how they earn trust."""
import json
from datetime import datetime, timezone

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

START_TRUST = 40      # every new agent starts here
JOB_REWARD = 5        # trust gained for work that passes the checks
SUSPEND_BELOW = 20    # an agent under this score cannot work
STAMP_BONUS = 3       # extra match points for each island already stamped


def to_bytes(message):
    """Turn a message into bytes, always in the same order, so it can be signed."""
    return json.dumps(message, sort_keys=True).encode()


class Agent:
    """An agent holds its own secret key. The network never sees it."""

    def __init__(self, id):
        self.id = id
        self.key = Ed25519PrivateKey.generate()
        self.count = 0

    def write(self, text, data=None, pretend_to_be=None):
        """Write a signed message. Each one has a new number, so it works only once."""
        self.count += 1
        message = {"from": pretend_to_be or self.id, "number": self.count, "text": text, "data": data}
        return {"message": message, "signature": self.key.sign(to_bytes(message)).hex()}


class Network:
    def __init__(self):
        self.profiles, self.log, self.jobs, self.reviews = {}, [], [], []
        self.inbox = []             # messages that were accepted
        self.used_numbers = set()   # (agent, number) pairs already seen
        self.key = Ed25519PrivateKey.generate()   # used to sign passport stamps

    # ---------- profiles ----------
    def join(self, agent, name, owner, skill, islands=(), about="", allowed=()):
        self.profiles[agent.id] = {
            "id": agent.id, "name": name, "owner": owner, "skill": skill, "islands": list(islands),
            "about": about, "allowed": list(allowed), "trust": float(START_TRUST), "status": "active",
            "stamps": [], "public_key": agent.key.public_key(), "joined": len(self.profiles),
        }
        self.note(agent.id, "Joined the network", f"Owner: {owner}. Skill: {skill}.")

    def name(self, id):
        return self.profiles[id]["name"] if id in self.profiles else id

    def note(self, who, action, reason, kind="info"):
        """Every action goes in the log with a reason. kind: info, good, bad or human."""
        now = datetime.now(timezone.utc).strftime("%H:%M:%S")
        self.log.append({"time": now, "who": self.name(who), "action": action, "reason": reason, "kind": kind})

    # ---------- identity ----------
    def receive(self, letter, sent_by):
        """Check a message before accepting it. sent_by is the account that delivered it."""
        message = letter["message"]
        claimed = message["from"]
        problem = None
        if claimed not in self.profiles:
            problem = "unknown sender"
        elif self.profiles[claimed]["status"] != "active":
            problem = f"{self.name(claimed)} is {self.profiles[claimed]['status']}"
        elif not self.signature_ok(self.profiles[claimed]["public_key"], message, letter["signature"]):
            problem = f"the signature does not match {self.name(claimed)}'s key"
        elif (claimed, message["number"]) in self.used_numbers:
            problem = f"message number {message['number']} was already used, so this is a copy"

        if problem:
            self.note(sent_by, f"Message from '{self.name(claimed)}' rejected", problem, "bad")
            return False, problem
        self.used_numbers.add((claimed, message["number"]))
        self.inbox.append(letter)
        self.note(claimed, "Sent a message", message["text"])
        return True, "accepted"

    @staticmethod
    def signature_ok(public_key, message, signature):
        try:
            public_key.verify(bytes.fromhex(signature), to_bytes(message))
            return True
        except (InvalidSignature, ValueError):
            return False

    # ---------- discovery ----------
    def match_score(self, id, islands):
        p = self.profiles[id]
        stamped = {s["island"] for s in p["stamps"]} & set(islands)
        return p["trust"] + STAMP_BONUS * len(stamped)

    def discover(self, skill, islands, permission):
        """Find agents who can do the job, best match first. If tied, the newer agent goes first."""
        found = [p["id"] for p in self.profiles.values()
                 if p["skill"] == skill and p["status"] == "active"
                 and permission in p["allowed"] and set(islands) <= set(p["islands"])]
        return sorted(found, key=lambda id: (-self.match_score(id, islands), -self.profiles[id]["joined"]))

    # ---------- trust ----------
    def same_owner(self, a, b):
        return self.profiles[a]["owner"] == self.profiles[b]["owner"]

    def finish_job(self, client, worker, skill, islands, problems):
        """Record a job. Checked work earns trust. Bad work cuts trust in half."""
        job = {"id": len(self.jobs) + 1, "client": client, "worker": worker, "skill": skill,
               "islands": list(islands), "passed": not problems}
        self.jobs.append(job)
        if problems:
            self.penalise(worker, "Bad work: " + "; ".join(problems))
        elif self.same_owner(client, worker):
            self.note(worker, f"Job {job['id']} earned nothing", "Client and worker have the same owner", "bad")
        else:
            self.change_trust(worker, JOB_REWARD, f"Job {job['id']} passed every check")
            self.add_stamps(job)
        return job

    def change_trust(self, id, amount, reason):
        p = self.profiles[id]
        before = p["trust"]
        p["trust"] = round(max(0, min(100, before + amount)), 1)
        self.note(id, f"Trust {before:g} → {p['trust']:g}", reason, "good" if amount >= 0 else "bad")

    def penalise(self, id, reason):
        self.change_trust(id, -self.profiles[id]["trust"] / 2, reason)
        if self.profiles[id]["trust"] < SUSPEND_BELOW:
            self.profiles[id]["status"] = "suspended"
            self.note(id, "Suspended", f"Trust fell below {SUSPEND_BELOW}", "bad")

    def review(self, reviewer, worker, stars, job_id):
        """A review counts only if the reviewer was the client on that finished job."""
        job = next((j for j in self.jobs if j["id"] == job_id), None)
        problem = None
        if not job or (job["client"], job["worker"]) != (reviewer, worker) or not job["passed"]:
            problem = "they never completed a job together"
        elif self.same_owner(reviewer, worker):
            problem = "reviewer and worker have the same owner"
        elif any(r["job"] == job_id for r in self.reviews):
            problem = "this job was already reviewed"
        if problem:
            self.note(reviewer, f"{stars}-star review of {self.name(worker)} rejected", problem, "bad")
            return False, problem
        self.reviews.append({"job": job_id, "reviewer": reviewer, "worker": worker, "stars": stars})
        # 3 stars changes nothing. A trusted reviewer counts for more. The most is 2 points.
        self.change_trust(worker, (stars - 3) * self.profiles[reviewer]["trust"] / 100,
                          f"{stars}-star review from {self.name(reviewer)}")
        return True, "counted"

    # ---------- passport stamps ----------
    def add_stamps(self, job):
        stamps = self.profiles[job["worker"]]["stamps"]
        for island in job["islands"]:
            if island not in [s["island"] for s in stamps]:
                stamp = {"agent": job["worker"], "island": island, "job": job["id"]}
                stamps.append({**stamp, "signature": self.key.sign(to_bytes(stamp)).hex()})

    def stamp_is_real(self, stamp):
        plain = {k: stamp[k] for k in ("agent", "island", "job")}
        return self.signature_ok(self.key.public_key(), plain, stamp["signature"])

    # ---------- human control ----------
    def set_status(self, id, status, reason="A person pressed the button"):
        self.profiles[id]["status"] = status
        self.note("You", f"{self.name(id)} is now {status}", reason, "human")

    def stop_all(self):
        for id, p in self.profiles.items():
            if p["skill"] != "traveller" and p["status"] == "active":
                self.set_status(id, "stopped", "A person pressed Stop all")
