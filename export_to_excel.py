import logging
from pathlib import Path
from typing import Any, Dict, Iterable, List

from openpyxl import Workbook
from datetime import datetime

def save_rows_to_excel(rows: Iterable[Dict[str, Any]]) -> None:
    """
    将按行组织的统计结果写入 Excel（.xlsx）文件。

    本函数假设 rows 是一个「字典列表」：
    - 每个元素代表一名玩家的一行统计结果；
    - 字典的 key 为列名（例如 "account_id"、"hu_count" 等）；
    - 字典的 value 为对应单元格的值。

    :param rows: 需要写入的多行数据。
    """
    rows = list(rows)
    if not rows:
        logging.warning("save_rows_to_excel: rows 为空，取消写入。")
        return

    # 统一列顺序：按第一行的 key 顺序写表头
    header_keys: List[str] = list(rows[0].keys())

    wb = Workbook()
    ws = wb.active
    ws.title = "stats"

    # 写表头
    ws.append(header_keys)

    # 写数据行
    for row in rows:
        ws.append([row.get(key) for key in header_keys])

    # 输出文件路径
    timestamp = datetime.now().strftime("%Y-%m-%d %H-%M-%S")
    output_path = f"{timestamp}.xlsx"

    wb.save(output_path)
    logging.info("统计结果已写入 Excel 文件：%s", output_path)

