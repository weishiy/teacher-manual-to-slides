from __future__ import annotations

from typing import Any

SupplementMap = dict[tuple[int, int], dict[str, Any]]

_CLOSING: dict[str, Any] = {
    "title": "情绪锁定强化信心收尾",
    "teacher_notes": (
        "老师（中文，温和）：“你今天说得很好。重复让你更强。下次我们继续。”"
    ),
    "keywords": ["classroom", "confidence"],
}

_READING_NOTES = "老师指向图片或文字。学生3秒内说出句子。"
_MICRO_FIRST_NOTES = "老师慢速朗读一遍。学生只听，不解释。"
_MICRO_REINFORCE_NOTES = "全班跟读。重复5轮。第三轮开始学生闭眼听。"
_WRITING_NOTES = "写三句：老师巡视，只示范，不指出错误。"


def get_lesson_supplements(lesson_number: int) -> SupplementMap:
    builders = {
        1: _lesson_1,
        2: _lesson_2,
        3: _lesson_3,
        4: _lesson_4,
        5: _lesson_5,
        6: _lesson_6,
        7: _lesson_7,
        8: _lesson_8,
        9: _lesson_9,
        10: _lesson_10,
    }
    builder = builders.get(lesson_number)
    if builder is None:
        return {}
    return builder()


def _lesson_2() -> SupplementMap:
    return {
        (0, 5): {
            "title": "安全开场，热启动",
            "keywords": ["classroom", "welcome"],
        },
        (5, 15): {
            "title": "复习问答 - 加快节奏再做一轮。",
            "student_lines": [
                "I am here. You are here.",
                "This is a pen. It is on the table.",
                "The cup is on the table.",
            ],
            "teacher_notes": "复习问答 - 加快节奏再做一轮。全班跟读，重复5次。",
            "keywords": ["pen", "table", "cup"],
        },
        (15, 35): {
            "title": "新内容听觉输入（动作）",
            "student_lines": [
                "The pen is in the room.",
                "The pen is on the table.",
                "I am at the door.",
                "This is a cup of tea.",
                "I go to the shop.",
            ],
            "teacher_notes": (
                "板书：in the ___ on the ___ at the ___ a cup of ___ go to the ___\n"
                "老师带读：不断换词。每组至少重复5次。"
            ),
            "keywords": ["room", "table", "door", "tea", "shop"],
        },
        (40, 50): {
            "title": "快速反应, 动作强化记忆。",
            "keywords": ["pen", "table", "bag", "door"],
        },
        (45, 55): {
            "title": "小结 + 信心",
            "keywords": ["pen", "table", "bag", "door", "tea", "shop"],
        },
        (70, 80): {
            "title": "微故事",
            "student_lines": [
                "The pen is on the table.",
                "The pen is in the bag.",
                "I am at the door.",
                "A cup of tea.",
                "I go to the shop.",
            ],
            "teacher_notes": _MICRO_FIRST_NOTES,
            "keywords": ["pen", "bag", "door", "tea", "shop"],
        },
        (80, 95): {
            "title": "微故事强化",
            "student_lines": [
                "The cup is on the table.",
                "It is a cup of tea.",
                "The bag is at the door.",
                "I go to the shop.",
                "You are in the room with me.",
            ],
            "teacher_notes": _MICRO_REINFORCE_NOTES,
            "keywords": ["cup", "table", "tea", "bag", "door", "shop", "room"],
        },
        (90, 105): {
            "title": "阅读识别视觉强化",
            "student_lines": [
                "The cup is on the table.",
                "The bag is at the door.",
                "I go to the shop.",
                "You are in the room with me.",
            ],
            "teacher_notes": _READING_NOTES,
            "keywords": ["cup", "bag", "shop", "room"],
        },
        (105, 115): {
            "title": "写作输出强化",
            "keywords": ["pen", "table", "bag", "shop", "writing"],
        },
        (115, 120): _CLOSING,
    }


