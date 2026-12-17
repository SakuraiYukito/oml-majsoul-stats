"""
交叉验证脚本：对比本地 parse_game_to_player_stats 的统计结果
与服务端 fetch_game_records_detail_v2 的预计算值。

使用方式：python verify_stats.py
（需要 config.ini 中有有效的 username、password、contest_id）
"""

import asyncio
import logging
from configparser import ConfigParser

import ms.protocol_pb2 as pb

from connection import connect_to_ms, login
from contest_records import (
    enter_contest,
    fetch_contest_game_records,
    get_contest_info_by_id,
)
from game_log import fetch_and_parse_game_details, parse_game_to_player_stats

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s: %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)

CONFIG_PATH = "config.ini"
CHECK_COUNT = 5  # 验证前 N 局


def load_config():
    """从 config.ini 读取账号和赛事 ID。"""
    cfg = ConfigParser()
    cfg.read(CONFIG_PATH, encoding="utf-8")
    username = cfg.get("majsoul", "username", fallback=None)
    password = cfg.get("majsoul", "password", fallback=None)
    contest_id = cfg.getint("majsoul", "contest_id", fallback=None)
    return username, password, contest_id


async def fetch_v2_stats(lobby, uuids: list[str]) -> dict[str, list]:
    """
    批量拉取 V2 摘要，返回 {uuid: [4 个玩家的服务端统计]}。
    每个玩家是一个 dict：account_id, nickname, seat, liqi, rong, zimo, chong。
    """
    req = pb.ReqGameRecordsDetailV2()
    req.uuid_list.extend(uuids)
    res = await lobby.fetch_game_records_detail_v2(req)

    result = {}
    for entry in res.entries:
        players_v2 = []
        for p in entry.players:
            players_v2.append({
                "account_id": p.account_id,
                "nickname": p.nickname,
                "seat": p.seat,
                "liqi": p.action_liqi,
                "rong": p.action_rong,
                "zimo": p.action_zimo,
                "chong": p.action_chong,
            })
        result[entry.uuid] = players_v2
    return result


def compare_one_game(uuid: str, parsed: list, server: list) -> bool:
    """
    对比一局牌谱的本地解析结果与服务端数据。
    返回 True 表示全部一致，False 表示有差异。
    """
    all_ok = True
    seat_names = ["东家(0)", "南家(1)", "西家(2)", "北家(3)"]

    print(f"\n{'='*70}")
    print(f"牌谱 UUID: {uuid}")
    print(f"{'='*70}")
    print(f"{'座位':<10} {'昵称':<16} {'指标':<10} {'本地':>6} {'服务端':>6} {'结果':>6}")
    print(f"{'-'*10} {'-'*16} {'-'*10} {'-'*6} {'-'*6} {'-'*6}")

    for seat in range(4):
        ps = parsed[seat]          # PlayerStats（本地解析）
        sv = server[seat]          # dict（服务端 V2）

        nickname = (sv["nickname"] or "")[:12]

        comparisons = [
            ("立直", ps.riichi_count, sv["liqi"]),
            ("荣和", ps.hu_count - ps.zimo_count, sv["rong"]),
            ("自摸", ps.zimo_count, sv["zimo"]),
            ("放铳", ps.fangchong_count, sv["chong"]),
            # 和牌总数 = 荣和 + 自摸
            ("和牌总计", ps.hu_count, sv["rong"] + sv["zimo"]),
        ]

        for label, local_val, server_val in comparisons:
            match = "✅" if local_val == server_val else "❌"
            if local_val != server_val:
                all_ok = False
            # 只在第一行打印座位和昵称
            if label == "立直":
                print(f"{seat_names[seat]:<10} {nickname:<16} {label:<10} {local_val:>6} {server_val:>6} {match:>6}")
            else:
                print(f"{'':<10} {'':<16} {label:<10} {local_val:>6} {server_val:>6} {match:>6}")

    return all_ok


async def main():
    username, password, contest_id = load_config()
    if not all([username, password, contest_id]):
        logging.error("请在 config.ini 中配置 username、password、contest_id")
        return

    # 连接与登录
    lobby, channel, version = await connect_to_ms()
    success = await login(lobby, username, password, version)
    if not success:
        await channel.close()
        return

    # 进入赛事，获取牌谱列表
    res = await get_contest_info_by_id(lobby, contest_id)
    if res.HasField("error"):
        await channel.close()
        return
    unique_id = res.contest_info.unique_id

    res = await enter_contest(lobby, unique_id)
    if res.HasField("error"):
        await channel.close()
        return

    record_list = await fetch_contest_game_records(lobby, unique_id)
    if record_list is None:
        await channel.close()
        return

    # 取前 N 局验证
    sample = record_list[:CHECK_COUNT]
    uuids = [r.uuid for r in sample]
    logging.info("将验证 %d 局牌谱（共 %d 局可用）", len(sample), len(record_list))

    # 服务端 V2 批量拉取（一次调用拿到全部 N 局摘要）
    v2_stats_map = await fetch_v2_stats(lobby, uuids)

    # 逐局拉取完整牌谱 → 本地解析 → 对比
    ok_count = 0
    fail_count = 0

    for i, record in enumerate(sample):
        uuid = record.uuid
        logging.info("[%d/%d] 正在处理 %s", i + 1, len(sample), uuid)

        # 本地解析
        result = await fetch_and_parse_game_details(lobby, uuid, version)
        if result is None:
            logging.warning("  跳过：无法拉取牌谱详情")
            continue
        game_details, player_info_list = result
        parsed_stats = await parse_game_to_player_stats(game_details)

        # 服务端数据
        server_stats = v2_stats_map.get(uuid, [])
        if not server_stats:
            logging.warning("  跳过：V2 接口无此牌谱数据")
            continue

        # 对比
        if compare_one_game(uuid, parsed_stats, server_stats):
            ok_count += 1
        else:
            fail_count += 1

    print(f"\n{'='*70}")
    print(f"验证完成：{ok_count} 局全部一致，{fail_count} 局存在差异")
    print(f"{'='*70}")

    await channel.close()


if __name__ == "__main__":
    asyncio.run(main())
