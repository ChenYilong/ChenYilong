"""Inline a .riv into the runtime test page. usage: python3 -I test_page.py <index.html> <file.riv>"""
import base64, re, sys
page, riv = sys.argv[1:]
data = base64.b64encode(open(riv, "rb").read()).decode()
html = open(page).read()
html, n = re.subn(r'atob\("[^"]*"\)', lambda _: 'atob("%s")' % data, html)
assert n == 1, n
open(page, "w").write(html)
