#!/usr/bin/env python3
"""产出硬校验器（机器校验层 v2）

用法：python3 fact_check.py <产出文件.md> [--source <原文文件.md>] [--allow-residue]
exit 0 = 通过；exit 1 = 有 P0 问题（不过不登记，产出方必须修完再交）。

四道检查（全部确定性规则，零模型）：
1. 引用完整性：产出里出现的原文路径/链接，原文文件必须真实存在
2. 断言可追溯（--source 时）：产出里的**事实性数字**（阿拉伯 + 中文数字，含金额/天数/百分比/计数）
   必须能在原文中找到同一个数；找不到 → P0。短数字（年份/序号/日期/页码/列表序号）豁免。
3. 残留标记：AI 生成痕迹（TODO/待填/占位/【】未闭合）= 不过
4. 结构最小要求：标题存在 + 正文≥50字（防交空壳）

v2 变更（v1 抓不到编造，已实测）：
- 新增中文数字识别：三万八 / 五万二 / 三十天 / 十五个人 → 统一折成数值比对
- 带单位/量词的短数字不再豁免（「30 天交付」「签了 3 份」在原文找不到 = P0）
- 去掉 frontmatter 再比对（frontmatter 里的 token / 时长是元信息，不是断言）
- 去掉 markdown 列表序号、标题序号、时间戳（00:22:36）、日期（2026-12-17）

设计契约（机器校验层思路，致谢 卡兹克）：
- 校验失败输出机器可读 JSON + 人话摘要
- 产出方（bot 或人）拿输出逐条修，修完重跑，exit 0 才许登记/投递
- 定时任务里接法：归档前跑本脚本，exit≠0 时不更新状态文件
"""
import json
import re
import sys
import os

P0 = []
WARN = []

# ---------- 中文数字 → 数值 ----------
CN_DIGIT = {"零": 0, "〇": 0, "一": 1, "二": 2, "两": 2, "三": 3, "四": 4,
            "五": 5, "六": 6, "七": 7, "八": 8, "九": 9}
CN_UNIT = {"十": 10, "百": 100, "千": 1000}
CN_BIG = {"万": 10000, "亿": 100000000}
CN_NUM_RE = re.compile(
    r"[零〇一二两三四五六七八九十百千万亿]{1,15}"
    r"(?:来)?"
    r"(?:块钱|块|毛|分|万|亿|元|角|成|折|"
    r"(?:个|位|名|人|家|条|次|天|日|号|周|星期|个月|年|小时|分钟|分|秒|%"
    r"|单|份|个点|个|折|成|倍|万|千|百)?)"
)


def cn_to_value(s: str):
    """中文数字串 → 数值。
    支持：三十八 / 三万八（=38000，口语「万」后省「千」）/ 一万二千五百 / 十五 / 二十 / 两百 / 十来万
    不是纯数字串返回 None。"""
    s = s.replace("来", "")           # 十来万 / 三来十个 → 按约数处理，取主数
    core = re.match(r"[零〇一二两三四五六七八九十百千万亿]+", s)
    if not core:
        return None
    s = core.group(0)
    if not s:
        return None
    # 按「万/亿」切大段，段内按 十/百/千 累加
    total, section, num = 0, 0, 0
    big_units = []
    for ch in s:
        if ch in CN_DIGIT:
            num = CN_DIGIT[ch]
        elif ch == "十":
            section += (num if num else 1) * 10
            num = 0
        elif ch in CN_UNIT:
            section += num * CN_UNIT[ch]
            num = 0
        elif ch in CN_BIG:
            section = (section + num) or 1
            big_units.append((section, CN_BIG[ch]))
            section, num = 0, 0
    tail = section + num          # 最后一段（万/亿 之后的部分）
    total = 0
    for sec, mult in big_units:
        total += sec * mult
    if tail:
        if big_units:
            # 口语省位：「三万八」= 3 万 + 8 千；「十万五」= 10 万 + 5 千；「一亿三」= 1 亿 + 3 千万
            last_mult = big_units[-1][1]
            # 零头若 < 1000，按「省了紧邻的下一位」补：万→千、亿→千万
            if tail < last_mult // 10:
                tail *= 1000 if last_mult == 10000 else 10000000
            total += tail
        else:
            total = tail
    return total


def strip_frontmatter(text: str) -> str:
    if text.startswith("---"):
        parts = text.split("\n---", 2)
        if len(parts) >= 3:
            return parts[2]
    return text


