"""Labels are computed here. No generated prose."""
from collections import Counter

RANDOM = "Tested in randomised trials in people"
ONE_RANDOM = "Tested in at least one randomised trial in people"
COMPARED = "Compared in people, but maybe not at random"
TRIED = "Tried in people, with nothing to compare it to"
UNCLEAR = "Tried in people, study design unclear"
PARTLY = "Tried in people, but we couldn't confirm every result"
UNCONFIRMED = "Tested in people, but we couldn't confirm a result"
NONE = "No study in people found for this"
EMPTY = "No papers found. Check the spelling."
FAILED = "We couldn't finish"
SAID = {"supports": "supported the claim", "does not support": "did not support the claim"}


def said(row):
    return SAID.get(row["direction"], "had a mixed or unclear result")


def each(rows):
    """ "supported the claim", or "1 supported the claim and 1 did not support the claim". Unclear isn't a disagreement."""
    found = Counter(map(said, rows))
    parts = [f"{found[k]} {k}" for k in (*SAID.values(), said(dict(direction=""))) if found[k]]
    return said(rows[0]) if len(parts) == 1 else ", ".join(parts[:-1]) + " and " + parts[-1]


def people(row):
    return "1 person" if row["people"] == 1 else f"{row['people']:,} people"


def tally(group, reviews=(), lost=(), others=0):
    """What the counted studies said, in short sentences."""
    lines = []
    kinds = {r["kind"] for r in group}
    trials = kinds == {"randomised trial"}
    compared = kinds == {"comparison without randomisation"}
    # One paper can report two trials, and two papers the same one. So this counts papers.
    one, many = (("paper on this", "papers on randomised trials") if trials else
                 ("paper with a comparison group", "papers with a comparison group") if compared else ("paper on this", "papers on this"))
    sized = [r for r in group if r["people"]]
    if len(group) == 1:
        size = f", with {people(sized[0])}" if sized else ""
        lines.append(f"We read 1 {one}{size}. It {said(group[0])}.")
    elif group:
        found = Counter(r["direction"] for r in group)
        n, yes, no = len(group), found["supports"], found["does not support"]
        parts = [f"{yes} supported the claim", f"{no} did not"]
        if n - yes - no:
            parts.append(f"{n - yes - no} had mixed or unclear results")
        lines.append(f"We read {n} {many}. " + ", ".join(parts[:-1]) + " and " + parts[-1] + ".")
        if trials or n >= 5:
            lines.append(f"Several papers can describe the same {'trial' if trials else 'study'}.")
        top = max((r["people"] for r in sized), default=0)
        if top > 1:
            larger = any((r["people"] or 0) > top for r in lost)
            the = ("Of those whose size and result we could confirm, the" if larger else "The" if len(sized) == n else
                   "Of those whose size we could confirm, the")
            # Two reports of one trial have the same size, but can answer different questions.
            most = [r for r in sized if r["people"] == top]
            which = f"one with the most people, {top:,}" if len(most) == 1 else f"ones with the most people, {top:,} each"
            lines.append(f"{the} {which}, {each(most)}." if len(set(map(said, most))) == 1 else
                         f"{the} ones with the most people had {top:,} each. {each(most)}.")
    if group and others:
        lines.append("1 more paper looked at this in another way." if others == 1 else f"{others} more papers looked at this in other ways.")
    if reviews:
        newest = [r for r in reviews if r["year"] == reviews[0]["year"]]
        which = "The newest systematic review" if len(newest) == 1 else f"The {len(newest)} newest systematic reviews"
        lines.append(f"{which} we read, from {newest[0]['year']}, {each(newest)}." if len(set(map(said, newest))) == 1 else
                     f"{which} we read are from {newest[0]['year']}. {each(newest)}.")
    return " ".join(lines)


def summarize(counts, rows, unread=0, reviews=(), apart=False):
    """apart: at least two of the papers are about different trials."""
    tested = [r for r in rows if r["tests"]]
    studies = [r for r in tested if r["finding_quote"]]
    trials = [r for r in studies if r["kind"] == "randomised trial"]
    compared = [r for r in studies if r["kind"] == "comparison without randomisation"]
    group = trials or compared or studies
    lost = [r for r in tested if not r["finding_quote"]]
    # One study with an unclear design, or a lost one with a comparison, is enough not to say "nothing to compare it to".
    single = all(r["kind"] in ("no comparison group", "case report") for r in tested)
    label = (RANDOM if trials and apart else ONE_RANDOM if trials else COMPARED if compared else UNCONFIRMED if tested and not studies else
             TRIED if studies and single else UNCLEAR if any(r["kind"] == "study design unclear" for r in tested) else
             PARTLY if studies else NONE if counts["papers"] else EMPTY)

    sample = counts["sample"]
    share = ""
    if sample >= 20 and counts["author"] >= .3 * sample:
        base = "the papers" if sample == counts["papers"] else f"the {sample} papers checked"
        share = f'{counts["author"] * 100 // sample}% of {base} share one author.'

    gaps = []
    if unread:
        gaps.append(f"{unread} abstract{'' if unread == 1 else 's'} couldn't be read.")
    if studies and lost:
        gaps.append(f"{len(lost)} more {'paper' if len(lost) == 1 else 'papers'} looked at this, but we couldn't confirm the result.")
    mixtures = sum(r.get("mixture", False) for r in rows)
    if mixtures:
        gaps.append(f"In {mixtures} {'paper' if mixtures == 1 else 'papers'}, people got the substance in a food or a mixture.")
    if counts["papers"] and not counts["controlled"] and not any(r["kind"] == "randomised trial" for r in rows):
        gaps.append("PubMed lists no randomised trial of it, for any use.")
    elif counts["papers"] and not any(r["kind"] == "randomised trial" for r in tested):
        gaps.append("We found no randomised trial of this claim.")
    if counts["registered"] and not counts["results"]:
        gaps.append("A search on ClinicalTrials.gov finds 1 study. It has not posted results." if counts["registered"] == 1 else
                    f'A search on ClinicalTrials.gov finds {counts["registered"]} studies. None has posted results.')
    return dict(label=label, tally=tally(group, reviews, lost, len(studies) - len(group)), trials=len(trials), share=share, gaps=gaps)
