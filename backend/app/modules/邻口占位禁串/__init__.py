"""邻口占位禁串：票域隔离 + 核证。

刀口声明：本题咬的是 **票域**，不是结点口号当场校验（那条刀口属跨口串绑禁，
在另一题另交，本模块不实现也不依赖口号与结点的当场比对）。

票域规则（整题只选一条，单通道）：
    本口专属票袋发放、袋外票号整拒。
    票号本身不带域、不带口号前缀；票域只由「票袋归属」承载。
    本口钉写只吃本口票袋里的票，邻口票袋里的票拿到本口一律整拒。
    明确不做票号前缀闸/域标签闸——前缀闸与票袋并行即双通道，当场红。
"""
from __future__ import annotations

from app.modules.插脊枚举 import 新号, 现在, 脊异常

#: 本题唯一票域规则。禁止再引入前缀闸/域标签闸（双通道即错）。
票域规则 = "本口专属票袋发放、袋外票号整拒"

错码_邻口占位串 = "邻口占位串"

# 票袋状态
票态_待钉 = "待钉"
票态_已钉 = "已钉"
票态_残 = "残"


class 邻串异常(脊异常):
    """邻口占位串入本口。错码固定为 邻口占位串。"""

    def __init__(self, 文案: str):
        super().__init__(文案)
        self.错码 = 错码_邻口占位串


def 初始化(c) -> None:
    """建票袋表，并给底座既有表补票域列（幂等，老库可重复迁移）。"""
    from app.modules.插脊枚举 import 初始化 as 底座初始化

    底座初始化(c)
    c.executescript(
        """
CREATE TABLE IF NOT EXISTS 票袋 (
  票号 TEXT PRIMARY KEY,
  票域 TEXT NOT NULL,
  结点号 TEXT NOT NULL DEFAULT '',
  态 TEXT NOT NULL DEFAULT '待钉',
  发时 TEXT NOT NULL,
  钉时 TEXT NOT NULL DEFAULT '',
  占位号 TEXT NOT NULL DEFAULT ''
);
"""
    )
    既有列 = {r["name"] for r in c.execute("PRAGMA table_info(接口占位)").fetchall()}
    if "票号" not in 既有列:
        c.execute("ALTER TABLE 接口占位 ADD COLUMN 票号 TEXT NOT NULL DEFAULT ''")
    if "票域" not in 既有列:
        c.execute("ALTER TABLE 接口占位 ADD COLUMN 票域 TEXT NOT NULL DEFAULT ''")
    流水列 = {r["name"] for r in c.execute("PRAGMA table_info(插拔流水)").fetchall()}
    if "错码" not in 流水列:
        c.execute("ALTER TABLE 插拔流水 ADD COLUMN 错码 TEXT NOT NULL DEFAULT ''")
    if "邻口号" not in 流水列:
        c.execute("ALTER TABLE 插拔流水 ADD COLUMN 邻口号 TEXT NOT NULL DEFAULT ''")
    c.commit()


def _口在册(c, 口号: str) -> bool:
    return c.execute(
        "SELECT 1 FROM 宿主口册 WHERE 口号=?", (口号,)
    ).fetchone() is not None


def 发票(c, 口号: str, 结点号: str = "") -> dict:
    """向本口专属票袋发一张票。票号中性，不含口号前缀，域只落在票袋。"""
    if not _口在册(c, 口号):
        raise 脊异常("宿主口不存在")
    ts = 现在()
    票号 = 新号("票")  # 仅随机号，不嵌域/口号
    c.execute(
        "INSERT INTO 票袋(票号,票域,结点号,态,发时,钉时,占位号) VALUES(?,?,?,?,?,?,?)",
        (票号, 口号, 结点号, 票态_待钉, ts, "", ""),
    )
    c.commit()
    return {"票号": 票号, "票域": 口号, "结点号": 结点号, "态": 票态_待钉}


def _记邻串拒行(c, 请求口号: str, 票域: str, 票号: str) -> None:
    """邻串拒入插拔流水，带邻口号，可按邻口号检索。

    失败路径不落任何钉，也不动他口票袋里的合法票——邻票回其本口仍须能钉绿。
    """
    ts = 现在()
    c.execute(
        "INSERT INTO 插拔流水(流水号,口号,向,结果,记时,错码,邻口号) "
        "VALUES(?,?,?,?,?,?,?)",
        (新号("流水"), 请求口号, "邻串", "拒", ts, 错码_邻口占位串, 票域),
    )
    c.commit()


