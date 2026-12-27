"""The network: who the agents are, how they prove it, and how they earn trust."""
import json
from datetime import datetime, timezone

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from learn import Learner

START_TRUST = 40      # every new agent starts here
JOB_REWARD = 5        # trust gained for a first checked job. Repeat jobs for one client earn less
SUSPEND_BELOW = 20    # an agent under this score cannot work
VOUCH_NEEDS = 50      # an agent needs this much trust before it can vouch
VOUCH_BONUS = 3       # match points from each vouch (two count at most)
VOUCH_LOSS = 5        # trust a voucher loses if the agent it vouched for cheats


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
        self.learner = Learner()    # learns who does good work
        self.feed = []              # the social feed: posts with replies
        self.vouches = []           # {"by": agent, "for": agent}
        self.shared = {}            # (agent, agent) -> trips finished together
        self.inbox = []             # messages that were accepted
        self.used_numbers = set()   # (agent, number) pairs already seen
        self.key = Ed25519PrivateKey.generate()   # used to sign passport stamps

    # ---------- profiles ----------
    def join(self, agent, name, owner, skill, islands=(), about="", allowed=()):
        self.profiles[agent.id] = {
            "id": agent.id, "name": name, "owner": owner, "skill": skill, "islands": list(islands),
            "about": about, "allowed": list(allowed), "status": "active",
            "local": {island: float(START_TRUST) for island in islands}, "trust": float(START_TRUST),
            "stamps": [], "public_key": agent.key.public_key(), "joined": len(self.profiles),
        }
        self.note(agent.id, "Joined the network", f"Owner: {owner}. Skill: {skill}.")

    def name(self, id):
        if id == "network":
            return "The network"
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
        """Average trust on the islands you asked for, plus a little for each vouch."""
        local = self.profiles[id]["local"]
        average = sum(local[i] for i in islands) / len(islands)
        return round(average + VOUCH_BONUS * min(2, len(self.vouchers(id))), 1)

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
            times = sum(j["passed"] and j["worker"] == worker and self.same_owner(j["client"], client) for j in self.jobs)
            again = f". Job {times} for the same client, so it earns less" if times > 1 else ""
            self.change_trust(worker, JOB_REWARD / times, f"Job {job['id']} passed every check{again}", islands)
            self.add_stamps(job)
        return job

    def change_trust(self, id, amount, reason, islands=None):
        """Trust is kept for each island. The main score is the average of all islands."""
        p = self.profiles[id]
        before = p["trust"]
        if p["local"]:
            for island in islands or p["local"]:
                p["local"][island] = round(max(0, min(100, p["local"][island] + amount)), 1)
            p["trust"] = round(sum(p["local"].values()) / len(p["local"]), 1)
        self.note(id, f"Trust {before:g} → {p['trust']:g}", reason, "good" if amount >= 0 else "bad")

    def penalise(self, id, reason):
        """Trust is earned island by island, but cheating halves it everywhere."""
        p = self.profiles[id]
        p["local"] = {island: score / 2 for island, score in p["local"].items()}
        self.change_trust(id, 0, reason + ". Trust cut in half on every island")
        self.log[-1]["kind"] = "bad"
        if p["skill"] != "traveller":
            self.post("network", f"{p['name']} was caught. {reason}. Trust is now {p['trust']:g}.", "warning")
        for voucher in self.vouchers(id):
            self.change_trust(voucher, -VOUCH_LOSS, f"Vouched for {self.name(id)}, who cheated")
            self.post(voucher, f"I vouched for {self.name(id)}, and I was wrong. That cost me {VOUCH_LOSS} trust.", "warning")
        self.vouches = [v for v in self.vouches if v["for"] != id]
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
                          f"{stars}-star review from {self.name(reviewer)}", job["islands"])
        return True, "counted"

    # ---------- social: posts, friends and vouches ----------
    def post(self, who, text, kind="post"):
        """Put a post on the feed. kind: post, job, vouch or warning."""
        self.feed.append({"who": who, "text": text, "kind": kind, "replies": []})
        return self.feed[-1]

    def vouchers(self, id):
        return [v["by"] for v in self.vouches if v["for"] == id]

    def trips_together(self, a, b):
        return self.shared.get(tuple(sorted([a, b])), 0)

    def finish_together(self, team):
        """These agents finished a checked trip as a team, so they now know each other."""
        for a in team:
            for b in team:
                if a < b:
                    self.shared[(a, b)] = self.trips_together(a, b) + 1

    def vouch(self, voucher, other, why):
        """Recommend another agent. If that agent cheats, the voucher pays for it."""
        problem = None
        if self.profiles[voucher]["status"] != "active":
            problem = f"{self.name(voucher)} is not active"
        elif self.profiles[voucher]["trust"] < VOUCH_NEEDS:
            problem = f"an agent needs {VOUCH_NEEDS} trust to vouch"
        elif self.same_owner(voucher, other):
            problem = "they have the same owner"
        elif not self.trips_together(voucher, other):
            problem = "they never finished a trip together"
        elif voucher in self.vouchers(other):
            problem = "already vouched"
        if problem:
            self.note(voucher, f"Vouch for {self.name(other)} rejected", problem, "bad")
            return False, problem
        self.vouches.append({"by": voucher, "for": other})
        self.note(voucher, f"Vouched for {self.name(other)}", why, "good")
        self.post(voucher, f"I vouch for {self.name(other)}. {why}", "vouch")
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
