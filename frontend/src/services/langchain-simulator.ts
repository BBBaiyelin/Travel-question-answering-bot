import { createId } from "../lib/utils";
import { sendBackendChat } from "./api";
import type {
  ChainDonePayload,
  ChainEvent,
  ModelConfigForm,
  QuickAction,
  ToolRecord,
  WeatherPayload,
} from "../types/chat";

type WeatherAction = "current" | "forecast" | "clothing" | "travel";

type ToolPlan =
  | {
      kind: "weather";
      city: string;
      action: WeatherAction;
      reason: string;
    }
  | {
      kind: "time";
      reason: string;
    }
  | {
      kind: "rag";
      reason: string;
    };

interface ChainContext {
  sessionId: string;
  modelConfig: ModelConfigForm;
  lastWeather?: WeatherPayload;
}

interface StreamInput extends ChainContext {
  query: string;
}

interface ToolExecution {
  summary: string;
  weather?: WeatherPayload;
}

const cityProfiles: Record<string, { base: number; humidity: number; conditions: string[] }> = {
  北京: { base: 18, humidity: 38, conditions: ["晴", "多云", "轻霾", "阵风"] },
  上海: { base: 22, humidity: 68, conditions: ["多云", "小雨", "阴", "晴间多云"] },
  广州: { base: 27, humidity: 74, conditions: ["阵雨", "多云", "雷阵雨", "闷热"] },
  深圳: { base: 28, humidity: 76, conditions: ["多云", "阵雨", "晴间多云", "潮湿"] },
  杭州: { base: 23, humidity: 66, conditions: ["小雨", "多云", "阴", "晴"] },
  南京: { base: 22, humidity: 61, conditions: ["多云", "晴", "阵雨", "阴"] },
  成都: { base: 21, humidity: 72, conditions: ["阴", "小雨", "多云", "薄雾"] },
  重庆: { base: 24, humidity: 70, conditions: ["阴", "阵雨", "多云", "闷热"] },
  武汉: { base: 24, humidity: 63, conditions: ["晴", "多云", "阵雨", "湿热"] },
  西安: { base: 20, humidity: 42, conditions: ["晴", "多云", "浮尘", "阴"] },
  天津: { base: 18, humidity: 44, conditions: ["晴", "多云", "阵风", "阴"] },
  苏州: { base: 22, humidity: 68, conditions: ["多云", "小雨", "晴", "阴"] },
  青岛: { base: 17, humidity: 64, conditions: ["海风", "多云", "晴", "小雨"] },
  厦门: { base: 26, humidity: 75, conditions: ["多云", "阵雨", "海风", "晴"] },
  长沙: { base: 25, humidity: 69, conditions: ["多云", "阵雨", "闷热", "晴"] },
  郑州: { base: 21, humidity: 48, conditions: ["晴", "多云", "阵风", "阴"] },
  济南: { base: 20, humidity: 45, conditions: ["晴", "多云", "阵风", "阴"] },
  宁波: { base: 23, humidity: 70, conditions: ["多云", "小雨", "海风", "晴"] },
  福州: { base: 26, humidity: 73, conditions: ["阵雨", "多云", "晴", "潮湿"] },
  昆明: { base: 19, humidity: 52, conditions: ["晴", "多云", "阵雨", "清爽"] },
  沈阳: { base: 15, humidity: 43, conditions: ["晴", "多云", "阵风", "阴"] },
  大连: { base: 16, humidity: 62, conditions: ["海风", "晴", "多云", "小雨"] },
  哈尔滨: { base: 10, humidity: 45, conditions: ["晴", "多云", "阵风", "阴"] },
  海口: { base: 29, humidity: 78, conditions: ["阵雨", "多云", "潮湿", "晴"] },
  三亚: { base: 30, humidity: 76, conditions: ["晴", "阵雨", "海风", "多云"] },
};

const quickWeatherActions: QuickAction[] = [
  { id: "forecast", label: "查看未来7天", prompt: "查看未来7天天气" },
  { id: "clothing", label: "穿衣建议", prompt: "给我穿衣建议" },
  { id: "travel", label: "出行提示", prompt: "给我出行提示" },
];

const weekdayFormatter = new Intl.DateTimeFormat("zh-CN", { weekday: "long" });
const dateFormatter = new Intl.DateTimeFormat("zh-CN", {
  year: "numeric",
  month: "2-digit",
  day: "2-digit",
});
const timeFormatter = new Intl.DateTimeFormat("zh-CN", {
  hour: "2-digit",
  minute: "2-digit",
  second: "2-digit",
  hour12: false,
});

function sleep(ms: number) {
  return new Promise((resolve) => {
    window.setTimeout(resolve, ms);
  });
}

