import logging

import ms.protocol_pb2 as pb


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

    record_wrapper = pb.Wrapper()
    record_wrapper.ParseFromString(res.data)

    game_details = pb.GameDetailRecords()
    game_details.ParseFromString(record_wrapper.data)

    game_actions_count = len(game_details.actions)
    logging.info("找到了 %s 条牌谱操作", game_actions_count)

    return game_details
