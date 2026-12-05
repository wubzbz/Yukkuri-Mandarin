"""默认音节表（声/韵）与音声记号合成。

:data:`READINGS` 是 415 个音节的默认读法（声部、韵部），也是内置数据库的
数据源。运行时不直接用它：用户可以在数据库里改声/韵，转换时一律查库。
声调 → H/L、记号合成固定在代码里，不暴露给用户。

记号语义：

- ``'`` 标记「高 → 低」，比 ``/`` 更强；句末的下降也只能写 ``H'L``；
- ``/`` 只在**后面要抬高**或**连续低音要压住**时使用；
- ``っ`` 是占位的无声拍，只在句首让真正的前两拍都落在高音上。
"""

from __future__ import annotations

from typing import Sequence

from ..mora import Level, Mora, split_morae
from ..phonology.pinyin import neutral_level, tone_levels

#: 音节 → (声部, 韵部) 假名串
READINGS: dict[str, tuple[str, str]] = {
    "a": ("あ", "あ"),
    "ai": ("あ", "い"),
    "an": ("あ", "ん"),
    "ang": ("あ", "ん"),
    "ao": ("あ", "お"),
    "ba": ("ば", "あ"),
    "bai": ("ば", "い"),
    "ban": ("ばあ", "ん"),
    "bang": ("ば", "ん"),
    "bao": ("ば", "お"),
    "bei": ("べ", "い"),
    "ben": ("べ", "ん"),
    "beng": ("べ", "ん"),
    "bi": ("び", "い"),
    "bian": ("びゃ", "ん"),
    "biao": ("びゃ", "お"),
    "bie": ("び", "え"),
    "bin": ("び", "ん"),
    "bing": ("び", "ん"),
    "bo": ("ぼ", "お"),
    "bu": ("ぶ", "う"),
    "ca": ("つ", "あ"),
    "cai": ("つぁ", "い"),
    "can": ("つぁ", "ん"),
    "cang": ("つあ", "ん"),
    "cao": ("つぁ", "お"),
    "ce": ("つ", "え"),
    "cen": ("つぇ", "ん"),
    "ceng": ("つぇ", "ん"),
    "cha": ("つ", "あ"),
    "chai": ("つぁ", "い"),
    "chan": ("つぁ", "ん"),
    "chang": ("つあ", "ん"),
    "chao": ("つぁ", "お"),
    "che": ("つ", "え"),
    "chen": ("ちぇ", "ん"),
    "cheng": ("ちぇ", "ん"),
    "chi": ("つ", "い"),
    "chong": ("つぉ", "ん"),
    "chou": ("つぉ", "う"),
    "chu": ("つ", "う"),
    "chua": ("つ", "わ"),
    "chuai": ("つ", "わい"),
    "chuan": ("つ", "わん"),
    "chuang": ("つ", "わん"),
    "chui": ("つ", "うい"),
    "chun": ("つ", "うん"),
    "chuo": ("つ", "を"),
    "ci": ("つ", "い"),
    "cong": ("つぉ", "ん"),
    "cou": ("つぉ", "う"),
    "cu": ("つ", "う"),
    "cuan": ("つ", "わん"),
    "cui": ("つ", "うい"),
    "cun": ("つ", "うん"),
    "cuo": ("つ", "を"),
    "da": ("だ", "あ"),
    "dai": ("だ", "い"),
    "dan": ("だ", "ん"),
    "dang": ("だ", "あん"),
    "dao": ("だ", "お"),
    "de": ("で", "え"),
    "dei": ("で", "い"),
    "den": ("で", "ん"),
    "deng": ("で", "ん"),
    "di": ("でぃ", "い"),
    "dia": ("でぃ", "あ"),
    "dian": ("でぃあ", "ん"),
    "diao": ("でぃ", "あお"),
    "die": ("でぃ", "え"),
    "ding": ("でぃ", "ん"),
    "diu": ("でぃ", "う"),
    "dong": ("ど", "ん"),
    "dou": ("ど", "う"),
    "du": ("で", "う"),
    "duan": ("でわ", "ん"),
    "dui": ("で", "うい"),
    "dun": ("で", "うん"),
    "duo": ("で", "を"),
    "e": ("え", "え"),
    "ei": ("え", "い"),
    "en": ("え", "ん"),
    "eng": ("え", "ん"),
    "er": ("え", "え"),
    "fa": ("ふぁ", "あ"),
    "fan": ("ふぁ", "ん"),
    "fang": ("ふぁ", "あん"),
    "fei": ("ふぇ", "い"),
    "fen": ("ふぇ", "ん"),
    "feng": ("ふぇ", "ん"),
    "fo": ("ふぉ", "お"),
    "fou": ("ふぉ", "う"),
    "fu": ("ふ", "う"),
    "ga": ("が", "あ"),
    "gai": ("が", "い"),
    "gan": ("が", "ん"),
    "gang": ("が", "あん"),
    "gao": ("が", "お"),
    "ge": ("げ", "え"),
    "gei": ("げ", "い"),
    "gen": ("げ", "ん"),
    "geng": ("げ", "ん"),
    "gong": ("ご", "ん"),
    "gou": ("ご", "う"),
    "gu": ("ぐ", "う"),
    "gua": ("ぐ", "あ"),
    "guai": ("ぐあ", "い"),
    "guan": ("ぐあ", "ん"),
    "guang": ("ぐ", "あん"),
    "gui": ("ぐ", "い"),
    "gun": ("ぐ", "ん"),
    "guo": ("ぐ", "お"),
    "ha": ("は", "あ"),
    "hai": ("は", "い"),
    "han": ("は", "ん"),
    "hang": ("は", "あん"),
    "hao": ("は", "お"),
    "he": ("へ", "え"),
    "hei": ("へ", "い"),
    "hen": ("へ", "ん"),
    "heng": ("へ", "ん"),
    "hm": ("ふ", "ん"),
    "hng": ("ふ", "ん"),
    "hong": ("ほ", "ん"),
    "hou": ("ほ", "う"),
    "hu": ("ふ", "う"),
    "hua": ("ふ", "あ"),
    "huai": ("ふ", "あい"),
    "huan": ("ふ", "あん"),
    "huang": ("ふ", "あん"),
    "hui": ("ふ", "い"),
    "hun": ("ふう", "ん"),
    "huo": ("ふ", "お"),
    "ji": ("じ", "い"),
    "jia": ("じゃ", "あ"),
    "jian": ("じゃ", "ん"),
    "jiang": ("じゃ", "ん"),
    "jiao": ("じゃ", "お"),
    "jie": ("じ", "え"),
    "jin": ("じ", "ん"),
    "jing": ("じ", "いん"),
    "jiong": ("じょ", "ん"),
    "jiu": ("じゅ", "う"),
    "ju": ("じ", "う"),
    "juan": ("じゅ", "あん"),
    "jue": ("じゅ", "え"),
    "jun": ("じゅ", "ん"),
    "ka": ("か", "あ"),
    "kai": ("か", "い"),
    "kan": ("か", "ん"),
    "kang": ("か", "あん"),
    "kao": ("か", "お"),
    "ke": ("け", "え"),
    "kei": ("け", "い"),
    "ken": ("け", "ん"),
    "keng": ("け", "ん"),
    "kong": ("こ", "ん"),
    "kou": ("こ", "う"),
    "ku": ("く", "う"),
    "kua": ("く", "あ"),
    "kuai": ("く", "あい"),
    "kuan": ("く", "あん"),
    "kuang": ("く", "あん"),
    "kui": ("く", "い"),
    "kun": ("く", "ん"),
    "kuo": ("く", "お"),
    "la": ("ら", "あ"),
    "lai": ("ら", "い"),
    "lan": ("ら", "ん"),
    "lang": ("ら", "あん"),
    "lao": ("ら", "お"),
    "le": ("れ", "え"),
    "lei": ("れ", "い"),
    "leng": ("れ", "ん"),
    "li": ("り", "い"),
    "lia": ("り", "あ"),
    "lian": ("りゃ", "ん"),
    "liang": ("りあ", "ん"),
    "liao": ("り", "あお"),
    "lie": ("り", "え"),
    "lin": ("り", "ん"),
    "ling": ("り", "いん"),
    "liu": ("り", "う"),
    "lo": ("ろ", "お"),
    "long": ("ろ", "ん"),
    "lou": ("ろ", "う"),
    "lu": ("る", "う"),
    "lv": ("り", "う"),
    "luan": ("る", "あん"),
    "lve": ("る", "え"),
    "lun": ("る", "ん"),
    "luo": ("る", "お"),
    "m": ("ん", "ん"),
    "ma": ("ま", "あ"),
    "mai": ("ま", "い"),
    "man": ("ま", "ん"),
    "mang": ("ま", "あん"),
    "mao": ("ま", "お"),
    "me": ("め", "え"),
    "mei": ("め", "い"),
    "men": ("め", "ん"),
    "meng": ("め", "ん"),
    "mi": ("み", "い"),
    "mian": ("みゃ", "ん"),
    "miao": ("みゃ", "お"),
    "mie": ("み", "え"),
    "min": ("み", "ん"),
    "ming": ("み", "いん"),
    "miu": ("み", "う"),
    "mo": ("も", "お"),
    "mou": ("も", "う"),
    "mu": ("む", "う"),
    "n": ("ん", "ん"),
    "na": ("な", "あ"),
    "nai": ("な", "い"),
    "nan": ("な", "ん"),
    "nang": ("な", "あん"),
    "nao": ("な", "お"),
    "ne": ("ね", "え"),
    "nei": ("ね", "い"),
    "nen": ("ね", "ん"),
    "neng": ("ね", "ん"),
    "ng": ("ん", "ん"),
    "ni": ("に", "い"),
    "nian": ("ね", "ん"),
    "niang": ("にゃ", "ん"),
    "niao": ("にゃ", "お"),
    "nie": ("に", "え"),
    "nin": ("に", "ん"),
    "ning": ("に", "いん"),
    "niu": ("にゅ", "う"),
    "nong": ("の", "ん"),
    "nou": ("の", "う"),
    "nu": ("ぬ", "う"),
    "nv": ("ぬ", "い"),
    "nuan": ("ぬ", "あん"),
    "nve": ("ぬ", "え"),
    "nuo": ("ぬ", "お"),
    "o": ("お", "お"),
    "ou": ("お", "う"),
    "pa": ("ぱ", "あ"),
    "pai": ("ぱ", "い"),
    "pan": ("ぱ", "ん"),
    "pang": ("ぱ", "あん"),
    "pao": ("ぱ", "お"),
    "pei": ("ぺ", "い"),
    "pen": ("ぺ", "ん"),
    "peng": ("ぺ", "ん"),
    "pi": ("ぴ", "い"),
    "pian": ("ぴゃ", "ん"),
    "piao": ("ぴゃ", "お"),
    "pie": ("ぴ", "え"),
    "pin": ("ぴ", "ん"),
    "ping": ("ぴ", "いん"),
    "po": ("ぽ", "お"),
    "pou": ("ぽ", "う"),
    "pu": ("ぷ", "う"),
    "qi": ("ち", "い"),
    "qia": ("ちゃ", "あ"),
    "qian": ("ちゃ", "ん"),
    "qiang": ("ち", "あん"),
    "qiao": ("ちゃ", "お"),
    "qie": ("ち", "え"),
    "qin": ("ち", "ん"),
    "qing": ("ち", "いん"),
    "qiong": ("ちょ", "ん"),
    "qiu": ("ちゅ", "う"),
    "qu": ("ち", "う"),
    "quan": ("ち", "わん"),
    "que": ("ち", "うえ"),
    "qun": ("ち", "うん"),
    "ran": ("ら", "ん"),
    "rang": ("ら", "あん"),
    "rao": ("ら", "お"),
    "re": ("れ", "え"),
    "ren": ("れ", "ん"),
    "reng": ("れ", "ん"),
    "ri": ("り", "い"),
    "rong": ("ろ", "ん"),
    "rou": ("ろ", "う"),
    "ru": ("る", "う"),
    "rua": ("る", "あ"),
    "ruan": ("る", "あん"),
    "rui": ("る", "い"),
    "run": ("る", "ん"),
    "ruo": ("る", "お"),
    "sa": ("さ", "あ"),
    "sai": ("さ", "い"),
    "san": ("さ", "ん"),
    "sang": ("さ", "あん"),
    "sao": ("さ", "お"),
    "se": ("せ", "え"),
    "sen": ("せ", "ん"),
    "seng": ("せ", "ん"),
    "sha": ("さ", "あ"),
    "shai": ("し", "あい"),
    "shan": ("さ", "ん"),
    "shang": ("さ", "あん"),
    "shao": ("さ", "お"),
    "she": ("し", "え"),
    "shei": ("しぇ", "い"),
    "shen": ("せ", "ん"),
    "sheng": ("せ", "えん"),
    "shi": ("す", "い"),
    "shou": ("そ", "う"),
    "shu": ("す", "う"),
    "shua": ("す", "わ"),
    "shuai": ("す", "わい"),
    "shuan": ("す", "わん"),
    "shuang": ("す", "わん"),
    "shui": ("す", "うい"),
    "shun": ("す", "うん"),
    "shuo": ("す", "を"),
    "si": ("す", "い"),
    "song": ("そ", "ん"),
    "sou": ("そ", "う"),
    "su": ("す", "う"),
    "suan": ("す", "わん"),
    "sui": ("す", "うい"),
    "sun": ("す", "ん"),
    "suo": ("す", "を"),
    "ta": ("た", "あ"),
    "tai": ("た", "い"),
    "tan": ("た", "ん"),
    "tang": ("た", "あん"),
    "tao": ("た", "お"),
    "te": ("て", "え"),
    "teng": ("て", "ん"),
    "ti": ("てぃ", "い"),
    "tian": ("てや", "ん"),
    "tiao": ("てや", "お"),
    "tie": ("てぃ", "え"),
    "ting": ("てぃ", "ん"),
    "tong": ("と", "ん"),
    "tou": ("と", "う"),
    "tu": ("て", "う"),
    "tuan": ("て", "わん"),
    "tui": ("て", "うい"),
    "tun": ("て", "うん"),
    "tuo": ("て", "を"),
    "wa": ("う", "あ"),
    "wai": ("わ", "い"),
    "wan": ("わ", "ん"),
    "wang": ("う", "あん"),
    "wei": ("うぇ", "い"),
    "wen": ("うぇ", "ん"),
    "weng": ("う", "えん"),
    "wo": ("う", "お"),
    "wu": ("う", "う"),
    "xi": ("し", "い"),
    "xia": ("しゃ", "あ"),
    "xian": ("しゃ", "ん"),
    "xiang": ("しゃ", "ん"),
    "xiao": ("しゃ", "お"),
    "xie": ("し", "え"),
    "xin": ("し", "ん"),
    "xing": ("し", "いん"),
    "xiong": ("しょ", "ん"),
    "xiu": ("しゅ", "う"),
    "xu": ("し", "う"),
    "xuan": ("しゅ", "あん"),
    "xue": ("しゅ", "え"),
    "xun": ("し", "うん"),
    "ya": ("や", "あ"),
    "yan": ("や", "ん"),
    "yang": ("や", "あん"),
    "yao": ("や", "お"),
    "ye": ("い", "え"),
    "yi": ("い", "い"),
    "yin": ("い", "ん"),
    "ying": ("い", "いん"),
    "yo": ("よ", "お"),
    "yong": ("よ", "ん"),
    "you": ("よ", "う"),
    "yu": ("ゆ", "う"),
    "yuan": ("ゆ", "あん"),
    "yue": ("ゆ", "え"),
    "yun": ("ゆ", "ん"),
    "za": ("ざ", "あ"),
    "zai": ("ざ", "い"),
    "zan": ("ざ", "ん"),
    "zang": ("ざ", "あん"),
    "zao": ("ざ", "お"),
    "ze": ("ぜ", "え"),
    "zei": ("ぜ", "い"),
    "zen": ("ぜ", "ん"),
    "zeng": ("ぜ", "ん"),
    "zha": ("ざ", "あ"),
    "zhai": ("ざ", "い"),
    "zhan": ("ざ", "ん"),
    "zhang": ("ざ", "あん"),
    "zhao": ("ざ", "お"),
    "zhe": ("ぜ", "え"),
    "zhei": ("ぜ", "い"),
    "zhen": ("ぜ", "ん"),
    "zheng": ("ぜ", "ん"),
    "zhi": ("ず", "い"),
    "zhong": ("ぞ", "ん"),
    "zhou": ("ぞ", "う"),
    "zhu": ("ず", "う"),
    "zhua": ("ず", "わ"),
    "zhuai": ("ず", "わい"),
    "zhuan": ("ず", "わん"),
    "zhuang": ("ず", "わん"),
    "zhui": ("ず", "うい"),
    "zhun": ("ず", "うん"),
    "zhuo": ("ず", "を"),
    "zi": ("ず", "い"),
    "zong": ("ぞ", "ん"),
    "zou": ("ぞ", "う"),
    "zu": ("ず", "う"),
    "zuan": ("ず", "わん"),
    "zui": ("ず", "うい"),
    "zun": ("ず", "うん"),
    "zuo": ("ず", "を"),
}