def _lesson_1() -> SupplementMap:
    return {
        (75, 90): {
            "title": "微故事强化",
            "student_lines": [
                "I am in the room.",
                "The cup is on the table.",
                "It is a cup of tea.",
                "You are here with me.",
            ],
            "teacher_notes": "老师慢速朗读一遍。学生只听，然后跟读，然后复述。",
            "keywords": ["room", "cup", "table", "tea"],
        },
        (90, 105): {
            "title": "阅读识别视觉强化",
            "student_lines": [
                "I am in the room.",
                "The cup is on the table.",
                "It is not big.",
            ],
            "teacher_notes": "Circle these words: the / is / in / on / at. Write each word three times.",
            "keywords": ["room", "cup", "table"],
        },
        (115, 120): {
            "title": "情绪锁定强化信心收尾",
            "student_lines": ["We are here.", "See you in the next class."],
            "teacher_notes": "老师（中文，温和）：“你今天说得很好。下次见。”",
            "keywords": ["classroom", "confidence"],
        },
    }


def _lesson_3() -> SupplementMap:
    return {
        (0, 10): {
            "title": "复习唤醒（快速）",
            "student_lines": [
                "The pen is on the table.",
                "I am at the door.",
                "I go to the shop.",
                "You are in the room with me.",
            ],
            "teacher_notes": "先复习。重复让大脑变强。全班跟读，重复5次。",
            "keywords": ["pen", "table", "door", "shop"],
        },
        (10, 20): {
            "title": "新词听觉输入（不解释）",
            "student_lines": [
                "He is here.",
                "She is here.",
                "He is there.",
                "She is there.",
            ],
            "teacher_notes": "慢速读：第一轮只听，第二轮跟读，第三轮闭眼听。",
            "keywords": ["man", "woman", "classroom"],
        },
        (20, 35): {
            "title": "极简中文解释（轻中文辅助）",
            "student_lines": [
                "He is at the door.",
                "She is in the room.",
                "This is his pen.",
                "This is your bag.",
                "He is there.",
            ],
            "teacher_notes": (
                "板书：He is ___ She is ___ This is his ___ This is your ___ He is there\n"
                "中文解释（非常短）：“he 男的。she 女的。his 他的。your 你的。there 那边。”"
            ),
            "keywords": ["pen", "bag", "door", "room"],
        },
        (35, 50): {
            "title": "快速反应 （节奏加快）：",
            "student_lines": [
                "He is my friend.",
                "She is my teacher.",
                "This is his cup.",
                "This is your book.",
            ],
            "teacher_notes": "节奏逐渐加快。模拟：学生两人一组。3秒内回答。",
            "keywords": ["friend", "teacher", "cup", "book"],
        },
        (50, 60): {
            "title": "微故事（第一次）",
            "student_lines": [
                "He is at home.",
                "She is in the room.",
                "This is his bag.",
                "This is your cup.",
                "He is there.",
            ],
            "teacher_notes": _MICRO_FIRST_NOTES,
            "keywords": ["home", "room", "bag", "cup"],
        },
        (70, 85): {
            "title": "情境对话（家庭介绍）- 学生两人一组练习：",
            "student_lines": [
                "This is my family.",
                "He is my father.",
                "She is my mother.",
                "This is his house.",
                "This is your room.",
            ],
            "teacher_notes": "学生两人一组练习。老师示范，然后轮换。",
            "keywords": ["family", "father", "mother", "house"],
        },
        (85, 95): {
            "title": "There 强化",
            "student_lines": [
                "He is there.",
                "She is there.",
                "The bag is there.",
                "We are here. They are not here.",
            ],
            "teacher_notes": "全班跟读。重复5次。指向远处物品。",
            "keywords": ["door", "bag", "classroom"],
        },
        (95, 105): {
            "title": "阅读视觉强化",
            "student_lines": [
                "He is at the door.",
                "She is in the room.",
                "This is his pen.",
                "This is your bag.",
            ],
            "teacher_notes": _READING_NOTES,
            "keywords": ["pen", "bag", "door", "room"],
        },
        (105, 115): {
            "title": "写作输出强化",
            "keywords": ["pen", "bag", "writing"],
        },
        (115, 120): _CLOSING,
    }


