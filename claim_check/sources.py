"""Public, read-only searches. Only validated terms and numeric IDs go on the wire."""
import json
import re
import ssl
import threading
import time
import unicodedata
import xml.etree.ElementTree as ET
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from difflib import SequenceMatcher
from html import unescape
from http.client import HTTPException
from itertools import combinations
from urllib.error import HTTPError
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen

PUB = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/"
REG = "https://clinicaltrials.gov/api/v2/studies"
ALL = 240   # Read every abstract that could be about people when there are at most this many.
BEST = 80   # Otherwise read this many, trials first.
CERTIFICATES = ("Python can't check web certificates. On a Mac, open Applications, then your Python folder, "
                "and double-click Install Certificates.")
_gate = threading.Lock()
_next = 0.0


class Stopped(Exception):
    pass


def pause(stop, seconds=0):
    if stop.wait(max(seconds, 0)):
        raise Stopped()


def download(url, stop):
    global _next
    pub = url.startswith(PUB)
    for attempt in range(8):
        pause(stop)
        try:
            if pub:
                with _gate:
                    pause(stop, _next - time.monotonic())
                    _next = time.monotonic() + .35
            with urlopen(Request(url, headers={"User-Agent": "claim-check-demo"}), timeout=12) as response:
                return response.read()
        except (OSError, HTTPException) as exc:  # HTTPException: the connection dropped halfway
            if isinstance(getattr(exc, "reason", None), ssl.SSLCertVerificationError):
                raise RuntimeError(CERTIFICATES) from None
            # PubMed allows three requests a second for everybody on the same Wi-Fi together.
            busy = isinstance(exc, HTTPError)
            if busy:
                exc.close()
            if attempt == 7 or attempt == 3 and not busy:
                host = urlsplit(url).hostname
                source = "PubMed" if pub else "ClinicalTrials.gov" if host == "clinicaltrials.gov" else host
                raise RuntimeError(f"{source} did not respond. Check your internet connection, or try again in a minute.") from None
            pause(stop, min(.35 * 2**attempt, 3))


def text(node):
    """Some journals send web code such as "<br/>" and "&lt;" as part of the words."""
    s = "".join(node.itertext()) if node is not None else ""
    s = re.sub(r"</?(?:em|i|b|strong|su[bp])>", "", re.sub(r"<(?:br|/?p)\b[^<>]*>", " ", s))
    return unescape(s).strip()


def plain(name):
    """A name without case, spaces and hyphens, and with Greek letters written out."""
    letters = []
    for c in name.casefold():
        full = unicodedata.name(c, "")
        letters.append(full.split()[-1].casefold() if full.startswith("GREEK") else c if c.isalnum() else "")
    return "".join(letters)


def person(author):
    """Last name, first names if they are written out, and initials. Without accents, spaces and hyphens."""
    last, first, initials = ("".join(c for c in unicodedata.normalize("NFD", text(author.find(k)).casefold()) if c.isalpha())
                             for k in ("LastName", "ForeName", "Initials"))
    return (last, first if len(first) > len(initials) else "", initials) if last else None


def most_shared(papers):
    """On how many papers is the most frequent author? Kim Jihye and Kim Junghwan are two people."""
    names = defaultdict(lambda: defaultdict(set))
    for number, p in enumerate(papers):
        for last, first, initials in p["authors"]:
            names[last][first, initials].add(number)

    def same(one, other):
        # Older records only give initials, so a plain "Kim J" can be this person.
        return (one[0] == other[0] or len(other[0]) > 3 and one[0].startswith(other[0])) if other[0] else one[1].startswith(other[1])

    return max((len(set().union(*(found for other, found in group.items() if same(one, other))))
                for group in names.values() for one in group), default=0)


# NCT02065791 and other registration numbers, and names such as "the CREDENCE trial" or "Prevention Trial (SELECT)"
REGISTERED = re.compile(r"\b(?:NCT|ISRCTN|ACTRN|ChiCTR|UMIN|IRCT|DRKS|NTR|PACTR|KCT|TCTR|CTRI|RBR|jRCT)[\s:/-]{0,2}(?:[\w/-]*\d)|\b\d{4}-\d{6}-\d{2}\b")
CALLED = re.compile(r"\b([A-Z]{2}[\w-]{2,})(?: [\w-]+){0,2} (?:[Tt]rial|[Ss]tudy)\b|\b(?:[Tt]rial|[Ss]tudy) \(([A-Z]{2}[\w-]{2,})\)")
# A second look at an earlier trial says so in its title.
AGAIN = re.compile(r"\b(?:post[ -]?hoc|(?:secondary|pooled|subgroup) analys[ei]s|sub-?(?:stud(?:y|ies)|analys[ei]s)|re-?analys[ei]s|ancillary)\b", re.I)


