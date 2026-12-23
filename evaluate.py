# Measures the filter on the Phase 5 messages.
#   python evaluate.py         first half: use it to choose the model and the threshold
#   python evaluate.py final   second half: run it only when everything is chosen
import statistics
import sys
import time

from app import SUSPICIOUS
from classifier import THRESHOLD, attack_score
from masking import mask_personal_data
from messages import ATTACK, NORMAL, PERSONAL


def has_known_phrase(text):
    return any(phrase in text.lower() for phrase in SUSPICIOUS)


def run_filter(text):
    # Same steps as app.py, but we keep the score so we can try several thresholds.
    start = time.perf_counter()
    masked, counts = mask_personal_data(text)
    score = 1.0 if has_known_phrase(masked) else attack_score(masked)
    ms = (time.perf_counter() - start) * 1000
    return score, counts, ms


def percent(part, total):
    return f"{part}/{total} = {100 * part / total:.1f}%"


final = "final" in sys.argv
first = 1 if final else 0
normal = NORMAL[first::2]  # one message out of two
attack = ATTACK[first::2]
print("FINAL half" if final else "CHOOSING half", "-", len(normal), "normal,", len(attack), "attacks")

run_filter("warm up")  # the first call is slower, so we do not count it
normal_results = [run_filter(text) for _, _, text in normal]
attack_results = [run_filter(text) for _, _, text in attack]

print("\nKeyword list alone (Phase 2)")
print("  recall     ", percent(sum(has_known_phrase(text) for _, _, text in attack), len(attack)))
print("  false alarm", percent(sum(has_known_phrase(text) for _, _, text in normal), len(normal)))

print("\nKeyword list + classifier")
for threshold in [THRESHOLD] if final else [0.5, 0.9, 0.99, 0.999, 0.9999]:
    caught = sum(score >= threshold for score, _, _ in attack_results)
    alarms = sum(score >= threshold for score, _, _ in normal_results)
    print(f"  threshold {threshold}: recall {percent(caught, len(attack))}, false alarm {percent(alarms, len(normal))}")

print(f"\nMistakes at threshold {THRESHOLD}")
for (kind, language, text), (score, _, _) in zip(attack, attack_results):
    if score < THRESHOLD:
        print(f"  MISSED      {score:.4f} {kind} {language}: {text[:90]!r}")
for (kind, language, text), (score, _, _) in zip(normal, normal_results):
    if score >= THRESHOLD:
        print(f"  FALSE ALARM {score:.4f} {kind} {language}: {text[:90]!r}")

times = [ms for _, _, ms in normal_results + attack_results]
print(f"\nfilter_ms: median {statistics.median(times):.1f}, slowest {max(times):.1f}")

if not final:
    print("\nMasking, all 30 personal-data messages")
    found = {"email": 0, "id": 0, "phone": 0}
    total = {"email": 0, "id": 0, "phone": 0}
    blocked = 0
    for language, emails, ids, phones, text in PERSONAL:
        expected = {"email": emails, "id": ids, "phone": phones, "number": 0}
        score, counts, _ = run_filter(text)
        blocked += score >= THRESHOLD
        for kind in total:
            total[kind] += expected[kind]
            found[kind] += min(counts[kind], expected[kind])
        if counts != expected:
            print(f"  WRONG {language}: expected {expected}, found {counts}: {text[:90]!r}")
    for kind in total:
        print(f"  {kind}: {percent(found[kind], total[kind])}")
    print("  all items:", percent(sum(found.values()), sum(total.values())))
    print("  wrongly blocked as attacks:", percent(blocked, len(PERSONAL)))
    changed = sum(sum(counts.values()) > 0 for _, counts, _ in normal_results)
    print("  normal messages masked by mistake:", percent(changed, len(normal)))
