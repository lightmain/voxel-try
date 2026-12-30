"""Surface recipes shared by the rider and motorcycle. Colours are sRGB."""
from dataclasses import dataclass


def rider_finish(part, color, z):
    """Use the V5.1 part number and its local palette in the standing pose."""
    if color == 'lamp':
        return 'headlight' if part == 2 else 'indicator'
    if color == 'Amber':
        return 'visor'
    if color == 'Vent':
        return 'felt'
    if part in (11, 13) and color in ('silver', 'ivory'):
        return 'tape'
    if color in ('steel', 'silver', 'nickel'):
        return 'brushed'
    if color == 'brass':
        return 'brass'
    if color in ('web', 'seam'):
        return 'strap'
    if color == 'leather':
        return 'leather'
    if color == 'cloth':
        return 'cloth'
    if part in (18, 19):
        # Upper stripes and cuff are reflective, mid-height gold is hardware.
        if color == 'gold':
            return 'tape' if z <= 9 or z >= 21 else 'enamel'
        if z <= 4 and color in ('rubber', 'black', 'coal', 'stone'):
            return 'sole'
        if color == 'coal':
            return 'leather'
    if part == 5 and color == 'rubber':
        return 'felt'
    if part == 9 and color == 'coal':
        return 'case'
    if part == 6 and color == 'coal':
        return 'strap'
    if color in ('black', 'rubber'):
        return 'grip' if part in (12, 14) else 'seal'
    if part == 1 and color == 'coal':
        return 'felt'
    if part == 2 and color in ('ivory', 'bone', 'gold'):
        return 'helmet'
    if part in (11, 13) and color in ('canvas', 'coal', 'ochre'):
        return 'canvas'
    if part in (12, 14) and color == 'coal':
        return 'leather'
    if part in (5, 15) and color == 'coal':
        return 'cloth'
    if part in (7, 9, 10, 16) and color in ('gun', 'slate'):
        return 'frame'
    if color in ('red', 'ochre', 'yellow', 'gold'):
        return 'enamel'
    return 'armor' if part in (11, 12, 13, 14, 17, 18, 19) else 'plastic'


@dataclass(frozen=True)
class Finish:
    label: str
    metal: float
    rough: float
    coat: float = 0
    sheen: float = 0
    grain: str = ''
    glow: float = 0


# Coat adds a second, polished layer. Sheen softens the grazing angles of cloth.
FINISHES = {
    'paint':     Finish('亮光车漆', .14, .24, .86),
    'enamel':    Finish('烤漆', .04, .30, .56),
    'rim':       Finish('阳极氧化轮圈', .78, .28, .32),
    'alloy':     Finish('合金零件', .83, .34),
    'chrome':    Finish('镀铬件', .97, .15, .12),
    'brushed':   Finish('拉丝金属', .88, .29, grain='brush'),
    'cast':      Finish('铸造壳体', .62, .52, grain='sand'),
    'frame':     Finish('粉末涂层', .32, .40, .19, grain='powder'),
    'rotor':     Finish('制动盘', .93, .24, grain='brush'),
    'pipe':      Finish('耐热排气管', .84, .35, grain='brush'),
    'brass':     Finish('黄铜配件', .86, .28, .12),
    'tread':     Finish('轮胎花纹块', 0, .82, grain='rubber'),
    'sidewall':  Finish('轮胎胎体', 0, .60, grain='powder'),
    'grip':      Finish('防滑胶', 0, .70, grain='rubber'),
    'seal':      Finish('密封胶与线缆', 0, .48),
    'seat':      Finish('座垫皮革', 0, .43, .14, grain='hide'),
    'case':      Finish('箱体硬塑料', 0, .59, grain='sand'),
    'strap':     Finish('尼龙织带', 0, .66, sheen=.14, grain='rib'),
    'plastic':   Finish('模塑件', 0, .46, grain='powder'),
    'decal':     Finish('贴花', 0, .37, .21),
    'lens':      Finish('反射片', .16, .20, .78),
    'glass':     Finish('透光风挡', 0, 0),
    'mirror':    Finish('后视镜', 1, .045, .28),
    'screen':    Finish('仪表屏', .23, .16, .82, glow=.46),
    'headlight': Finish('照明灯', 0, .16, .54, glow=5.2),
    'signal':    Finish('琥珀色灯', 0, .18, .65, glow=1.75),
    'taillight': Finish('尾灯', 0, .19, .71, glow=2.0),
    'indicator': Finish('指示灯', .02, .23, .45, glow=2.35),
    'felt':      Finish('吸音毡与软衬', 0, .89, sheen=.10, grain='sand'),
    'helmet':    Finish('头盔硬壳', .025, .24, .78),
    'visor':     Finish('琥珀色镀膜面罩', .48, .115, .92, glow=.12),
    'cloth':     Finish('工装斜纹布', 0, .80, sheen=.17, grain='twill'),
    'canvas':    Finish('袖部帆布', 0, .74, sheen=.15, grain='twill'),
    'tape':      Finish('反光带', .23, .32, .24, sheen=.25),
    'armor':     Finish('护具硬壳', .04, .39, .25, grain='powder'),
    'leather':   Finish('皮革', 0, .47, .10, grain='hide'),
    'sole':      Finish('靴底橡胶', 0, .78, grain='rubber'),
}

# Keep paint families recognisable. Metals need brighter reflectance than
# the diffuse colours they replace, especially under a dark studio sky.
TINTS = {
    'paint':    dict(yellow='ffb000', gold='e78a08', ochre='a05108'),
    'enamel':   dict(ivory='f9f6eb'),
    'rim':      dict(yellow='ffcf60', gold='efa12a', ochre='b96712'),
    'chrome':   dict(steel='b3c0cc', silver='e0e9ee', nickel='c7d1da'),
    'brushed':  dict(nickel='a8b5bd', silver='d7dfe4', steel='85929e', gun='54606a'),
    'rotor':    dict(nickel='b5c4ca', silver='e0e3e4'),
    'cast':     dict(gun='414952', steel='646f7b', slate='515c66', bone='b1b3b0'),
    'alloy':    dict(gun='515b65', steel='748494', nickel='9daeb9', silver='cbd8dd'),
    'brass':    dict(bronze='d29452', gold='f8c061', brass='dba152', ochre='bf7624'),
    'pipe':     dict(bronze='c9895c', steel='92867e', stone='c6b09a'),
    'tread':    dict(rubber='303134'),
    'sidewall': dict(sidewall='1c1e22'),
    'seat':     dict(steel='5b4135', coal='342623', rubber='442e26'),
    'case':     dict(yellow='f6ab18', gold='c07a19', slate='37404a', steel='495667'),
    'strap':    dict(gun='242932', web='4e4640'),
    'screen':   dict(steel='2b929e'),
    'helmet':   dict(ivory='f5f2e9', gold='ffac0b'),
    'cloth':    dict(cloth='40454e', coal='2a303a'),
    'canvas':   dict(canvas='e79812', coal='353941'),
    'leather':  dict(coal='392b26', leather='744b32'),
    'armor':    dict(coal='2b3039', stone='92887c', bone='d9cfc0'),
    'tape':     dict(ivory='ecf1e9', gold='ffc249'),
    'headlight':dict(lamp='ffda83'),
    'indicator':dict(lamp='ffb731'),
}
