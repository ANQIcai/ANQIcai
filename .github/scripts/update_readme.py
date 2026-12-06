"""Hourly profile README swap: picks the sky (London clock) and the cats (today's contributions).

Only swaps image file names in README.md; never redraws the SVGs.
Env: GH_TOKEN (for GraphQL), GH_LOGIN (default ANQIcai), FORCE_HOUR / FORCE_COUNT (tests only).
Prints "sky=<state> cats=<typing|nap> london=<iso>" and exits 0; exits 1 with a message on failure.
"""
import json, os, re, sys, urllib.request
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

LONDON = ZoneInfo("Europe/London")
SUN = {1: (8, 16), 2: (7, 17), 3: (6, 18), 4: (6, 20), 5: (5, 21), 6: (5, 21),
       7: (5, 21), 8: (6, 20), 9: (7, 19), 10: (7, 18), 11: (7, 16), 12: (8, 16)}


def sky_state(now):
    rise, sset = SUN[now.month]
    h = now.hour
    if h in (rise, sset):
        return "dusk"
    if rise < h < sset:
        return "day"
    return "night"


def contributions_today(login, now):
    start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    end = start + timedelta(days=1)
    q = """query($login:String!,$from:DateTime!,$to:DateTime!){user(login:$login){
      contributionsCollection(from:$from,to:$to){contributionCalendar{totalContributions}}}}"""
    body = json.dumps({"query": q, "variables": {"login": login, "from": start.isoformat(), "to": end.isoformat()}}).encode()
    req = urllib.request.Request("https://api.github.com/graphql", data=body, headers={
        "Authorization": "bearer " + os.environ["GH_TOKEN"], "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    if "errors" in data:
        raise RuntimeError("GraphQL errors: %s" % data["errors"])
    return data["data"]["user"]["contributionsCollection"]["contributionCalendar"]["totalContributions"]


def main():
    now = datetime.now(LONDON)
    if os.environ.get("FORCE_HOUR"):
        now = now.replace(hour=int(os.environ["FORCE_HOUR"]))
    sky = sky_state(now)
    if os.environ.get("FORCE_COUNT") is not None and os.environ.get("FORCE_COUNT") != "":
        count = int(os.environ["FORCE_COUNT"])
    else:
        count = contributions_today(os.environ.get("GH_LOGIN", "ANQIcai"), now)
    cats = "typing" if count > 0 else "nap"
    path = os.environ.get("README", "README.md")
    text = open(path).read()
    new = re.sub(r"assets/angelaos-banner-(day|dusk|night)\.svg", "assets/angelaos-banner-%s.svg" % sky, text)
    new = re.sub(r"assets/cat-office(-nap)?\.svg", "assets/cat-office%s.svg" % ("" if cats == "typing" else "-nap"), new)
    if new.count("assets/angelaos-banner-") != 1 or new.count("assets/cat-office") != 1:
        print("README no longer has exactly one banner and one cat image; refusing to edit", file=sys.stderr)
        sys.exit(1)
    if new != text:
        open(path, "w").write(new)
    print("sky=%s cats=%s contributions=%d london=%s changed=%s" % (sky, cats, count, now.isoformat(timespec="minutes"), new != text))
    out = os.environ.get("GITHUB_OUTPUT")
    if out:
        with open(out, "a") as f:
            f.write("sky=%s\ncats=%s\n" % (sky, cats))


if __name__ == "__main__":
    main()
