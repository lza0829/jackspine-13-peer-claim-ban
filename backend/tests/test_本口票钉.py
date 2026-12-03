"""本口票钉：本口专属票袋的票在本口钉写框必须绿，票域核证分路径可过。

刀口声明：票域 ≠ 口号。本题只走「本口专属票袋发放、袋外票号整拒」单通道，
不做票号前缀/域标签闸（双通道即红），也不做结点口号当场校验（那是跨口串绑禁
另一题的刀口）。
"""
import json
import os
import tempfile
from pathlib import Path

import pytest

_tmpdir = tempfile.mkdtemp(prefix="jackspine-local-ticket-")
os.environ["预置目录"] = str(Path(__file__).resolve().parent.parent.parent / "fixtures")

from app.db import 连接  # noqa: E402
import app.db as db模  # noqa: E402
from app.modules import 插脊枚举, 邻口占位禁串  # noqa: E402
from app import seed  # noqa: E402

夹具 = json.loads(
    (Path(os.environ["预置目录"]) / "本口票钉料.json").read_text(encoding="utf-8")
)


@pytest.fixture(autouse=True)
def _fresh():
    # app.db.库路径 在首次 import 时固化，直接在活动库上复位（清台+票袋重发）
    c = 连接()
    邻口占位禁串.初始化(c)
    插脊枚举.演示清台(c)
    c.execute("DELETE FROM 票袋")
    邻口占位禁串.发票(c, "口甲")
    邻口占位禁串.发票(c, "口乙")
    c.commit()
    c.close()
    yield


def _长树发票(c, 口号="口甲"):
    r = 插脊枚举.插(c, 口号, 产品="本口棒", 类码="08")
    票 = 邻口占位禁串.发票(c, 口号, r["结点号"])
    return r, 票


def test_夹具刀口声明票域非口号():
    assert "票域" in 夹具["刀口"]
    assert 邻口占位禁串.票域规则 == "本口专属票袋发放、袋外票号整拒"


def test_本口票钉写绿():
    c = 连接()
    _, 票 = _长树发票(c, "口甲")
    out = 邻口占位禁串.票域钉写(c, "口甲", 票["票号"])
    assert out["态"] == "钉"
    assert out["票域"] == "口甲"
    assert out["票号"] == 票["票号"]
    # 占位行落票域，接口占位页可展示
    row = c.execute(
        "SELECT * FROM 接口占位 WHERE 占位号=?", (out["占位号"],)
    ).fetchone()
    assert row["票域"] == "口甲"
    assert row["票号"] == 票["票号"]
    c.close()


def test_核证票域分路径四项核对点():
    c = 连接()
    _, 票 = _长树发票(c, "口甲")
    邻口占位禁串.票域钉写(c, "口甲", 票["票号"])
    核 = 邻口占位禁串.核证票域(c, "口甲", 票["票号"])
    # 核对点四件：票口号、请求口号、占位有无、核对点
    assert 核["票口号"] == "口甲"
    assert 核["请求口号"] == "口甲"
    assert 核["占位有无"].startswith("有:")
    assert any("票口号=口甲" in p for p in 核["核对点"])
    assert any("请求口号=口甲" in p for p in 核["核对点"])
    assert 核["过"] is True
    c.close()


def test_连点本口票禁冒充双线程():
    c = 连接()
    _, 票 = _长树发票(c, "口甲")
    邻口占位禁串.票域钉写(c, "口甲", 票["票号"])
    with pytest.raises(邻口占位禁串.邻串异常) as ei:
        邻口占位禁串.票域钉写(c, "口甲", 票["票号"])
    assert ei.value.错码 == "邻口占位串"
    # 只产生一个钉态占位，没有第二线程
    n = c.execute(
        "SELECT COUNT(*) FROM 接口占位 WHERE 票号=? AND 态='钉'", (票["票号"],)
    ).fetchone()[0]
    assert n == 1
    c.close()


def test_票号中性不带口号前缀():
    c = 连接()
    _, 票 = _长树发票(c, "口甲")
    # 票号只以中性「票-」起头，不嵌口号；域只由票袋承载
    assert not 票["票号"].startswith("口甲")
    assert c.execute(
        "SELECT 票域 FROM 票袋 WHERE 票号=?", (票["票号"],)
    ).fetchone()["票域"] == "口甲"
    c.close()


def test_seed本口票与邻口票各一():
    # 单独换库路径验证 seed 发两票，不污染活动库
    旧路径 = db模.库路径
    隔库 = Path(_tmpdir) / "seed隔离.db"
    if 隔库.exists():
        隔库.unlink()
    db模.库路径 = 隔库
    try:
        seed.初始化库()
        c = 连接()
        甲 = c.execute("SELECT COUNT(*) FROM 票袋 WHERE 票域='口甲'").fetchone()[0]
        乙 = c.execute("SELECT COUNT(*) FROM 票袋 WHERE 票域='口乙'").fetchone()[0]
        assert 甲 == 1 and 乙 == 1
        # seed 票号中性，不带口号前缀
        票号 = c.execute("SELECT 票号 FROM 票袋 WHERE 票域='口甲'").fetchone()[0]
        assert not 票号.startswith("口甲")
        c.close()
    finally:
        db模.库路径 = 旧路径
