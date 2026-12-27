import json
import subprocess
from collections import Counter
from html import escape
from pathlib import Path

USER = "zhui-zi"
QUERY = """
query($user: String!, $endCursor: String) {
  user(login: $user) {
    repositories(first: 100, after: $endCursor, ownerAffiliations: OWNER,
                 privacy: PUBLIC, isFork: false) {
      pageInfo { hasNextPage endCursor }
      nodes {
        name
        stargazerCount
        languages(first: 100) { edges { size node { name color } } }
      }
    }
  }
}
"""


def api(*args):
    return json.loads(subprocess.check_output(["gh", "api", *args], timeout=90))


def count(endpoint, filters):
    result = api(f"search/{endpoint}?q=author:{USER}+is:public{filters}&per_page=1")
    if result["incomplete_results"]:
        raise RuntimeError("Incomplete GitHub search")
    return result["total_count"]


def card(title, icon, body):
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="390" height="210" viewBox="-4 0 390 210" role="img">
<title>{title}</title>
<style>
  text {{ font: 14px -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; fill: #1f2328; font-variant-numeric: tabular-nums }}
  .title {{ font-size: 17px; font-weight: 600 }}
  .value {{ font-size: 23px; font-weight: 600 }}
  .muted {{ font-size: 13px; fill: #59636e }}
  .border {{ stroke: #d1d9e0 }}
  .accent {{ stroke: #0969da }}
  @media (prefers-color-scheme: dark) {{
    text {{ fill: #f0f6fc }}
    .muted {{ fill: #a2acb8 }}
    .border {{ stroke: #3d444d }}
    .accent {{ stroke: #58a6ff }}
  }}
</style>
<rect class="border" x=".5" y=".5" width="381" height="209" rx="10" fill="none"/>
<path class="accent" transform="translate(21 18)" d="{icon}" fill="none" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>
<text class="title" x="51" y="34">{title}</text>
{body}
</svg>
"""


def languages(repos):
    sizes, colors = Counter(), {}
    for repo in repos:
        if repo["name"] == USER:
            continue
        for edge in repo["languages"]["edges"]:
            name = edge["node"]["name"]
            sizes[name] += edge["size"]
            colors[name] = edge["node"]["color"] or "#8c959f"
    total = sum(sizes.values())
    if not total:
        raise RuntimeError("Missing language data")
    items = sizes.most_common()
    if len(items) > 8:
        items = items[:7] + [("Other", sum(size for _, size in items[7:]))]
        colors["Other"] = "#8c959f"

    bar = ['<clipPath id="bar"><rect x="22" y="55" width="338" height="13" rx="6.5"/></clipPath>',
           '<g clip-path="url(#bar)">']
    labels = []
    offset = 22
    for i, (name, size) in enumerate(items):
        color = colors[name]
        fraction = size / total
        width = (338 - 2 * (len(items) - 1)) * fraction
        bar.append(f'<rect x="{offset:.2f}" y="55" width="{width:.2f}" height="13" fill="{color}"/>')
        offset += width + 2
        x, y = 27 + 183 * (i // 4), 100 + 28 * (i % 4)
        labels.append(f'<circle cx="{x}" cy="{y - 5}" r="5" fill="{color}"/>'
                      f'<text x="{x + 13}" y="{y}">{escape(name)}</text>'
                      f'<text class="muted" x="{x + 150}" y="{y}" text-anchor="end">{fraction:.1%}</text>')
    return card("Most Used Languages", "M6 5 1 10l5 5 M14 5l5 5-5 5 M12 2 8 18",
                "\n".join(bar + ["</g>"] + labels))


def stats(repos):
    stars = sum(r["stargazerCount"] for r in repos)
    metrics = [
        ("Commits", count("commits", ""), "#388bfd", "M1 10h4.5m9 0H19M5.5 10a4.5 4.5 0 1 0 9 0 4.5 4.5 0 1 0-9 0"),
        ("Pull requests", count("issues", "+type:pr"), "#a371f7", "M4 6v8m5-9h4a3 3 0 0 1 3 3v6M12 2 9 5l3 3M2 4a2 2 0 1 0 4 0 2 2 0 1 0-4 0M2 16a2 2 0 1 0 4 0 2 2 0 1 0-4 0M14 16a2 2 0 1 0 4 0 2 2 0 1 0-4 0"),
        ("Stars earned", stars, "#d99c12", "M10 1.5l2.7 5.4 6 .9-4.4 4.2 1.1 6-5.4-2.8L4.6 18l1.1-6-4.4-4.2 6-.9Z"),
        ("Issues opened", count("issues", "+type:issue"), "#2da44e", "M2 10a8 8 0 1 0 16 0 8 8 0 1 0-16 0M9 10a1 1 0 1 0 2 0 1 1 0 1 0-2 0"),
    ]
    body = ['<path class="border" d="M191 55v133M22 121h338" fill="none"/>']
    for i, (label, value, color, icon) in enumerate(metrics):
        x, y = 106 + (i % 2) * 169, 84 + (i // 2) * 72
        body.append(f'<g transform="translate({x} {y})">'
                    f'<path d="{icon}" transform="translate(-50 -8)" fill="none" stroke="{color}" '
                    'stroke-linecap="round" stroke-linejoin="round" stroke-width="1.8"/>'
                    f'<text x="-19" class="value">{value:,}</text>'
                    f'<text class="muted" x="-19" y="20">{label}</text></g>')
    return card("GitHub Stats", "M1 10h4l3-8 4 16 3-8h4", "\n".join(body))


pages = api("graphql", "--paginate", "--slurp", "-f", f"query={QUERY}", "-f", f"user={USER}")
repos = [repo for page in pages for repo in page["data"]["user"]["repositories"]["nodes"]]
profile = Path("profile")
profile.mkdir(exist_ok=True)
for name, svg in [("languages", languages(repos)), ("stats", stats(repos))]:
    (profile / f"{name}.svg").write_text(svg, encoding="utf-8", newline="\n")