def _lesson_4() -> SupplementMap:
    return {
        (0, 10): {
            "title": "复习唤醒（快速循环）",
            "student_lines": [
                "He is here.",
                "She is there.",
                "This is his pen.",
                "This is your bag.",
            ],
            "teacher_notes": "我们先复习前面内容。重复让大脑更强记忆。",
            "keywords": ["pen", "bag", "classroom"],
        },
        (10, 20): {
            "title": "新词听觉输入（不解释）",
            "student_lines": [
                "We are here.",
                "They are here.",
                "We are together.",
                "They are there.",
            ],
            "teacher_notes": "慢速读：第一轮只听，第二轮跟读，第三轮闭眼听。",
            "keywords": ["group", "classroom", "friends"],
        },
        (20, 25): {
            "title": "极简中文解释（轻中文辅助）",
            "student_lines": [
                "We are in the room.",
                "They are at the door.",
                "Their bag is here.",
                "One pen.",
                "All cups.",
            ],
            "teacher_notes": (
                "板书：We are ___ They are ___ Their ___ is ___ One ___ All ___\n"
                "中文解释（非常短）：“we 我们。they 他们。their 他们的。one 一个。all 全部。”"
            ),
            "keywords": ["room", "door", "bag", "cup"],
        },
        (25, 35): {
            "title": "结构操练，高频词强化 - 每组至少5次。",
            "student_lines": [
                "We are here.",
                "They are at home.",
                "Their house is there.",
                "One cup of tea.",
                "All pens are here.",
            ],
            "teacher_notes": "动作强化记忆。每组至少5次。",
            "keywords": ["house", "tea", "pen", "classroom"],
        },
        (35, 45): {
            "title": "快速问答反应",
            "keywords": ["group", "bag", "cup"],
        },
        (50, 60): {
            "title": "微故事（第一次）",
            "student_lines": [
                "We are here.",
                "They are at home.",
                "Their bag is on the table.",
                "One cup of tea.",
                "All friends are here.",
            ],
            "teacher_notes": _MICRO_FIRST_NOTES,
            "keywords": ["family", "home", "table", "tea"],
        },
        (70, 85): {
            "title": "情境练习（家庭 + 团体）- 学生两人一组",
            "keywords": ["family", "home", "house"],
        },
        (85, 95): {
            "title": "One / All 强化",
            "student_lines": [
                "One pen.",
                "One cup.",
                "All cups.",
                "All pens are on the table.",
            ],
            "teacher_notes": "全班跟读。重复5次。",
            "keywords": ["pen", "cup", "table"],
        },
        (90, 105): {
            "title": "阅读识别视觉强化",
            "student_lines": [
                "We are here.",
                "They are there.",
                "Their bag is here.",
                "One cup. All cups.",
            ],
            "teacher_notes": _READING_NOTES,
            "keywords": ["bag", "cup", "classroom"],
        },
        (105, 115): {
            "title": "写作输出强化",
            "keywords": ["writing", "pen", "cup"],
        },
        (115, 120): _CLOSING,
    }


