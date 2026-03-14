import hashlib
import hmac
import logging
import random
import uuid

import aiohttp

from ms.base import MSRPCChannel
from ms.rpc import Lobby
import ms.protocol_pb2 as pb


MS_HOST = "https://game.maj-soul.com"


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
    logging.info("使用账号密码登录中...")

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
    else:
        logging.info("登录成功，ID：%s，昵称：%s", res.account_id, res.account.nickname)
        return True
