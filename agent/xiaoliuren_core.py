"""
小六壬核心：按公历时间起课（月日时）。

忠实移植自 js/lunar.js 与 js/xiaoliuren.js 的「按时间起小六壬课」算法与中文断语。
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any, Optional
from zoneinfo import ZoneInfo

BEIJING_TZ = ZoneInfo("Asia/Shanghai")

# --- 农历数据表（与 js/lunar.js 一致，1900–2100）---
LUNAR_INFO = [
    0x04BD8, 0x04AE0, 0x0A570, 0x054D5, 0x0D260, 0x0D950, 0x16554, 0x056A0, 0x09AD0, 0x055D2,
    0x04AE0, 0x0A5B6, 0x0A4D0, 0x0D250, 0x1D255, 0x0B540, 0x0D6A0, 0x0ADA2, 0x095B0, 0x14977,
    0x04970, 0x0A4B0, 0x0B4B5, 0x06A50, 0x06D40, 0x1AB54, 0x02B60, 0x09570, 0x052F2, 0x04970,
    0x06566, 0x0D4A0, 0x0EA50, 0x06E95, 0x05AD0, 0x02B60, 0x186E3, 0x092E0, 0x1C8D7, 0x0C950,
    0x0D4A0, 0x1D8A6, 0x0B550, 0x056A0, 0x1A5B4, 0x025D0, 0x092D0, 0x0D2B2, 0x0A950, 0x0B557,
    0x06CA0, 0x0B550, 0x15355, 0x04DA0, 0x0A5B0, 0x14573, 0x052B0, 0x0A9A8, 0x0E950, 0x06AA0,
    0x0AEA6, 0x0AB50, 0x04B60, 0x0AAE4, 0x0A570, 0x05260, 0x0F263, 0x0D950, 0x05B57, 0x056A0,
    0x096D0, 0x04DD5, 0x04AD0, 0x0A4D0, 0x0D4D4, 0x0D250, 0x0D558, 0x0B540, 0x0B6A0, 0x195A6,
    0x095B0, 0x049B0, 0x0A974, 0x0A4B0, 0x0B27A, 0x06A50, 0x06D40, 0x0AF46, 0x0AB60, 0x09570,
    0x04AF5, 0x04970, 0x064B0, 0x074A3, 0x0EA50, 0x06B58, 0x055C0, 0x0AB60, 0x096D5, 0x092E0,
    0x0C960, 0x0D954, 0x0D4A0, 0x0DA50, 0x07552, 0x056A0, 0x0ABB7, 0x025D0, 0x092D0, 0x0CAB5,
    0x0A950, 0x0B4A0, 0x0BAA4, 0x0AD50, 0x055D9, 0x04BA0, 0x0A5B0, 0x15176, 0x052B0, 0x0A930,
    0x07954, 0x06AA0, 0x0AD50, 0x05B52, 0x04B60, 0x0A6E6, 0x0A4E0, 0x0D260, 0x0EA65, 0x0D530,
    0x05AA0, 0x076A3, 0x096D0, 0x04AFB, 0x04AD0, 0x0A4D0, 0x1D0B6, 0x0D250, 0x0D520, 0x0DD45,
    0x0B5A0, 0x056D0, 0x055B2, 0x049B0, 0x0A577, 0x0A4B0, 0x0AA50, 0x1B255, 0x06D20, 0x0ADA0,
    0x14B63, 0x09370, 0x049F8, 0x04970, 0x064B0, 0x168A6, 0x0EA50, 0x06B20, 0x1A6C4, 0x0AAE0,
    0x0A2E0, 0x0D2E3, 0x0C960, 0x0D557, 0x0D4A0, 0x0DA50, 0x05D55, 0x056A0, 0x0A6D0, 0x055D4,
    0x052D0, 0x0A9B8, 0x0A950, 0x0B4A0, 0x0B6A6, 0x0AD50, 0x055A0, 0x0ABA4, 0x0A5B0, 0x052B0,
    0x0B273, 0x06930, 0x07337, 0x06AA0, 0x0AD50, 0x14B55, 0x04B60, 0x0A570, 0x054E4, 0x0D160,
    0x0E968, 0x0D520, 0x0DAA0, 0x16AA6, 0x056D0, 0x04AE0, 0x0A9D4, 0x0A2D0, 0x0D150, 0x0F252,
    0x0D520,
]

MONTH_DAYS = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
GAN = list("甲乙丙丁戊己庚辛壬癸")
ZHI = list("子丑寅卯辰巳午未申酉戌亥")
ANIMALS = list("鼠牛虎兔龙蛇马羊猴鸡狗猪")
CN_MONTH = ["正", "二", "三", "四", "五", "六", "七", "八", "九", "十", "冬", "腊"]
CN_DAY = [
    "初一", "初二", "初三", "初四", "初五", "初六", "初七", "初八", "初九", "初十",
    "十一", "十二", "十三", "十四", "十五", "十六", "十七", "十八", "十九", "二十",
    "廿一", "廿二", "廿三", "廿四", "廿五", "廿六", "廿七", "廿八", "廿九", "三十",
]

SHICHEN_RANGE = [
    "23:00-01:00", "01:00-03:00", "03:00-05:00", "05:00-07:00",
    "07:00-09:00", "09:00-11:00", "11:00-13:00", "13:00-15:00",
    "15:00-17:00", "17:00-19:00", "19:00-21:00", "21:00-23:00",
]

PALACES = [
    {
        "name": "大安",
        "wuxing": "木",
        "direction": "正东",
        "color": "青绿",
        "nature": "吉",
        "short": "安稳守成，宜静不宜动",
        "poem": "大安事事昌，求谋在东方。失物去不远，宅舍保安康。",
    },
    {
        "name": "留连",
        "wuxing": "水",
        "direction": "正北",
        "color": "黑蓝",
        "nature": "平",
        "short": "事多纠缠，宜缓不宜急",
        "poem": "留连事难成，求谋日未明。官事只宜缓，去者未回程。",
    },
    {
        "name": "速喜",
        "wuxing": "火",
        "direction": "正南",
        "color": "朱红",
        "nature": "大吉",
        "short": "喜事将至，宜进不宜退",
        "poem": "速喜喜来临，求财向南行。失物申未午，逢人路上寻。",
    },
    {
        "name": "赤口",
        "wuxing": "金",
        "direction": "正西",
        "color": "白金",
        "nature": "凶",
        "short": "口舌是非，宜防争执官非",
        "poem": "赤口主口舌，官非切要防。失物急去寻，人身有损伤。",
    },
    {
        "name": "小吉",
        "wuxing": "木",
        "direction": "东南",
        "color": "青绿",
        "nature": "吉",
        "short": "小有所成，宜合作互助",
        "poem": "小吉最吉昌，路上好商量。阴人来报喜，失物在坤方。",
    },
    {
        "name": "空亡",
        "wuxing": "土",
        "direction": "中央",
        "color": "土黄",
        "nature": "凶",
        "short": "多虚少实，宜守不宜攻",
        "poem": "空亡事不长，阴人多乖张。求财无利益，行人有灾殃。",
    },
]

ASPECTS = {
    "大安": {
        "overall": "今日气场偏安稳，宜守成、复盘与巩固既有成果。心神易定，适合做需要耐心的事，不宜贸然开辟新战场。",
        "career": "工作上以稳为主，完成既定任务比追求亮眼突破更有利。汇报、整理、复盘类事务较顺；跳槽、强推新方案宜暂缓。",
        "wealth": "正财稳、偏财弱。工资、回款、固定收益较可期；投机、冲动消费、高风险博弈不建议。",
        "love": "关系宜温存维系。情侣适合共同做安静的事；单身不宜强求速成，以诚意与稳定形象吸引人。",
        "health": "身心偏和，注意肝胆与颈椎劳损。宜早睡、散步、少怒。",
        "travel": "短途平安，长途无妨但勿赶急。失物多未远去，可在东方或熟悉处寻。",
        "social": "贵人多在东方与旧识之中。少言多听，避免卷入他人争执。",
        "study": "适合温习巩固、考证备考、深度阅读，不宜分心多开新课题。",
        "suit": "守成、签约复核、访旧、静养、整理家居",
        "avoid": "冒险投机、激烈争论、远途奔波求成、临时起意的重大决定",
    },
    "留连": {
        "overall": "事情容易拖泥带水，信息不全、进度反复。今日宜耐心铺垫，不宜逼迫结果。",
        "career": "项目可能卡在审批、协作或细节返工。先把关键人催齐、材料补齐，再推进会更有效。",
        "wealth": "钱款易拖延到账，或有额外开销纠缠。不宜借钱担保；账目宜当日核对清楚。",
        "love": "情感易陷入拉扯、冷战或旧事重提。先沟通情绪，再谈结论；勿用冷暴力。",
        "health": "湿气、肠胃、睡眠容易受扰。少油腻，避免久坐不动。",
        "travel": "行程易变，交通可能延误。出行提前预留时间；寻人寻物多费周折。",
        "social": "人际有粘滞感，口头答应未必立刻兑现。重要事尽量落成文字。",
        "study": "效率起伏，适合拆小任务推进；避免一次想啃完大部头。",
        "suit": "沟通协调、补充资料、慢性事务、拜访需要多次跟进的人",
        "avoid": "强求当日见分晓、情绪化决裂、大额借贷、轻信口头承诺",
    },
    "速喜": {
        "overall": "喜气来得快，消息、机会与转机较为明朗。宜主动出击，但忌得意忘形。",
        "career": "适合提案、面试、公开表达、推进关键节点。南方方位与午后时段较有利。",
        "wealth": "偏财与意外之喜概率升高，正财也有加速到账之象。仍需理性，勿因小胜加杠杆。",
        "love": "表白、约会、复合信号都更活跃。单身可扩大社交；有伴者适合制造小惊喜。",
        "health": "精力充沛，防上火与心率偏快。少辛辣熬夜，喜中勿纵欲耗神。",
        "travel": "出行吉利，访人易遇。失物可向南方、申未午方位留意。",
        "social": "贵人主动出现，适合请客联络。言辞真诚最易得助。",
        "study": "灵感来得快，适合冲刺、发表、答辩；记下灵感以免过后遗忘。",
        "suit": "求财求职、告白求婚、公开喜讯、短线推进、拜访南方相关事务",
        "avoid": "骄傲轻敌、透支身体、把运气当实力去豪赌",
    },
    "赤口": {
        "overall": "口舌锋芒显露，易因言语、合同、态度引发冲突。宜低调、留痕、少争。",
        "career": "会议与邮件措辞要格外谨慎。合同细则、责任边界务必核对；避免当众指责。",
        "wealth": "破财多因争执、罚款、冲动消费或担保。财务签字慢半拍，少做口头交易。",
        "love": "最忌冷嘲热讽与翻旧账。有矛盾先降温再谈；单身者勿因一句戏言结怨。",
        "health": "注意口咽、肺部、外伤与血压。少饮酒争执，开车骑车格外小心。",
        "travel": "路途防争执与剐蹭。西方事务多波折；能改期则改，不能则少言语。",
        "social": "小人与是非易近。不传播未经证实的消息，不站队站错。",
        "study": "适合独立完成；小组讨论易起摩擦，意见不同先写下来再辩。",
        "suit": "证据留存、冷静处理纠纷、就医检查、修订条款",
        "avoid": "争吵诉讼硬刚、酒后发言、网络撕扯、危险运动",
    },
    "小吉": {
        "overall": "有和气与小成就，贵人多在女性、晚辈或协作伙伴中。宜借力，不宜独断。",
        "career": "团队合作、客户沟通、跨部门协调较顺。小目标容易落地，大目标宜分步。",
        "wealth": "小额进账、折扣优惠、合伙分成较有机会。不宜贪大；细水长流更应景。",
        "love": "关系温馨，适合约会、见家长、化解小误会。单身可通过朋友介绍认识新缘。",
        "health": "总体平稳，注意脾胃与过敏。饮食清淡规律即可。",
        "travel": "出行顺利，问路问人多有帮助。西南方向较吉。",
        "social": "和气生财，适合送礼回访、维护弱连接人脉。",
        "study": "讨论班、互助小组效果好；把知识讲给别人听更能巩固。",
        "suit": "合作谈判、拜访女贵人、小额投资稳健品种、社交联谊",
        "avoid": "独断专行、好高骛远、忽略细节导致前功尽弃",
    },
    "空亡": {
        "overall": "多虚少实，期望易落空。今日宜收缩战线、验证信息，不宜押注未知。",
        "career": "会议多、落实少；承诺需二次确认。重要签约、上线发布能推迟则推迟。",
        "wealth": "求财费力，投资易空。守住现有资金，避免新坑；谨防诈骗与“稳赚”话术。",
        "love": "情感易有落差感或对方心不在焉。降低预期，务实沟通；勿因空虚冲动绑定。",
        "health": "精神易疲惫、免疫力波动。以休息为主，体检复查可安排，避免过度消耗。",
        "travel": "行程易取消或白跑一趟。非必要不出远门；寻人寻物常无果。",
        "social": "表面热络未必可靠。少托付重任，先看行动再交心。",
        "study": "效率偏低，适合整理笔记、划掉无效信息，不要硬啃高难度新内容。",
        "suit": "休整复盘、清理无效事项、核实真伪、储蓄防守",
        "avoid": "重大投资、远行求成、轻信承诺、情绪化恋爱决定",
    },
}


def _leap_month(y: int) -> int:
    return LUNAR_INFO[y - 1900] & 0xF


def _leap_days(y: int) -> int:
    if _leap_month(y):
        return 30 if (LUNAR_INFO[y - 1900] & 0x10000) else 29
    return 0


def _month_days(y: int, m: int) -> int:
    return 30 if (LUNAR_INFO[y - 1900] & (0x10000 >> m)) else 29


def _year_days(y: int) -> int:
    total = 348
    i = 0x8000
    while i > 0x8:
        if LUNAR_INFO[y - 1900] & i:
            total += 1
        i >>= 1
    return total + _leap_days(y)


def _is_leap_solar(y: int) -> bool:
    return (y % 4 == 0 and y % 100 != 0) or (y % 400 == 0)


def _solar_days_in_month(y: int, m: int) -> int:
    if m == 2:
        return 29 if _is_leap_solar(y) else 28
    return MONTH_DAYS[m - 1]


def solar_to_lunar(y: int, m: int, d: int) -> dict[str, Any]:
    """公历 → 农历，算法与 js/lunar.js 的 Lunar.solarToLunar 一致。"""
    if y < 1900 or y > 2100:
        raise ValueError("农历仅支持 1900-2100 年")

    offset = 0
    for i in range(1900, y):
        offset += 366 if _is_leap_solar(i) else 365
    for i in range(1, m):
        offset += _solar_days_in_month(y, i)
    offset += d - 1
    # 1900-01-31 为正月初一
    offset -= 30

    lunar_year = 1900
    days_of_year = _year_days(lunar_year)
    while offset >= days_of_year:
        offset -= days_of_year
        lunar_year += 1
        days_of_year = _year_days(lunar_year)

    leap = _leap_month(lunar_year)
    is_leap = False
    lunar_month = 1
    while True:
        if leap > 0 and lunar_month == leap + 1 and not is_leap:
            lunar_month -= 1
            is_leap = True
            md = _leap_days(lunar_year)
        else:
            md = _month_days(lunar_year, lunar_month)
        if is_leap and lunar_month == leap + 1:
            is_leap = False
        if offset < md:
            break
        offset -= md
        lunar_month += 1

    lunar_day = offset + 1
    gz_year_index = (lunar_year - 4) % 60
    return {
        "year": lunar_year,
        "month": lunar_month,
        "day": lunar_day,
        "isLeap": is_leap,
        "monthCn": ("闰" if is_leap else "") + CN_MONTH[lunar_month - 1] + "月",
        "dayCn": CN_DAY[lunar_day - 1],
        "animal": ANIMALS[(lunar_year - 4) % 12],
        "yearGanZhi": GAN[gz_year_index % 10] + ZHI[gz_year_index % 12],
    }


def hour_to_zhi_index(hour: int, minute: int = 0) -> int:
    """时辰地支索引，与 js/lunar.js 的 hourToZhiIndex 一致。"""
    total = hour + minute / 60
    if total >= 23 or total < 1:
        return 0
    return int((total + 1) // 2)


def calc_palace(lunar_month: int, lunar_day: int, zhi_index: int) -> dict[str, Any]:
    """从大安起月，月上起日，日上起时（时辰以子=1…亥=12）。"""
    month_idx = (lunar_month - 1) % 6
    day_idx = (month_idx + lunar_day - 1) % 6
    hour_num = zhi_index + 1
    final_idx = (day_idx + hour_num - 1) % 6
    return {
        "monthPalace": PALACES[month_idx],
        "dayPalace": PALACES[day_idx],
        "finalPalace": PALACES[final_idx],
        "indices": {"monthIdx": month_idx, "dayIdx": day_idx, "finalIdx": final_idx},
    }


def nature_to_score(nature: str) -> int:
    if nature == "大吉":
        return 92
    if nature == "吉":
        return 78
    if nature == "平":
        return 58
    return 36


def build_tip(palace: dict[str, Any], aspects: dict[str, str]) -> str:
    return (
        f"得{palace['name']}（{palace['nature']}），五行属{palace['wuxing']}，"
        f"宜向{palace['direction']}，喜用{palace['color']}。"
        f"{palace['short']}。今日宜：{aspects['suit']}；忌：{aspects['avoid']}。"
    )


def _to_beijing(dt: Optional[datetime] = None) -> datetime:
    if dt is None:
        return datetime.now(BEIJING_TZ)
    if dt.tzinfo is None:
        return dt.replace(tzinfo=BEIJING_TZ)
    return dt.astimezone(BEIJING_TZ)


@dataclass
class CastResult:
    """起课结果（面向 Agent / 测试的结构化输出）。"""

    matter: str
    solar: str
    lunar_year: int
    lunar_month: int
    lunar_day: int
    lunar_month_cn: str
    lunar_day_cn: str
    is_leap: bool
    shichen: str
    shichen_zhi: str
    shichen_range: str
    palace: str
    nature: str
    short: str
    poem: str
    tip: str
    overall: str
    aspects: dict[str, str]
    path: str
    score: int

    def to_dict(self) -> dict[str, Any]:
        return {
            "matter": self.matter,
            "solar": self.solar,
            "lunar_year": self.lunar_year,
            "lunar_month": self.lunar_month,
            "lunar_day": self.lunar_day,
            "lunar_month_cn": self.lunar_month_cn,
            "lunar_day_cn": self.lunar_day_cn,
            "is_leap": self.is_leap,
            "shichen": self.shichen,
            "shichen_zhi": self.shichen_zhi,
            "shichen_range": self.shichen_range,
            "palace": self.palace,
            "nature": self.nature,
            "short": self.short,
            "poem": self.poem,
            "tip": self.tip,
            "overall": self.overall,
            "aspects": self.aspects,
            "path": self.path,
            "score": self.score,
        }

    def format_chinese(self) -> str:
        leap = "（闰）" if self.is_leap else ""
        return (
            f"所问之事：{self.matter}\n"
            f"起课时间（北京时间）：{self.solar}\n"
            f"农历：{self.lunar_year}年{self.lunar_month_cn}{self.lunar_day_cn}{leap}\n"
            f"时辰：{self.shichen}（{self.shichen_range}）\n"
            f"落宫：{self.palace}（{self.nature}）\n"
            f"路径：{self.path}\n"
            f"口诀：{self.poem}\n"
            f"断语：{self.short}\n"
            f"{self.tip}\n"
            f"总评：{self.overall}"
        )


def cast_xiaoliuren(
    matter: str,
    when: Optional[datetime] = None,
) -> CastResult:
    """
    按时间起小六壬课。

    :param matter: 所问之事（字符串）
    :param when: 起课时间；默认当前北京时间（Asia/Shanghai）。
                 无时区的 naive datetime 视为北京时间墙钟。
    """
    dt = _to_beijing(when)
    y, m, d = dt.year, dt.month, dt.day
    h, mi, s = dt.hour, dt.minute, dt.second

    lunar = solar_to_lunar(y, m, d)
    zhi_index = hour_to_zhi_index(h, mi)
    zhi = ZHI[zhi_index]
    path = calc_palace(lunar["month"], lunar["day"], zhi_index)
    palace = path["finalPalace"]
    aspects = dict(ASPECTS[palace["name"]])
    tip = build_tip(palace, aspects)
    solar = f"{y:04d}-{m:02d}-{d:02d} {h:02d}:{mi:02d}:{s:02d}"

    return CastResult(
        matter=matter or "未具名之事",
        solar=solar,
        lunar_year=lunar["year"],
        lunar_month=lunar["month"],
        lunar_day=lunar["day"],
        lunar_month_cn=lunar["monthCn"],
        lunar_day_cn=lunar["dayCn"],
        is_leap=lunar["isLeap"],
        shichen=f"{zhi}时",
        shichen_zhi=zhi,
        shichen_range=SHICHEN_RANGE[zhi_index],
        palace=palace["name"],
        nature=palace["nature"],
        short=palace["short"],
        poem=palace["poem"],
        tip=tip,
        overall=aspects["overall"],
        aspects=aspects,
        path=(
            f"{path['monthPalace']['name']} → "
            f"{path['dayPalace']['name']} → "
            f"{palace['name']}"
        ),
        score=nature_to_score(palace["nature"]),
    )


# 兼容别名
cast_from_datetime = cast_xiaoliuren