def _lesson_5() -> SupplementMap:
    return {
        (0, 10): {
            "title": "复习唤醒（高速循环）",
            "student_lines": [
                "We are here.",
                "They are there.",
                "Their bag is here.",
                "One cup of tea.",
            ],
            "teacher_notes": "我们先复习。今天会更快一点。",
            "keywords": ["tea", "bag", "classroom"],
        },
        (10, 20): {
            "title": "新词听觉输入（不解释）",
            "student_lines": [
                "Tea or water?",
                "Tea and milk.",
                "Tea but not coffee.",
                "What is this?",
            ],
            "teacher_notes": "慢速读：第一轮只听，第二轮跟读，第三轮闭眼听。",
            "keywords": ["tea", "water", "milk"],
        },
        (20, 25): {
            "title": "极简中文解释（轻中文辅助）",
            "student_lines": [
                "Tea or water?",
                "Tea and milk.",
                "Tea but not coffee.",
                "What is your cup?",
                "What is this?",
            ],
            "teacher_notes": (
                "板书：___ or ___ ___ and ___ ___ but ___ What is ___? What is your ___?\n"
                "中文解释（非常短）：“or 选择。and 和。but 但是。what 什么。”"
            ),
            "keywords": ["tea", "water", "milk", "cup"],
        },
        (25, 40): {
            "title": "控制操练（选择训练）- 重复每组至少5次。",
            "student_lines": [
                "Tea or water?",
                "Milk or tea?",
                "This and that.",
                "It is tea but not coffee.",
            ],
            "teacher_notes": "重复每组至少5次。动作强化记忆。",
            "keywords": ["tea", "water", "milk"],
        },
        (40, 50): {
            "title": "快速问答反应 What 强化",
            "student_lines": [
                "What is this?",
                "What is your cup?",
                "What is in the bag?",
                "Tea or water?",
            ],
            "teacher_notes": "节奏逐渐加快。3秒内回答。",
            "keywords": ["cup", "bag", "tea"],
        },
        (50, 60): {
            "title": "微故事（第一次）",
            "student_lines": [
                "I go to the shop.",
                "Tea or water?",
                "This is a cup of tea.",
                "Milk and tea.",
                "What is your cup?",
            ],
            "teacher_notes": _MICRO_FIRST_NOTES,
            "keywords": ["shop", "tea", "cup", "milk"],
        },
        (70, 85): {
            "title": "情境练习（商店对话）- 学生两人一组轮换。",
            "student_lines": [
                "I go to the shop.",
                "Tea or water?",
                "This is a cup of tea.",
                "What is this?",
                "One cup, please.",
            ],
            "teacher_notes": "学生两人一组轮换。老师示范商店对话。",
            "keywords": ["shop", "tea", "cup", "water"],
        },
        (75, 90): {
            "title": "微故事强化",
            "student_lines": [
                "I go to the shop.",
                "Tea or water?",
                "This is a cup of tea.",
                "Tea and milk.",
                "What is your cup?",
            ],
            "teacher_notes": _MICRO_REINFORCE_NOTES,
            "keywords": ["shop", "tea", "cup", "milk"],
        },
        (95, 105): {
            "title": "阅读识别视觉强化",
            "student_lines": [
                "Tea or water?",
                "Tea and milk.",
                "Tea but not coffee.",
                "What is this?",
            ],
            "teacher_notes": _READING_NOTES,
            "keywords": ["tea", "water", "milk"],
        },
        (105, 115): {
            "title": "写作输出强化",
            "keywords": ["tea", "water", "writing"],
        },
        (115, 120): _CLOSING,
    }


