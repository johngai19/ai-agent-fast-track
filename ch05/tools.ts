// 第 5 章：工具定义。tool() 的 inputSchema 用 zod 描述，
// 与第 4 章手写 JSON Schema 是同一份合同的另一种写法：
// 执行前由 SDK 校验，校验失败以工具错误形式回喂模型。
import { tool } from "ai";
import { z } from "zod";

const FLIGHTS = [
  { flight_no: "CA1234", from: "深圳", to: "上海", date: "2026-12-10",
    depart: "07:35", arrive: "09:55", seats: 5, price_cny: 890 },
  { flight_no: "MU5678", from: "深圳", to: "上海", date: "2026-12-10",
    depart: "11:20", arrive: "13:40", seats: 9, price_cny: 760 },
];

export const researchTools = {
  searchFlights: tool({
    description: "按出发城市、到达城市、日期查询航班，返回候选航班列表",
    inputSchema: z.object({
      from_city: z.string().describe("出发城市"),
      to_city: z.string().describe("到达城市"),
      date: z.string().regex(/^\d{4}-\d{2}-\d{2}$/, "日期格式 YYYY-MM-DD"),
      latest_departure: z.string().regex(/^([01]\d|2[0-3]):[0-5]\d$/)
        .optional().describe("最晚起飞时间 HH:MM"),
    }),
    execute: async ({ from_city, to_city, date, latest_departure }) =>
      FLIGHTS.filter((f) => f.from === from_city && f.to === to_city
        && f.date === date
        && (!latest_departure || f.depart <= latest_departure)),
  }),
  convertCurrency: tool({
    description: "把人民币金额换算为目标货币",
    inputSchema: z.object({
      amount_cny: z.number().nonnegative(),
      target: z.enum(["USD", "EUR", "JPY"]),
    }),
    execute: async ({ amount_cny, target }) => {
      const rates: Record<string, number> = { USD: 0.14, EUR: 0.13, JPY: 21.5 };
      return { amount_cny, target,
               converted: Math.round(amount_cny * rates[target] * 100) / 100 };
    },
  }),
};
