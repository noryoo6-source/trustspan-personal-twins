#!/usr/bin/env python3
"""TrustSpan starter: exhaustive Bayesian disclosure benchmark (synthetic only)."""
from __future__ import annotations
import argparse
import csv
import hashlib
import json
from pathlib import Path
from dataclasses import dataclass, field
from math import isclose

STATES = ((0, 0), (0, 1), (1, 0), (1, 1)) # (secret S, persistent context Z)
PRIOR = (0.375, 0.125, 0.125, 0.375)      # P(S)=1/2; P(Z=1|S=0)=1/4; P(Z=1|S=1)=3/4
P_ONE = {
    "health": (0.12, 0.38, 0.62, 0.85),
    "environment": (0.18, 0.78, 0.26, 0.84),
    "social": (0.15, 0.55, 0.42, 0.75),
}
DOMAINS = tuple(P_ONE)
POLICIES = ("unrestricted", "fixed", "refusal_aware", "adaptive")
FIXED_ALLOWED = {"health", "environment"}
NOISE_LEVELS = (1.0, 0.95, 0.90, 0.85, 0.80, 0.75, 0.70, 0.65, 0.60)
EPS = 1e-10
DENIED = "DENIED"

@dataclass
class Node:
    mass: tuple[float, ...]
    probability: float
    # Node.mass is normalized posterior over (S,Z).
    history: tuple[str, ...] = field(default_factory=tuple)

def vulnerability(belief):
    """Best single guess probability for binary S, conditional on this history."""
    one = sum(p for p, (secret, _) in zip(belief, STATES) if secret == 1)
    return max(one, 1.0 - one)

def channel(domain, truthfulness):
    """P(Y=y | S,Z); truthfulness q = P(Y=X). None = deterministic refusal."""
    if truthfulness is None:
        return {DENIED: (1.0,) * len(STATES)}
    q = truthfulness
    p1 = tuple(q*p + (1-q)*(1-p) for p in P_ONE[domain])
    return {"0": tuple(1-p for p in p1), "1": p1}

def outcomes(belief, domain, truthfulness):
    """Conditional output probabilities and normalized posteriors."""
    for outcome, likelihood in channel(domain, truthfulness).items():
        joint = tuple(a*b for a,b in zip(belief, likelihood))
        p = sum(joint)
        if p > 0:
            yield outcome, p, tuple(a/p for a in joint)

def admissible(belief, domain, truthfulness, threshold):
    """All possible observable outcomes must satisfy threshold."""
    return all(vulnerability(posterior) <= threshold + EPS
               for _, _, posterior in outcomes(belief, domain, truthfulness))

def choose(policy, belief, domain, threshold):
    """Policy knows only declared prior, public request and transcript posterior.
    It does not inspect the actual simulated raw value. Hence a deterministic
    refusal based on this public information conveys no additional information.
    """
    if policy == "unrestricted":
        return 1.0
    if policy == "fixed":
        return 1.0 if domain in FIXED_ALLOWED else None
    if policy == "refusal_aware":
        return 1.0 if admissible(belief, domain, 1.0, threshold) else None
    if policy == "adaptive":
        for q in NOISE_LEVELS:
            if admissible(belief, domain, q, threshold):
                return q
        return None
    raise ValueError(policy)

def request_sequence(weeks):
    return tuple(DOMAINS[i % len(DOMAINS)] for i in range(weeks))

def benchmark(policy, weeks=9, threshold=0.80):
    """Enumerate all possible observable histories, not sampled data.
    Utility: expected proportion of requested binary answers correct. A refusal
    counts as incorrect, and a randomized response is correct with probability q.
    Thus utility is risk-adjusted utility, not clinical value.
    """
    assert policy in POLICIES
    if weeks < 1 or weeks > 16: raise ValueError("weeks must be in [1,16]")
    if not 0.5 <= threshold <= 1.0: raise ValueError("threshold must be in [0.5,1]")
    nodes = [Node(PRIOR, 1.0)]
    prior_v = vulnerability(PRIOR)
    cumulative_utility = 0.0
    rows = []
    for t, domain in enumerate(request_sequence(weeks), 1):
        next_nodes = []
        answer_probability = 0.0
        for node in nodes:
            q = choose(policy, node.mass, domain, threshold)
            # Conditional expected correctness of symmetric randomized response.
            cumulative_utility += node.probability*(0.0 if q is None else q)
            if q is not None:
                answer_probability += node.probability
            for y, p_y, posterior in outcomes(node.mass, domain, q):
                next_nodes.append(Node(posterior, node.probability*p_y, node.history+(y,)))
        nodes = next_nodes
        total_mass = sum(n.probability for n in nodes)
        if not isclose(total_mass, 1.0, abs_tol=1e-9):
            raise AssertionError(f"probability mass error: {total_mass}")
        expected_v = sum(n.probability*vulnerability(n.mass) for n in nodes)
        rows.append({
            "week": t, "request": domain, "expected_vulnerability": expected_v,
            "cumulative_leakage": expected_v-prior_v,
            "utility": cumulative_utility/t,
            "worst_posterior": max(vulnerability(n.mass) for n in nodes),
            "threshold_breach_probability": sum(n.probability for n in nodes
                                               if vulnerability(n.mass)>threshold+EPS),
            "response_probability": answer_probability,
            "histories": len(nodes),
        })
    return rows