def apart(papers, names=()):
    """Are two of these papers about different trials? Then they share no author, registration number or trial name."""
    papers = [(p["authors"], " ".join((p["title"], p["abstract"], *p.get("registered", ())))) for p in papers if not AGAIN.search(p["title"])]
    # One paper says "the MAPLE trial", the other only "in MAPLE". But "DHEA trial" names no trial.
    called = {a or b for _, words in papers for a, b in CALLED.findall(words)} - {n.upper() for n in names}
    known = [({last for last, *_ in authors}, {re.sub(r"\W", "", m).upper() for m in REGISTERED.findall(words)} | called & set(re.findall(r"[A-Z][\w-]+", words)))
             for authors, words in papers]
    return any(a and b and a.isdisjoint(b) and one.isdisjoint(other) for (a, one), (b, other) in combinations(known, 2))


def records(data):
    root = ET.fromstring(data)
    papers = {}
    # Book chapters come in their own shape. They count as papers and are never read as studies.
    for item in root.findall("PubmedBookArticle/BookDocument"):
        pmid = text(item.find("PMID"))
        authors = {person(a) for a in item.findall("AuthorList/Author")} - {None}
        year = re.search(r"\d{4}", text(item.find("Book/PubDate")))
        papers[pmid] = dict(pmid=pmid, year=year[0] if year else "", authors=authors, title=text(item.find("ArticleTitle")),
                            abstract="", retracted=False, randomized=False, pooled=False)
    for item in root.findall("PubmedArticle"):
        med = item.find("MedlineCitation")
        article = med.find("Article")
        pmid = text(med.find("PMID"))
        types = [text(n).lower() for n in article.findall("PublicationTypeList/PublicationType")]
        authors = {person(a) for a in article.findall("AuthorList/Author")} - {None}
        date = article.find("Journal/JournalIssue/PubDate")
        year = re.search(r"\d{4}", text(date) or text(article.find("ArticleDate")))
        papers[pmid] = dict(pmid=pmid, year=year[0] if year else "", authors=authors,
                            title=text(article.find("ArticleTitle")),
                            abstract=" ".join(text(n) for n in article.findall("Abstract/AbstractText")).strip(),
                            retracted="retracted publication" in types or
                            med.find(".//CommentsCorrections[@RefType='RetractionIn']") is not None,
                            randomized="randomized controlled trial" in types,
                            registered=[text(n) for n in article.findall("DataBankList/DataBank/AccessionNumberList/AccessionNumber")],
                            pooled=bool({"systematic review", "meta-analysis"} & set(types)))
    return papers


