"""邻票粘贴：邻口票袋的票粘进本口钉写框必须红；半截邻钉拉起禁残。

与 test_本口票钉.py 分文件；不使用跨口串绑题的任何粘料。
收口顺序：先邻票粘贴红，再本口票钉绿（见 test_本口票钉），半截清残单独绿。
"""
import json
import os
import tempfile
from pathlib import Path

import pytest

_tmpdir = tempfile.mkdtemp(prefix="jackspine-peer-ticket-")
os.environ["预置目录"] = str(Path(__file__).resolve().parent.parent.parent / "fixtures")

from app.db import 连接  # noqa: E402
from app.modules import 插脊枚举, 邻口占位禁串  # noqa: E402

夹具 = json.loads(
    (Path(os.environ["预置目录"]) / "邻票粘贴料.json").read_text(encoding="utf-8")
)


@pytest.fixture(autouse=True)
def _fresh():
    # app.db.库路径 在首次 import 时固化，直接在活动库上复位（清台+票袋清干净）
    c = 连接()
    邻口占位禁串.初始化(c)
    插脊枚举.演示清台(c)
    c.execute("DELETE FROM 票袋")
    c.commit()
    c.close()
    yield


def _两口各长树(c):
    甲 = 插脊枚举.插(c, "口甲", 产品="本口棒")
    乙 = 插脊枚举.插(c, "口乙", 产品="邻口棒")
    本口票 = 邻口占位禁串.发票(c, "口甲", 甲["结点号"])
    邻票 = 邻口占位禁串.发票(c, "口乙", 乙["结点号"])
    return 甲, 乙, 本口票, 邻票


def test_邻票粘进本口钉写红():
    c = 连接()
    _, _, _, 邻票 = _两口各长树(c)
    with pytest.raises(邻口占位禁串.邻串异常) as ei:
        邻口占位禁串.票域钉写(c, "口甲", 邻票["票号"])
    assert ei.value.错码 == "邻口占位串"
    assert "邻口占位串拒" in str(ei.value)
    c.close()


def test_邻串拒行可按邻口号检索样张():
    c = 连接()
    _, _, _, 邻票 = _两口各长树(c)
    with pytest.raises(邻口占位禁串.邻串异常):
        邻口占位禁串.票域钉写(c, "口甲", 邻票["票号"])
    行 = 邻口占位禁串.邻串拒行(c, "口乙")
    assert len(行) >= 1
    assert all(r["邻口号"] == "口乙" for r in 行)
    assert all(r["错码"] == "邻口占位串" for r in 行)
    assert all(r["结果"] == "拒" and r["向"] == "邻串" for r in 行)
    c.close()


def test_袋外票号整拒():
    c = 连接()
    _两口各长树(c)
    with pytest.raises(邻口占位禁串.邻串异常) as ei:
        邻口占位禁串.票域钉写(c, "口甲", "票-袋外不存在")
    assert ei.value.错码 == "邻口占位串"
    assert "袋外" in str(ei.value)
    # 袋外也留拒行，邻口号标「袋外」
    行 = 邻口占位禁串.邻串拒行(c, "袋外")
    assert len(行) == 1
    c.close()


def test_邻口徽章不得拉亮本口忙():
    c = 连接()
    _, _, _, 邻票 = _两口各长树(c)
    前 = c.execute("SELECT 态 FROM 宿主口册 WHERE 口号='口甲'").fetchone()["态"]
    with pytest.raises(邻口占位禁串.邻串异常):
        邻口占位禁串.票域钉写(c, "口甲", 邻票["票号"])
    后 = c.execute("SELECT 态 FROM 宿主口册 WHERE 口号='口甲'").fetchone()["态"]
    assert 后 == 前
    assert 后 != "忙"
    # 本口没有任何钉态占位
    n = c.execute(
        "SELECT COUNT(*) FROM 接口占位 WHERE 口号='口甲' AND 态='钉'"
    ).fetchone()[0]
    assert n == 0
    c.close()


def test_半截邻票不得残钉():
    c = 连接()
    _, _, _, 邻票 = _两口各长树(c)
    with pytest.raises(邻口占位禁串.邻串异常):
        邻口占位禁串.票域钉写(c, "口甲", 邻票["票号"])
    # 拒绝路径不留任何钉态占位、不留票号挂接
    assert c.execute(
        "SELECT COUNT(*) FROM 接口占位 WHERE 票号=?", (邻票["票号"],)
    ).fetchone()[0] == 0
    票态 = c.execute(
        "SELECT 态, 占位号 FROM 票袋 WHERE 票号=?", (邻票["票号"],)
    ).fetchone()
    assert 票态["占位号"] == ""
    c.close()


