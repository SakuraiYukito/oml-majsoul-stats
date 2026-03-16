class PlayerStats:
    """
    单个玩家在一个半庄中的统计量。
    """

    def __init__(self):
        self.total_rounds = 0           # 总局数

        self.hu_count = 0               # 和牌次数
        self.zimo_count = 0             # 自摸次数
        self.total_points_won = 0       # 总得点
        self.total_turns_to_hu = 0      # 总和牌巡数

        self.riichi_count = 0           # 立直次数
        self.ippatsu_count = 0          # 一发次数
        self.dora_count = 0             # 宝牌数

        self.fulu_count = 0             # 副露次数

        self.liuju_count = 0            # 流局次数
        self.liuting_count = 0          # 流听次数

        self.dama_hu_count = 0          # 门清默听和牌局数

        self.fangchong_count = 0        # 放铳次数
        self.total_points_lost = 0      # 总铳点


class PlayerInfo:
    """
    单个玩家的信息。
    """
    def __init__(self):
        self.account_id = 0             # 账号ID
        self.nickname = ""              # 昵称
        self.seat = 0                   # 座位