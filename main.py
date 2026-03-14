import asyncio
import logging
import os
from configparser import ConfigParser
from optparse import OptionParser

from connection import connect_to_ms, login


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


async def main():
    """
    主函数
    """
    parser = OptionParser()
    parser.add_option("-u", "--username", type="string", help="账号/邮箱")
    parser.add_option("-p", "--password", type="string", help="密码")

    opts, _ = parser.parse_args()
    username = opts.username
    password = opts.password

    if not username or not password:
        cfg_user, cfg_pass = load_account_from_ini()
        username = username or cfg_user
        password = password or cfg_pass

    if not username or not password:
        logging.error(
            "请提供账号与密码：\n"
            "1. 使用 -u / -p\n"
            "2. 在 config.ini 中配置 username 与 password"
        )
        return

    # 连接雀魂国服并登录
    lobby, channel, version_to_force = await connect_to_ms()
    success = await login(lobby, username, password, version_to_force)

    if not success:
        await channel.close()
        return

    # 关闭连接
    logging.info("关闭连接中...")
    await channel.close()


if __name__ == "__main__":
    asyncio.run(main())
