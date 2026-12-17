import asyncio
import logging
import os
from configparser import ConfigParser
from optparse import OptionParser

from connection import connect_to_ms, login
from contest_records import get_contest_info_by_id, enter_contest, fetch_contest_game_records

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s: %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)

CONFIG_PATH = "config.ini"
CONFIG_SECTION = "majsoul"


def load_account_from_ini(path=CONFIG_PATH):
    """
    从 INI 文件读取 [majsoul] 下的 username、password。
    """
    if not os.path.isfile(path):
        return None, None

    cfg = ConfigParser()
    cfg.read(path, encoding="utf-8")
    if not cfg.has_section(CONFIG_SECTION):
        return None, None

    username = cfg.get(CONFIG_SECTION, "username", fallback=None)
    password = cfg.get(CONFIG_SECTION, "password", fallback=None)

    if username:
        username = username.strip()
    if password:
        password = password.strip()

    return username, password


def load_contest_id_from_ini(path=CONFIG_PATH):
    """
    从 INI 文件读取 [majsoul] 下的 contest_id。
    返回 int 或 None（未配置或解析失败时）。
    """
    if not os.path.isfile(path):
        return None
    cfg = ConfigParser()
    cfg.read(path, encoding="utf-8")
    if not cfg.has_section(CONFIG_SECTION):
        return None
    raw = cfg.get(CONFIG_SECTION, "contest_id", fallback=None)
    if not raw or not raw.strip():
        return None
    try:
        return int(raw.strip())
    except ValueError:
        return None


async def disconnect(channel):
    """
    关闭连接
    """
    logging.info("关闭连接中...")
    await channel.close()


async def main():
    """
    主函数
    """
    # 解析命令行参数
    parser = OptionParser()
    parser.add_option("-u", "--username", type="string", help="账号/邮箱")
    parser.add_option("-p", "--password", type="string", help="密码")
    parser.add_option("-c", "--contest-id", type="int", help="赛事ID")

    opts, _ = parser.parse_args()
    username = opts.username
    password = opts.password
    contest_id = opts.contest_id

    # 从 config.ini 中加载账号密码
    if not username or not password:
        cfg_user, cfg_pass = load_account_from_ini()
        username = username or cfg_user
        password = password or cfg_pass

    if not username or not password:
        logging.error(
            "请提供账号与密码：\n"
            "1. 使用 -u / -p\n"
            "2. 在 config.ini 的 [majsoul] 下配置 username 与 password"
        )
        return

    # 连接雀魂国服并登录
    lobby, channel, version, platform = await connect_to_ms()
    success = await login(lobby, username, password, version, platform)

    if not success:
        await disconnect(channel)
        return

    # 从命令行或 config.ini 中加载赛事 ID
    if contest_id is None:
        contest_id = load_contest_id_from_ini()
    if contest_id is None:
        logging.error("请提供赛事 ID：使用 -c/--contest-id 或在 config.ini 的 [majsoul] 下配置 contest_id")
        await disconnect(channel)
        return
    
    # 获取赛事唯一标识符
    res = await get_contest_info_by_id(lobby, contest_id)
    if res.HasField("error"):
        await disconnect(channel)
        return
    unique_id = res.contest_info.unique_id

    # 进入赛事
    res = await enter_contest(lobby, unique_id)
    if res.HasField("error"):
        await disconnect(channel)
        return

    # 分页拉取赛事牌谱列表
    records = await fetch_contest_game_records(lobby, unique_id)
    if records is None:
        await disconnect(channel)
        return

    # 关闭连接
    await disconnect(channel)


if __name__ == "__main__":
    asyncio.run(main())
