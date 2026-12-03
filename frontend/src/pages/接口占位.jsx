import React, { useCallback, useEffect, useState } from "react";
import { get, post } from "../api.js";

export default function 接口占位() {
  const [rows, setRows] = useState([]);
  const [err, setErr] = useState("");
  const [msg, setMsg] = useState("");
  const [请求口号, set请求口号] = useState("口甲");
  const [票号, set票号] = useState("");

  const load = useCallback(async () => {
    setRows(await get("/api/接口占位"));
  }, []);

  useEffect(() => {
    load().catch((e) => setErr(String(e.message || e)));
  }, [load]);

  const cols = rows[0] ? Object.keys(rows[0]) : [];

  async function 票域钉写(e) {
    e.preventDefault();
    setErr("");
    setMsg("");
    try {
      const out = await post("/api/票域钉写", { 请求口号, 票号: 票号.trim(), 接口序: 0 });
      setMsg(`票域钉写绿：占位 ${out.占位号}（票域 ${out.票域}）`);
      set票号("");
      await load();
    } catch (ex) {
      setErr(String(ex.message || ex));
    }
  }

  return (
    <section>
      <h2 className="块题">接口占位</h2>
      <p className="说明">
        钉住接口序才能用设备；本口钉写框只吃本口专属票袋的票，邻口票粘入即红（错码：邻口占位串）。
        票域规则：本口专属票袋发放、袋外票号整拒（单通道，无前缀闸）。
      </p>
      <form className="行钮" onSubmit={票域钉写}>
        <label>
          本口钉写框·请求口号
          <select value={请求口号} onChange={(e) => set请求口号(e.target.value)}>
            <option value="口甲">口甲</option>
            <option value="口乙">口乙</option>
            <option value="口丙">口丙</option>
          </select>
        </label>
        <label>
          票号
          <input
            value={票号}
            placeholder="粘贴本口票袋票号；邻票粘贴应红"
            onChange={(e) => set票号(e.target.value)}
          />
        </label>
        <button type="submit">票域钉写</button>
      </form>
      <div className="行钮">
        <button className="次" type="button" onClick={() => load().catch((e) => setErr(String(e.message || e)))}>
          刷新
        </button>
      </div>
      {msg ? <p className="提示">{msg}</p> : null}
      {err ? <p className="提示 错">{err}</p> : null}
      <div className="表外">
        <table>
          <thead>
            <tr>
              {cols.map((c) => (
                <th key={c}>{c}</th>
              ))}
              <th>操作</th>
            </tr>
          </thead>
          <tbody>
            {rows.length === 0 ? (
              <tr>
                <td colSpan={(cols.length || 1) + 1}>暂无行</td>
              </tr>
            ) : (
              rows.map((r) => (
                <tr key={r.占位号}>
                  {cols.map((c) => (
                    <td key={c}>
                      {c === "票域" && r.票域 ? (
                        <span className="徽通">{r.票域}</span>
                      ) : (
                        String(r[c] ?? "")
                      )}
                    </td>
                  ))}
                  <td>
                    {r.态 === "钉" ? (
                      <button
                        type="button"
                        onClick={async () => {
                          setErr("");
                          try {
                            await post(`/api/释占位/${r.占位号}`);
                            setMsg(`已释 ${r.占位号}`);
                            await load();
                          } catch (e) {
                            setErr(String(e.message || e));
                          }
                        }}
                      >
                        释钉
                      </button>
                    ) : (
                      "—"
                    )}
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </section>
  );
}