def _lesson_6() -> SupplementMap:
    return {
        (0, 10): {
            "title": "复习唤醒（速度稍提升）",
            "student_lines": [
                "Tea or water?",
                "What is this?",
                "We are here.",
                "They are there.",
            ],
            "teacher_notes": "今天我们会更流畅一点。",
            "keywords": ["tea", "classroom"],
        },
        (10, 20): {
            "title": "新词听觉输入（无解释）",
            "student_lines": [
                "I come from home.",
                "I go by bus.",
                "I am with my friend.",
                "We talk about tea.",
            ],
            "teacher_notes": "慢速读：第一轮只听，第二轮跟读，第三轮闭眼听。",
            "keywords": ["home", "bus", "friend"],
        },
        (20, 25): {
            "title": "极简中文解释（控制1分钟）",
            "student_lines": [
                "I come from home.",
                "I go by bus.",
                "I am with my friend.",
                "We talk about tea.",
                "We learn as a group.",
            ],
            "teacher_notes": (
                "板书：I come from ___ I go by ___ I am with ___ We talk about ___ We learn as ___\n"
                "中文解释（非常短）：“from 从。by 乘。with 和…一起。about 关于。as 作为。”"
            ),
            "keywords": ["home", "bus", "friend", "tea"],
        },
        (25, 40): {
            "title": "控制操练（替换训练）",
            "student_lines": [
                "I come from home.",
                "I go by bus.",
                "I am with my friend.",
                "We talk about English.",
                "We learn as a group.",
            ],
            "teacher_notes": "不断换词。每组至少重复5次。",
            "keywords": ["home", "bus", "friend", "classroom"],
        },
        (40, 50): {
            "title": "快速问答反应- 3秒内回答，节奏逐渐加快。",
            "student_lines": [
                "Where do you come from?",
                "I come from home.",
                "How do you go?",
                "I go by bus.",
            ],
            "teacher_notes": "3秒内回答。节奏逐渐加快。",
            "keywords": ["home", "bus", "friend"],
        },
        (50, 60): {
            "title": "微故事（第一次）",
            "student_lines": [
                "I come from home.",
                "I go by bus.",
                "I am with my friend.",
                "We talk about tea.",
                "We learn as a group.",
            ],
            "teacher_notes": _MICRO_FIRST_NOTES,
            "keywords": ["home", "bus", "friend", "tea"],
        },
        (70, 85): {
            "title": "情境练习 （真实生活）- 轮换练习。",
            "student_lines": [
                "I come from home.",
                "I go to the shop by bus.",
                "I am with my friend.",
                "We talk about our day.",
                "We learn English as a group.",
            ],
            "teacher_notes": "轮换练习。学生用真实生活句子对话。",
            "keywords": ["home", "bus", "shop", "friend"],
        },
        (85, 95): {
            "title": "微故事强化about / as",
            "student_lines": [
                "I come from home.",
                "I go by bus.",
                "I am with my friend.",
                "We talk about tea.",
                "We learn as a group.",
            ],
            "teacher_notes": _MICRO_REINFORCE_NOTES,
            "keywords": ["home", "bus", "friend", "tea"],
        },
        (95, 105): {
            "title": "阅读识别视觉强化",
            "student_lines": [
                "I come from home.",
                "I go by bus.",
                "I am with my friend.",
                "We talk about tea.",
            ],
            "teacher_notes": _READING_NOTES,
            "keywords": ["home", "bus", "friend"],
        },
        (105, 115): {
            "title": "写作输出强化",
            "keywords": ["home", "bus", "writing"],
        },
        (115, 120): _CLOSING,
    }


def _lesson_7() -> SupplementMap:
    return {
        (0, 10): {
            "title": "复习唤醒（流畅节奏）",
            "student_lines": [
                "I come from home.",
                "I go by bus.",
                "I am with my friend.",
                "We talk about tea.",
            ],
            "teacher_notes": "今天我们会说‘我有’和‘我能’。不用怕，只要听，只要说。",
            "keywords": ["home", "bus", "friend"],
        },
        (10, 20): {
            "title": "新词听觉输入（不解释）",
            "student_lines": [
                "I have a pen.",
                "He has a phone.",
                "We have tea.",
                "I can speak.",
            ],
            "teacher_notes": "慢速读：第一轮只听，第二轮跟读，第三轮闭眼听。",
            "keywords": ["pen", "phone", "tea"],
        },
        (20, 25): {
            "title": "极简中文解释（轻中文辅助）",
            "student_lines": [
                "I have a pen.",
                "He has a phone.",
                "We have tea.",
                "I can speak.",
                "What do we do?",
            ],
            "teacher_notes": (
                "板书：I have ___ He has ___ We have ___ I can ___ What do we do?\n"
                "中文解释（非常短）：“have 有。has 他/她有。can 能。do 做。”"
            ),
            "keywords": ["pen", "phone", "tea", "book"],
        },
        (25, 40): {
            "title": "控制操练（大量替换）- 动作强化记忆。",
            "student_lines": [
                "I have a book.",
                "He has a bag.",
                "We have tea.",
                "I can speak English.",
                "What do we do? We learn.",
            ],
            "teacher_notes": "不断换词。动作强化记忆。每组至少5次。",
            "keywords": ["book", "bag", "tea", "classroom"],
        },
        (40, 50): {
            "title": "快速问答反应 - 节奏逐渐加快。",
            "student_lines": [
                "What do you have?",
                "I have a pen.",
                "What does he have?",
                "He has a phone.",
            ],
            "teacher_notes": "节奏逐渐加快。3秒内回答。",
            "keywords": ["pen", "phone", "book"],
        },
        (50, 60): {
            "title": "微故事（第一次）",
            "student_lines": [
                "I have a book.",
                "He has a phone.",
                "We have tea.",
                "I can speak.",
                "What do we do? We learn.",
            ],
            "teacher_notes": _MICRO_FIRST_NOTES,
            "keywords": ["book", "phone", "tea", "classroom"],
        },
        (70, 85): {
            "title": "情境练习（在教室）- Students轮换练习。",
            "student_lines": [
                "I have a pen.",
                "He has a book.",
                "We have tea.",
                "I can speak English.",
                "What do we do? We learn together.",
            ],
            "teacher_notes": "Students轮换练习。在教室情境中对话。",
            "keywords": ["classroom", "pen", "book", "tea"],
        },
        (85, 95): {
            "title": "Have / Has 强化对比",
            "student_lines": [
                "I have a pen.",
                "He has a phone.",
                "She has a bag.",
                "We have tea.",
            ],
            "teacher_notes": "全班跟读。对比 have / has。重复5次。",
            "keywords": ["pen", "phone", "bag", "tea"],
        },
        (90, 105): {
            "title": "阅读识别视觉强化",
            "student_lines": [
                "I have a book.",
                "He has a phone.",
                "We have tea.",
                "I can speak English.",
            ],
            "teacher_notes": _READING_NOTES,
            "keywords": ["book", "phone", "tea"],
        },
        (105, 115): {
            "title": "写作输出强化",
            "keywords": ["pen", "book", "writing"],
        },
        (115, 120): _CLOSING,
    }