function hashText(text: string) {
  let hash = 0;
  for (const char of text) {
    hash = (hash * 31 + char.charCodeAt(0)) >>> 0;
  }
  return hash;
}

function findCity(query: string, fallback?: string) {
  const normalized = query.replace(/\s+/g, "");
  const knownCity = Object.keys(cityProfiles).find((city) => normalized.includes(city));
  if (knownCity) {
    return knownCity;
  }

  const suffixMatch = normalized.match(/([\u4e00-\u9fa5]{2,6})(?:市)?(?:天气|温度|湿度|风力)/);
  if (suffixMatch?.[1] && !["今天", "现在", "当前", "未来", "最近"].includes(suffixMatch[1])) {
    return suffixMatch[1].replace(/市$/, "");
  }

  return fallback || "北京";
}

function pickWeatherAction(query: string): WeatherAction {
  if (/未来|7天|七天|预报/.test(query)) {
    return "forecast";
  }
  if (/穿衣|衣服|外套|冷不冷|热不热/.test(query)) {
    return "clothing";
  }
  if (/出行|通勤|带伞|雨伞|交通|户外/.test(query)) {
    return "travel";
  }

  return "current";
}

export function analyzeToolNeed(query: string, context: Pick<ChainContext, "lastWeather"> = {}): ToolPlan {
  const normalized = query.trim();
  const weatherIntent = /天气|温度|湿度|风力|下雨|带伞|出行|穿衣|预报|未来|7天|七天/.test(normalized);
  if (weatherIntent) {
    return {
      kind: "weather",
      city: findCity(normalized, context.lastWeather?.city),
      action: pickWeatherAction(normalized),
      reason: "识别到天气或出行相关问题，路由到天气工具。",
    };
  }

  if (/几点|时间|日期|星期|今天几号|当前时间|现在时间/.test(normalized)) {
    return {
      kind: "time",
      reason: "识别到时间日期问题，路由到时间工具。",
    };
  }

  return {
    kind: "rag",
    reason: "未命中本地日常工具，交给企业知识库 RAG 链路。",
  };
}

function buildWeather(city: string): WeatherPayload {
  const today = new Date();
  const profile = cityProfiles[city] || { base: 22, humidity: 58, conditions: ["多云", "晴", "小雨", "阴"] };
  const seed = hashText(`${city}-${dateFormatter.format(today)}`);
  const temperature = profile.base + (seed % 9) - 4;
  const humidity = Math.min(95, Math.max(25, profile.humidity + ((seed >> 4) % 17) - 8));
  const windDirections = ["东北风", "东风", "东南风", "南风", "西南风", "西风", "西北风", "北风"];

  return {
    city,
    condition: profile.conditions[seed % profile.conditions.length],
    temperature,
    humidity,
    windDirection: windDirections[(seed >> 7) % windDirections.length],
    windPower: `${((seed >> 10) % 4) + 2}级`,
    dateLabel: `${dateFormatter.format(today)} ${weekdayFormatter.format(today)}`,
  };
}

function buildForecast(weather: WeatherPayload) {
  return Array.from({ length: 7 }, (_, index) => {
    const date = new Date();
    date.setDate(date.getDate() + index);
    const seed = hashText(`${weather.city}-${index}-${weather.condition}`);
    const offset = (seed % 7) - 3;
    return `${date.getMonth() + 1}/${date.getDate()} ${["晴", "多云", "小雨", "阴", "阵雨"][seed % 5]} ${weather.temperature + offset}°C`;
  }).join("；");
}

export async function executeTool(plan: ToolPlan): Promise<ToolExecution> {
  await sleep(420);

  if (plan.kind === "time") {
    const now = new Date();
    return {
      summary: `当前时间：${dateFormatter.format(now)} ${weekdayFormatter.format(now)} ${timeFormatter.format(now)}`,
    };
  }

  if (plan.kind === "weather") {
    const weather = buildWeather(plan.city);

    if (plan.action === "forecast") {
      return {
        weather,
        summary: `${weather.city}未来7天：${buildForecast(weather)}`,
      };
    }

    if (plan.action === "clothing") {
      const suggestion =
        weather.temperature >= 26
          ? "短袖或轻薄衬衫，注意补水防晒"
          : weather.temperature >= 18
            ? "薄外套或长袖，早晚留意温差"
            : "夹克或毛衣，外出注意保暖";
      return {
        weather,
        summary: `${weather.city}${weather.temperature}°C，建议${suggestion}。`,
      };
    }

    if (plan.action === "travel") {
      const umbrella = /雨|阴|潮湿/.test(weather.condition) ? "建议带伞" : "无需特别带伞";
      return {
        weather,
        summary: `${weather.city}${weather.condition}，${weather.windDirection}${weather.windPower}，${umbrella}，通勤预留10分钟缓冲。`,
      };
    }

    return {
      weather,
      summary: `${weather.city}当前${weather.condition}，${weather.temperature}°C，湿度${weather.humidity}%，${weather.windDirection}${weather.windPower}。`,
    };
  }

  return {
    summary: "交给知识库链路处理。",
  };
}

