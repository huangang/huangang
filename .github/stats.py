import json
import subprocess
from collections import Counter
from html import escape
from pathlib import Path

query = """
query($endCursor: String) {
  user(login:"huangang") {
    followers { totalCount }
    contributionsCollection {
      contributionCalendar { totalContributions weeks { contributionDays { contributionCount } } }
    }
    repositories(first:100, after:$endCursor, privacy:PUBLIC, ownerAffiliations:OWNER) {
      totalCount
      pageInfo { hasNextPage endCursor }
      nodes { isFork stargazerCount forkCount primaryLanguage { name } }
    }
  }
}
"""
pages = json.loads(subprocess.check_output(
    ['gh', 'api', 'graphql', '--paginate', '--slurp', '-f', 'query='+query]))
user = pages[0]['data']['user']
repos = [r for page in pages for r in page['data']['user']['repositories']['nodes'] if not r['isFork']]
languages = Counter(r['primaryLanguage']['name'] for r in repos if r['primaryLanguage'])
calendar = user['contributionsCollection']['contributionCalendar']
weeks = [sum(d['contributionCount'] for d in w['contributionDays']) for w in calendar['weeks']]
colors = ['#72f6ec','#b4a0ff','#ff92be','#ffbe85','#8bc5ff']
svg = ['''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 840 304" width="840" height="304">
<defs>
<linearGradient id="bg" x2="1" y2=".5"><stop stop-color="#101334"/><stop offset="1" stop-color="#251949"/></linearGradient>
<linearGradient id="bars" x2="0" y2="1"><stop stop-color="#79f3f0"/><stop offset="1" stop-color="#8471ff"/></linearGradient>
</defs>
<rect width="840" height="304" rx="14" fill="url(#bg)"/>
<path d="M28 111H812M475 134V280" stroke="#423965"/>
<g font-family="Arial, sans-serif" fill="#f3f5ff">''']

def label(x, y, value, size=15, color='#f3f5ff', weight=500, anchor='start'):
    svg.append(f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" fill="{color}" text-anchor="{anchor}">{escape(str(value))}</text>')

metrics = [('公开仓库',user['repositories']['totalCount']),('Stars',sum(r['stargazerCount'] for r in repos)),
           ('Forks',sum(r['forkCount'] for r in repos)),('Followers',user['followers']['totalCount'])]
for i,(title,n) in enumerate(metrics):
    x = 105+210*i
    label(x,53,f'{n:,}',34,colors[i],700,'middle')
    label(x,83,title,16,'#ced1ef',500,'middle')

label(28,152,'近一年贡献',18,weight=700)
label(444,153,f"{calendar['totalContributions']:,}",26,colors[0],700,'end')
for i,n in enumerate(weeks):
    h = max(3,round(77*n/max(1,max(weeks))))
    fill = 'url(#bars)' if n else '#494371'
    svg.append(f'<rect x="{28+i*416/len(weeks):.1f}" y="{251-h}" width="5.5" height="{h}" rx="2" fill="{fill}"/>')
label(28,277,'每周贡献次数',13,'#b0add3')
label(444,277,'本周',13,'#b0add3',anchor='end')
label(502,152,'主要语言',18,weight=700)
label(812,152,'按非 Fork 仓库数',13,'#b0add3',anchor='end')
for i,(name,n) in enumerate(languages.most_common(5)):
    y = 181+24*i
    label(502,y,name,15)
    svg.append(f'<rect x="608" y="{y-10}" width="167" height="9" rx="4" fill="#40375e"/><rect x="608" y="{y-10}" width="{167*n/max(languages.values()):.1f}" height="9" rx="4" fill="{colors[i]}"/>')
    label(812,y,n,15,colors[i],700,'end')
Path('stats.svg').write_text('\n'.join(svg+['</g></svg>','']))
