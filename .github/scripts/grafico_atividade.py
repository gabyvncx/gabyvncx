"""Gera dist/activity.svg: gráfico animado das contribuições dos últimos 30 dias.

Roda no GitHub Actions (usa a API GraphQL com o GITHUB_TOKEN).
Para testar localmente sem API:  python grafico_atividade.py --exemplo
"""
import json, os, random, sys, urllib.request
from datetime import date, timedelta

USUARIO = os.environ.get("USUARIO", "gabyvncx")
DIAS = 30
SAIDA = os.environ.get("SAIDA", "dist/activity.svg")


def buscar_contribuicoes():
    consulta = """query($login:String!){user(login:$login){contributionsCollection{
      contributionCalendar{weeks{contributionDays{date contributionCount}}}}}}"""
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": consulta, "variables": {"login": USUARIO}}).encode(),
        headers={"Authorization": f"bearer {os.environ['GITHUB_TOKEN']}",
                 "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        dados = json.load(r)
    semanas = dados["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    dias = [(d["date"], d["contributionCount"]) for s in semanas for d in s["contributionDays"]]
    return dias[-DIAS:]


def exemplo():
    hoje = date.today()
    random.seed(3)
    return [((hoje - timedelta(days=DIAS - 1 - i)).isoformat(), random.choice([0, 0, 1, 2, 3, 5, 8]))
            for i in range(DIAS)]


def desenhar(dias):
    W, H = 1000, 280
    L, R, T, B = 64, 28, 74, 48          # margens
    pw, ph = W - L - R, H - T - B
    valores = [c for _, c in dias]
    total = sum(valores)
    topo = max(4, max(valores))
    topo = topo + (-topo) % 4            # arredonda para múltiplo de 4 (linhas de grade)
    xs = [L + pw * i / (len(dias) - 1) for i in range(len(dias))]
    ys = [T + ph - ph * v / topo for v in valores]

    # curva suave (Catmull-Rom -> Bézier)
    pts = list(zip(xs, ys))
    d = f"M{pts[0][0]:.1f},{pts[0][1]:.1f}"
    for i in range(len(pts) - 1):
        p0 = pts[i - 1] if i else pts[i]
        p1, p2 = pts[i], pts[i + 1]
        p3 = pts[i + 2] if i + 2 < len(pts) else p2
        c1 = (p1[0] + (p2[0] - p0[0]) / 6, min(T + ph, p1[1] + (p2[1] - p0[1]) / 6))
        c2 = (p2[0] - (p3[0] - p1[0]) / 6, min(T + ph, p2[1] - (p3[1] - p1[1]) / 6))
        d += f" C{c1[0]:.1f},{c1[1]:.1f} {c2[0]:.1f},{c2[1]:.1f} {p2[0]:.1f},{p2[1]:.1f}"
    area = d + f" L{xs[-1]:.1f},{T + ph} L{xs[0]:.1f},{T + ph} Z"

    grade = []
    for k in range(5):
        y = T + ph * k / 4
        grade.append(f'<line x1="{L}" y1="{y:.1f}" x2="{W - R}" y2="{y:.1f}" class="g"/>'
                     f'<text x="{L - 12}" y="{y + 4:.1f}" text-anchor="end" class="ax">{topo - topo * k // 4}</text>')
    rotulos = []
    for i, (dt, _) in enumerate(dias):
        if i % 5 == 0 or i == len(dias) - 1:
            dd = date.fromisoformat(dt)
            rotulos.append(f'<text x="{xs[i]:.1f}" y="{H - 20}" text-anchor="middle" class="ax">{dd:%d/%m}</text>')
    pontos = []
    for i, (x, y) in enumerate(pts):
        atraso = 0.4 + 1.6 * i / len(pts)
        destaque = ' class="pt hi"' if valores[i] == max(valores) and valores[i] > 0 else ' class="pt"'
        pontos.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.2"{destaque} style="animation-delay:{atraso:.2f}s"/>')

    ativos = sum(1 for v in valores if v)
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="{total} contribuições nos últimos {DIAS} dias">
<style>
text{{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,"DejaVu Sans Mono",monospace}}
.ax{{font-size:11px;fill:#6e7076}} .g{{stroke:#ffffff;stroke-opacity:.06}}
.line{{fill:none;stroke:#e6e7ea;stroke-width:2.2;stroke-linecap:round;stroke-dasharray:3000;stroke-dashoffset:3000;animation:draw 2.2s ease-out .3s forwards}}
@keyframes draw{{to{{stroke-dashoffset:0}}}}
.area{{opacity:0;animation:fade 1s ease-out 1.6s forwards}} @keyframes fade{{to{{opacity:1}}}}
.pt{{fill:#0e0e10;stroke:#c9ccd1;stroke-width:1.6;opacity:0;transform-box:fill-box;transform-origin:center;animation:pop .4s ease-out forwards}}
.hi{{fill:#f5f5f6;stroke:#f5f5f6}}
@keyframes pop{{0%{{opacity:0;transform:scale(0)}}70%{{opacity:1;transform:scale(1.5)}}100%{{opacity:1;transform:scale(1)}}}}
.run{{animation:run 6s linear infinite}} @keyframes run{{to{{stroke-dashoffset:-1000}}}}
.cur{{animation:blink 1s steps(1) infinite}} @keyframes blink{{50%{{opacity:0}}}}
</style>
<defs>
<linearGradient id="ag" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#c9ccd1" stop-opacity=".28"/><stop offset="1" stop-color="#c9ccd1" stop-opacity="0"/></linearGradient>
<linearGradient id="scan" x1="0" x2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".07"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>
<clipPath id="plot"><rect x="{L}" y="{T - 6}" width="{pw}" height="{ph + 8}"/></clipPath>
</defs>
<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="14" fill="#0e0e10" stroke="#232327"/>
<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="14" fill="none" stroke="#f5f5f6" stroke-width="1.5" pathLength="1000" stroke-dasharray="50 950" class="run" opacity=".5"/>
<text x="28" y="40" font-size="15" fill="#e6e7ea">$ git log --since="{DIAS} dias"</text>
<rect x="{28 + 9.03 * (24 + len(str(DIAS))):.0f}" y="28" width="8" height="16" fill="#e6e7ea" class="cur"/>
<text x="{W - 28}" y="40" text-anchor="end" font-size="13" fill="#9a9ca3">{total} contribuições · {ativos} dias ativos</text>
{"".join(grade)}
<path d="{area}" fill="url(#ag)" class="area"/>
<path d="{d}" class="line"/>
{"".join(pontos)}
{"".join(rotulos)}
<rect y="{T - 6}" width="160" height="{ph + 8}" fill="url(#scan)" clip-path="url(#plot)"><animate attributeName="x" values="{L - 170};{W - R}" dur="5s" begin="2.5s" repeatCount="indefinite"/></rect>
</svg>'''


if __name__ == "__main__":
    dias = exemplo() if "--exemplo" in sys.argv else buscar_contribuicoes()
    os.makedirs(os.path.dirname(SAIDA) or ".", exist_ok=True)
    with open(SAIDA, "w", encoding="utf-8") as f:
        f.write(desenhar(dias))
    print(f"{SAIDA}: {sum(c for _, c in dias)} contribuições em {len(dias)} dias")