def search(words, stop, emit, get=download, same=lambda doubts: ()):
    names = list(words["names"])
    def read(base, **params):
        pause(stop)
        return get(base + "?" + urlencode(params), stop)

    def registry():
        q = " OR ".join(f'"{s}"' for s in names)
        def count(**extra):
            data = json.loads(read(REG, **{"query.intr": q}, countTotal="true",
                                   pageSize=1, fields="NCTId", **extra))
            n = data["totalCount"]
            if type(n) is not int or n < 0:
                raise ValueError()
            return n
        try:
            total = count()
            completed = count(**{"filter.overallStatus": "COMPLETED"})
            results = count(**{"filter.advanced": "AREA[HasResults]true"})
            if max(completed, results) > total:
                raise ValueError()
            return dict(registered=total, completed=completed, results=results,
                        registry_url=REG.split("/api")[0]+"/search?"+urlencode({"intr": q}))
        except (ValueError, KeyError, TypeError):
            raise RuntimeError("ClinicalTrials.gov returned incomplete counts.") from None

    def terms(items):
        return "(" + " OR ".join(f'"{s}"[tiab]' for s in items) + ")"

    def find(extra="", limit=0, only=None):
        data = json.loads(read(PUB+"esearch.fcgi", db="pubmed", term=terms(only or names)+extra,
                               retmode="json", retmax=limit, sort="relevance"))["esearchresult"]
        if not re.fullmatch("[0-9]+", data["count"]):
            raise ValueError()
        n, ids = int(data["count"]), data["idlist"]
        if ("error" in data or type(ids) is not list or len(ids) != len(set(ids))
                or len(ids) != min(limit, n)
                or any(not re.fullmatch("[0-9]+", i) for i in ids)):
            raise ValueError()
        return n, ids

    def fetch(ids, pool):
        def chunk(batch):
            data = read(PUB+"efetch.fcgi", db="pubmed", id=",".join(batch), retmode="xml")
            return records(data)

        found = {}
        batches = [ids[start:start+100] for start in range(0, len(ids), 100)]
        for items in pool.map(chunk, batches):
            found.update(items)
        if set(found) != set(ids):
            raise ValueError()
        return found

    # Overlap response latency. The shared gate still spaces PubMed starts.
    with ThreadPoolExecutor(4) as pool:
        try:
            # A short code can also mean other things. An extra name stays if it is spelled like
            # the main name, if it has very few papers, or if at least a third of its papers also
            # use the main name. For the others, same() judges titles that use only that name.
            def alone(name):
                if SequenceMatcher(None, plain(name), plain(names[0])).ratio() >= .8:
                    return []
                n, _ = find(only=[name])
                n_alone, ids = find(f' NOT "{names[0]}"[tiab]', 8, only=[name])
                return ids if n > 10 and 3 * (n - n_alone) < n else []
            doubts = {s: ids for s, ids in zip(names[1:], pool.map(alone, names[1:])) if ids}
            dropped = []
            if doubts:
                seen = fetch(list(dict.fromkeys(i for ids in doubts.values() for i in ids)), pool)
                kept = same({s: [seen[i]["title"] for i in ids] for s, ids in doubts.items()})
                dropped = [s for s in doubts if s not in kept]
                names[1:] = [s for s in names[1:] if s not in dropped]
            words.update(names=names, dropped=dropped)
            reg = pool.submit(registry)
            total, sample = find(limit=400)
            emit("papers", total)
            filters = ("humans[mh]", "clinical trial[pt]", "randomized controlled trial[pt]")
            queries = [pool.submit(find, " AND "+f) for f in filters]
            # PubMed files a paper under "humans" weeks after it appears, and some papers never.
            # So this takes everything except papers filed under something else.
            human = " AND hasabstract NOT (medline[sb] NOT humans[mh]) NOT (animals[mh] NOT humans[mh])"
            # Papers with the claim's own word for the effect come first, then those with the other words.
            effects = dict.fromkeys((terms(words["effects"][:1]), terms(words["effects"])))
            def about(kinds, limit):
                return [pool.submit(find, f" AND ({kinds}) AND {e}{human}", limit) for e in effects]
            trial_queries = about("randomized controlled trial[pt] OR controlled clinical trial[pt] OR clinical trial[pt]"
                                  " OR randomized[ti] OR randomised[ti]", 120)
            review_queries = about("systematic review[pt] OR meta-analysis[pt]", 6)
            possible_query = pool.submit(find, human, ALL)
            counts = dict(papers=total, humans=queries[0].result()[0],
                          clinical=queries[1].result()[0], controlled=queries[2].result()[0])
            if max(counts.values()) > total:
                raise ValueError()
            trials, reviews = ([q.result() for q in queries] for queries in (trial_queries, review_queries))
            possible, people = possible_query.result()
            if max([possible] + [n for n, _ in trials + reviews]) > total:
                raise ValueError()
            trials = [i for _, ids in trials for i in ids]
            reviews = [i for _, ids in reviews for i in ids[:3]] + [i for _, ids in reviews for i in ids[3:]]
            papers = fetch(sample, pool)
            counts.update(sample=len(sample), author=most_shared(papers.values()),
                          retracted=sum(p["retracted"] for p in papers.values()))
            complete = possible <= ALL
            candidates = list(dict.fromkeys(list(dict.fromkeys(reviews))[:6] + trials + people))
            if not complete:
                candidates = candidates[:BEST + 40]  # A few to spare for retracted papers.
            papers.update(fetch([i for i in candidates if i not in papers], pool))
            selected = []
            skipped = 0
            seen = set()  # PubMed has some papers twice.
            for i in candidates:
                p = papers[i]
                if p["retracted"]:
                    skipped += 1
                elif p["abstract"] and p["abstract"] not in seen:
                    seen.add(p["abstract"])
                    selected.append(p)
                if not complete and len(selected) == BEST:
                    break
            counts.update(read=len(selected), excluded=skipped, possible=possible, complete=complete)
        except (ValueError, TypeError, KeyError, AttributeError, ET.ParseError):
            raise RuntimeError("PubMed returned incomplete records.") from None
        counts.update(reg.result())
    emit("reading", len(selected))
    return counts, selected
