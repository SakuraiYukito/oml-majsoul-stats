import hashlib
import hmac
import logging
import random
import uuid
import time

import aiohttp

from ms.base import MSRPCChannel
from ms.rpc import Lobby, Route
import ms.protocol_pb2 as pb


MS_HOST = "https://game.maj-soul.com"
GIT_HOST = "https://raw.githubusercontent.com/Avenshy/MajsoulData/main"

async def connect_to_ms_legacy():
    """
    获取版本与 config，选取 gateway，创建并连接 MSRPCChannel 与 Lobby。
    返回 (lobby, channel, version_to_force)。
    """
    async with aiohttp.ClientSession() as session:
        # 老版本0.11.252获取version.json的方式
        async with session.get(f"{MS_HOST}/1/version.json") as res:
            version_data = await res.json()
        logging.info("Version: %s", version_data)
        version = version_data["version"]
        version_to_force = version.replace(".w", "")

        # 老版本0.11.252获取config.json的方式
        async with session.get(f"{MS_HOST}/1/v{version}/config.json") as res:
            config = await res.json()
        logging.info("Config: %s", config)
        gateway_url = config["ip"][0]["gateways"][0]["url"]
        
        # 不知道为什么要请求 /api/clientgate/routes，直接用 config.json 里的 gateway_url 就可以了
        # 只是跟着 mahjong_soul_api 的做法重新写了一遍
        routes_params = {"platform": "Web","version": version}
        async with session.get(f"{gateway_url}/api/clientgate/routes", params=routes_params) as res:
            routes_data = await res.json()
        routes = routes_data["data"]["routes"]
        logging.info(f"可用路线： {[route['id'] for route in routes]}")

    route = random.choice(routes)
    endpoint = f"wss://{route['domain']}/gateway"

    logging.info("选定的端点: %s", endpoint)
    channel = MSRPCChannel(endpoint)
    await channel.connect(MS_HOST)
    await request_route_connection(channel, route["id"])
    logging.info("连接已建立")

    return Lobby(channel), channel, version_to_force


async def connect_to_ms():
    # 新版本0.16.*获取version.json的方式，通过 Avenshy/MajsoulData 项目获取最新版本信息
    async with aiohttp.ClientSession() as session:
        # 获取config.json中的版本与平台信息
        async with session.get(f"{GIT_HOST}/data/client/docs_version/version.json") as res:
            version_data = await res.json(content_type=None)
        version = version_data["version"]
        platform = version_data["platform"]
        logging.info("Version: %s", version)

        # 获取config.json中的网关信息
        async with session.get(f"{GIT_HOST}/data/client/docs/config.json") as res:
            config = await res.json(content_type=None)
        gateways = config["ip"][0]["gateways"]
        # 过滤掉 http 的 gateway（连不上），只保留 https 的
        for gateway in gateways:
            if gateway["url"].startswith("http://"):
                gateways.remove(gateway)
        gateway_url = random.choice(gateways)["url"]
        logging.info("已选择网关: %s", gateway_url)

        # 请求 /api/clientgate/routes 获取可用路线
        routes_params = {"platform": platform, "version": version}
        async with session.get(f"{gateway_url}/api/clientgate/routes", params=routes_params) as res:
            routes_data = await res.json()
        routes = routes_data["data"]["routes"]
        logging.info(f"可用路线： {[route['id'] for route in routes]}")
        route = random.choice(routes)
        logging.info("已选择路线: %s", route["id"])
        logging.info("路线域名: %s", route["domain"])
        endpoint = f"wss://{route['domain']}/gateway"  
        logging.info("最终连接地址: %s", endpoint)
    
    channel = MSRPCChannel(endpoint)
    await channel.connect(MS_HOST)
    await request_route_connection(channel, route["id"])
    logging.info("连接已建立")

    return Lobby(channel), channel, version, platform


async def request_route_connection(channel: MSRPCChannel, route_id: str):
    """
    请求连接到指定的 route_id。
    """
    req = pb.ReqRequestConnection()
    req.type = 2
    req.route_id = route_id
    req.timestamp = int(time.time() * 1000)
    req.platform = "Web"

    res = await Route(channel).request_connection(req)
    if res.result != 1:
        raise RuntimeError(f"连接到 {route_id} 失败: {res}")


async def login(lobby, username, password, version_to_force, platform):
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
    req.client_version_string = f"{platform}_2022-{version_to_force}"
    req.currency_platforms.append(2)

    res = await lobby.login(req)
    token = res.access_token
    if not token:
        logging.error("登录失败：%s", res)
        return False
    else:
        logging.info("登录成功，ID：%s，昵称：%s", res.account_id, res.account.nickname)
        return True