def _lesson_8() -> SupplementMap:
    return {
        (0, 10): {
            "title": "复习唤醒（流畅节奏）",
            "student_lines": [
                "I have a pen.",
                "He has a phone.",
                "We have tea.",
                "I can speak.",
            ],
            "teacher_notes": "今天我们会说‘昨天’。",
            "keywords": ["pen", "phone", "tea"],
        },
        (10, 20): {
            "title": "新词听觉输入（不解释）",
            "student_lines": [
                "Today I am here.",
                "Yesterday I was at home.",
                "Today we are here.",
                "Yesterday we were at school.",
            ],
            "teacher_notes": "慢速读：第一轮只听，第二轮跟读，第三轮闭眼听。",
            "keywords": ["home", "school", "classroom"],
        },
        (20, 25): {
            "title": "极简中文解释（1分钟）",
            "student_lines": [
                "Today I am here.",
                "Yesterday I was at home.",
                "Today we are here.",
                "Yesterday we were at school.",
                "When do we learn?",
            ],
            "teacher_notes": (
                "板书：Today I am ___ Yesterday I was ___ Today we are ___ "
                "Yesterday we were ___ When do we ___?\n"
                "中文解释（非常短）：“was 昨天是（我/他/她）。were 昨天是（我们/他们）。when 什么时候。”"
            ),
            "keywords": ["home", "school", "classroom"],
        },
        (25, 40): {
            "title": "Today / Yesterday 对比操练强化记忆。",
            "student_lines": [
                "Today I am here.",
                "Yesterday I was at home.",
                "Today we are here.",
                "Yesterday we were at school.",
                "He was there yesterday.",
            ],
            "teacher_notes": "Today / Yesterday 对比操练。每组至少5次。",
            "keywords": ["home", "school", "classroom"],
        },
        (35, 45): {
            "title": "快速问答反应When 强化",
            "student_lines": [
                "When were you at home?",
                "Yesterday I was at home.",
                "When were we at school?",
                "Yesterday we were at school.",
            ],
            "teacher_notes": "节奏逐渐加快。3秒内回答。",
            "keywords": ["home", "school", "yesterday"],
        },
        (50, 60): {
            "title": "微故事（第一次）",
            "student_lines": [
                "Yesterday I was at home.",
                "Yesterday we were at school.",
                "He was there.",
                "She was in the room.",
                "When do we learn? Today.",
            ],
            "teacher_notes": _MICRO_FIRST_NOTES,
            "keywords": ["home", "school", "room"],
        },
        (70, 85): {
            "title": "情境练习（昨天发生什么）学生两人一组练习。",
            "student_lines": [
                "Yesterday I was at home.",
                "Yesterday we were at school.",
                "He was at the shop.",
                "She was in the room.",
                "When do we learn? Every day.",
            ],
            "teacher_notes": "学生两人一组练习。谈论昨天发生的事。",
            "keywords": ["home", "school", "shop", "room"],
        },
        (85, 95): {
            "title": "Was / Were 识别强化",
            "student_lines": [
                "Yesterday I was at home.",
                "Yesterday we were at school.",
                "He was there.",
                "They were at home.",
            ],
            "teacher_notes": "全班跟读。对比 was / were。重复5次。",
            "keywords": ["home", "school", "classroom"],
        },
        (95, 105): {
            "title": "阅读视觉强化",
            "student_lines": [
                "Yesterday I was at home.",
                "Yesterday we were at school.",
                "He was at the shop.",
                "When do we learn?",
            ],
            "teacher_notes": _READING_NOTES,
            "keywords": ["home", "school", "shop"],
        },
        (105, 115): {
            "title": "写作输出强化 写三句：老师巡视，只示范，不指出错误。",
            "keywords": ["home", "school", "writing"],
        },
        (115, 120): _CLOSING,
    }


