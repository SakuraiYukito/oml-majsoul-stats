import asyncio
import hashlib
import hmac
import logging
import os
import random
import uuid
from configparser import ConfigParser
from optparse import OptionParser

import aiohttp

from ms.base import MSRPCChannel
from ms.rpc import Lobby
import ms.protocol_pb2 as pb


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s: %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)

MS_HOST = "https://game.maj-soul.com"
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
    连接雀魂国服并登录；仅完成身份认证后退出。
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

    lobby, channel, version_to_force = await connect_to_ms()
    success = await login(lobby, username, password, version_to_force)

    if success:
        logging.info("登录成功，正在关闭连接")
    else:
        logging.warning("登录失败或返回了空token")

    await channel.close()


async def connect_to_ms():
    """
    获取版本与 config，选取 gateway，创建并连接 MSRPCChannel 与 Lobby。
    返回 (lobby, channel, version_to_force)。
    """
    async with aiohttp.ClientSession() as session:
        async with session.get("{}/1/version.json".format(MS_HOST)) as res:
            version_data = await res.json()
            logging.info("Version: %s", version_data)
            version = version_data["version"]
            version_to_force = version.replace(".w", "")

        async with session.get(
            "{}/1/v{}/config.json".format(MS_HOST, version)
        ) as res:
            config = await res.json()
            # logging.info("Config: %s", config)
            gateways = config["ip"][0]["gateways"]
            chosen_gateway = random.choice(gateways)["url"]
            endpoint = chosen_gateway.replace("https://", "wss://") + "/gateway"

    logging.info("选定的端点: %s", endpoint)
    channel = MSRPCChannel(endpoint)
    lobby = Lobby(channel)
    await channel.connect(MS_HOST)
    logging.info("连接已建立")

    return lobby, channel, version_to_force


async def login(lobby, username, password, version_to_force):
    """
    使用账号密码登录，校验返回的 access_token。
    成功返回 True，否则返回 False。
    """
    logging.info("使用账号密码登录")

    uuid_key = str(uuid.uuid1())
    req = pb.ReqLogin()
    req.account = username
    req.password = hmac.new(
        b"lailai", password.encode(), hashlib.sha256
    ).hexdigest()
    req.device.is_browser = True
    req.random_key = uuid_key
    req.gen_access_token = True
    req.client_version_string = "web-{}".format(version_to_force)
    req.currency_platforms.append(2)

    res = await lobby.login(req)
    token = res.access_token
    if not token:
        logging.error("登录失败: %s", res)
        return False
    return True


if __name__ == "__main__":
    asyncio.run(main())