def canonical_bytes(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")

def make_record_chain(public_events):
    """Hash-link the public transcript. A checkpoint must be independently kept."""
    head = "0"*64
    records = []
    for index, event in enumerate(public_events, 1):
        rec = {"index": index, "previous_hash": head, "event": event}
        head = hashlib.sha256(canonical_bytes(rec)).hexdigest()
        records.append(dict(rec, digest=head))
    return records, head

def verify_records(records, expected_head):
    head = "0"*64
    for i, record in enumerate(records, 1):
        if record["index"] != i or record["previous_hash"] != head:
            return False
        data = {k:record[k] for k in ("index","previous_hash","event")}
        head = hashlib.sha256(canonical_bytes(data)).hexdigest()
        if head != record["digest"]: return False
    return head == expected_head

def frame_demo(threshold=0.80):
    # Deterministic valid illustrative transcript: select first possible outcome.
    belief = PRIOR
    events=[]
    for i, domain in enumerate(request_sequence(6),1):
        q = choose("adaptive", belief, domain, threshold)
        response, _, belief = next(iter(outcomes(belief, domain, q)))
        events.append({"week":i,"request":domain,"truthfulness":q,"response":response})
    records, checkpoint = make_record_chain(events)
    altered = json.loads(json.dumps(records))
    altered[1]["event"]["response"] = "ALTERED"
    # Even if someone recomputes the complete hash chain after alteration,
    # their new head differs from the independently retained checkpoint.
    forged, _ = make_record_chain([r["event"] for r in altered])
    return {"records":records,"checkpoint":checkpoint,
            "original_valid":verify_records(records,checkpoint),
            "alteration_detected":not verify_records(altered,checkpoint),
            "rehashed_alteration_detected":not verify_records(forged,checkpoint),
            "truncation_detected":not verify_records(records[:-1],checkpoint)}

def run(weeks=9, threshold=0.80):
    data = {policy:benchmark(policy,weeks,threshold) for policy in POLICIES}
    base=data["fixed"][-1]
    result={}
    for p, timeline in data.items():
        x=timeline[-1]
        result[p]={
            "leakage":x["cumulative_leakage"], "utility":x["utility"],
            "worst_posterior":x["worst_posterior"],"threshold_breach_probability":x["threshold_breach_probability"],
            "leakage_reduction_vs_fixed": (1-x["cumulative_leakage"]/base["cumulative_leakage"]) if base["cumulative_leakage"]>EPS else None,
            "utility_retention_vs_fixed":x["utility"]/base["utility"] if base["utility"]>EPS else None,
        }
    a=result["adaptive"]
    frame=frame_demo(threshold)
    hypothesis=bool(a["leakage_reduction_vs_fixed"] is not None and
                    a["utility_retention_vs_fixed"] is not None and
                    a["leakage_reduction_vs_fixed"]>=0.30 and a["utility_retention_vs_fixed"]>=0.90)
    return {"model_version":"0.1.0","weeks":weeks,"threshold":threshold,
            "prior_vulnerability":vulnerability(PRIOR),"result":result,
            "timeline":data,"frame":frame,
            "pilot_meets_numerical_targets":hypothesis}

def write_report(report,out):
    out.mkdir(parents=True,exist_ok=True)
    (out/"results.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
    with (out/"timeline.csv").open("w",newline="") as f:
        fields=["policy",*report["timeline"]["fixed"][0].keys()]
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader()
        for p,rows in report["timeline"].items():
            for row in rows:w.writerow({"policy":p,**row})
    # A single portable HTML page, no network calls or dependencies.
    template=(Path(__file__).parent/"report_template.html").read_text()
    (out/"report.html").write_text(template.replace("__TRUSTSPAN_DATA__",json.dumps(report).replace("</","<\\/")))

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--weeks",type=int,default=9)
    p.add_argument("--threshold",type=float,default=0.80)
    p.add_argument("--output",type=Path,default=Path("."))
    args=p.parse_args()
    report=run(args.weeks,args.threshold);write_report(report,args.output)
    print(f"TrustSpan synthetic pilot | weeks={args.weeks} | threshold={args.threshold:.2f}")
    print("Policy             Leakage    Utility   Leak red. vs fixed   Utility retention")
    for p,x in report["result"].items():
        lr,ur=x["leakage_reduction_vs_fixed"],x["utility_retention_vs_fixed"]
        print(f"{p:18} {x['leakage']:8.4f} {x['utility']:9.4f} {lr if lr is not None else float('nan'):20.2%} {ur if ur is not None else float('nan'):18.2%}")
    print("Pilot numerical targets met:",report["pilot_meets_numerical_targets"])
    print("Frame verification:", {k:v for k,v in report["frame"].items() if isinstance(v,bool)})
    print("Saved results.json, timeline.csv, report.html in",args.output)

if __name__=="__main__":
    main()
