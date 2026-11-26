PROJECT_NAME = "展柜湿度缓冲复标"
ROLE = "馆藏保护值班员"
MODEL_LABEL = "时滚回放指数平滑"
TARGET = "continuous"
UNIT = "% RH"
ACTION_LABEL = "预约展柜湿度复标"
RESERVE_LABEL = "当班保护工位"
DEFAULT_DAY = 144
DEFAULT_BUDGET = 13
REPORT_LAG = 1
GROUPS = ("纸本手稿", "织物柜", "木雕柜", "封闭暂存柜")
SIGNAL_NAMES = ("rh_deviation", "envelope_gap", "buffer_age", "air_exchange")
WATCH_FEATURE = "rh_deviation"
METRIC_LABEL = "平均绝对误差"
ACTION_THRESHOLD = 4.0
# 现行复标门槛：预测湿度偏离超过 4 % RH 才形成正的处置收益。
RELABEL_THRESHOLD = ACTION_THRESHOLD
OMISSION_REVIEW_NUMERATOR = 1
OMISSION_REVIEW_DENOMINATOR = 5
FIELD_LABELS = {
    "current_rh": "当前相对湿度 %",
    "setpoint": "目标湿度 %",
    "ambient": "展厅相对湿度 %",
    "buffer_days": "缓冲材料服役 d",
    "open_min": "开柜累计 min",
    "visiting": "开馆后剩余时长 min",
    "fragile": "开柜须预约保护员",
}
FIELD_BOUNDS = {
    "current_rh": (31, 72),
    "setpoint": (42, 56),
    "ambient": (34, 76),
    "buffer_days": (0, 90),
    "open_min": (0, 50),
    "visiting": (0, 140),
    "fragile": (0, 1),
}
CRITICAL_FIELDS = frozenset(("current_rh", "fragile", "visiting"))
