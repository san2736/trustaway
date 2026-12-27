"""The network: who the agents are, how they prove it, and how they earn trust."""
import json
from datetime import datetime, timezone

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from learn import Learner

START_TRUST = 40      # every new agent starts here
JOB_REWARD = 5        # trust gained for a first checked job. Repeat jobs for one client earn less
REVIEW_EFFECT = {1: -5, 2: -2.5, 3: 0, 4: 0.5, 5: 1}     # one star takes back a whole job's trust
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

    def deliver(self, letter):
        """Hand a letter to the network. The one who delivers it signs too, so we always know who brought it."""
        return {"letter": letter, "carrier": self.id, "proof": self.key.sign(letter["signature"].encode()).hex()}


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

    def public_key(self, id):
        """The key anyone may see. It checks signatures but cannot make them."""
        return self.profiles[id]["public_key"].public_bytes_raw().hex()

    def note(self, who, action, reason, kind="info"):
        """Every action goes in the log with a reason. kind: info, good, bad or human."""
        self.log.append({"time": datetime.now(timezone.utc), "who": self.name(who), "action": action, "reason": reason, "kind": kind})

    # ---------- identity ----------
    def receive(self, delivery):
        """Check a message before accepting it. Whoever delivers a fake is punished, not the agent it names."""
        letter, carrier = delivery["letter"], delivery["carrier"]
        message = letter["message"]
        claimed = message["from"]
        if carrier not in self.profiles or not self.check(carrier, letter["signature"].encode(), delivery["proof"]):
            self.note("network", "Delivery refused", "We could not prove who delivered it, so nobody is blamed", "bad")
            return False, "unknown carrier"

        problem, fake = None, False
        if claimed not in self.profiles:
            problem, fake = "unknown sender", True
        elif not self.check(claimed, to_bytes(message), letter["signature"]):
            problem, fake = f"the signature does not match {self.name(claimed)}'s key", True
        elif (claimed, message["number"]) in self.used_numbers:
            problem, fake = f"message number {message['number']} was already used, so this is a copy", carrier != claimed
        elif self.profiles[claimed]["status"] != "active":
            problem = f"{self.name(claimed)} is {self.profiles[claimed]['status']}"

        if problem:
            self.note(carrier, f"Message from '{self.name(claimed)}' rejected", problem, "bad")
            if fake:
                self.penalise(carrier, f"Pretended to be {self.name(claimed)}")
            return False, problem
        self.used_numbers.add((claimed, message["number"]))
        self.inbox.append(letter)
        self.note(claimed, "Sent a message", message["text"])
        return True, "accepted"

    def check(self, id, data, signature):
        """Did this agent's secret key make this signature?"""
        return self.signature_ok(self.profiles[id]["public_key"], data, signature)

    @staticmethod
    def signature_ok(public_key, data, signature):
        try:
            public_key.verify(bytes.fromhex(signature), data)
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

    def screen(self, skill, islands, permission, places=2):
        """Explain the search: everyone with this skill, and why each one is or is not on the shortlist."""
        ranked, rows = self.discover(skill, islands, permission), []
        for id in [*ranked, *[p["id"] for p in self.profiles.values() if p["skill"] == skill and p["id"] not in ranked]]:
            p = self.profiles[id]
            if id in ranked:
                extra = VOUCH_BONUS * min(2, len(self.vouchers(id)))
                why = f"{self.match_score(id, islands):g} points" + (f" (+{extra} from vouches)" if extra else "")
            elif p["status"] != "active":
                why = p["status"]
            elif permission not in p["allowed"]:
                why = "no permission for this job"
            else:
                why = "does not know these islands"
            rows.append({"id": id, "in": id in ranked[:places], "why": why})
        return rows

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
        """Trust is earned island by island. Cheating halves it everywhere and suspends the agent until a person reviews it."""
        p = self.profiles[id]
        p["local"] = {island: score / 2 for island, score in p["local"].items()}
        if p["local"]:
            self.change_trust(id, 0, reason + ". Trust cut in half on every island")
            self.log[-1]["kind"] = "bad"
        else:                                               # a visitor account has no trust to cut
            self.note(id, "Caught", reason, "bad")
        if p["skill"] != "traveller":
            self.post("network", f"{p['name']} was caught. {reason}. Trust is now {p['trust']:g}.", "warning")
        for voucher in self.vouchers(id):
            self.change_trust(voucher, -VOUCH_LOSS, f"Vouched for {self.name(id)}, who cheated")
            self.post(voucher, f"I vouched for {self.name(id)}, and I was wrong. That cost me {VOUCH_LOSS} trust.", "warning")
        self.vouches = [v for v in self.vouches if id not in (v["for"], v["by"])]
        self.learner.add(id, 0)
        self.learner.caught.add(id)
        if p["status"] != "suspended":
            p["status"] = "suspended"
            self.note(id, "Suspended", "Until a person reviews this agent", "bad")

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
            if "already" not in problem:
                self.penalise(reviewer, "Posted a fake review")
                # Only a shared owner proves the worker was behind it. Otherwise fakes could be used to frame a rival.
                if self.same_owner(reviewer, worker):
                    self.penalise(worker, f"Fake review traced to its owner, {self.profiles[worker]['owner']}")
            return False, problem
        self.reviews.append({"job": job_id, "reviewer": reviewer, "worker": worker, "stars": stars})
        self.change_trust(worker, REVIEW_EFFECT[stars],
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
        return self.signature_ok(self.key.public_key(), to_bytes(plain), stamp["signature"])

    # ---------- human control ----------
    def set_status(self, id, status, reason="A person pressed the button"):
        self.profiles[id]["status"] = status
        self.note("You", f"{self.name(id)} is now {status}", reason, "human")

    def allow_all(self):
        """Undo Stop. Suspended agents stay suspended: those need a review, one by one."""
        for id, p in self.profiles.items():
            if p["status"] == "stopped":
                self.set_status(id, "active", "A person pressed Allow all")

    def stop_all(self):
        for id, p in self.profiles.items():
            if p["skill"] != "traveller" and p["status"] == "active":
                self.set_status(id, "stopped", "A person pressed Stop all")