def 票域钉写(c, 请求口号: str, 票号: str, 接口序: int = 0) -> dict:
    """本口钉写框的票域闸 + 核证 + 钉占位（单事务，失败闭、无残钉）。

    唯一闸口是票袋归属：票号必须存在、且票域 == 请求口号，且仍待钉。
    不做结点口号当场校验（跨口串绑禁那一题的刀口），也不做前缀/域标签闸。
    """
    if not _口在册(c, 请求口号):
        raise 脊异常("宿主口不存在")

    票 = c.execute("SELECT * FROM 票袋 WHERE 票号=?", (票号,)).fetchone()
    if 票 is None:
        # 袋外票号整拒
        _记邻串拒行(c, 请求口号, "袋外", 票号)
        raise 邻串异常(
            f"邻口占位串拒：票号 {票号} 不在本口（{请求口号}）专属票袋，袋外票号整拒（{错码_邻口占位串}）"
        )
    if 票["票域"] != 请求口号:
        # 邻口票袋的票拿到本口钉写框：邻串，红
        _记邻串拒行(c, 请求口号, 票["票域"], 票号)
        raise 邻串异常(
            f"邻口占位串拒：邻口 {票['票域']} 的票 {票号} 不得串入本口 {请求口号} 钉写"
            f"（票域 {票['票域']}≠请求口 {请求口号}，{错码_邻口占位串}）"
        )
    if 票["态"] == 票态_已钉:
        # 连点同票禁冒充本口双线程：一张票只能钉一次
        raise 邻串异常(
            f"邻口占位串拒：票 {票号} 已钉（占位 {票['占位号']}），连点不得再冒充本口钉写"
            f"（{错码_邻口占位串}）"
        )
    if 票["态"] == 票态_残:
        raise 邻串异常(
            f"邻口占位串拒：票 {票号} 已标残，须先清残，不得再钉（{错码_邻口占位串}）"
        )
    # 进事务前先验结点，避免半截写后再笼统回滚
    node = c.execute(
        "SELECT * FROM 枚举树 WHERE 结点号=?", (票["结点号"],)
    ).fetchone()
    if node is None:
        raise 脊异常(f"票 {票号} 关联结点不存在，先插棒长树再钉写")

    # 票域核证通过。整段钉写在一个事务里，任何半截失败都回滚，不留残钉。
    try:
        c.execute("BEGIN IMMEDIATE")
        # 拿写锁后二次核票态：并发对钉时，后到者必须在此失败闭，不得双钉。
        锁内票 = c.execute(
            "SELECT * FROM 票袋 WHERE 票号=?", (票号,)
        ).fetchone()
        if 锁内票 is None or 锁内票["票域"] != 请求口号:
            raise 邻串异常(
                f"邻口占位串拒：并发核票失败，票 {票号} 不属本口 {请求口号}"
                f"（{错码_邻口占位串}）"
            )
        if 锁内票["态"] != 票态_待钉:
            raise 邻串异常(
                f"邻口占位串拒：票 {票号} 在本口已被并发钉写（{锁内票['态']}），"
                f"连点/对钉不得再开第二线程（{错码_邻口占位串}）"
            )
        ts = 现在()
        占位号 = 新号("占")
        c.execute(
            "INSERT INTO 接口占位(占位号,结点号,口号,接口序,态,幂等键,钉时,释时,票号,票域) "
            "VALUES(?,?,?,?,?,?,?,?,?,?)",
            (占位号, node["结点号"], 请求口号, 接口序, "钉", "", ts, "", 票号, 请求口号),
        )
        c.execute(
            "UPDATE 宿主口册 SET 态=?, 更新时=? WHERE 口号=?",
            ("忙", ts, 请求口号),
        )
        c.execute(
            "UPDATE 票袋 SET 态=?, 钉时=?, 占位号=? WHERE 票号=?",
            (票态_已钉, ts, 占位号, 票号),
        )
        c.commit()
    except 邻串异常:
        c.rollback()
        raise
    except Exception as e:
        # 半截邻钉/任何中途失败：事务回滚，占位、口态、票态全部不留痕
        c.rollback()
        清残(c)
        raise 脊异常(f"钉写失败闭，已回滚无残钉：{e}") from e

    return {
        "占位号": 占位号,
        "票号": 票号,
        "票域": 请求口号,
        "口号": 请求口号,
        "结点号": 票["结点号"],
        "接口序": 接口序,
        "态": "钉",
    }


def 核证票域(c, 请求口号: str, 票号: str) -> dict:
    """GET 核证票域（与钉写分路径，只读、不产生任何写）。

    核对点四项：票口号（票袋归属域）、请求口号、占位有无、核对点（逐条列）。
    """
    if not _口在册(c, 请求口号):
        raise 脊异常("宿主口不存在")
    票 = c.execute("SELECT * FROM 票袋 WHERE 票号=?", (票号,)).fetchone()
    占位 = None
    if 票 is not None and 票["占位号"]:
        占位 = c.execute(
            "SELECT * FROM 接口占位 WHERE 占位号=?", (票["占位号"],)
        ).fetchone()
    if 票 is None:
        return {
            "票号": 票号,
            "票口号": "",
            "请求口号": 请求口号,
            "占位有无": "无",
            "过": False,
            "核对点": ["袋外票号：本口专属票袋查无此票，整拒"],
            "错码": 错码_邻口占位串,
        }
    核对点 = [
        f"票口号={票['票域']}",
        f"请求口号={请求口号}",
        f"票态={票['态']}",
        f"占位有无={'有:' + 票['占位号'] if 占位 is not None else '无'}",
    ]
    过 = 票["票域"] == 请求口号 and 票["态"] == 票态_已钉 and 占位 is not None
    return {
        "票号": 票号,
        "票口号": 票["票域"],
        "请求口号": 请求口号,
        "占位有无": f"有:{票['占位号']}" if 占位 is not None else "无",
        "过": 过,
        "核对点": 核对点,
        "错码": "" if 过 else 错码_邻口占位串,
    }


