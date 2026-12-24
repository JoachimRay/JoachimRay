import json, os, urllib.request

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

if __name__ == '__main__':
    open('assets/term/activity.svg', 'w').write(draw(fetch()))
