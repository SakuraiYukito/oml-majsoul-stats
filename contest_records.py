import logging

import ms.protocol_pb2 as pb


async def get_contest_info_by_id(lobby, contest_id, lang="zh-cn"):
    """
    根据 contest_id 获取赛事摘要信息（含 unique_id，用于后续进入赛事与拉取牌谱）。

    :param lobby: ms.rpc.Lobby 实例（已连接）
    :param contest_id: 赛事ID
    :param lang: 语言，默认 "zh-cn"
    :return: ResFetchCustomizedContestByContestId 的 response；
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