def 邻串拒行(c, 邻口号: str | None = None) -> list[dict]:
    """插拔流水里的邻串拒行，可按邻口号检索样张。"""
    if 邻口号:
        rows = c.execute(
            "SELECT * FROM 插拔流水 WHERE 向='邻串' AND 邻口号=? "
            "ORDER BY 记时 DESC, 流水号 DESC",
            (邻口号,),
        ).fetchall()
    else:
        rows = c.execute(
            "SELECT * FROM 插拔流水 WHERE 向='邻串' ORDER BY 记时 DESC, 流水号 DESC"
        ).fetchall()
    return [dict(r) for r in rows]


def 清残(c) -> dict:
    """半截邻钉拉起禁残：清掉无主占位与悬空残票，回滚被误拉亮的本口忙态。

    - 票袋标残/已钉却找不到钉态占位的票：回置待钉（本口票）或标残待核（邻口票）。
    - 接口占位里引用了票袋不存在或非已钉票的钉态行：删除（残钉）。
    - 若本口已无任何钉态占位，口态不得停在「忙」——邻口徽章不得拉亮本口忙。
    """
    删占位 = 0
    收票 = 0
    # 1) 残钉占位：引用的票不存在或票不是已钉
    for r in c.execute(
        "SELECT p.占位号, p.口号, p.票号 FROM 接口占位 p WHERE p.态='钉' AND p.票号!=''"
    ).fetchall():
        票 = c.execute("SELECT * FROM 票袋 WHERE 票号=?", (r["票号"],)).fetchone()
        if 票 is None or 票["态"] != 票态_已钉 or 票["占位号"] != r["占位号"]:
            c.execute("DELETE FROM 接口占位 WHERE 占位号=?", (r["占位号"],))
            删占位 += 1
            if 票 is not None:
                c.execute(
                    "UPDATE 票袋 SET 态=?, 占位号=?, 钉时=? WHERE 票号=?",
                    (票态_待钉, "", "", r["票号"]),
                )
                收票 += 1
    # 2) 悬空票：票袋说已钉但占位没了
    for 票 in c.execute("SELECT * FROM 票袋 WHERE 态=?", (票态_已钉,)).fetchall():
        在 = c.execute(
            "SELECT 1 FROM 接口占位 WHERE 占位号=? AND 态='钉'", (票["占位号"],)
        ).fetchone()
        if not 在:
            c.execute(
                "UPDATE 票袋 SET 态=?, 占位号=?, 钉时=? WHERE 票号=?",
                (票态_待钉, "", "", 票["票号"]),
            )
            收票 += 1
    # 3) 口态收敛：无钉态占位的口不得挂忙
    for p in c.execute("SELECT 口号, 态 FROM 宿主口册").fetchall():
        钉数 = c.execute(
            "SELECT COUNT(*) FROM 接口占位 WHERE 口号=? AND 态='钉'", (p["口号"],)
        ).fetchone()[0]
        树数 = c.execute(
            "SELECT COUNT(*) FROM 枚举树 WHERE 口号=? AND 父结点=''", (p["口号"],)
        ).fetchone()[0]
        if 钉数 == 0 and p["态"] == "忙":
            新态 = "有树" if 树数 else "空"
            c.execute(
                "UPDATE 宿主口册 SET 态=?, 更新时=? WHERE 口号=?",
                (新态, 现在(), p["口号"]),
            )
    c.commit()
    return {"清掉残占位": 删占位, "回收票": 收票}


def 票域枚口核(c, 口号: str) -> dict:
    """在底座枚口核之上加票域核：占位票域必须等于本口，否则落败文案含「邻串」。"""
    from app.modules.插脊枚举 import 枚口核 as 底座核

    底 = 底座核(c, 口号)
    行 = 底["行"][0] if 底["行"] else {}
    串位 = c.execute(
        "SELECT 占位号, 票号, 票域 FROM 接口占位 "
        "WHERE 口号=? AND 态='钉' AND 票域!=? AND 票域!=''",
        (口号, 口号),
    ).fetchall()
    落败文案 = ""
    if 串位:
        名 = ", ".join(f"{r['占位号']}(票域{r['票域']})" for r in 串位)
        落败文案 = f"邻串落败：本口 {口号} 出现邻口票域占位 {名}（{错码_邻口占位串}）"
        行 = dict(行)
        行["核对"] = "破"
    return {
        "口号": 口号,
        "口态": 行.get("口态", ""),
        "核对": 行.get("核对", ""),
        "邻串占位": [dict(r) for r in 串位],
        "落败文案": 落败文案,
    }
