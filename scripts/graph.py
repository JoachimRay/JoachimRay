import json, os, urllib.request
from collections import Counter
from datetime import date
from xml.sax.saxutils import escape

COLORS = {'NONE':'#1b222c','FIRST_QUARTILE':'#0e4534','SECOND_QUARTILE':'#14704f',
          'THIRD_QUARTILE':'#22a372','FOURTH_QUARTILE':'#35d39a'}

def fetch():
    q = '{user(login:"JoachimRay"){contributionsCollection{contributionCalendar{totalContributions weeks{contributionDays{weekday contributionLevel}}}}}}'
    req = urllib.request.Request('https://api.github.com/graphql', json.dumps({'query': q}).encode(),
                                 {'Authorization': 'bearer ' + os.environ['GITHUB_TOKEN']})
    data = json.load(urllib.request.urlopen(req))
    return data['data']['user']['contributionsCollection']['contributionCalendar']

def draw(cal):
    cells = ''.join(
        f'<rect x="{16+x*13.5}" y="{52+d["weekday"]*13.5}" width="11" height="11" rx="2" fill="{COLORS[d["contributionLevel"]]}"/>'
        for x, w in enumerate(cal['weeks']) for d in w['contributionDays'])
    total = cal['totalContributions']
    label = 'waiting for first run' if total is None else f'{total} contributions in the last year'
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="750" height="178" viewBox="0 0 750 178" font-family="ui-monospace,Menlo,Consolas,monospace">'
            '<rect x=".5" y=".5" width="749" height="177" rx="8" fill="#0d1117" stroke="#26303a"/>'
            '<text x="16" y="23" fill="#7d8590" font-size="12">joachimray@github: ~/activity</text>'
            f'<path d="M0 36H750" stroke="#26303a"/>{cells}'
            f'<text x="16" y="164" fill="#35d39a" font-size="12">{label}</text></svg>')

def card(name, title, h, body):
    open(f'assets/term/{name}.svg','w').write(
        f'<svg xmlns="http://www.w3.org/2000/svg" width="750" height="{h}" viewBox="0 0 750 {h}" font-family="ui-monospace,Menlo,Consolas,monospace" font-size="14">'
        f'<rect x=".5" y=".5" width="749" height="{h-1}" rx="8" fill="#0d1117" stroke="#26303a"/>'
        f'<text x="16" y="23" fill="#7d8590" font-size="12">joachimray@github: ~/{title}</text><path d="M0 36H750" stroke="#26303a"/>{body}</svg>')

def line(x, y, text, color='#e6edf3'):
    return f'<text x="{x}" y="{y}" fill="{color}">{escape(str(text))}</text>'

def draw_stats(s):
    body = ''.join(line(28,66+i*26,k,'#35d39a') + line(280,66+i*26,v) for i,(k,v) in enumerate(s['stats']))
    card('stats','stats',190,body)
    body = ''
    for i,(name,pct) in enumerate(s['langs']):
        y = 66+i*26
        body += line(28,y,name,'#35d39a') + f'<rect x="150" y="{y-10}" width="500" height="10" rx="3" fill="#1b222c"/><rect x="150" y="{y-10}" width="{pct*5:.0f}" height="10" rx="3" fill="#35d39a"/>' + line(670,y,f'{pct:.1f}%')
    card('languages','top-languages',52+26*len(s['langs'])+8,body)
    body = ''.join(line(28+i*250,76,v) .replace('<text ','<text font-size="30" ') + line(28+i*250,106,k,'#35d39a') for i,(k,v) in enumerate(s['streak']))
    card('streak','streak',130,body)

def gql(q):
    req = urllib.request.Request('https://api.github.com/graphql', json.dumps({'query': q}).encode(),
                                 {'Authorization': 'bearer ' + os.environ['GITHUB_TOKEN']})
    res = json.load(urllib.request.urlopen(req))
    if 'errors' in res: raise SystemExit(res['errors'])
    return res['data']['user']

def fetch_stats():
    u = gql('{user(login:"JoachimRay"){contributionsCollection{totalCommitContributions contributionYears} pullRequests{totalCount} issues{totalCount} repositoriesContributedTo{totalCount} repositories(first:100,ownerAffiliations:OWNER,isFork:false,privacy:PUBLIC){nodes{stargazerCount languages(first:20){edges{size node{name}}}}}}}')
    repos = u['repositories']['nodes']
    sizes = Counter()
    for r in repos:
        for e in r['languages']['edges']: sizes[e['node']['name']] += e['size']
    total = sum(sizes.values()) or 1
    days = []
    for year in sorted(u['contributionsCollection']['contributionYears']):
        cal = gql('{user(login:"JoachimRay"){contributionsCollection(from:"%d-01-01T00:00:00Z",to:"%d-12-31T23:59:59Z"){contributionCalendar{weeks{contributionDays{date contributionCount}}}}}}' % (year,year))
        days += [d for w in cal['contributionsCollection']['contributionCalendar']['weeks'] for d in w['contributionDays']]
    today = date.today().isoformat()
    days = [d for d in days if d['date'] <= today]
    best = run = 0
    for d in days:
        run = run+1 if d['contributionCount'] else 0
        best = max(best, run)
    # a day with nothing yet does not break the current streak
    past = days[:-1] if days and not days[-1]['contributionCount'] else days
    current = 0
    for d in reversed(past):
        if not d['contributionCount']: break
        current += 1
    return {
        'stats': [('stars earned', sum(r['stargazerCount'] for r in repos)), ('commits, last year', u['contributionsCollection']['totalCommitContributions']),
                  ('pull requests', u['pullRequests']['totalCount']), ('issues', u['issues']['totalCount']), ('repos contributed to', u['repositoriesContributedTo']['totalCount'])],
        'langs': [(n, v*100/total) for n,v in sizes.most_common(6)],
        'streak': [('total contributions', sum(d['contributionCount'] for d in days)), ('current streak', current), ('longest streak', best)]}

SEED = {'stats':[('stars earned',6),('commits, last year',219),('pull requests',1),('issues',0),('repos contributed to',3)],
        'langs':[('TypeScript',31.74),('Java',30.81),('CSS',17.23),('JavaScript',13.15),('HTML',4.32),('C++',2.76)],
        'streak':[('total contributions',398),('current streak',1),('longest streak',7)]}

if __name__ == '__main__':
    open('assets/term/activity.svg', 'w').write(draw(fetch()))
    draw_stats(fetch_stats())