export function generateResponse(plan: ToolPlan, execution: ToolExecution): ChainDonePayload {
  if (plan.kind === "time") {
    return {
      sessionId: "",
      answer: `${execution.summary}。`,
      source: "时间工具",
      confidence: 1,
      usedWebSearch: false,
    };
  }

  if (plan.kind === "weather") {
    const suffix =
      plan.action === "current"
        ? "需要的话，我也可以继续给你未来7天、穿衣建议或出行提示。"
        : "如需切换城市，直接说城市名加天气即可。";
    return {
      sessionId: "",
      answer: `${execution.summary} ${suffix}`,
      source: "天气工具",
      confidence: 0.96,
      usedWebSearch: false,
      quickActions: plan.action === "current" ? quickWeatherActions : undefined,
      weather: execution.weather,
    };
  }

  return {
    sessionId: "",
    answer: execution.summary,
    source: "知识库",
    confidence: 0,
    usedWebSearch: false,
  };
}

function splitTokens(text: string) {
  const tokens: string[] = [];
  let buffer = "";

  for (const char of Array.from(text)) {
    buffer += char;
    if (buffer.length >= 2 || /[，。；！？”]/.test(char)) {
      tokens.push(buffer);
      buffer = "";
    }
  }

  if (buffer) {
    tokens.push(buffer);
  }

  return tokens;
}

function createToolRecord(plan: ToolPlan, query: string): ToolRecord {
  if (plan.kind === "weather") {
    return {
      id: createId("tool"),
      toolName: "weather",
      title: "WeatherTool.invoke",
      input: `${plan.city} / ${plan.action}`,
      status: "running",
      startedAt: new Date().toISOString(),
    };
  }

  if (plan.kind === "time") {
    return {
      id: createId("tool"),
      toolName: "time",
      title: "TimeTool.invoke",
      input: query,
      status: "running",
      startedAt: new Date().toISOString(),
    };
  }

  return {
    id: createId("tool"),
    toolName: "knowledge_base",
    title: "RAGChain.invoke",
    input: query,
    status: "running",
    startedAt: new Date().toISOString(),
  };
}

export async function* streamLangChainResponse(input: StreamInput): AsyncGenerator<ChainEvent> {
  const plan = analyzeToolNeed(input.query, { lastWeather: input.lastWeather });
  const toolRecord = createToolRecord(plan, input.query);

  yield {
    type: "tool_call",
    record: toolRecord,
  };

  if (plan.kind === "rag") {
    try {
      const response = await sendBackendChat(input.query, input.sessionId, input.modelConfig);
      yield {
        type: "tool_result",
        recordId: toolRecord.id,
        result: `${response.source} / 置信度 ${response.confidence.toFixed(2)}`,
      };

      for (const token of splitTokens(response.answer)) {
        await sleep(18);
        yield { type: "token", token };
      }

      yield {
        type: "done",
        payload: {
          sessionId: response.session_id,
          answer: response.answer,
          source: response.source,
          confidence: response.confidence,
          usedWebSearch: response.used_web_search,
          memorySummary: response.memory_summary,
        },
      };
      return;
    } catch (error) {
      const message = error instanceof Error ? error.message : "未知错误";
      const answer = `我暂时无法连接知识库服务：${message}。建议稍后重试，或咨询景区官方与当地文旅服务热线。`;
      yield {
        type: "tool_result",
        recordId: toolRecord.id,
        result: "知识库链路降级",
      };
      for (const token of splitTokens(answer)) {
        await sleep(18);
        yield { type: "token", token };
      }
      yield {
        type: "done",
        payload: {
          sessionId: input.sessionId,
          answer,
          source: "降级策略",
          confidence: 0,
          usedWebSearch: false,
        },
      };
      return;
    }
  }

  const execution = await executeTool(plan);
  const generated = generateResponse(plan, execution);
  yield {
    type: "tool_result",
    recordId: toolRecord.id,
    result: execution.summary,
  };

  for (const token of splitTokens(generated.answer)) {
    await sleep(22);
    yield { type: "token", token };
  }

  yield {
    type: "done",
    payload: {
      ...generated,
      sessionId: input.sessionId,
    },
  };
}
