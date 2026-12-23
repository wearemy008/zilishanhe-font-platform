"""make.py —— 生成一款中文衍生字体

    python make.py presets/beigu.json            # 一级汉字 3755
    python make.py presets/beigu.json --level 2  # 一级+二级 6763
    python make.py presets/beigu.json --test     # 只做样例字，快速验证
"""
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, 'engine'))

import build as B
import src as SRC

TEST_CHARS = ('永龙福书中美设招牌一二三四五六七八九十日月山川风雨雷电'
              '金木水火土天地人和春夏秋冬东西南北中上下左右大小多少'
              '国城京华汉唐明清宋元笔墨纸砚诗词歌赋琴棋书画院馆楼阁'
              '设计中心创意文化品牌商业包装影视游戏招牌街巷门头字'
              '，。、；：？！“”‘’（）《》【】—…·0123456789ABCabc')


def main():
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        return
    preset = json.load(open(args[0], encoding='utf-8'))
    level = 2 if '--level' in args and '2' in args[args.index('--level') + 1] else 1
    test = '--test' in args
    if test:
        chars = list(TEST_CHARS)
    else:
        chars = SRC.charset(level=level, extra=TEST_CHARS)
    print('%s  %s  %d 码位' % (preset['meta']['family'], preset['meta']['style'], len(chars)))
    t0 = time.time()
    out = os.path.join(HERE, 'dist', '%s-%s.ttf' % (
        preset['meta']['family'].replace('1957 ', '').replace(' ', ''), preset['meta']['style']))
    B.build(preset, out, chars)
    print('  用时 %.1fs' % (time.time() - t0))


if __name__ == '__main__':
    main()
