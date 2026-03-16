import logging

import ms.protocol_pb2 as pb

from stats import PlayerStats, PlayerInfo

async def fetch_and_parse_game_details(lobby, game_uuid, version_to_force):
    """
    拉取指定 UUID 的牌谱详情，并解析为 GameDetailActions。

    :param lobby: ms.rpc.Lobby 实例（已连接）
    :param game_uuid: 牌谱 UUID（来自 RecordGame.uuid）
    :param version_to_force: 客户端版本字符串，如 "web-{version}"
    :return: 成功时为 pb.GameDetailRecords；失败时打日志并返回 None。
    """
    logging.info("正在拉取牌谱: game_uuid=%s", game_uuid)
    
    req = pb.ReqGameRecord()
    req.game_uuid = game_uuid
    req.client_version_string = f"web-{version_to_force}"
    res = await lobby.fetch_game_record(req)

    if not res.data:
        logging.error("拉取牌谱失败: game_uuid=%s", game_uuid)
        return None

    player_info_list = [PlayerInfo() for _ in range(4)]
    for account in res.head.accounts:
        player_info_list[account.seat].account_id = account.account_id
        player_info_list[account.seat].nickname = account.nickname

    record_wrapper = pb.Wrapper()
    record_wrapper.ParseFromString(res.data)

    game_details = pb.GameDetailRecords()
    game_details.ParseFromString(record_wrapper.data)

    return game_details, player_info_list


async def parse_game_to_player_stats(game_details):
    """
    解析一份牌谱的详细记录，为每个玩家统计原始麻将指标数据。

    :param game_details: pb.GameDetailRecords（来自 fetch_and_parse_game_details）
    :return: 长度为4的PlayerStats实例列表，每个对应一个座位（东家为0，依次为1/2/3）
    """
    round_action_wrapper = pb.Wrapper()

    # 初始化玩家统计列表
    player_stats_list = [PlayerStats() for _ in range(4)]
    player_deal_count = [0 for _ in range(4)]
    player_is_chipenggang = [False for _ in range(4)]
    total_rounds = 0

    for action in game_details.actions:

        round_action_wrapper.ParseFromString(action.result)

        # 新局事件
        if round_action_wrapper.name == ".lq.RecordNewRound":
            total_rounds += 1
            # logging.info("开始第 %d 局", total_rounds)
        
        # 和牌事件
        if round_action_wrapper.name == ".lq.RecordHule":
            round_data = pb.RecordHule()
            round_data.ParseFromString(round_action_wrapper.data)

            # 头跳规则，只有一个和牌者
            hule_data = round_data.hules[0]
            player_stats_list[hule_data.seat].hu_count += 1
            player_stats_list[hule_data.seat].total_points_won += hule_data.dadian
            # logging.info("玩家 %d 和牌，得点 %d", hule_data.seat, hule_data.dadian)

            # 统计番种
            for fan in hule_data.fans:
                # 一发
                if fan.id == 30:
                    player_stats_list[hule_data.seat].ippatsu_count += 1
                # 宝牌
                if fan.id == 31 or fan.id == 32 or fan.id == 33:
                    player_stats_list[hule_data.seat].dora_count += fan.val

            # 荣和和牌，统计放铳数据
            if not hule_data.zimo:
                # 和了巡数+1
                player_deal_count[hule_data.seat] += 1
                # 统计放铳数据
                for seat in range(4):
                    if round_data.delta_scores[seat] < 0:
                        player_stats_list[seat].fangchong_count += 1
                        player_stats_list[seat].total_points_lost -= round_data.delta_scores[seat]
            # 自摸和牌，统计自摸数据
            else:
                player_stats_list[hule_data.seat].zimo_count += 1

            # 统计和了巡数
            player_stats_list[hule_data.seat].total_turns_to_hu += player_deal_count[hule_data.seat]

            # 门清默听和牌
            if hule_data.ming == []:
                if not hule_data.liqi:
                    player_stats_list[hule_data.seat].dama_hu_count += 1
            
            # 增加鸣牌次数
            for seat in range(4):
                if player_is_chipenggang[seat]:
                    player_stats_list[seat].fulu_count += 1

            # 计数清零
            player_deal_count = [0] * 4
            player_is_chipenggang = [False] * 4

        # 流局事件
        if round_action_wrapper.name == ".lq.RecordNoTile":
            round_data = pb.RecordNoTile()
            round_data.ParseFromString(round_action_wrapper.data)

            for seat in range(4):
                # 统计流局次数
                player_stats_list[seat].liuju_count += 1
                # 增加流听次数
                if round_data.players[seat].tingpai:
                    player_stats_list[seat].liuting_count += 1
                # 增加副露次数
                if player_is_chipenggang[seat]:
                    player_stats_list[seat].fulu_count += 1

            # 计数清零
            player_deal_count = [0] * 4
            player_is_chipenggang = [False] * 4

        # 摸牌事件
        if round_action_wrapper.name == ".lq.RecordDealTile":
            round_data = pb.RecordDealTile()
            round_data.ParseFromString(round_action_wrapper.data)

            # 统计摸牌次数
            seat = round_data.seat
            player_deal_count[seat] += 1

            # 统计立直次数
            if round_data.HasField("liqi") and not round_data.liqi.failed:
                riichi_seat = round_data.liqi.seat
                player_stats_list[riichi_seat].riichi_count += 1

        # 鸣牌事件
        if round_action_wrapper.name == ".lq.RecordChiPengGang":
            round_data = pb.RecordChiPengGang()
            round_data.ParseFromString(round_action_wrapper.data)

            # 统计鸣牌
            seat = round_data.seat
            if not player_is_chipenggang[seat]:
                player_is_chipenggang[seat] = True

            # 统计立直次数
            if round_data.HasField("liqi") and not round_data.liqi.failed:
                riichi_seat = round_data.liqi.seat
                player_stats_list[riichi_seat].riichi_count += 1

        # # 打牌事件
        # if round_action_wrapper.name == ".lq.RecordDiscardTile":
        #     round_data = pb.RecordDiscardTile()
        #     round_data.ParseFromString(round_action_wrapper.data)

    for seat in range(4):
        player_stats_list[seat].total_rounds = total_rounds
        
    return player_stats_list
