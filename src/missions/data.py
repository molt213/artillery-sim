"""Mission definitions and dialog."""

MISSIONS = [
    {
        "title": "试射校准",
        "location": "赤峰山 · 1024 高地",
        "date": "1985.03.15  06:30",
        "enemy": "敌前沿警戒阵地，驻有约1个班的兵力。有简易沙袋工事，无装甲目标。",
        "background": (
            "边境局势持续紧张。今日凌晨，师部命令我连前出至 1024 高地西南侧，"
            "进行一次炮火试射，校准射击诸元，为后续大规模炮击做准备。"
        ),
        "objectives": ["摧毁敌 07 号观察哨", "校准射击诸元"],
        "support": {"HE": 999, "AP": 999, "charges": 999},
        "unlimited_ammo": True,
        "targets": [
            {"name": "敌07号观察哨", "x_m": 5000, "y_m": 4000,
             "fixed": True, "armored": False, "radius": 20, "pre_identified": True}
        ],
        "observers": [
            {"name": "Obs-A", "x_m": 4500, "y_m": 5500},
            {"name": "Obs-B", "x_m": 5500, "y_m": 2000},
        ],
        "observer_reports": [
            {"obs": "Obs-A", "azimuth": 18, "distance": 1581},
            {"obs": "Obs-B", "azimuth": 194, "distance": 2062},
        ],
        "ai_phase": 1,
        "briefing": (
            "这是一次简单的试射任务。目标位于 1024 高地西南侧，坐标已标注在地图上。\n\n"
            "操作说明：\n"
            "1. 在地图上找到目标位置\n"
            "2. 使用火控计算机或计算盘解算射击诸元\n"
            "3. 输入方位角、高低角和发射药号\n"
            "4. 选择弹种，发射！\n\n"
            "提示：你可以按 Space 暂停时间，慢慢计算。"
        ),
    },
    {
        "title": "拔除前哨",
        "location": "赤峰山 · 前沿阵地",
        "date": "1985.03.15  14:00",
        "enemy": "敌前哨阵地，驻有约2个班的兵力。有机枪火力点，无装甲目标。",
        "background": (
            "试射校准完毕。师部命令我连在下午发起一次有限打击，"
            "拔除敌军前沿的两个火力点，为主力部队夜间穿插扫清障碍。"
        ),
        "objectives": ["摧毁敌 1 号火力点", "摧毁敌 2 号火力点"],
        "support": {"HE": 12, "AP": 4, "charges": 16},
        "targets": [
            {"name": "敌1号火力点", "x_m": 6500, "y_m": 2800,
             "fixed": True, "armored": False, "radius": 15},
            {"name": "敌2号火力点", "x_m": 7800, "y_m": 4500,
             "fixed": True, "armored": False, "radius": 15},
        ],
        "observers": [
            {"name": "Obs-A", "x_m": 4500, "y_m": 5500},
            {"name": "Obs-B", "x_m": 5500, "y_m": 2000},
        ],
        "observer_reports": [
            {"obs": "Obs-A", "azimuth": 37, "distance": 3360},
            {"obs": "Obs-B", "azimuth": 129, "distance": 1281},
            {"obs": "Obs-A", "azimuth": 73, "distance": 3448},
            {"obs": "Obs-B", "azimuth": 137, "distance": 3397},
        ],
        "ai_phase": 1,
        "briefing": (
            "两个火力点对我军集结地域构成严重威胁。\n"
            "Obs-A 和 Obs-B 将提供目标方位数据。\n\n"
            "每个观察哨会提供目标的方向和距离信息。\n"
            "建议使用射击图板在地图上标定目标位置。\n\n"
            "注意：弹药有限，每一发都要算准。"
        ),
    },
    {
        "title": "清除阵地",
        "location": "赤峰山 · 敌炮兵阵地",
        "date": "1985.03.16  05:00",
        "enemy": "敌122mm榴弹炮阵地，约4门火炮。有简易防护工事。",
        "background": (
            "前哨已清除。侦察兵发现敌军一个炮兵阵地正在对我军后方"
            "实施火力压制。必须在天亮前摧毁该阵地。"
        ),
        "objectives": ["摧毁敌炮兵阵地"],
        "support": {"HE": 8, "AP": 6, "charges": 14},
        "targets": [
            {"name": "敌火炮阵地", "x_m": 7500, "y_m": 5500,
             "fixed": True, "armored": False, "radius": 40},
        ],
        "observers": [
            {"name": "Obs-A", "x_m": 4500, "y_m": 5500},
            {"name": "Obs-B", "x_m": 3500, "y_m": 7000},
        ],
        "observer_reports": [
            {"obs": "Obs-A", "azimuth": 90, "distance": 3000},
            {"obs": "Obs-B", "azimuth": 69, "distance": 4272},
        ],
        "ai_phase": 1,
        "briefing": (
            "这次任务的关键在于精确打击。敌炮兵阵地散布面积较大，\n"
            "建议使用 HE 弹实施范围覆盖。\n\n"
            "两个观察哨已就位，他们将提供交叉定位数据。\n\n"
            "使用射击图板将两条方向线交叉，标定目标中心位置。"
        ),
    },
    {
        "title": "装甲来犯",
        "location": "赤峰山 · 东侧公路",
        "date": "1985.03.16  11:20",
        "enemy": "敌装甲连，约6辆59式坦克。沿公路向赤峰山方向机动。",
        "background": (
            "敌军装甲部队开始反击。侦察兵报告一个装甲连正沿"
            "东侧公路向赤峰山驶来。必须阻止他们突破防线。"
        ),
        "objectives": ["摧毁敌军坦克群", "至少摧毁 4 辆坦克"],
        "support": {"HE": 6, "AP": 10, "charges": 16},
        "targets": [
            {"name": "坦克编队", "x_m": 8000, "y_m": 3000,
             "fixed": False, "armored": True, "radius": 10},
        ],
        "observers": [
            {"name": "Obs-A", "x_m": 4500, "y_m": 5500},
            {"name": "Obs-B", "x_m": 5500, "y_m": 2000},
        ],
        "observer_reports": [
            {"obs": "Obs-A", "azimuth": 54, "distance": None},
            {"obs": "Obs-B", "azimuth": 112, "distance": None},
        ],
        "ai_phase": 2,
        "briefing": (
            "注意！这次观察哨只能提供方位角，无法测距！\n"
            "你需要利用两个方位角进行三角交叉定位。\n\n"
            "在射击图板上：\n"
            "1. 从 Obs-A 画 310° 方向线\n"
            "2. 从 Obs-B 画 35° 方向线\n"
            "3. 两条线的交点即为目标位置\n\n"
            "目标在移动中，建议使用 AP 弹。"
        ),
    },
    {
        "title": "敌军反扑",
        "location": "赤峰山 · 敌军集结地",
        "date": "1985.03.17  04:00",
        "enemy": "敌军步兵连和装甲混合部队集结中，准备发起反扑。",
        "background": (
            "敌军正在组织大规模反扑。侦察发现多个目标聚集在"
            "我阵地前沿。必须在拂晓前削弱敌军攻势。"
        ),
        "objectives": ["摧毁敌军弹药堆积所", "摧毁至少 1 辆装甲车"],
        "support": {"HE": 10, "AP": 6, "charges": 16},
        "targets": [
            {"name": "弹药堆积所", "x_m": 7000, "y_m": 6500,
             "fixed": True, "armored": False, "radius": 25},
            {"name": "装甲车", "x_m": 7300, "y_m": 6000,
             "fixed": False, "armored": True, "radius": 12},
        ],
        "observers": [
            {"name": "Obs-A", "x_m": 4500, "y_m": 5500},
            {"name": "Obs-B", "x_m": 3500, "y_m": 7000},
        ],
        "observer_reports": [
            {"obs": "Obs-A", "azimuth": 112, "distance": None},
            {"obs": "Obs-B", "azimuth": 82, "distance": None},
            {"obs": "Obs-A", "azimuth": 100, "distance": None},
            {"obs": "Obs-B", "azimuth": 75, "distance": None},
        ],
        "ai_phase": 2,
        "briefing": (
            "两个观察哨已就位。\n"
            "固定目标(弹药堆积所)和移动目标(装甲车)的数据分开报告。\n"
            "先用 HE 摧毁固定目标，再用 AP 猎杀移动的装甲车。\n\n"
            "注意：移动目标的方位角会持续更新。"
        ),
    },
    {
        "title": "决战时刻",
        "location": "赤峰山 · 敌军前沿指挥部",
        "date": "1985.03.17  16:00",
        "enemy": "敌军前沿指挥部及卫戍部队，含装甲车辆。",
        "background": (
            "战役进入关键阶段。情报显示敌军前沿指挥部位于"
            "赤峰山北麓。端掉它，敌军将陷入指挥混乱。"
        ),
        "objectives": ["摧毁敌指挥部", "摧毁敌通信车"],
        "support": {"HE": 8, "AP": 8, "charges": 14},
        "targets": [
            {"name": "敌军指挥部", "x_m": 8200, "y_m": 4800,
             "fixed": True, "armored": False, "radius": 25},
            {"name": "通信车", "x_m": 8500, "y_m": 5200,
             "fixed": False, "armored": True, "radius": 10},
        ],
        "observers": [
            {"name": "Obs-A", "x_m": 4500, "y_m": 5500},
            {"name": "Obs-B", "x_m": 5500, "y_m": 2000},
        ],
        "observer_reports": [
            {"obs": "Obs-A", "azimuth": 79, "distance": 3766},
            {"obs": "Obs-B", "azimuth": 136, "distance": 3890},
        ],
        "ai_phase": 2,
        "briefing": (
            "这是目前为止最重要的任务。指挥部有伪装，\n"
            "需要精确打击。先用 HE 弹覆盖指挥部区域，\n"
            "再用 AP 弹猎杀通信车。\n\n"
            "行动要快——敌军可能已经察觉我们的意图。"
        ),
    },
    {
        "title": "反炮兵作战",
        "location": "赤峰山 · 敌后纵深",
        "date": "1985.03.18  08:00",
        "enemy": "敌远程炮兵阵地，配有炮位雷达。我方的每一次开火都可能被定位。",
        "background": (
            "敌军调来了先进的炮位侦察雷达，我方多门火炮"
            "因反炮兵火力被毁。上级命令我连实施反炮兵作战，"
            "摧毁敌军雷达和火炮阵地。"
        ),
        "objectives": ["摧毁敌炮位雷达", "摧毁敌远程火炮"],
        "support": {"HE": 10, "AP": 4, "charges": 12},
        "targets": [
            {"name": "炮位雷达", "x_m": 7000, "y_m": 6500,
             "fixed": True, "armored": False, "radius": 15},
            {"name": "远程火炮", "x_m": 7500, "y_m": 7000,
             "fixed": False, "armored": False, "radius": 20},
        ],
        "observers": [
            {"name": "Obs-A", "x_m": 4500, "y_m": 5500},
            {"name": "Obs-B", "x_m": 5500, "y_m": 2000},
        ],
        "observer_reports": [
            {"obs": "Obs-A", "azimuth": 112, "distance": None},
            {"obs": "Obs-B", "azimuth": 162, "distance": None},
            {"obs": "Obs-A", "azimuth": 117, "distance": None},
            {"obs": "Obs-B", "azimuth": 158, "distance": None},
        ],
        "ai_phase": 3,
        "briefing": (
            "警告！敌军拥有炮位侦察雷达，可以定位我们的发射位置。\n"
            "开火后约3分钟敌人会发动反炮兵反击！\n\n"
            "战术建议：\n"
            "1. 先摧毁雷达（最高优先级）\n"
            "2. 远程火炮会移动，注意持续观察\n"
            "3. 发射后立即按 M 键转移阵地避免被反击\n"
            "4. 转移后敌军将失去目标定位\n\n"
            "利用反炮兵间隙，机动歼敌！"
        ),
    },
    {
        "title": "突围与反击",
        "location": "赤峰山 · 最终战场",
        "date": "1985.03.19  06:00",
        "enemy": "敌军残部龟缩在最后阵地，含装甲力量和火炮。困兽犹斗。",
        "background": (
            "持续四天的战斗已到尾声。敌军残部集结在最后的阵地"
            "负隅顽抗。这是最后一战——打掉他们，战役胜利！"
        ),
        "objectives": ["摧毁敌全部装甲目标", "摧毁敌最后火炮阵地"],
        "support": {"HE": 8, "AP": 8, "charges": 16},
        "targets": [
            {"name": "敌军坦克", "x_m": 7600, "y_m": 4000,
             "fixed": False, "armored": True, "radius": 10},
            {"name": "敌火炮阵地", "x_m": 8000, "y_m": 6000,
             "fixed": True, "armored": False, "radius": 30},
            {"name": "敌指挥车", "x_m": 8300, "y_m": 5000,
             "fixed": False, "armored": True, "radius": 10},
        ],
        "observers": [
            {"name": "Obs-A", "x_m": 4500, "y_m": 5500},
            {"name": "Obs-B", "x_m": 3500, "y_m": 7000},
            {"name": "Obs-C", "x_m": 5500, "y_m": 7500},
        ],
        "observer_reports": [
            {"obs": "Obs-A", "azimuth": 64, "distance": None},
            {"obs": "Obs-B", "azimuth": 54, "distance": None},
            {"obs": "Obs-C", "azimuth": 31, "distance": None},
            {"obs": "Obs-A", "azimuth": 98, "distance": None},
            {"obs": "Obs-B", "azimuth": 77, "distance": None},
        ],
        "ai_phase": 3,
        "briefing": (
            "最终决战。三个观察哨都已就位。\n"
            "注意反炮兵威胁——敌军虽然残破，但仍有反击能力。\n\n"
            "全军的荣誉在此一战。\n"
            "炮兵排，准备射击！"
        ),
    },
]