def strip_inline_code(text: str) -> str:
    """反引号里的内容是路径/token/命令/标识符，不是事实断言，整段跳过。"""
    return re.sub(r"`[^`\n]*`", " ", text)


TS_RE = re.compile(r"\b\d{1,2}:\d{2}(?::\d{2})?(?:\.\d+)?\b")          # 00:22:36
DATE_RE = re.compile(r"\b\d{4}[-/.年]\d{1,2}[-/.月]\d{1,2}日?\b")        # 2026-12-17
LIST_RE = re.compile(r"^(\s*(?:[-*+]|\d{1,2}[.、)])\s+)+", re.M)         # - / 1. 列表序号
HEAD_RE = re.compile(r"^(#{1,6})\s+(?:\d{1,2}[.、]\s*)?", re.M)          # ## 1. 标题
YEAR_RE = re.compile(r"(?<!\d)(19|20)\d{2}(?!\d)")                      # 年份
# 结构性元数据：纪要作者自己算出来的规模统计、引文/行号编号、表格序号——不是从录音里提炼的事实
META_RE = re.compile(
    r"\d+\s?(?:段|条引文|行|字|万字|个说话人|位参与者|人参与|页|节)"
    r"|\[\d+\]"
    r"|占全稿\s?\d+%|占\s?\d+%"
    r"|^\|\s*\d+\s*\|"
    , re.M
)


def strip_meta(text: str) -> str:
    return META_RE.sub(" ", text)


def check_refs(text: str, base_dir: str) -> None:
    """产出里引用的本地路径必须存在。"""
    home = os.path.expanduser("~")
    for m in re.findall(r"`?(" + re.escape(home) + r"/[^\s`）)\]，。]*?)`?[，。）\s]", text):
        p = m.rstrip(".,;:）")
        if not re.search(r"\.(md|py|json|png|jpg|html|txt|sh)$", p):
            continue
        if "占位" in p or "example" in p:
            continue
        if not os.path.exists(p):
            P0.append(f"引用的本地文件不存在: {p}")


UNIT_CTX_RE = re.compile(
    r"(?:块钱|块|元|万|亿|天|日|周|个月|年|小时|分钟|秒|%"
    r"|个|位|名|人|家|条|次|单|份|倍|成|折|点|款|项|场|期|届|步|页|章|节)"
)


def _norm_num(s: str) -> int:
    """阿拉伯数字串 → 整数（去小数点后比较；3.5万 → 35000 由调用方处理）"""
    try:
        return int(round(float(s)))
    except ValueError:
        return -1


def extract_numbers(text: str):
    """抽取事实性数字，返回 [(原样, 数值, 上下文)]。跳过时间戳/日期/年份/序号。"""
    text = strip_frontmatter(text)
    text = strip_inline_code(text)
    text = strip_meta(text)
    text = TS_RE.sub(" ", text)
    text = DATE_RE.sub(" ", text)
    text = LIST_RE.sub("", text)
    text = HEAD_RE.sub(r"\1 ", text)
    out = []
    # 阿拉伯：支持 3.5万 / 38000 / 30天 / 15%
    for m in re.finditer(r"(?<![\d.])(\d{1,3}(?:\.\d)?\s?(?:万|千|亿)|\d+(?:\.\d+)?)(?![\d.])"
                         r"(\s?(?:块钱|块|元|万|亿|天|日|周|个月|年|小时|分钟|秒|%|个|位|名|人|家|条|次|单|份|倍|成|折|点))?", text):
        raw, unit = m.group(1), (m.group(2) or "")
        raw_s = raw.replace(" ", "")
        if YEAR_RE.fullmatch(raw_s):
            continue
        val = _norm_num(re.sub(r"[万千亿]", "", raw_s))
        if "亿" in raw_s:
            val *= 100000000
        elif "万" in raw_s:
            val *= 10000
        elif "千" in raw_s:
            val *= 1000
        # 短数字无单位（如「第 3 章」的 3 已被序号规则吃掉；剩下的是裸计数）→ 只在 ≥2 位时算断言
        if len(raw_s.replace(".", "")) < 2 and not unit:
            continue
        out.append((raw_s, val, text[max(0, m.start() - 8):m.end() + 8].replace("\n", " ")))
    # 中文：三万八 / 三十天 / 十五个人 / 三成 / 一半不算
    for m in CN_NUM_RE.finditer(text):
        raw = m.group(0)
        if len(raw) < 2:            # 单字「一/十」多为虚指（一起 / 十分），跳过
            continue
        if re.fullmatch(r"[一二三四五六七八九十]+[个]?[点成折]?", raw) and len(raw) <= 2:
            continue
        # 约数「七八千 / 两三个 / 十来个」：两个数字相连，不是精确断言 → 原文有任一相近值即可，跳过
        if re.match(r"^[一二三四五六七八九]{2,}", raw) or "来" in raw:
            continue
        val = cn_to_value(raw)
        if val is None or val < 10:  # 「三句话」「四问」这种小计数不作为事实断言
            continue
        out.append((raw, val, text[max(0, m.start() - 8):m.end() + 8].replace("\n", " ")))
    return out