def syllables() -> tuple[str, ...]:
    """返回全部合法音节（不含声调），顺序稳定。"""
    return tuple(READINGS)


def build_moras(
    onset: str, rhyme: str, tone: int, *, previous_tone: int = 0
) -> tuple[Mora, ...]:
    """把（声部, 韵部, 声调）展开成「拍 + 音高」。

    Args:
        onset: 声部假名串。
        rhyme: 韵部假名串。
        tone: 变调后的声调，1–5。
        previous_tone: 同一句内前一个音节的**原调**，只用于轻声定性；
            句首或片段开头传 0。

    Returns:
        拍序列；声韵都为空时返回空元组。
    """
    onset_morae = split_morae(onset)
    rhyme_morae = split_morae(rhyme)
    if not onset_morae and not rhyme_morae:
        return ()
    if tone == 5:
        levels = tone_levels(
            tone,
            len(onset_morae),
            len(rhyme_morae),
            neutral=neutral_level(previous_tone),
        )
    else:
        levels = tone_levels(tone, len(onset_morae), len(rhyme_morae))
    return tuple(
        Mora(kana, level) for kana, level in zip(onset_morae + rhyme_morae, levels)
    )


def render_run(
    groups: Sequence[Sequence[Mora]], *, without_accent: bool = False
) -> str:
    """渲染一个连续汉字片段（句切之内）的全部拍。

    Args:
        groups: 逐音节的拍序列，按发音顺序排列。
        without_accent: 为 True 时跳过记号步骤，只拼假名。

    Returns:
        带音声记号的字符串；without_accent 时只含假名。
    """
    moras = [mora for group in groups for mora in group]
    if not moras:
        return ""
    if without_accent:
        return "".join(mora.kana for mora in moras)
    return _render_accented(moras)