def _lesson_9() -> SupplementMap:
    return {
        (0, 10): {
            "title": "复习唤醒（流畅节奏）",
            "student_lines": [
                "Yesterday I was at home.",
                "Yesterday we were at school.",
                "I have a pen.",
                "We have tea.",
            ],
            "teacher_notes": "今天我们会说‘明天’和‘如果’。",
            "keywords": ["home", "school", "pen"],
        },
        (10, 20): {
            "title": "新词听觉输入（不解释）",
            "student_lines": [
                "I will go tomorrow.",
                "We will try.",
                "If you want, we will go.",
                "Which one do you want?",
            ],
            "teacher_notes": "慢速读：第一轮只听，第二轮跟读，第三轮闭眼听。",
            "keywords": ["tomorrow", "choice", "classroom"],
        },
        (20, 25): {
            "title": "极简中文解释（1分钟）",
            "student_lines": [
                "I will go tomorrow.",
                "We will try.",
                "If you want, we will go.",
                "Which one do you want?",
                "How do we learn?",
            ],
            "teacher_notes": (
                "板书：I will ___ We will ___ If you ___ Which one ___? How do we ___?\n"
                "中文解释（非常短）：“will 将要。if 如果。which 哪一个。how 怎么。up 上。out 出去。”"
            ),
            "keywords": ["tomorrow", "choice", "classroom"],
        },
        (25, 40): {
            "title": "控制操练（未来表达）",
            "student_lines": [
                "I will go to the shop tomorrow.",
                "We will learn English.",
                "If you want, we will try.",
                "Which one? This one.",
                "How do we go? By bus.",
            ],
            "teacher_notes": "不断换词。每组至少5次。",
            "keywords": ["shop", "bus", "classroom"],
        },
        (50, 60): {
            "title": "微故事（第一次）",
            "student_lines": [
                "I will go to the shop tomorrow.",
                "We will try.",
                "If you want, we will go together.",
                "Which one do you want?",
                "How do we learn? We speak.",
            ],
            "teacher_notes": _MICRO_FIRST_NOTES,
            "keywords": ["shop", "friend", "classroom"],
        },
        (70, 85): {
            "title": "情境练习（计划 + 选择）",
            "student_lines": [
                "I will go tomorrow.",
                "We will go to the shop.",
                "If you want, we will try.",
                "Which one? Tea or water?",
                "How do we go? By bus.",
            ],
            "teacher_notes": "学生两人一组。谈论计划和选择。",
            "keywords": ["shop", "tea", "bus"],
        },
        (85, 95): {
            "title": "How 强化",
            "student_lines": [
                "How do we go?",
                "We go by bus.",
                "How do we learn?",
                "We learn together.",
            ],
            "teacher_notes": "全班跟读。重复5次。",
            "keywords": ["bus", "classroom", "friends"],
        },
        (95, 105): {
            "title": "阅读识别视觉强化",
            "student_lines": [
                "I will go tomorrow.",
                "If you want, we will try.",
                "Which one do you want?",
                "How do we learn?",
            ],
            "teacher_notes": _READING_NOTES,
            "keywords": ["tomorrow", "choice", "classroom"],
        },
        (105, 115): {
            "title": "写作输出强化",
            "keywords": ["tomorrow", "writing", "choice"],
        },
        (115, 120): _CLOSING,
    }