def source_values(src: str):
    """原文里出现过的所有数值集合（阿拉伯 + 中文，含「万/亿」换算）。"""
    src = strip_frontmatter(src) if src.startswith("---") else src
    src_n = src.replace(",", "").replace("，", "")
    vals = set()
    raws = set()
    for m in re.finditer(r"(?<![\d.])(\d{1,3}(?:\.\d)?\s?(?:万|千|亿)|\d+(?:\.\d+)?)(?![\d.])", src_n):
        raw_s = m.group(1).replace(" ", "")
        val = _norm_num(re.sub(r"[万千亿]", "", raw_s))
        if "亿" in raw_s:
            val *= 100000000
        elif "万" in raw_s:
            val *= 10000
        elif "千" in raw_s:
            val *= 1000
        vals.add(val)
        raws.add(raw_s)
    for m in CN_NUM_RE.finditer(src_n):
        v = cn_to_value(m.group(0))
        if v is not None:
            vals.add(v)
    return vals, raws


def check_numbers(text: str, source_text: str) -> None:
    if not source_text:
        return
    vals, raws = source_values(source_text)
    missing = []
    for raw, val, ctx in extract_numbers(text):
        if val in vals or raw in raws:
            continue
        missing.append(f"{raw}（…{ctx}…）")
    if missing:
        P0.append("以下数字在原文中找不到，须人工确认不是编造: " + "；".join(missing[:10]))


def check_residue(text: str, allow_residue: bool = False) -> None:
    body = strip_frontmatter(text)
    for pat, label in [
        (r"TODO[:：]", "TODO 残留"),
        (r"待填|待补【|【待", "待填占位"),
        (r"XXX|xxx占位", "xxx 占位"),
        (r"<？（?![)）]", "未闭合标记"),
    ]:
        if re.search(pat, body):
            if allow_residue:
                WARN.append(f"{label}（--allow-residue 已豁免，须人工确认是转写原文自带）")
            else:
                P0.append(label)
    if re.search(r"【[^】]*【", body) and not allow_residue:
        P0.append("【】嵌套未闭合")


def check_structure(text: str) -> None:
    if not re.search(r"^#\s+\S", text, re.M):
        P0.append("无一级标题")
    body = re.sub(r"\s", "", strip_frontmatter(text))
    if len(body) < 50:
        P0.append(f"正文过短({len(body)}字),疑似空壳")


def main() -> None:
    args = sys.argv[1:]
    if not args or args[0].startswith("-"):
        print(json.dumps({"ok": False, "error": "用法: fact_check.py <产出.md> [--source <原文.md>] [--allow-residue]"},
                         ensure_ascii=False))
        sys.exit(2)
    target = args[0]
    source = ""
    allow_residue = "--allow-residue" in args
    if "--source" in args:
        i = args.index("--source")
        if i + 1 < len(args):
            try:
                source = open(args[i + 1], encoding="utf-8", errors="replace").read()
            except OSError as e:
                P0.append(f"原文文件读不到: {args[i+1]} ({e})")
    try:
        text = open(target, encoding="utf-8", errors="replace").read()
    except OSError as e:
        print(json.dumps({"ok": False, "error": f"产出文件读不到: {e}"}, ensure_ascii=False))
        sys.exit(2)

    check_structure(text)
    check_residue(text, allow_residue)
    check_refs(text, os.path.dirname(os.path.abspath(target)))
    check_numbers(text, source)

    result = {
        "ok": not P0,
        "file": target,
        "P0": P0,
        "warnings": WARN,
        "rule": "P0 不过不投递；修完重跑至 exit 0",
        "version": "2",
    }
    print(json.dumps(result, ensure_ascii=False, indent=1))
    sys.exit(0 if not P0 else 1)


if __name__ == "__main__":
    main()
