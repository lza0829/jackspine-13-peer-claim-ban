import { useEffect, useState } from "react";
import { get } from "../api.js";

export default function 枚口核() {
  const [data, setData] = useState(null);
  const [票域核, set票域核] = useState({});
  const [err, setErr] = useState("");

  async function load() {
    setErr("");
    try {
      const d = await get("/api/枚口核");
      setData(d);
      const 逐口 = await Promise.all(
        (d.行 || []).map((r) =>
          get(`/api/票域枚口核?口号=${encodeURIComponent(r.口号)}`).catch(() => null)
        )
      );
      const map = {};
      for (const v of 逐口) if (v) map[v.口号] = v;
      set票域核(map);
    } catch (e) {
      setErr(String(e.message || e));
    }
  }

  useEffect(() => {
    load();
  }, []);

  const rows = data?.行 || [];
  const cols = rows[0] ? Object.keys(rows[0]) : [];
  const 邻串落败 = Object.values(票域核).filter((v) => v && v.落败文案);

  return (
    <section>
      <h2 className="块题">枚口核</h2>
      <p className="说明">口态须与树根、钉中占位同票；票域核另查占位票域是否串入邻口票。</p>
      <div className="行钮">
        <button className="次" type="button" onClick={load}>
          刷新
        </button>
      </div>
      {err ? <p className="提示 错">{err}</p> : null}
      {data ? (
        <p className="提示">
          全过：{" "}
          <span className={data.全过 ? "徽通" : "徽破"}>{data.全过 ? "是" : "否"}</span>
        </p>
      ) : null}
      {邻串落败.length ? (
        <div className="提示 错">
          {邻串落败.map((v) => (
            <p key={v.口号}>{v.落败文案}</p>
          ))}
        </div>
      ) : null}
      <div className="表外">
        <table>
          <thead>
            <tr>
              {cols.map((c) => (
                <th key={c}>{c}</th>
              ))}
              <th>票域核</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((r, i) => (
              <tr key={i}>
                {cols.map((c) => (
                  <td key={c}>
                    {c === "核对" ? (
                      <span className={r[c] === "过" ? "徽通" : "徽破"}>{r[c]}</span>
                    ) : (
                      String(r[c] ?? "")
                    )}
                  </td>
                ))}
                <td>
                  {票域核[r.口号]?.落败文案 ? (
                    <span className="徽破">{票域核[r.口号].落败文案}</span>
                  ) : (
                    <span className="徽通">票域同口</span>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}
