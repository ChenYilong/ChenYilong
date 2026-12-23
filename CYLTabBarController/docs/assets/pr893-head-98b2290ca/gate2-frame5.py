import sys
src = open('<LOGS>/r34/shots.py', encoding='utf-8').read().replace('\nrun()\n', '\n')
sys.argv = [sys.argv[0], sys.argv[1], sys.argv[2], 'x', sys.argv[3]]
exec(compile(src, 'shots.py', 'exec'))
open_screen('rive-and-pag', CYLDemoLanguage='en', cylColorMode='light')
wait_for('cyl-pag-show', 60); time.sleep(2)
nodes = dump()
print('texts before:', [(n['id'], n['text']) for n in nodes if n['text']][:30])
tap('cyl-pag-show', nodes); time.sleep(3)
nodes = dump()
print('texts after pag-show:', [(n['id'], n['text']) for n in nodes if n['text']][:40])
im = snap('rive-pag')
compose('rive-and-pag-sample', [(im, '')], 'Rive and PAG page (cylScreen rive-and-pag) after tapping the PAG show button; head build with the PAG sample fetched (rawfile/pag/demo.pag in the HAP)', 'light mode, English')
