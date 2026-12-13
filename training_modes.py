"""Stable identifiers for training modes and lesson stages.

Integer values match the original menu order. Display labels are kept separate
from program logic; changing a label must not change how a mode is selected.
"""

from enum import IntEnum


class TrainingMode(IntEnum):
    CAGED = 0
    INTERVAL = 1
    PITCH = 2
    CHORD = 3
    STAFF = 4


class ChordPracticeMode(IntEnum):
    RANDOM = 0
    FIXED_ROOT = 1
    AUDITION = 2


CHORD_MODE_LABELS = {
    ChordPracticeMode.RANDOM: "随机抽测",
    ChordPracticeMode.FIXED_ROOT: "自选根音",
    ChordPracticeMode.AUDITION: "和弦试听",
}


class CagedStage(IntEnum):
    ROOT_LOCATION = 0
    SHAPE_CONNECTION = 1
    CIRCLE_OF_FIFTHS = 2
    DIATONIC_CHORD = 3
    CHORD_TONES = 4
    TRIAD_FRAGMENT = 5


class StaffStage(IntEnum):
    KEY_SIGNATURE = 0
    SCALE_NOTES = 1
    SCALE_DEGREE = 2
    GUIDED_COURSE = 3


MODE_LABELS = {
    TrainingMode.CAGED: "CAGED · 五度圆",
    TrainingMode.INTERVAL: "音程关系",
    TrainingMode.PITCH: "标准听音",
    TrainingMode.CHORD: "和弦听音",
    TrainingMode.STAFF: "调号 · 五线谱",
}
CAGED_STAGE_LABELS = {
    CagedStage.ROOT_LOCATION: "① 根音定位",
    CagedStage.SHAPE_CONNECTION: "② 指型连接",
    CagedStage.CIRCLE_OF_FIFTHS: "③ 五度圆",
    CagedStage.DIATONIC_CHORD: "④ 级数和弦",
    CagedStage.CHORD_TONES: "⑤ 和弦组成音",
    CagedStage.TRIAD_FRAGMENT: "⑥ 5R3 三弦片段",
}
STAFF_STAGE_LABELS = {
    StaffStage.KEY_SIGNATURE: "① 识别调号",
    StaffStage.SCALE_NOTES: "② 调内组成音",
    StaffStage.SCALE_DEGREE: "③ 五线谱级数",
    StaffStage.GUIDED_COURSE: "④ 调号入门",
}


class StaffCourseLesson(IntEnum):
    SIGNATURE_ORDER = 0
    SHARP_KEYS = 1
    FLAT_KEYS = 2
    SCALE_SPELLING = 3
    THIRDS_CYCLE = 4


STAFF_COURSE_LABELS = {
    StaffCourseLesson.SIGNATURE_ORDER: "第1课 · 口诀与顺序",
    StaffCourseLesson.SHARP_KEYS: "第2课 · 升号调",
    StaffCourseLesson.FLAT_KEYS: "第3课 · 降号调",
    StaffCourseLesson.SCALE_SPELLING: "第4课 · 调内组成音",
    StaffCourseLesson.THIRDS_CYCLE: "第5课 · 三度循环（补充）",
}