def _render_accented(moras: Sequence[Mora]) -> str:
    """按拍逐个加前缀记号。"""
    levels: list[Level] = [mora.level for mora in moras]
    count = len(levels)
    # 句中升调：把 / 放在上升前的最后一个低音拍上
    starts = {
        index
        for index in range(1, count - 1)
        if levels[index] == "L" and levels[index + 1] == "H"
    }
    starts |= _low_run_breaks(levels)
    parts: list[str] = []
    for index, mora in enumerate(moras):
        parts.append(_prefix(levels, index, starts) + mora.kana)
    return "".join(parts)


def _low_run_breaks(levels: Sequence[Level]) -> set[int]:
    """连续低音段：除第一拍外，每拍都补 ``/`` 压住。"""
    breaks: set[int] = set()
    index = 0
    while index < len(levels):
        if levels[index] != "L":
            index += 1
            continue
        end = index
        while end < len(levels) and levels[end] == "L":
            end += 1
        breaks |= set(range(index + 1, end))
        index = end
    return breaks


def _prefix(levels: Sequence[Level], index: int, starts: set[int]) -> str:
    """返回第 index 拍的前缀记号。"""
    if index == 0:
        if levels[0] == "H":
            # 句首就是高音：第二拍也高时，用っ吃掉默认的低音拍
            return "" if len(levels) > 1 and levels[1] == "L" else "/っ"
        # 句首是不稳定点：第二拍也低时，必须用 ' 压住（LLH → 'L/LH）
        if len(levels) == 1 or levels[1] == "L":
            return "'"
        return ""
    rising = index in starts
    falling = levels[index - 1] == "H" and levels[index] == "L"
    if rising and falling:
        # 同一点既下降又抬高：先 ' 再 /，' 更强
        return "'/"
    if rising:
        return "/"
    if falling:
        return "'"
    return ""