def test_半截邻票清残():
    """半截邻钉拉起禁残：手工制造半截残骸，清残函数必须单独绿。"""
    c = 连接()
    甲, _, 本口票, 邻票 = _两口各长树(c)
    # 模拟半截：邻票被标已钉、占位号悬空；另有一条引用残票的钉态占位拉亮了本口忙
    ts = 插脊枚举.现在()
    悬占位 = 插脊枚举.新号("占")
    c.execute(
        "INSERT INTO 接口占位(占位号,结点号,口号,接口序,态,幂等键,钉时,释时,票号,票域) "
        "VALUES(?,?,?,?,?,?,?,?,?,?)",
        (悬占位, 甲["结点号"], "口甲", 1, "钉", "", ts, "", 邻票["票号"], "口乙"),
    )
    c.execute("UPDATE 宿主口册 SET 态='忙' WHERE 口号='口甲'")
    c.execute(
        "UPDATE 票袋 SET 态='已钉', 钉时=?, 占位号=? WHERE 票号=?",
        (ts, 插脊枚举.新号("占"), 本口票["票号"]),
    )
    c.commit()

    out = 邻口占位禁串.清残(c)
    assert out["清掉残占位"] >= 1
    # 残占位没了
    assert c.execute(
        "SELECT COUNT(*) FROM 接口占位 WHERE 态='钉' AND 票域='口乙'"
    ).fetchone()[0] == 0
    # 悬空本口票被回收为待钉，可重新钉
    assert c.execute(
        "SELECT 态 FROM 票袋 WHERE 票号=?", (本口票["票号"],)
    ).fetchone()["态"] == "待钉"
    # 口态收敛：邻口徽章不再拉亮本口忙
    assert c.execute(
        "SELECT 态 FROM 宿主口册 WHERE 口号='口甲'"
    ).fetchone()["态"] != "忙"
    c.close()


def test_枚口核落败文案含邻串可断言():
    c = 连接()
    甲, _, _, 邻票 = _两口各长树(c)
    ts = 插脊枚举.现在()
    # 植入一条邻口票域的钉态占位（绕过闸口模拟串绑既成事实）
    c.execute(
        "INSERT INTO 接口占位(占位号,结点号,口号,接口序,态,幂等键,钉时,释时,票号,票域) "
        "VALUES(?,?,?,?,?,?,?,?,?,?)",
        (插脊枚举.新号("占"), 甲["结点号"], "口甲", 2, "钉", "", ts, "",
         邻票["票号"], "口乙"),
    )
    c.commit()
    核 = 邻口占位禁串.票域枚口核(c, "口甲")
    assert 核["核对"] == "破"
    assert "邻串" in 核["落败文案"]
    assert len(核["邻串占位"]) == 1
    c.close()


def test_揭掉本口后再拿邻票来钉切开验():
    """本口不存在/不匹配时，邻票照样被票域闸切开，不会落到口号校验刀口。"""
    c = 连接()
    _, _, _, 邻票 = _两口各长树(c)
    # 邻票在其本口乙是合法的；揭掉甲口语境，拿去甲钉写仍红
    with pytest.raises(邻口占位禁串.邻串异常) as ei:
        邻口占位禁串.票域钉写(c, "口甲", 邻票["票号"])
    assert ei.value.错码 == "邻口占位串"
    # 同一张票回邻口乙钉写则绿——证明闸的是票域而非口号/结点本身
    out = 邻口占位禁串.票域钉写(c, "口乙", 邻票["票号"])
    assert out["态"] == "钉" and out["票域"] == "口乙"
    c.close()


def test_并发对钉失败闭无残():
    """本邻对钉同一张邻票并发：最多一成，失败闭，无残钉、本口不忙。"""
    import threading

    c = 连接()
    甲, 乙, _, 邻票 = _两口各长树(c)
    c.close()

    错 = []

    def 钉(口号):
        cc = 连接()
        try:
            邻口占位禁串.票域钉写(cc, 口号, 邻票["票号"])
        except 邻口占位禁串.邻串异常 as e:
            错.append(e.错码)
        except Exception as e:  # noqa: BLE001
            错.append(str(e))
        finally:
            cc.close()

    t1 = threading.Thread(target=钉, args=("口乙",))
    t2 = threading.Thread(target=钉, args=("口甲",))
    t1.start(); t2.start()
    t1.join(); t2.join()

    cc = 连接()
    # 全库该票只允许一条钉态占位
    n = cc.execute(
        "SELECT COUNT(*) FROM 接口占位 WHERE 票号=? AND 态='钉'", (邻票["票号"],)
    ).fetchone()[0]
    assert n == 1
    行 = cc.execute(
        "SELECT 口号 FROM 接口占位 WHERE 票号=? AND 态='钉'", (邻票["票号"],)
    ).fetchone()
    assert 行["口号"] == "口乙"  # 只有票域本口能钉成
    # 甲口不被拉忙
    assert cc.execute(
        "SELECT 态 FROM 宿主口册 WHERE 口号='口甲'"
    ).fetchone()["态"] != "忙"
    cc.close()


def test_夹具文案含邻串可断言():
    场景 = {s["名"]: s for s in 夹具["场景"]}
    assert "邻串" in 场景["枚口核落败文案"]["文案含"]
    assert 场景["邻票粘进本口钉写框"]["错码"] == "邻口占位串"