def _lesson_10() -> SupplementMap:
    return {
        (0, 5): {
            "title": "全面复习唤醒（高速滚动）",
            "student_lines": [
                "I am here.",
                "The cup is on the table.",
                "He is there.",
                "We are together.",
                "I have a pen.",
                "Yesterday I was at home.",
                "I will go tomorrow.",
            ],
            "teacher_notes": "今天我们用所有学过的词。连续滚动，重复3轮。",
            "keywords": ["classroom", "review", "students"],
        },
        (15, 30): {
            "title": "综合微故事",
            "student_lines": [
                "I am here in the room.",
                "The cup is on the table.",
                "He is there. She is with me.",
                "We are together. They are at home.",
                "I have a pen. We have tea.",
                "Yesterday I was at home.",
                "Tomorrow I will go to the shop.",
            ],
            "teacher_notes": _MICRO_REINFORCE_NOTES,
            "keywords": ["room", "table", "family", "shop"],
        },
        (30, 45): {
            "title": "教室描述练习",
            "student_lines": [
                "This is our classroom.",
                "The pen is on the table.",
                "The bag is at the door.",
                "We are here.",
                "They are there.",
            ],
            "teacher_notes": "老师示范。学生描述教室。",
            "keywords": ["classroom", "table", "door", "pen"],
        },
        (45, 60): {
            "title": "家庭描述练习",
            "student_lines": [
                "This is my family.",
                "He is my father.",
                "She is my mother.",
                "We are at home.",
                "Their house is there.",
            ],
            "teacher_notes": "老师示范。学生描述家庭。",
            "keywords": ["family", "home", "house"],
        },
        (70, 85): {
            "title": "问答整合训练",
            "student_lines": [
                "What is this?",
                "Where is the pen?",
                "Do you have tea?",
                "When were you at home?",
                "If you want, we will try.",
            ],
            "teacher_notes": "快速问答整合训练。3秒内回答。",
            "keywords": ["pen", "tea", "home", "classroom"],
        },
        (85, 95): {
            "title": "阅读整合",
            "student_lines": [
                "I am here.",
                "We are together.",
                "I have a pen.",
                "Yesterday I was at home.",
                "Tomorrow I will go to the shop.",
            ],
            "teacher_notes": _READING_NOTES,
            "keywords": ["classroom", "pen", "home", "shop"],
        },
        (95, 105): {
            "title": "写作整合",
            "keywords": ["writing", "pen", "classroom"],
        },
        (105, 115): {
            "title": "口语小测（非考试）",
            "student_lines": [
                "I am here.",
                "This is a pen.",
                "Yesterday I was at home.",
                "Tomorrow I will go to the shop.",
                "What is this?",
            ],
            "teacher_notes": (
                "每个学生说：2句现在，1句昨天，1句明天，1个问题。"
                "老师只鼓励，不纠错。"
            ),
            "keywords": ["student", "speaking", "classroom"],
        },
        (115, 120): {
            "title": "情绪锁定（最重要）",
            "teacher_notes": (
                "老师（中文，温和）：“十节课完成了。你已经可以说很多句子。"
                "重复让你更强。继续练习。”"
            ),
            "keywords": ["celebration", "classroom", "confidence"],
        },
    }
