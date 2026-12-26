import json
import threading
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path
from uuid import uuid4

from . import check, label, models, sources

ROOT = Path(__file__).resolve().parent.parent
AT_ONCE = 8
lock = threading.Lock()


def save(result, folder):
    folder.mkdir(exist_ok=True)
    path = folder / (uuid4().hex + ".json")
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")
    tmp.replace(path)


def read(claim, words, batch):
    """One batch, tried twice. A string is the reason why these abstracts stay unread."""
    for _ in range(2):
        try:
            return check.read(claim, words, batch)
        except RuntimeError as exc:
            sources.pause(models.stop)
            reason = str(exc)
    return reason


def execute(claim, emit, folder=ROOT/"runs", get=sources.download):
    if not lock.acquire(False):
        return dict(status="busy", message="A check is already running.")
    try:
        models.stop.clear()
        claim = claim.strip()
        if len(claim) > 500:
            return dict(status="invalid", message="Please keep the claim under 500 characters.")
        if check.refused(claim):
            return dict(status="refused", message=check.REFUSAL)
        if not claim:
            return dict(status="invalid", message=check.GUIDE)
        words = check.words(claim)
        if isinstance(words, str):
            return dict(status="refused" if words == check.REFUSAL else "invalid", message=words)

        def same(doubts):
            try:
                return check.same(words, doubts)
            except RuntimeError:
                return ()  # The page lists these names as left out.
        counts, papers = sources.search(words, models.stop, emit, get, same)
        offered = confirmed = unread = 0
        rows = {}
        # Ollama answers one request at a time.
        with ThreadPoolExecutor(1 if models.model.startswith("ollama:") else AT_ONCE) as pool:
            work = {pool.submit(read, claim, words, papers[i:i+10]): papers[i:i+10]
                    for i in range(0, len(papers), 10)}
            for future in as_completed(work):
                sources.pause(models.stop)
                batch = work[future]
                answers = future.result()
                if isinstance(answers, str):
                    unread += len(batch)
                    reason = answers
                    continue
                for paper in batch:
                    i = paper["pmid"]
                    rows[i], n, valid = check.verify(paper, answers[i], words["names"])
                    offered += n
                    confirmed += valid
                emit("quotes", [confirmed, offered])
                emit("dots", [rows[p["pmid"]]["sort"] if p["pmid"] in rows else "" for p in papers])
        sources.pause(models.stop)
        if unread * 4 > len(papers):
            raise RuntimeError(f"{unread} of {len(papers)} abstracts were not read. {reason}")
        done = [rows[p["pmid"]] for p in papers if p["pmid"] in rows]
        studies = [r for r in done if r["human"]]
        studies.sort(key=lambda r: (not r["tests"], check.KINDS.index(r["kind"]) if r["kind"] in check.KINDS else 9))
        reviews = sorted((r for r in done if r["pooled"]), key=lambda r: r["year"], reverse=True)[:3]
        sorts = Counter(r["sort"] for r in done)
        trials = {r["pmid"] for r in studies if r["tests"] and r["kind"] == "randomised trial"}
        result = dict(status="done", claim=claim, words=words, counts=counts,
                      model=models.model, fake=models.model.startswith("fake:"), studies=studies, reviews=reviews,
                      sorts={k: sorts[k] for k in ("claim", "people", "other", "lab")}, unread=unread,
                      confirmed=confirmed, offered=offered, discarded=offered-confirmed,
                      checked=datetime.now().astimezone().isoformat(timespec="seconds"),
                      **label.summarize(counts, studies, unread, reviews, sources.apart([p for p in papers if p["pmid"] in trials], words["names"])))
        save(result, folder)
        return result
    except Exception as exc:
        if models.stop.is_set():
            return dict(status="stopped", message="Check stopped.")
        reason = str(exc) if type(exc) is RuntimeError else "A source, model or local file was unavailable."
        return dict(status="failed", label=label.FAILED, message=reason)
    finally:
        lock.release()
