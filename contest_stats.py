"""运行 python contest_stats.py，将 config.ini 指定赛事的玩家统计导出到 Excel。"""

import asyncio
import logging

from connection import connect_to_ms, login
from contest_records import (
    enter_contest,
    fetch_contest_game_records,
    get_contest_info_by_id,
)
from export_to_excel import save_rows_to_excel
from game_log import fetch_and_parse_game_details, parse_game_to_player_stats
from main import disconnect, load_account_from_ini, load_contest_id_from_ini


async def main():
    username, password = load_account_from_ini()
    contest_id = load_contest_id_from_ini()
    if not username or not password or contest_id is None:
        logging.error("请在 config.ini 的 [majsoul] 下配置 username、password 和 contest_id")
        return

    lobby, channel, version_to_force = await connect_to_ms()
    try:
        if not await login(lobby, username, password, version_to_force):
            return

        res = await get_contest_info_by_id(lobby, contest_id)
        if res.HasField("error"):
            return
        unique_id = res.contest_info.unique_id

        res = await enter_contest(lobby, unique_id)
        if res.HasField("error"):
            return

        record_list = await fetch_contest_game_records(lobby, unique_id)
        if record_list is None:
            return

        player_rows = []
        for record in record_list:
            result = await fetch_and_parse_game_details(lobby, record.uuid, version_to_force)
            if result is None:
                return
            game_details, player_info_list = result
            player_stats_list = await parse_game_to_player_stats(game_details)

            for seat in range(4):
                player = player_info_list[seat]
                stats = player_stats_list[seat]
                player_rows.append(
                    {
                        "account_id": player.account_id,
                        "nickname": player.nickname,
                        "total_rounds": stats.total_rounds,
                        "hu_count": stats.hu_count,
                        "zimo_count": stats.zimo_count,
                        "total_points_won": stats.total_points_won,
                        "total_turns_to_hu": stats.total_turns_to_hu,
                        "riichi_count": stats.riichi_count,
                        "ippatsu_count": stats.ippatsu_count,
                        "dora_count": stats.dora_count,
                        "fulu_count": stats.fulu_count,
                        "liuju_count": stats.liuju_count,
                        "liuting_count": stats.liuting_count,
                        "dama_hu_count": stats.dama_hu_count,
                        "fangchong_count": stats.fangchong_count,
                        "total_points_lost": stats.total_points_lost,
                    }
                )

        save_rows_to_excel(player_rows)
    finally:
        await disconnect(channel)


if __name__ == "__main__":
    asyncio.run(main())
