import logging

import ms.protocol_pb2 as pb


async def get_contest_info_by_id(lobby, contest_id, lang="zh-cn"):
    """
    根据 contest_id 获取赛事摘要信息（含 unique_id，用于后续进入赛事与拉取牌谱）。

    :param lobby: ms.rpc.Lobby 实例（已连接）
    :param contest_id: 赛事ID
    :param lang: 语言，默认 "zh-cn"
    :return: ResFetchCustomizedContestByContestId 的 response
    """
    req = pb.ReqFetchCustomizedContestByContestId()
    req.contest_id = contest_id
    req.lang = lang

    res = await lobby.fetch_customized_contest_by_contest_id(req)

    if res.HasField("error"):
        logging.error(
            "获取赛事信息失败: contest_id=%s, error=%s",
            contest_id,
            res.error
        )
    else:
        info = res.contest_info
        logging.info(
            "赛事摘要: contest_id=%s, unique_id=%s, name=%s",
            info.contest_id,
            info.unique_id,
            info.contest_name
        )

    return res


async def enter_contest(lobby, unique_id, lang="zh-cn"):
    """
    用 unique_id 进入比赛大厅，取得后续拉取牌谱等操作所需的权限与详情。

    :param lobby: ms.rpc.Lobby 实例（已连接）
    :param unique_id: 比赛唯一 ID（来自 get_contest_info_by_id 返回的 contest_info.unique_id）
    :param lang: 语言，默认 "zh-cn"
    :return: ResEnterCustomizedContest 的 response
    """
    req = pb.ReqEnterCustomizedContest()
    req.unique_id = unique_id
    req.lang = lang

    res = await lobby.enter_customized_contest(req)

    if res.HasField("error"):
        logging.error(
            "进入赛事失败: unique_id=%s, error=%s",
            unique_id,
            res.error
        )
    else:
        logging.info("已进入赛事: unique_id=%s", unique_id)

    return res


async def fetch_contest_game_records(lobby, unique_id, season_id=0):
    """
    分页拉取该赛事下的所有牌谱列表。

    :param lobby: ms.rpc.Lobby 实例（已连接，且已通过 enter_contest 进入该赛事）
    :param unique_id: 赛事唯一标识符
    :param season_id: 赛季 ID，默认 0 表示不按赛季筛选
    :return: 成功时为 list of RecordGame；失败时打 error 日志并返回 None。
    """
    req = pb.ReqFetchCustomizedContestGameRecords()
    req.unique_id = unique_id
    req.season_id = season_id

    record_list = []
    last_index = 0
    count = 0

    while True:
        count += 1
        logging.info("第 %s 次拉取赛事牌谱", count)
        req.last_index = last_index
        logging.info("正在拉取赛事牌谱: last_index=%s", last_index)

        res = await lobby.fetch_customized_contest_game_records(req)

        if res.HasField("error"):
            logging.error("拉取赛事牌谱失败: %s", res.error)
            return None

        record_list.extend(res.record_list)
        next_index = res.next_index
        logging.info("下一页索引: next_index=%s", next_index)

        if next_index == 0 or not res.record_list:
            break
        last_index = next_index

    logging.info("已拉取赛事牌谱数量: %s", len(record_list))
    return record_list
