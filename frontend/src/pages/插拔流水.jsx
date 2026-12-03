import React, { useState } from "react";
import { post } from "../api.js";
import TablePage from "./TablePage.jsx";

export default function 插拔流水() {
  const [key, setKey] = useState(0);
  const [邻口号, set邻口号] = useState("");
  const path = 邻口号.trim()
    ? `/api/插拔流水?邻口号=${encodeURIComponent(邻口号.trim())}`
    : "/api/插拔流水";
  return (
    <section>
      <TablePage
        key={key}
        title="插拔流水"
        desc="插/拔事件。占位未释时拔会拒并记热拔账；邻口占位串入的拒行可按邻口号检索（错码：邻口占位串）。"
        path={path}
      />
      <div className="行钮" style={{ marginTop: "0.8rem" }}>
        <label>
          按邻口号检索邻串拒行
          <input
            value={邻口号}
            placeholder="如 口乙 / 袋外"
            onChange={(e) => set邻口号(e.target.value)}
          />
        </label>
        <button className="次" type="button" onClick={() => setKey((k) => k + 1)}>
          检索
        </button>
        <button
          type="button"
          onClick={async () => {
            try {
              await post("/api/拔", { 口号: "口甲" });
            } catch (_) {
              /* 忙点热拔预期失败 */
            }
            setKey((k) => k + 1);
          }}
        >
          热拔口甲
        </button>
      </div>
    </section>
  );
}
