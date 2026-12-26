"""Offline replies for the invented papers in fixtures."""
import json
from pathlib import Path
from urllib.parse import parse_qsl

from claim_check.sources import PUB, REG

HERE = Path(__file__).parent / "fixtures"
words = json.loads((HERE/"fake.json").read_text())["words"]
searches = json.loads((HERE/"searches.json").read_text())


def replay(url, stop):
    base, query = url.split("?")
    params = dict(parse_qsl(query))
    if base == REG:
        return json.dumps(searches["registry"][query]).encode()
    if base == PUB+"efetch.fcgi":
        return (HERE/searches["fetch"][params["id"]]).read_bytes()
    assert base == PUB+"esearch.fcgi"
    assert params["db"] == "pubmed" and params["sort"] == "relevance" and params["retmode"] == "json"
    result = searches["search"][params["term"]]
    return json.dumps({"esearchresult": result | {"idlist": result["idlist"][:int(params["retmax"])]}}).encode()


def fake(path, prompt):
    fixture = json.loads(Path(path).read_text())
    data = json.loads(prompt.split("\nDATA\n")[-1])
    if "papers" in data:
        return json.dumps([fixture["answers"].get(p["pmid"], fixture["default"] | dict(pmid=p["pmid"]))
                           for p in data["papers"]])
    if "titles" in data:
        return json.dumps({name: name in fixture["same"] for name in data["titles"]})
    if data["claim"] == fixture["claim"]:
        return json.dumps(fixture["words"])
    raise RuntimeError("Fake model only knows the test claim.")
