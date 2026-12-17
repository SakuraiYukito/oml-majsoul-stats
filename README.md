# osu!M.League S1 程序与数据归档

> [!WARNING]
> **本分支不支持雀魂新版接口。** 
> 
> 这里保留的是第一届比赛时使用的旧版连接方式，如今无法直接通过新版接口登录和拉取牌谱。

## 关于赛事
osu!M.League（简称 OML）是由 osu! 社区玩家 [silly me](https://osu.ppy.sh/users/6433183) 一拍脑袋后发起的一项线上日麻团体赛事。

比赛参考了日本职业麻将联赛 M.LEAGUE，采用雀魂国服赛事场内置的「M联赛」预设规则，以四人自由组队的形式进行。

第一届比赛于 2026 年 2 月 23 日至 3 月 15 日举行，共有 9 支队伍、36 名选手参加。经过小组赛、资格赛与决赛三个阶段，共进行了 38 个半庄。
- 雀魂赛事 ID：339045
- [赛事规则](https://docs.google.com/document/d/1XlnKhrB9rXRXa1miQAXL1lYp0gIJ0_AKazgzjSkSlBQ)
- [赛事主表（Mainsheet）](https://docs.google.com/spreadsheets/d/1Ao0rpAAyWwo-UpagQ0e_m3LJpKTCNoDfeeD_ULQaCy8)

## 项目背景
在 OML S1 举办期间，silly me 一直在手动整理和填写比赛数据。为了减轻工作量，我一拍脑袋写了这个程序。

程序通过雀魂的 API 获取赛事牌谱，逐局解析选手的对局行为，统计各项麻将数据，并最终导出为 Excel 文件。

赛事主表中「玩家数据」工作表的统计数据来源于本项目导出的 Excel 文件。

## 致谢

感谢 silly me 发起并组织了第一届 osu!M.League，也感谢每一位参与的选手。

特别感谢 [wanderloop](https://osu.ppy.sh/users/13858681) 的技术支持。
