"""shot.py —— 用本机 Edge 逐屏截图（headless），便于目检样张"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
EDGE = r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe'
SRC = os.path.join(ROOT, 'dist', 'samples.html')
OUT = os.path.join(ROOT, 'out')


def main():
    html = open(SRC, encoding='utf-8').read()
    only = sys.argv[1:] or ['1', '2', '3', '4', '5', '6']
    for i in only:
        css = ('<style>section{display:none!important}'
               'section#s%s{display:grid!important;min-height:100vh!important}'
               'body{overflow:hidden}</style>' % i)
        tmp = os.path.join(OUT, '_shot%s.html' % i)
        open(tmp, 'w', encoding='utf-8').write(html.replace('</head>', css + '</head>'))
        png = os.path.join(OUT, 'shot%s.png' % i)
        subprocess.run([EDGE, '--headless=new', '--disable-gpu', '--hide-scrollbars',
                        '--virtual-time-budget=9000', '--window-size=1440,900',
                        '--screenshot=' + png, 'file:///' + tmp.replace('\\', '/')],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=90)
        print(png, os.path.getsize(png) // 1024, 'KB')


if __name__ == '__main__':
    main()
